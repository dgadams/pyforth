"""Terminal input, output, history, styling, and platform setup.

Exports: Terminal, VERSION, readline, and terminal helpers.
"""

import ast
import builtins
import symtable
import atexit
import getpass
import hashlib
import stat
import socket
import contextlib
import errno
import io
import math
import operator
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from collections.abc import MutableMapping
from dataclasses import dataclass
from typing import Callable, Optional
from weakref import WeakSet
import unicodedata
from pathlib import Path

# Optional on some platforms (notably native Windows).
try:
    import readline
except ImportError:
    readline = None

# Apple libedit emits marked colors before the visible prompt. Load GNU
# readline last so input() and the completer use the same editor.
_libedit_history = None
if (sys.platform == 'darwin' and readline is not None
        and 'libedit' in (readline.__doc__ or '')):
    try:
        import gnureadline
    except ImportError:
        pass
    else:
        _libedit_history = readline
        readline = gnureadline

try:
    import termios
    import tty
except ImportError:
    termios = tty = None

_COLORS = "black red green yellow blue magenta cyan white".split()
_STYLES = dict(reset=0, bold=1, dim=2, underline=4, reverse=7)
for offset, color in enumerate(_COLORS):
    _STYLES[color] = 30 + offset
    _STYLES['bright-' + color] = 90 + offset


VERSION = "3.0.0"


def _style(name):
    """Return the ANSI style sequence when this output supports color."""
    if name not in _STYLES:
        raise ValueError(f"Unknown terminal style: {name}")
    if (not sys.stdout.isatty() or 'NO_COLOR' in os.environ
            or os.getenv('TERM') == 'dumb'):
        return ''
    return f"\033[{_STYLES[name]}m"


def term_rows_cols():
    """Return terminal dimensions as rows followed by columns."""
    cols, rows = shutil.get_terminal_size((80, 24))
    return rows, cols


def _history_paths():
    """History file to write, and an older location to read if it is absent."""
    state = (os.environ.get('XDG_STATE_HOME')
             or os.path.expanduser('~/.local/state'))
    return (os.path.join(state, 'pyforth', 'history'),
            os.path.expanduser('~/.pyforth_history'))


def _load_history():
    """Read the selected editor's history and return its save destination.

    On the first GNU session after libedit, let libedit decode its own
    escaped entries. Copy only newly read entries into GNU history and
    never replace the original file with a different format.
    """
    history, legacy = _history_paths()
    path = history if os.path.exists(history) else legacy
    if _libedit_history is None:
        with contextlib.suppress(OSError):
            readline.read_history_file(path)
        return history

    destination = history + '.gnu'
    with contextlib.suppress(OSError):
        if os.path.exists(destination):
            readline.read_history_file(destination)
        else:
            first = _libedit_history.get_current_history_length() + 1
            _libedit_history.read_history_file(path)
            last = _libedit_history.get_current_history_length()
            for index in range(first, last + 1):
                readline.add_history(_libedit_history.get_history_item(index))
    return destination


def _enable_ansi():
    """Enable escape-code support in older Windows consoles."""
    if os.name != 'nt':
        return
    import ctypes
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.GetStdHandle(-11)  # standard output
    mode = ctypes.c_ulong()
    if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
        # 0x0004: ENABLE_VIRTUAL_TERMINAL_PROCESSING
        kernel32.SetConsoleMode(handle, mode.value | 0x0004)


def _use_utf8():
    """Windows may default to a legacy code page for redirected streams."""
    if os.name != 'nt':
        return
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors=stream.errors)


