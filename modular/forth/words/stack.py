"""Forth stack and words.

Exports: Stack, arithmetic, base, output, help, and error words
Layout: Stack primitives -> numeric and display words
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

from .core import (
    BLOCK_CLOSERS, BLOCK_OPENERS, CORE_VOCABULARY, DOCS, NAME_WORDS,
    PARSE_SKIP, SYNTAX, WORD_GROUPS, Word, WordSpec, _control_words,
    _delete, _format, _method, _mutate, _operand_count, _op, _push_from,
    _radix, _set_item, _source, _stack,
)
from ..parsing import (
    CONSTANTS, DIGITS, ESCAPE, NUMBER_PREFIXES, QUOTED, STRING, TOKEN,
    WORD as TOKEN_WORD, ForthThrow, _Block, _Delimiter, _ForthContinue,
    _ForthExit, _ForthLeave, _InputTokens, _Ref, _check_base,
    _check_python, _format_integer, _record_token_span, _scan_comment,
    _scan_string, _token_pattern, decode_escapes, string_value, tokenize,
)
from ..storage import (
    Library, SaveTracker, _Cell, _SaveFile, _Variables, _literal_value,
    _portable_literal, _valid_py_header,
)
from ..terminal import (
    Terminal, VERSION, _enable_ansi, _error_text, _history_paths,
    _load_history, _style, _use_utf8, readline, term_rows_cols, termios, tty,
)


class ForthStackWords:
    """Method family mixed into Forth."""

    def _clear_stack(self):
        """Clear the stack and flag any loss of preexisting compiler inputs."""
        if self._tracker:
            self._tracker.check_stack(0, clearing=True)
        self.stack.clear()

    def _depth(self):
        """Push the current depth and track its compile-time dependency."""
        if self._tracker:
            self._tracker.check_stack(0)
        self.push(len(self.stack))

    def push(self, val):
        """Place one Python object on the data stack without conversion."""
        self.stack.append(val)

    def pop(self):
        """Remove the top item and track reads across the compiler boundary."""
        if not self.stack:
            raise IndexError("Stack underflow")
        if self._tracker:
            self._tracker.check_stack(len(self.stack) - 1)
        return self.stack.pop()

    def _take(self, count):
        """Pop `count` items, returned deepest first."""
        if type(count) is not int or count < 0:
            raise ValueError("Argument count must be a nonnegative integer")
        if len(self.stack) < count:
            raise IndexError("Stack underflow")
        start = len(self.stack) - count  # also correct when count is 0
        if self._tracker:
            self._tracker.check_stack(start)
        items = self.stack[start:]
        del self.stack[start:]
        return items

    def _shuffle(self, count, order):
        """Replace the top items using the requested permutation."""
        items = self._take(count)
        self.stack.extend(items[k] for k in order)

    def _pick_roll(self, move):
        """Validate the depth before changing the stack."""
        if not self.stack:
            raise IndexError("Stack underflow")
        depth = self.stack[-1]
        if type(depth) is not int or depth < 0:
            raise ValueError("Stack depth must be a nonnegative integer")
        if depth >= len(self.stack) - 1:
            raise IndexError("Stack underflow")
        self.stack.pop()
        index = -1 - depth
        if self._tracker:
            self._tracker.check_stack(len(self.stack) + index)
        self.push(self.stack.pop(index) if move else self.stack[index])

    def _qdup(self):
        """Duplicate the top item only when it is truthy."""
        x = self.pop()
        self.push(x)
        if x:
            self.push(x)

    def _rtop(self, remove=False):
        """Inspect or remove the return-stack top with compiler tracking."""
        if not self.rstack:
            raise IndexError("Return stack underflow")
        if self._tracker:
            self._tracker.check_return_stack(len(self.rstack) - 1)
        return self.rstack.pop() if remove else self.rstack[-1]

    def _divmod(self):
        """Push the remainder followed by the floor quotient."""
        a, b = self._take(2)
        quot, rem = divmod(a, b)
        self.stack += [rem, quot]

    def _star_slash(self):
        """Multiply two operands and floor-divide by the third."""
        a, b, c = self._take(3)
        self.push(a * b // c)

    def _star_slash_mod(self):
        """Push the product's remainder and quotient in Forth order."""
        a, b, c = self._take(3)
        quot, rem = divmod(a * b, c)
        self.stack += [rem, quot]

    def _loop_index(self, level):
        """Push the index of the requested enclosing loop."""
        if len(self.loops) < level:
            raise IndexError("Loop index underflow")
        self.push(self.loops[-level])

    def _leave(self):
        """Signal the innermost loop to stop."""
        raise _ForthLeave("BREAK or LEAVE outside a loop")

    def _continue(self):
        """Signal the innermost loop to begin its next iteration."""
        raise _ForthContinue("CONTINUE outside a loop")

    def _exit(self):
        """Return from the current definition through nested control blocks."""
        raise _ForthExit("EXIT outside a definition")

    def _set_base(self, base):
        """Set the validated radix used for integer input and output."""
        self.vars['base'] = base

    def _to_base(self):
        """Format an integer in the supplied radix without changing BASE."""
        num, base = self._take(2)
        self.push(_format_integer(num, base))

    def _base_to(self):
        """Convert text to an integer using the supplied radix."""
        text, base = self._take(2)
        self.push(int(str(text), _check_base(base)))

    def _display(self, value):
        """Use the current base for integers; preserve other Python objects."""
        if type(value) is int:
            return _format_integer(value, self.vars['base'])
        return str(value)

    def _dot_r(self):
        """Print the value right-aligned in the requested field."""
        num, width = self._take(2)
        self._out(self._display(num).rjust(width))

    def _stack_text(self):
        """Format the depth and contents without consuming any values."""
        items = ' '.join(self._display(x) if type(x) is int else repr(x)
                         for x in self.stack)
        return f"<{len(self.stack)}> {items}"

    def _dot(self):
        """Print and consume the top item using the current numeric base."""
        self._out(f"{self._display(self.pop())} ")

    def _dot_s(self):
        """Display the whole data stack without consuming it."""
        self._out(f"{self._stack_text()} ")

    def _typeof(self):
        """Print the Python type name of the consumed item."""
        self._out(f"{type(self.pop()).__name__} ")

    def _all_word_names(self):
        """Collect dictionary and syntax names for listing and completion."""
        return sorted({
            *self.words, *self.control, *SYNTAX, *self.syntax_aliases
        })

    def _print_columns(self, names):
        """Print word names aligned cleanly into terminal-width columns."""
        if not names:
            return
        _, cols = term_rows_cols()
        width = max(len(w) for w in names) + 2
        per_row = max(1, cols // width)
        for idx in range(0, len(names), per_row):
            chunk = names[idx:idx + per_row]
            line = ''.join(w.ljust(width) for w in chunk).rstrip()
            self._out(line + '\n')

    def _list_words(self):
        """Print all defined dictionary words in aligned columns."""
        self._print_columns(self._all_word_names())

    def _words_like(self, pattern):
        """Print dictionary words containing `pattern`."""
        matches = [w for w in self._all_word_names() if pattern in w]
        self._print_columns(matches)

    def _words_in(self, category):
        """List common words in a named category."""
        if category not in self.word_groups:
            raise NameError(f"Unknown category: {category}")
        self._print_columns(self.word_groups[category])

    @staticmethod
    def _definition_text(name, word):
        """Format stored source consistently for HELP and SEE."""
        if word.kind in ('python', 'constant') and word.source_text:
            if name == word.name:
                return word.source_text
            # A detached synonym must display its own callable spelling.
            if word.kind == 'python':
                _, _, body = word.source_text.partition('\n')
                header = word.source_text.splitlines()[0].split()
                diagram = f" {' '.join(header[2:])}" if len(header) > 2 else ''
                return f"py: {name}{diagram}\n{body}"
            return f"{word.source_text.rsplit(None, 1)[0]} {name}"
        if word.kind == 'constant':
            return f"{word.source[0]} constant {name}"
        suffix = " immediate" if word.immediate else ""
        return f": {name} {' '.join(word.source)} ;{suffix}"

    def _show_help(self, name):
        """Display stack effect and description for `name`."""
        word = self.words.get(name)
        target = self._resolve(name)
        if word and word.doc is not None:
            self._out(f"{word.name}: {word.doc}\n")
        elif word is None and target in DOCS:
            self._out(f"{target}: {DOCS[target]}\n")
        elif word and word.source is not None:
            self._out(self._definition_text(name, word) + "\n")
        elif word:
            self._out(f"{name}: user-defined word\n")
        else:
            raise NameError(f"Undefined word: {name}")

    def _show_see(self, name):
        """A detached synonym must describe its own definition."""
        word = self.words.get(name)
        original = self._resolve(name)
        if original != name and (not word or self.words.get(original) is word):
            self._out(f"synonym {name} {original} ")
        elif word and word.kind == 'defer':
            action = word.cell.value
            label = 'unset' if action is None else getattr(
                action, 'name', 'anonymous')
            self._out(f"defer {name} ( action: {label} ) ")
        elif word and word.source is not None:
            self._out(self._definition_text(name, word) + " ")
        elif word and word.kind == 'value':
            self._out(f"{word.cell.value!r} value {name} ")
        elif word and word.kind == 'variable':
            self._out(f"variable {name} ( value: {word.cell.value!r} ) ")
        elif word and word.kind == 'marker':
            self._out(f"marker {name} ")
        elif self._word_defined(name):
            self._out(f"<built-in word: {original}> ")
        else:
            raise NameError(f"Undefined word: {name}")

    def _key(self):
        """KEY: push the code of one keypress, or -1 at end of input."""
        sys.stdout.flush()
        if sys.stdin.isatty() and termios is None:
            char = msvcrt.getwch()
            if char == '\x03':  # getwch reads Ctrl-C as an ordinary key
                raise KeyboardInterrupt
        elif sys.stdin.isatty():
            saved = termios.tcgetattr(sys.stdin)
            try:
                tty.setcbreak(sys.stdin)
                char = sys.stdin.read(1)
            finally:
                termios.tcsetattr(sys.stdin, termios.TCSADRAIN, saved)
        else:
            char = sys.stdin.read(1)
        self.push(ord(char) if char else -1)

    def _accept(self):
        """ACCEPT: push a line typed by the user."""
        try:
            self.push(input())
        except EOFError:
            self.push('')
        self._midline = False

    def _assert(self):
        """Throw the assertion failure code if the flag is false."""
        if not self.pop():
            raise ForthThrow(-256, "Assertion failed")

    def _throw(self):
        """Raise a Forth exception for a nonzero throw code."""
        code = self.pop()
        if code:
            raise ForthThrow(code)

    def _abort(self):
        """Abort the current computation with the standard throw code."""
        raise ForthThrow(-1, "Aborted")

    def _catch(self):
        """( xt -- 0 | code ) Run xt, trapping THROW and other errors."""
        xt = self._pop_xt()
        stack, rstack = self.stack.copy(), self.rstack.copy()
        try:
            xt()
        except (_ForthExit, _ForthLeave, _ForthContinue, BrokenPipeError):
            raise
        except Exception as err:
            # Preserve the stack lists exposed to Python.
            # Mutable values and other side effects are not rolled back.
            if (self.compiling or self._paused) and not self._compiler_input:
                self._cancel_input()
            self.stack[:] = stack
            self.rstack[:] = rstack
            self.push(getattr(err, 'code', str(err)))
        else:
            self.push(0)
