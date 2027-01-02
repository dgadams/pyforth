"""Forth compiler.

Exports: Word lookup, definitions, operands, and block linking
Layout: Lookup -> compile -> link
"""

import ast
import builtins
import contextlib
import errno
import getpass
import hashlib
import io
import math
import operator
import os
import re
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import textwrap
import time
import unicodedata
from collections.abc import MutableMapping
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional
from weakref import WeakSet

from .words.core import (
    BLOCK_CLOSERS, BLOCK_OPENERS, CORE_VOCABULARY, DOCS, NAME_WORDS,
    PARSE_SKIP, SYNTAX, WORD_GROUPS, Word, WordSpec, _control_words,
    _delete, _format, _method, _mutate, _operand_count, _op, _push_from,
    _radix, _set_item, _source, _stack,
)
from .parsing import (
    CONSTANTS, DIGITS, ESCAPE, NUMBER_PREFIXES, QUOTED, STRING, TOKEN,
    WORD as TOKEN_WORD, ForthThrow, _Block, _Delimiter, _ForthContinue,
    _ForthExit, _ForthLeave, _InputTokens, _Ref, _check_base,
    _check_python, _format_integer, _record_token_span, _scan_comment,
    _scan_string, _token_pattern, decode_escapes, string_value, tokenize,
)
from .storage import (
    Library, SaveTracker, _Cell, _SaveFile, _Variables, _literal_value,
    _portable_literal, _valid_py_header,
)
from .terminal import (
    Terminal, VERSION, _enable_ansi, _error_text, _history_paths,
    _load_history, _style, _use_utf8, readline, term_rows_cols, termios, tty,
)


