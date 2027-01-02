"""Forth IO and Python words.

Exports: Arguments, source loading, files, shell hooks, and Python interop
Layout: Input sources -> IO words -> Python bridge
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


class ForthIO:
    """Method family mixed into Forth."""

    def _arg(self):
        """Push an indexed script argument or an empty string if missing."""
        n = int(self.pop())
        self.push(self.args[n] if 0 <= n < len(self.args) else '')

    def _next_arg(self):
        """Remove and push the next argument, retaining the script path."""
        self.push(self.args.pop(1) if len(self.args) > 1 else '')

    def _setenv(self):
        """Set the named environment variable to the supplied text."""
        value, name = self._take(2)
        os.environ[str(name)] = str(value)

    def _source_path(self):
        """Pop a source file name, relative to the including file."""
        path = Path(str(self.pop())).expanduser()
        if self.source_dirs and not path.is_absolute():
            path = Path(self.source_dirs[-1]) / path
        return str(path)

    def _include(self):
        """Load and execute a Forth source file from stack path."""
        self.load_file(self._source_path())

    def _require(self):
        """Like INCLUDE, but skip a file that was already loaded."""
        path = self._source_path()
        if os.path.realpath(path) not in self.required:
            self.load_file(path)

    def load_stream(self, stream, name="<stdin>"):
        """Run a text stream and report errors with source locations."""
        outer = self._location
        try:
            self._read_stream(stream, name)
        except KeyboardInterrupt:
            self._cancel_input()
            raise
        except Exception:
            # A stream can fail between lines, outside the dispatcher's
            # exception handler. Never leave a partial Python header live.
            if self.py_lines is not None:
                self._cancel_input()
            raise
        finally:
            self._location = outer

    def _read_stream(self, stream, name):
        """Feed numbered lines and attach file context to execution errors.

        Skip an initial shebang. Preserve Forth throw codes for an enclosing
        CATCH and discard unfinished input on errors or unexpected EOF. The
        enclosing stream restores its location when a nested load returns.
        """
        for lineno, line in enumerate(iter(stream.readline, ''), 1):
            self._location = name, lineno
            if lineno == 1 and line.startswith('#!'):
                continue
            try:
                self.feed_line(line)
            except ForthThrow as err:
                if name != "<stdin>":
                    # Re-raise as is, to keep the code for an enclosing CATCH.
                    err.location = err.location or f"{name}:{lineno}"
                    raise
                self._cancel_input()
                detail = _error_text(err)
                raise RuntimeError(f"{name}:{lineno}: {detail}") from err
            except BrokenPipeError:
                raise
            except Exception as err:
                self._cancel_input()
                detail = _error_text(err)
                raise RuntimeError(f"{name}:{lineno}: {detail}") from err
        if self._mode() != "INTERP":
            message = f"Unclosed block or definition in {name}"
            if self.py_lines:
                header = self.py_lines[0].strip()
                first = self._location[1] - len(self.py_lines) + 1
                message = f"{name}:{first}: Unclosed {header}, expected ;py"
            self._cancel_input()
            raise SyntaxError(message)

    def load_file(self, path):
        """Run a Forth source file, reporting the line of any error."""
        with open(path, encoding='utf-8') as handle:
            key = os.path.realpath(path)
            seen = key in self.required
            self.required[key] = True
            # Restore the parent directory even if the file fails.
            self.source_dirs.append(os.path.dirname(os.path.abspath(path)))
            try:
                self.load_stream(handle, path)
            except (Exception, KeyboardInterrupt):
                if not seen:
                    self.required.pop(key, None)  # allow another try
                raise
            finally:
                self.source_dirs.pop()

    def _shell(self, command, **options):
        """Run a child shell and remember its exit status."""
        result = subprocess.run(str(command), shell=True, **options)
        self.status = result.returncode
        return result

    def _capture(self):
        """Capture shell output and strip trailing newlines."""
        result = self._shell(self.pop(), stdout=subprocess.PIPE, text=True,
                             errors='replace')
        self.push(result.stdout.rstrip('\n'))

    def _err(self, text):
        """Flush normal output before writing a diagnostic to stderr."""
        sys.stdout.flush()
        print(text, end='', file=sys.stderr, flush=True)

    def _read_file(self):
        """Read a UTF-8 file and push its contents."""
        path = Path(str(self.pop())).expanduser()
        self.push(path.read_text(encoding='utf-8'))

    def _write_file(self):
        """Replace a file with the supplied UTF-8 text."""
        text, path = self._take(2)
        Path(str(path)).expanduser().write_text(str(text), encoding='utf-8')

    def _append_file(self):
        """Append UTF-8 text to the supplied path."""
        text, path = self._take(2)
        path = Path(str(path)).expanduser()
        with path.open('a', encoding='utf-8') as handle:
            handle.write(str(text))

    @staticmethod
    def _file_ior(err):
        """Return the system error number or a bad-handle fallback."""
        return getattr(err, 'errno', None) or errno.EBADF

    def _open_file(self, create):
        """Open or create a UTF-8 stream and push its handle and I/O result.

        Validate access before requesting truncation. If descriptor wrapping
        fails, close it before reporting the error to Forth.
        """
        path, mode = self._take(2)
        modes = {'r/o': (os.O_RDONLY, 'r'),
                 'w/o': (os.O_WRONLY, 'w'),
                 'r/w': (os.O_RDWR, 'r+')}
        # O_TRUNC can erase an existing file even with O_RDONLY.
        if mode not in modes or (create and mode == 'r/o'):
            self.stack.extend((None, errno.EINVAL))
            return
        flags, py_mode = modes[mode]
        if create:
            flags |= os.O_CREAT | os.O_TRUNC
        try:
            fd = os.open(Path(str(path)).expanduser(), flags, 0o666)
            try:
                handle = os.fdopen(fd, py_mode, encoding='utf-8')
            except Exception:
                os.close(fd)
                raise
        except (OSError, ValueError) as err:
            self.stack.extend((None, self._file_ior(err)))
        else:
            self.stack.extend((handle, 0))

    def _push_ior(self, action):
        """Run a file operation and push 0, or an error code."""
        try:
            action()
        except (AttributeError, OSError, ValueError) as err:
            self.push(self._file_ior(err))
        else:
            self.push(0)

    def _close_file(self):
        """Close the supplied handle and push its I/O result."""
        handle = self.pop()
        self._push_ior(lambda: handle.close())

    def _read_line(self):
        """Push line text, a flag distinguishing EOF and the I/O result."""
        handle = self.pop()
        try:
            line = handle.readline()
        except (AttributeError, OSError, ValueError) as err:
            self.stack.extend(('', False, self._file_ior(err)))
        else:
            self.stack.extend((line.removesuffix('\n'), line != '', 0))

    def _write_line(self):
        """Write one line with a trailing newline and push the I/O result."""
        line, handle = self._take(2)
        self._push_ior(lambda: handle.write(f"{line}\n"))

    def _time_date(self):
        """Push local time and date from seconds through year."""
        now = time.localtime()
        self.stack.extend((now.tm_sec, now.tm_min, now.tm_hour,
                           now.tm_mday, now.tm_mon, now.tm_year))

    def _py_namespace(self):
        """Globals shared by py: blocks, py-eval and py-call."""
        self.py_env.update(vm=self, stack=self.stack, vars=self.vars,
                           push=self.push, pop=self.pop)
        return self.py_env

    def _eval(self, expr):
        """Evaluate an expression in this VM's shared Python namespace."""
        return eval(expr, self._py_namespace())

    def _py_eval(self):
        """Evaluate the top string and push the resulting Python object."""
        self.push(self._eval(str(self.pop())))

    def _py_call(self):
        """Call a Python function: arg1 arg2 2 "math.pow" py-call."""
        argc, name = self._take(2)
        args = self._take(argc)
        res = self._eval(name)(*args)
        if res is not None:
            self.push(res)
