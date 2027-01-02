"""Forth input.

Exports: Input buffering, token parsing, and Python blocks
Layout: Buffer -> tokenize -> dispatch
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


class ForthInput:
    """Method family mixed into Forth."""

    def tokenize(self, line):
        """Tokenize one source line using the shared parser."""
        return tokenize(line)

    def parse_literal(self, tok):
        """Convert a literal using BASE or an explicit numeric prefix."""
        return _literal_value(tok, self.vars['base'], self._tracker)

    def feed_line(self, line):
        """Interpret one Forth line or collect a complete Python block.

        Keep the original header, body and terminator for inspection and
        saving. Compile a dedented copy only after leaving collection mode,
        so a syntax error cannot strand the interpreter in Python mode.
        Bare blocks run immediately. Named blocks publish their action only
        after compilation succeeds and run separately on every call.
        """
        line = line.rstrip('\r\n')
        if self.py_lines is None:
            self._feed_forth_line(line)
        elif line.strip().lower() == ';py':
            self._finish_python_block(line)
        else:
            self.py_lines.append(line)

    def _feed_forth_line(self, line):
        """Execute a Forth line or begin collecting a standalone PY: block."""
        parts = line.lower().split()
        if not parts or parts[0] != 'py:':
            self.feed_tokens(self.tokenize(line))
            return
        if self._mode() != 'INTERP':
            self._cancel_input()
            raise SyntaxError("PY: cannot be inside a definition or block")
        if not _valid_py_header(parts):
            message = ("Expected PY:, PY: name, or PY: name "
                       "( inputs -- outputs )")
            raise SyntaxError(message)
        if len(parts) >= 2:
            self._check_binding(parts[1])
        # Keep the header with the body so cancellation drops both.
        self.py_lines = [line]

    def _finish_python_block(self, terminator):
        """Compile and run a collected bare block or publish a named block."""
        lines, self.py_lines = self.py_lines, None
        source = textwrap.dedent('\n'.join(lines[1:]))
        parts = lines[0].lower().split()
        if len(parts) == 1:
            exec(compile(source, '<py:>', 'exec'), self._py_namespace())
            return
        self._compile_python(parts[1], source, lines, terminator)

    def _compile_python(self, name, source, lines, terminator):
        """Compile a named block before publishing its dictionary entry.

        Compile dedented source at its original line offset for diagnostics.
        Keep the unmodified lines, including both delimiters, for SEE and
        library saves. Each invocation receives its own namespace copy.
        """
        filename, number = self._location
        # Align tracebacks with the original file, including its header.
        start = max(1, number - len(lines))
        label = f'{filename} (py: {name})'
        code = compile('\n' * start + source, label, 'exec')

        def call():
            """Execute the body in a fresh copy of the VM namespace.

            Using one mapping for globals and locals lets nested functions
            see assignments made during this call. Referenced objects remain
            shared. Preserve exception types while recording the source line
            for CLI diagnostics.
            """
            try:
                exec(code, self._py_namespace().copy())
            except Exception as err:
                # Prefer the innermost line in this block, even when
                # the failing expression belongs to a nested helper.
                number = start + 1
                trace = err.__traceback__
                while trace:
                    if trace.tb_frame.f_code.co_filename == label:
                        number = trace.tb_lineno
                    trace = trace.tb_next
                if not hasattr(err, 'pyforth_location'):
                    with contextlib.suppress(AttributeError, TypeError):
                        err.pyforth_location = f"{label}:{number}"
                raise

        text = '\n'.join(lines + [terminator])
        word = self._define(name, call, [text], kind='python')
        word.source_text = text
        SaveTracker(0, 0).finish(word)

    def _token_name(self, raw):
        """Normalize a token and resolve parser aliases before dispatch."""
        name = raw.lower()
        return self.syntax_aliases.get(name, name)

    def _structure(self, tokens, start=0):
        """Skip parsed names so HELP IF cannot open a conditional."""
        i = start
        while i < len(tokens):
            tok = self._token_name(tokens[i])
            word = getattr(tokens[i], 'word', None) or self.words.get(tok)
            yield i, tok, word
            i += 1 + _operand_count(tok, word)

    def _open_block_depth(self, tokens):
        """Return nesting depth of unclosed IF/DO/BEGIN/CASE blocks."""
        stack = []
        in_colon = self.compiling or self._paused
        paused = self._paused
        # A new THEN alias can close a block later on the same line.
        closers = set()
        for i, t, word in self._structure(tokens):
            # Validate structural syntax even in a branch that never runs.
            # The compiler handles colon bodies, including locals comments.
            if t in ('py:', ';py') and (not in_colon or paused):
                self._cancel_input()
                raise SyntaxError(f"{t.upper()} requires a standalone line")
            if in_colon:
                if t == ';':
                    in_colon = paused = False
                    continue
                if t in ('[', ']'):
                    paused = t == '['
                    continue
                if not paused:
                    continue
            if t in (':', ':noname'):
                in_colon = True
            elif (getattr(word, 'name', None) == 'synonym'
                  and i + 2 < len(tokens)
                  and (self._token_name(tokens[i + 2]) == 'then'
                       or tokens[i + 2].lower() in closers)):
                closers.add(tokens[i + 1].lower())
            elif t in closers and stack and 'then' in stack[-1]:
                stack.pop()
            elif t in BLOCK_OPENERS:
                stack.append(BLOCK_OPENERS[t])
            elif t in BLOCK_CLOSERS and stack and t in stack[-1]:
                stack.pop()
        return len(stack)

    def feed_tokens(self, tokens):
        """Buffer multi-line interactive blocks until balanced, then run."""
        lines = self._pending_lines
        if self._definition_start is not None:
            lines = self._definition_start.lines
        if isinstance(tokens, _InputTokens):
            line = tokens.line
            lines.append(line if line.endswith(('\n', '\r')) else line + '\n')
            spans = tokens.spans
            tokens = list(tokens)
            for index, span in spans.items():
                tokens[index] = _Delimiter(tokens[index], lines, *span)
        if not tokens:
            if not self.pending_tokens:
                self._pending_lines = []
            return
        # Keep the entire block until its closing word arrives.
        if self.pending_tokens:
            self.pending_tokens.extend(tokens)
            tokens = self.pending_tokens
            self.pending_tokens = []
        if self._open_block_depth(tokens):
            self.pending_tokens = list(tokens)
            self._pending_lines = lines
        else:
            self._pending_lines = []
            self.run_tokens(tokens, direct=True)
