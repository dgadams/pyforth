"""Forth execution.

Exports: Evaluation, calls, recovery, and control flow
Layout: Tokens -> calls -> control flow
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


class ForthExecution:
    """Method family mixed into Forth."""

    def _evaluate(self):
        """Interpret a string without treating it as direct source input."""
        # Evaluate one string as a sequence of Forth tokens.
        self.run_tokens(self.tokenize(str(self.pop())))

    def run_tokens(self, tokens, *, source=True, direct=False):
        """Interpret or compile a list of tokens."""
        i = 0
        while i < len(tokens):
            raw = tokens[i]
            tok = self._token_name(raw)
            i += 1
            if source and self.compiling:
                i = self._compile(raw, tok, tokens, i)
            elif tok == ';' and self._paused:
                raise SyntaxError("Missing ] before ;")
            elif tok == ':':
                self._start_definition()
                if isinstance(raw, _Delimiter):
                    self._definition_start = raw
            elif tok.startswith(('."', 's"', 'abort"')) and tok[-1] == '"':
                self._interpret_string(raw, tok)
            elif tok.startswith('.(') and tok[-1] == ')':
                self._out(string_value(raw))
            elif tok == ':noname':
                self._start_definition(False)
            elif tok in ('char', '[defined]', '[undefined]', "[']"):
                self._interpret_operand(tok, tokens, i)
                i += 1
            elif tok in self.control:
                i = self.control[tok](tokens, i, source)
            else:
                # Compiled calls keep their original binding. Invoke here
                # so recursive words do not retain an extra Python frame.
                word = getattr(raw, 'word', None) or self.words.get(tok)
                if word is None:
                    value = self.parse_literal(raw)
                    self.push(value)
                    if direct and self._direct_constant(tokens, i, value):
                        i += 2
                else:
                    if source and self._paused:
                        self._tracker.uses(tok, word)
                    i = self._invoke(word, tok, tokens, i)

    def _interpret_string(self, raw, tok):
        """Print, push or conditionally throw the decoded string."""
        word, text = tok.split('"', 1)[0], string_value(raw)
        if word == '.':
            self._out(text)
        elif word == 's':
            self.push(text)
        elif self.pop():
            raise ForthThrow(-2, text)

    def _interpret_operand(self, tok, tokens, i):
        """Consume one character, definition query or interactive tick."""
        if tok == 'char':
            text = self._next_token(tokens, i, tok, "character")
            self.push(ord(text[0]))
        elif tok == "[']":
            self._tick(self._next_token(tokens, i, tok).lower())
        else:
            self.push(self._defined_token(tok, tokens, i))

    def _invoke(self, word, tok, tokens, i):
        """Call a word and return the next unread token position."""
        # Compiled literals and locals use plain zero-argument actions.
        if not isinstance(word, Word):
            word()
            return i

        if tok == 'immediate' and word.action == self._immediate:
            raw = tokens[i - 1]
            if isinstance(raw, _Delimiter):
                previous = tokens[i - 2] if i >= 2 else None
                self._immediate(raw.immediate_suffix(previous))
                return i

        # A defining word such as ARRAY supplies the name to CONSTANT.
        if self.new_name and word.defines:
            word(self.new_name)
            return i

        count = word.names
        if not count:
            word()
            return i

        end = i + count
        if end > len(tokens):
            raise SyntaxError(f"Missing name after {tok.upper()}")
        word(*(name.lower() for name in tokens[i:end]))
        return end

    def _call(self, body):
        """Run a definition with its own locals, honouring EXIT."""
        outer_locals, self.locals = self.locals, {}
        try:
            self.run_tokens(body, source=False)
        except _ForthExit:
            pass
        finally:
            self.locals = outer_locals

    @contextlib.contextmanager
    def private_stacks(self):
        """Run from interpreter mode with fresh stacks and a shared dictionary.

        Discard unfinished input on exit. Definitions and cell writes persist.
        """
        saved = self.stack, self.rstack, self.loops, self.locals, self.new_name
        self.stack, self.rstack, self.loops, self.locals = [], [], [], {}
        try:
            yield
        finally:
            self._cancel_input()
            (self.stack, self.rstack, self.loops,
             self.locals, self.new_name) = saved

    def _cancel_input(self):
        """Drop an unfinished definition or block; keep the stacks."""
        self._end_definition()
        self.pending_tokens.clear()
        self._pending_lines = []
        self.py_lines = None

    def _reset(self):
        """Discard interpreter state after an error or interrupt."""
        self.stack.clear()
        self.rstack.clear()
        self._cancel_input()
        self.new_name = None
        self.loops.clear()

    def _bounds(self, tokens, i):
        """Link an uncompiled block on demand and locate its delimiters."""
        pos = i - 1
        if not isinstance(tokens[pos], _Block):
            self._link_blocks(tokens, pos)
        block = tokens[pos]
        return block.marks, pos + block.end

    def _exec_if(self, tokens, i, source):
        """Consume the flag and execute only the selected branch."""
        marks, end = self._bounds(tokens, i)
        other = i - 1 + marks[0] if marks else end
        if self.pop():
            self.run_tokens(tokens[i:other], source=source)
        elif marks:
            self.run_tokens(tokens[other + 1:end], source=source)
        return end + 1

    def _exec_case(self, tokens, i, source):
        """selector CASE value OF ... ENDOF ... default ENDCASE.

        The selector is popped on entry, so no branch sees it on the stack.
        """
        marks, end = self._bounds(tokens, i)
        selector = self.pop()
        pos = i - 1
        for k in range(0, len(marks), 2):
            of, endof = pos + marks[k], pos + marks[k + 1]
            self.run_tokens(tokens[i:of], source=source)
            if selector == self.pop():
                self.run_tokens(tokens[of + 1:endof], source=source)
                break
            i = endof + 1
        else:
            self.run_tokens(tokens[i:end], source=source)
        return end + 1

    def _indexed_iteration(self, body, index, source):
        """Restore outer indices on every exit, including LEAVE and THROW."""
        depth = len(self.loops)
        self.loops.append(index)
        try:
            self.run_tokens(body, source=source)
        except _ForthLeave:
            return False
        except _ForthContinue:
            pass
        finally:
            del self.loops[depth:]
        return True

    def _exec_do(self, tokens, i, source):
        """DO excludes the limit, like range(); equal bounds skip the loop.

        LOOP advances by one. +LOOP pops its step after each pass, must
        step toward the limit, and stops on reaching or crossing it.
        CONTINUE jumps straight to that pop, so push the step first.
        Python integers do not wrap.
        """
        limit, idx = self._take(2)
        _, end = self._bounds(tokens, i)
        body, stepped = tokens[i:end], tokens[end].lower() == '+loop'
        if not stepped and idx > limit:
            raise ValueError(
                "Descending DO requires +LOOP with a negative step")
        ascending = idx <= limit
        while (idx < limit) if ascending else (idx > limit):
            if not self._indexed_iteration(body, idx, source):
                break
            step = self.pop() if stepped else 1
            if type(step) is not int or step == 0:
                raise ValueError("LOOP step must be a nonzero integer")
            if (step > 0) != ascending:
                raise ValueError("LOOP step moves away from the limit")
            idx += step
        return end + 1

    def _exec_for(self, tokens, i, source):
        """Push each item of an iterable before running the FOR body."""
        _, end = self._bounds(tokens, i)
        body = tokens[i:end]
        for index, item in enumerate(self.pop()):
            self.push(item)
            if not self._indexed_iteration(body, index, source):
                break
        return end + 1

    def _exec_begin(self, tokens, i, source):
        """Run a BEGIN loop and return the position after its closing word.

        WHILE tests the first part before executing the remainder. UNTIL tests
        after each pass. AGAIN repeats unconditionally. LEAVE and CONTINUE
        to the innermost loop.
        """
        marks, end = self._bounds(tokens, i)
        mid = i - 1 + marks[0] if marks else end
        before, after = tokens[i:mid], tokens[mid + 1:end]
        kind = tokens[end].lower()
        while True:
            try:
                self.run_tokens(before, source=source)
                if kind == 'repeat':
                    if not self.pop():
                        break
                    self.run_tokens(after, source=source)
                elif kind == 'until' and self.pop():
                    break
            except _ForthLeave:
                break
            except _ForthContinue:
                continue
        return end + 1