class Terminal:
    """Terminal output and interactive input inherited by Forth."""

    def _out(self, text):
        """Write program output, remembering whether a line is left open."""
        text = str(text)
        if text:
            try:
                print(text, end='', flush=True)
            except OSError as err:
                # Windows reports a closed pipe as EINVAL.
                if os.name == 'nt' and err.errno == errno.EINVAL:
                    raise BrokenPipeError from err
                raise
            self._midline = not text.endswith('\n')

    def _apply_style(self):
        """Apply the style named on the stack to terminal output."""
        sequence = _style(str(self.pop()))
        if sequence:
            sys.stdout.write(sequence)
            sys.stdout.flush()

    def _layout(self):
        """Scroll everything above the bottom row; put the cursor there."""
        rows, _ = term_rows_cols()
        if self.status_enabled and sys.stdout.isatty() and rows > 1:
            sys.stdout.write(f"\033[1;{rows - 1}r\033[{rows - 1};1H")
            self._bar_row = rows
            sys.stdout.flush()

    def _page(self):
        """Clear the terminal and rebuild the display layout."""
        if sys.stdout.isatty():
            sys.stdout.write("\033[2J")
            self._layout()
            sys.stdout.write("\033[H")
            sys.stdout.flush()
            self._midline = False

    def _clear_status(self):
        """Erase the bar and restore full-screen scrolling, cursor unmoved."""
        if self._midline:
            print()
            self._midline = False
        if self._bar_row is None:
            return
        row = min(self._bar_row, term_rows_cols()[0])
        sys.stdout.write(f"\0337\033[r\033[{row};1H\033[2K\0338")
        sys.stdout.flush()
        self._bar_row = None

    @contextlib.contextmanager
    def lend_display(self, foreground=True):
        """Give foreground programs all rows, then restore scrolling."""
        if not foreground or self._bar_row is None or not sys.stdout.isatty():
            yield
            return
        self._clear_status()
        try:
            yield
        finally:
            rows, _ = term_rows_cols()
            if self.status_enabled and rows > 1:
                # Editors can reset margins or resize the terminal. Index down
                # and move back up to scroll only if on the last row. Save
                # the resulting cursor because setting margins homes it.
                sys.stdout.write(f"\033D\033[A\0337\033[1;{rows - 1}r\0338")
                sys.stdout.flush()
                self._bar_row = rows

    def _status_off(self):
        """Disable the status display and release its reserved row."""
        self.status_enabled = False
        self._clear_status()

    def _status_on(self):
        """Enable the stack display and reserve its terminal row."""
        if not self.status_enabled:
            self.status_enabled = True
            print()  # Intentional: the blank line is needed on Windows.
            self._layout()

    def _draw_status(self):
        """Draw the stack on the reserved bottom row."""
        if not self.status_enabled or not sys.stdout.isatty():
            return
        rows, cols = term_rows_cols()
        if rows <= 1:
            return
        mode = self._mode()
        stack, tail = self._stack_text(), f" [{mode}]"
        room = max(0, cols - len(tail) - 1)
        if len(stack) > room:
            stack = "..." + stack[len(stack) - max(0, room - 3):]
        bar = f" {stack}{tail}"[:cols].ljust(cols)
        sys.stdout.write(f"\0337\033[{rows};1H\033[7m{bar}\033[0m\0338")
        sys.stdout.flush()
        self._bar_row = rows

    def _make_room_for_prompt(self):
        """Windows: keep the line being typed off the status bar."""
        if (os.name != 'nt' or not self.status_enabled
                or not sys.stdout.isatty()):
            return
        if self._bar_row != term_rows_cols()[0]:  # no resize signal here
            self._clear_status()
            self._layout()
        # Scroll if on the last free row, then step back up: one spare line.
        sys.stdout.write("\n\033[A")
        sys.stdout.flush()

    def _completer(self, text, state):
        """Readline asks for successive matches, starting at state zero."""
        if state == 0:
            self._matches = self._completion_options(text)
        return self._matches[state] if state < len(self._matches) else None

    def _completion_options(self, text):
        """Offer completions or indentation at a Python line start."""
        if self.py_lines is not None and not text:
            return ['    ']  # Tab indents Python
        low = text.lower()
        return [w + ' ' for w in self._all_word_names() if w.startswith(low)]

    def _setup_readline(self):
        """Configure tab completion and persistent command history."""
        if readline is None:
            return
        readline.set_completer(self._completer)
        readline.set_completer_delims(' \t\n')
        # macOS Python may use libedit, which has its own binding syntax.
        libedit = 'libedit' in (readline.__doc__ or '')
        readline.parse_and_bind(
            "bind ^I rl_complete" if libedit else "tab: complete")
        readline.set_history_length(1000)
        hist_file = _load_history()
        atexit.register(self._save_history, hist_file)

    @staticmethod
    def _save_history(hist_file):
        """Persist readline history when the history file is available."""
        with contextlib.suppress(OSError):
            folder = os.path.dirname(hist_file)
            os.makedirs(folder, mode=0o700, exist_ok=True)
            # Publish a complete, private file even on the first session.
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                path = os.path.join(tmp, 'history')
                readline.write_history_file(path)
                os.chmod(path, 0o600)
                os.replace(path, hist_file)

    def _mode(self):
        """What the next line of input will be treated as."""
        if self._paused:
            return "BRACKET"
        if self.compiling:
            return "COMPILE"
        if self.pending_tokens:
            return "BLOCK"
        if self.py_lines is not None:
            return "PYTHON"
        return "INTERP"

    def _prompt_fields(self, template):
        """Collect prompt values and fetch optional host data on demand."""
        fields = self._prompt_location_fields(template)
        fields.update(mode=self._mode(), version=VERSION, pid=os.getpid(),
                      time=time.strftime('%H:%M'))
        fields.update(self._prompt_identity_fields(template))
        return fields

    def _prompt_location_fields(self, template):
        """Return safe working-directory and interpreter-state values."""
        try:
            cwd = os.getcwd()
        except OSError:
            cwd = '?'
        shortcwd = cwd
        if '{shortcwd}' in template:
            try:
                relative = Path(cwd).relative_to(Path.home())
            except (ValueError, RuntimeError, OSError):
                pass  # Outside home or no home directory available.
            else:
                shortcwd = str(Path('~') / relative)

        return {'cwd': self._printable(cwd),
                'shortcwd': self._printable(shortcwd),
                'depth': len(self.stack), 'status': self.status}

    def _prompt_identity_fields(self, template):
        """Fetch optional account and host values with printable fallbacks."""
        fields = {}
        if '{user}' in template:
            try:
                fields['user'] = self._printable(getpass.getuser())
            except (KeyError, OSError, ImportError):
                fields['user'] = '?'
        if '{host}' in template or '{hostname}' in template:
            try:
                host = self._printable(socket.gethostname())
            except OSError:
                host = '?'
            fields.update(hostname=host, host=host.split('.')[0])
        return fields

    @staticmethod
    def _printable(value):
        """Replace control characters before displaying external text."""
        return ''.join(char if char.isprintable() else '?' for char in value)

    def _prompt_str(self):
        """Render the current prompt without losing the continuation cue.

        A template lacking a mode field falls back to the continuation prompt
        during multiline input, before any fields are collected.
        """
        continuing = self._mode() != "INTERP"
        template = self.prompt_template()
        if continuing and '{mode}' not in template:
            return ".. "
        fields = self._prompt_fields(template)

        def expand(match):
            """Expand a prompt field, preserving unrecognized placeholders."""
            key = match[1]
            if key in _STYLES:
                return _style(key)
            if key == 'failure':
                if not self.status:
                    return ''
                return f"{_style('red')}({self.status}){_style('reset')} "
            return str(fields.get(key, match[0]))

        return re.sub(r'{([a-z-]+)}', expand, template)

    def _prepare_terminal(self):
        """Enable terminal escapes before drawing the first page."""
        _enable_ansi()
        self._page()

    def _read_line_input(self):
        """Read a line without counting ANSI styling as cursor width."""
        prompt = self._prompt_str()
        if readline and sys.stdin.isatty() and sys.stdout.isatty():
            sgr = r'\033\[[\d;]*m'
            if 'libedit' not in (readline.__doc__ or ''):
                prompt = re.sub(sgr, lambda m: '\001' + m[0] + '\002', prompt)
            elif re.search(sgr, prompt):
                # Apple libedit emits marked escapes before the visible
                # prompt, losing the colors. Print details outside the editor
                # and start editing at column one with a plain, redrawable cue.
                label = re.sub(r'(?:' + sgr + r'|\s)+$', '', prompt)
                header, _, tail = label.rpartition(' ')
                cue = re.sub(sgr, '', tail)
                if not header or not cue:
                    header, cue = prompt, '>'
                if not header.endswith('\033[0m'):
                    header += '\033[0m'
                self._out(header + '\n')
                prompt = cue + ' '
        return input(prompt)

    def _on_resize(self, _signum, _frame):
        """Move the status bar and prompt to the new bottom rows."""
        if not self.status_enabled or not self._reading:
            return
        self._clear_status()
        sys.stdout.write("\r\033[2K")
        self._layout()
        buf = readline.get_line_buffer() if readline else ''
        sys.stdout.write("\033[2K" + self._prompt_str() + buf)
        self._draw_status()

    def _read_repl_line(self):
        """Draw the prompt and read one line while tracking child changes."""
        self._make_room_for_prompt()
        self._draw_status()
        self._reading = True
        try:
            return self._read_line_input()
        finally:
            self._reading = False

    def _run_repl_line(self, line):
        """Execute a line and close any output line it leaves open."""
        self._midline = False
        self.feed_line(line)
        if self._midline:
            self._out('\n')

    def _handle_repl_input_error(self, error):
        """Cancel continued input and report an EOF or prompt interrupt."""
        self._cancel_input()
        if isinstance(error, EOFError):
            print()
            return False
        print("^C")
        return True

    def repl(self):
        """Run interactive REPL with status bar, tab-complete & history."""
        self._setup_readline()
        if hasattr(signal, 'SIGWINCH'):
            signal.signal(signal.SIGWINCH, self._on_resize)
        while True:
            try:
                try:
                    line = self._read_repl_line()
                except (EOFError, KeyboardInterrupt) as error:
                    if self._handle_repl_input_error(error):
                        continue
                    break
                self._run_repl_line(line)
            except KeyboardInterrupt:
                print("\nInterrupted")
                self._reset()
            except Exception as err:
                print(f"\nError: {_error_text(err)}")
                self._reset()


def _error_text(err):
    """Include the original Python location when a named call fails."""
    location = getattr(err, 'pyforth_location', None)
    return f"{location}: {err}" if location else str(err)