class ForthCompiler:
    """Method family mixed into Forth."""

    def _word_defined(self, name):
        """Check dictionary entries, syntax and built-in literal names."""
        name = name.lower()
        return (name in CONSTANTS or name in self.words or name in self.control
                or name in SYNTAX or name in self.syntax_aliases)

    @staticmethod
    def _next_token(tokens, i, tok, what="name"):
        """The token that a parsing word such as CHAR or ['] reads."""
        if i >= len(tokens):
            raise SyntaxError(f"Missing {what} after {tok.upper()}")
        return tokens[i]

    def _lookup(self, name):
        """The dictionary entry for a lower-case name."""
        if name not in self.words:
            raise NameError(f"Undefined word: {name}")
        return self.words[name]

    def _defined_token(self, tok, tokens, i):
        """Evaluate a definition query and track its reload assumptions."""
        name = self._next_token(tokens, i, tok)
        if self._tracker:
            name = name.lower()
            if name in self.words:
                self._tracker.uses(name, self.words[name])
            elif not self._word_defined(name):
                self._tracker.expects_absent(name)
            elif (name in self.syntax_aliases
                  and name not in self._startup_aliases):
                self._tracker.issue(f"unsaved syntax alias {name}")
        return self._word_defined(name) == (tok == '[defined]')

    def _start_definition(self, name=None):
        """Enter compile state. None: read a name next. False: :NONAME."""
        if self._paused or self.compiling:
            raise SyntaxError("Nested definition")
        self._latest = None
        self._tracker = SaveTracker(len(self.stack), len(self.rstack))
        self.compiling = True
        self.current_word = name

    def _end_definition(self):
        """Reset compiler state without mutating a finished word's body."""
        self._tracker = None
        self._definition_start = None
        self.compiling = self._paused = False
        self.current_word = None
        self.current_def = []
        self.local_names = set()

    def lookup(self, name):
        """Return the current execution token for a dictionary word."""
        return self._lookup(name.lower())

    def define(self, name, action):
        """Register a zero-argument Python action and return its token."""
        if not name or any(c.isspace() for c in name):
            raise ValueError("Expected one word name")
        if not callable(action):
            raise TypeError("Expected a callable")
        return self._define(name.lower(), action)

    def define_immediate(self, name, action):
        """Register a Python callback that runs during compilation."""
        word = self.define(name, action)
        word.immediate = True
        return word

    def execute_word(self, name):
        """Resolve a name now and invoke its zero-operand action."""
        self.lookup(name)()

    def next_token(self):
        """Consume one source token from the active compiler callback."""
        if self._compiler_input is None:
            raise SyntaxError("No active compiler input")
        tokens, i = self._compiler_input
        if i >= len(tokens) or tokens[i] == ';':
            raise SyntaxError("Missing compiler operand")
        self._compiler_input = tokens, i + 1
        return tokens[i]

    def _check_compiling(self):
        """Require a definition with an active body before emitting code."""
        if not self.compiling or self.current_word is None:
            raise SyntaxError("Expected an active definition")

    def compile_literal(self, value):
        """Compile a push of the supplied object into the current body."""
        self._check_compiling()
        self.current_def.append(self._literal(repr(value), value))

    def compile_call(self, name):
        """Bind a call now and record the dependency needed during reload."""
        self._check_compiling()
        word = self.lookup(name)
        if word.names:
            raise SyntaxError("Cannot emit a parsing word without operands")
        self._tracker.uses(name.lower(), word)
        self.current_def.append(_Ref(name, word))

    def _compile_top(self):
        """Compile the current top value as a literal."""
        self._check_compiling()
        self.compile_literal(self.pop())

    def _pause_compilation(self):
        """Interpret bracketed input while retaining the unfinished body."""
        self._check_compiling()
        self.compiling, self._paused = False, True

    def _resume_compilation(self):
        """Resume the paused compiler after a matching closing bracket."""
        if not self._paused:
            raise SyntaxError("Unexpected ]")
        self.compiling, self._paused = True, False

    def _immediate(self, suffix=" immediate"):
        """Mark the latest eligible colon definition and retain its suffix."""
        word = self._latest
        if (self.compiling or self._paused or word is None
                or self.words.get(word.name) is not word or word.defines):
            raise SyntaxError("IMMEDIATE needs a completed named definition")
        if word.source_text is not None and not word.immediate:
            word.source_text += suffix
            self._record_binding(word.name)
        word.immediate = True

    def _literal(self, source, value):
        """A compiled token that pushes a value fixed at compile time."""
        return _Ref(source, lambda: self.push(value))

    def _compile(self, raw, tok, tokens, i):
        """Compile one token and return the next unread position.

        Bind known calls immediately so redefinitions cannot change them.
        Leave forward references as strings for lookup when the word runs.
        """
        if self.current_word is None:
            if tok == ';':
                raise SyntaxError("Missing name after :")
            self.current_word = raw.lower()
        elif tok in ('[defined]', '[undefined]', 'char'):
            self._compile_operand(raw, tok, tokens, i)
            i += 1
        elif tok == '{:':
            i = self._compile_locals(tokens, i)
        elif tok in self.local_names:
            self.current_def.append(
                _Ref(raw, lambda: self.push(self.locals[tok])))
        elif (store := self._compile_store(raw, tok, tokens, i)) is not None:
            self.current_def.append(store)
            i += 1
        elif tok == ';':
            self._finish_definition(raw)
        elif tok in ('py:', ';py'):
            # Parsed operands such as HELP PY: have already been consumed.
            # A delimiter here would otherwise become an unusable call.
            self._cancel_input()
            raise SyntaxError(f"{tok.upper()} requires a standalone line")
        elif tok == ']':
            raise SyntaxError('Unexpected ]')
        elif tok == 'recurse':
            self._compile_recurse()
        elif tok == "[']":
            self._compile_operand(raw, tok, tokens, i)
            i += 1
        else:
            return self._compile_call_or_literal(raw, tok, tokens, i)
        return i

    def _compile_operand(self, raw, tok, tokens, i):
        """Bind a literal with one parsed operand, retaining its spelling.

        Definition queries and ticks record the binding needed at reload.
        Keep tick dispatch after local-name resolution in the caller.
        """
        if tok == 'char':
            text = self._next_token(tokens, i, tok, "character")
            value = ord(text[0])
        elif tok == "[']":
            text = self._next_token(tokens, i, tok)
            name = text.lower()
            value = self._lookup(name)
            self._tracker.uses(name, value)
        else:
            value = self._defined_token(tok, tokens, i)
            text = tokens[i]
        self.current_def.append(self._literal(f"{raw} {text}", value))

    def _compile_recurse(self):
        """Leave a reference to the current named definition for linking."""
        if self.current_word is False:
            raise SyntaxError("RECURSE needs a named definition")
        self.current_def.append(_Ref(self.current_word))

    def _compile_call_or_literal(self, raw, tok, tokens, i):
        """Bind known words and numbers now; leave forward calls for later."""
        if tok in self.control or tok in SYNTAX:
            name = raw.lower()
            if (name in self.syntax_aliases
                    and name not in self._startup_aliases):
                self._tracker.uses(name, None)
            self.current_def.append(self.syntax_aliases.get(name, raw))
        elif tok in self.words:
            word = self.words[tok]
            self._tracker.uses(tok, word)
            if word.immediate:
                outer = self._compiler_input
                self._compiler_input = tokens, i
                try:
                    word()
                    return self._compiler_input[1]
                finally:
                    self._compiler_input = outer
            self.current_def.append(_Ref(raw, word))
            # Arguments such as HELP CHAR are names, not instructions.
            count = _operand_count(tok, word)
            if word.name == "'" and word.kind == "builtin" and i < len(tokens):
                name = tokens[i].lower()
                self._tracker.uses(name, self.words.get(name))
            if count and i + count <= len(tokens):
                self.current_def.extend(tokens[i:i + count])
                return i + count
        else:
            try:
                value = self.parse_literal(raw)
            except NameError:
                self._tracker.uses(tok, None)
                self.current_def.append(raw)
            else:
                self.current_def.append(self._literal(raw, value))
        return i

    def _compile_store(self, raw, tok, tokens, i):
        """Bind TO name or IS name at compile time.

        Return None when this is not a TO or IS on a known local, VALUE
        or DEFER; the caller then compiles it as an ordinary word.
        """
        if tok not in ('to', 'is') or i >= len(tokens):
            return None
        name = tokens[i].lower()
        source = f"{raw} {tokens[i]}"

        if tok == 'to' and name in self.local_names:
            def assign():
                """Store the top value in this invocation's local binding."""
                self.locals[name] = self.pop()

            return _Ref(source, assign)

        # A user word called TO or IS, or a synonym, keeps its own meaning.
        builtin = self._kind(tok) == 'builtin' and self.words[tok].name == tok
        kind = 'value' if tok == 'to' else 'defer'
        if not builtin or self._kind(name) != kind:
            return None
        target = self.words[name]
        self._tracker.uses(name, target)
        read = self.pop if tok == 'to' else self._pop_xt

        def update():
            """Assign through the cell captured at compile time."""
            self._assign(target.cell, read())

        return _Ref(source, update)

    def _compile_locals(self, tokens, i):
        """{: a b | c -- comment :} on one line; return the next index."""
        end = next((k for k in range(i, len(tokens)) if tokens[k] == ':}'),
                   None)
        if end is None:
            raise SyntaxError("{: needs :} on the same line")
        names = [t.lower() for t in tokens[i:end]]
        if '--' in names:
            names = names[:names.index('--')]
        bar = names.index('|') if '|' in names else len(names)
        args, spare = names[:bar], names[bar + 1:]
        for name in args + spare:
            if name in self.local_names:
                raise SyntaxError(f"Duplicate local name: {name}")
            self.local_names.add(name)
            if (name in self.control or name in SYNTAX
                    or name in self.syntax_aliases):
                raise SyntaxError(f"Invalid local name: {name}")

        def bind():
            """Initialize argument and scratch locals for one invocation."""
            values = self._take(len(args))
            self.locals.update(zip(args, values))
            self.locals.update(dict.fromkeys(spare, 0))

        source = ' '.join(['{:', *tokens[i:end], ':}'])
        self.current_def.append(_Ref(source, bind))
        return end + 1

    def _link_blocks(self, body, start=None):
        """Link a definition at compile time or a block on demand.

        IF 10 ELSE 20 THEN has marks=[2] and end=4. All offsets start
        at IF, so they still work when the body is sliced out of a loop.
        """
        # A definition links every block. Interactive execution only
        # needs the block beginning at start and its nested blocks.
        openers = []
        defines = False
        for i, tok, word in self._structure(body, start or 0):
            if isinstance(word, Word) and word.defines:
                defines = True
            if tok in BLOCK_OPENERS:
                body[i] = _Block(body[i])
                openers.append(i)
            elif tok in ('else', 'while', 'of', 'endof'):
                if not openers:
                    raise SyntaxError(f"Unexpected {tok.upper()}")
                pos = openers[-1]
                body[pos].mark(tok, i - pos)
            elif tok in BLOCK_CLOSERS:
                if not openers:
                    raise SyntaxError(f"Unexpected {tok.upper()}")
                pos = openers.pop()
                body[pos].close(tok, i - pos)
                if start is not None and not openers:
                    break
        if openers:
            raise SyntaxError(f"Unmatched {body[openers[-1]].upper()}")
        return defines

    def _finish_definition(self, last):
        """Link the completed body and publish its stable execution target.

        Anonymous bodies leave an execution token. Named bodies also receive
        declaration and dependency metadata. Resolve RECURSE only after
        the final Word exists so later redefinitions cannot redirect it.
        """
        start = self._definition_start
        name, body = self.current_word, self.current_def
        tracker = self._tracker
        defines = self._link_blocks(body)
        self._end_definition()
        if name is False:
            self.push(Word('anonymous', lambda: self._call(body), body))
            return
        if defines:
            word = self._defining_word(body)
        else:
            word = lambda: self._call(body)
        word = self._define(name, word, body, names=int(defines),
                            defines=defines)
        if start is not None:
            word.source_text = start.through(last)
            tracker.finish(word)
        self._latest = word
        for item in body:
            if isinstance(item, _Ref) and item.word is None:
                item.word = word  # RECURSE

    def _defining_word(self, body):
        """A definition that names what it creates from its caller's input."""
        def builder(name):
            """Supply the caller's name until this defining word returns."""
            outer, self.new_name = self.new_name, name
            try:
                self._call(body)
            finally:
                self.new_name = outer

        return builder
