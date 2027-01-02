"""PFSH session and terminal.

Exports: Directory, history, terminal, and completion methods
Layout: Session -> terminal hooks -> completion
"""

import contextlib
import difflib
import errno
import fnmatch
import glob
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .jobs import _Job, _Jobs, _foreground, _terminal_fd
from forth import Forth
from forth.words.core import WordSpec, _method, _push_from
from forth.terminal import readline, termios
from .parser import (
    _ASSIGNMENT, _BUILTINS, _CHAIN, _NAME, _OPERATOR, _PART, _REDIRECT,
    _SHELL_WORDS, _UNSUPPORTED, _VARIABLE, _Command, _CommandGroup,
    _Redirect, _Stage, _UnsupportedSyntax, _executables, _expand_text,
    _expand_word, _parse_commands, _parameter, _path_options, _redirect_files,
    _span_end, _tokens,
)
from .words import SHELL_DOCS, _SHELL_VOCABULARY


class ShellSession:
    """Method family mixed into Shell."""

    def _wait_word(self, foreground=False):
        """Wait for the numbered job and push its status."""
        self.status = self.jobs.wait(self.pop(), foreground)
        self.push(self.status)

    def _install_words(self):
        """Bind OS operations to this interpreter. shell.fs composes them."""
        for name, spec in _SHELL_VOCABULARY.items():
            if spec.bind is not None:
                self._define(name, spec.bind(self), kind='builtin')

    def _original_cd(self):
        """Check that CD still points to the original directory action."""
        word = self.words.get('cd')
        return (word is not None and word.origin == 'shell'
                and word.name == 'cd')

    @staticmethod
    def _cd(path, *, expand=True):
        """Change directories, update PWD and return the old path."""
        previous = os.getcwd()
        os.chdir(os.path.expanduser(path) if expand else path)
        os.environ['OLDPWD'] = previous
        os.environ['PWD'] = os.getcwd()
        return previous

    def _pushd(self):
        """Save the old directory after a successful directory change."""
        self._dirs.append(self._cd(self.pop()))

    def _popd(self):
        """Return to the saved directory and remove it only on success."""
        if not self._dirs:
            raise IndexError("Directory stack empty")
        self._cd(self._dirs[-1])
        self._dirs.pop()  # Keep inaccessible paths available for a retry.

    def _glob(self):
        """Push sorted matches after expanding a leading home directory."""
        self.push(sorted(glob.glob(os.path.expanduser(self.pop()))))

    def _history(self):
        """Push a snapshot of the available readline history."""
        if readline is None:
            self.push([])
            return
        count = readline.get_current_history_length()
        self.push([readline.get_history_item(i) for i in range(1, count + 1)])

    def _prepare_terminal(self):
        """Restore interrupt handling before preparing the terminal display."""
        # A launcher may ignore interrupts. Restore Ctrl+C for the shell
        # and the foreground programs it starts.
        if (os.name == 'posix'
                and signal.getsignal(signal.SIGINT) == signal.SIG_IGN):
            signal.signal(signal.SIGINT, signal.default_int_handler)
        super()._prepare_terminal()

    def _child_changed(self, *_):
        """Refresh background jobs while the prompt is waiting for input."""
        # The foreground wait owns waitpid while a command is executing.
        if self._reading:
            self._reading = False
            try:
                self.jobs.refresh()
            finally:
                self._reading = True

    def repl(self):
        """Run the interactive shell and restore the previous child handler."""
        if os.name != 'posix':
            return super().repl()
        old = signal.signal(signal.SIGCHLD, self._child_changed)
        try:
            super().repl()
        finally:
            signal.signal(signal.SIGCHLD, old)

    def _setup_readline(self):
        """Configure history and editing for the readline backend."""
        super()._setup_readline()
        if readline is None:
            return
        try:
            limit = int(os.getenv('PFSH_HISTSIZE', '1000'))
        except ValueError:
            limit = 1000
        self._history_limit = limit if 0 < limit <= 2**31 - 1 else 1000
        readline.set_history_length(self._history_limit)
        if hasattr(readline, 'set_auto_history'):
            readline.set_auto_history(False)
        if 'libedit' in (readline.__doc__ or ''):
            bindings = ('bind "^[[A" ed-search-prev-history',
                        'bind "^[[B" ed-search-next-history',
                        'bind ^R em-inc-search-prev')
        else:
            bindings = (r'"\e[A": history-search-backward',
                        r'"\e[B": history-search-forward',
                        r'"\C-r": reverse-search-history')
        for binding in bindings:
            readline.parse_and_bind(binding)
        self._remember_line('')

    def _remember_line(self, line):
        """Record interactive input according to the shell history policy."""
        if readline is None or self._history_limit is None:
            return
        count = readline.get_current_history_length()
        if (line.strip() and hasattr(readline, 'set_auto_history')
                and (not count or readline.get_history_item(count) != line)):
            readline.add_history(line)
            count += 1
        for _ in range(count - self._history_limit):
            readline.remove_history_item(0)

    def _completion_options(self, text):
        """Choose completions using the text before the cursor and the input
        mode.

        Delegate Python indentation to the interpreter. In command mode
        distinguish executable names from arguments, redirections and job
        numbers. Retain Forth candidates when either language can begin the
        line.
        """
        if readline is None or self.py_lines is not None:
            return super()._completion_options(text)
        before = readline.get_line_buffer()[:readline.get_begidx()]
        line, prefix, native, shell = self._completion_context(before)
        paths = self._quoted_options(before, text, shell)
        if paths is not None:
            return paths
        if shell:
            options = self._shell_completion_options(text, prefix, native)
            if options is not None:
                return options
        if (shell or (native and not line)) and text and not text.startswith(
                ('/', '.', '~', '"', "'", '$')):
            return self._command_options(text, native, shell)
        if (shell or text.startswith('"')
                or (native and not line and '/' in text)):
            paths = _path_options(text, shell or not text.startswith('"'))
            if not shell and not text.startswith('"'):
                options = set(paths).union(super()._completion_options(text))
                return sorted(options)
            return paths
        return super()._completion_options(text)

    def _completion_context(self, before):
        """Classify the current line and remove an explicit shell prefix."""
        line = before.lstrip()
        top = self._mode() == 'INTERP'
        explicit = top and line.startswith(('$ ', '$\t', '$$ ', '$$\t'))
        native = top and os.name == 'posix' and not line.startswith('$$')
        shell = explicit or (
            native and (self._implicit(line)
                        or (line.startswith('cd ') and self._original_cd()))
        )
        prefix = re.sub(r'^\$\$?\s+', '', line) if explicit else line
        return line, prefix, native, shell

    def _shell_completion_options(self, text, prefix, native):
        """Return shell-specific variable, job, Git or path candidates."""
        variables = self._variable_options(text)
        if variables is not None:
            return variables
        stage = re.split(r'&&|\|\||[|;]', prefix)[-1].strip()
        if native and re.fullmatch(r'(fg|bg|wait|kill)(\s+-\w+)?', stage):
            return self._job_options(text)
        if stage == 'git':
            return self._git_options(text)
        if stage and not re.fullmatch(r'(?:\w+=\S+\s*)+', stage):
            return _path_options(text, True, directories=stage == 'cd')
        return None

    @staticmethod
    def _quoted_options(before, text, shell):
        """Return only the missing path suffix, or None outside quotes."""
        quoted = re.search(r"""(?:^|\s)(["'])([^"']*)$""", before)
        if quoted:
            head = quoted[1] + quoted[2]
            return [item[len(head):]
                    for item in _path_options(head + text, shell)
                    if item.startswith(head)]
        return None

    @staticmethod
    def _variable_options(text):
        """Distinguish an unmatched variable prefix from a nonvariable."""
        variable = re.search(r'(\$\{?)([a-zA-Z_]\w*)?$', text)
        if variable and not text.startswith("'"):
            suffix = '}' if variable[1].endswith('{') else ''
            return sorted(text[:variable.start()] + variable[1] + key + suffix
                          for key in os.environ
                          if key.startswith(variable[2] or ''))
        return None

    def _job_options(self, text):
        """Complete job numbers in numeric order, retaining a leading %."""
        mark = '%' if text.startswith('%') else ''
        return [mark + str(n) + ' ' for n in sorted(self.jobs.table)
                if (mark + str(n)).startswith(text)]

    @staticmethod
    def _git_options(text):
        """Complete common Git subcommands without invoking Git."""
        commands = (
            'add bisect branch checkout cherry-pick clone commit '
            'diff fetch init log merge pull push rebase remote '
            'reset restore revert show stash status switch tag'
        ).split()
        return [cmd + ' ' for cmd in commands if cmd.startswith(text)]

    def _command_options(self, text, native, shell):
        """Combine runnable names with Forth words on ambiguous lines."""
        options = set(_executables(text))
        if native:
            names = _BUILTINS.keys() | self.aliases.keys()
            options.update(w + ' ' for w in names if w.startswith(text))
        if not shell:
            options.update(super()._completion_options(text))
        return sorted(options)

    def _read_line_input(self):
        """Record the input before adding an implicit command prefix."""
        self._child_changed()
        line = super()._read_line_input()
        self._remember_line(line)
        if (os.name == 'posix' and self._mode() == 'INTERP'
                and self._implicit(line)):
            return '$ ' + line
        return line

    def _implicit(self, line):
        """Decide whether a top-level interactive line names a native command.

        Give literals, syntax and dictionary words priority. Only the original
        CD binding supports the path shorthand. For leading assignments, check
        the program that follows them before choosing shell execution.
        """
        fields = line.split(None, 1)
        if not fields:
            return False
        first = fields[0]
        if first.startswith(('$', '"', "'", '\\', '(', '.(')):
            return False
        if first.lower().startswith(('s"', '."', 'abort"', 'py:')):
            return False
        if self._word_defined(first):
            # Bare cd still consumes a Forth path. Only the original cd
            # with a path argument has command shorthand.
            return (first == 'cd' and len(fields) == 2
                    and self._original_cd()
                    and not self._word_defined(fields[1].split()[0]))
        try:
            self.parse_literal(first)
            return False
        except NameError:
            pass
        name = re.split(r'[|&;<>]', first, maxsplit=1)[0]
        if name != first and self._word_defined(name):
            return False
        if _ASSIGNMENT.match(first):
            for token in _tokens(line):
                if not isinstance(token, list):
                    return False
                if not _ASSIGNMENT.match(token[0]):
                    return bool(shutil.which(os.path.expanduser(token[0])))
            return False
        return (name in _BUILTINS or name in self.aliases
                or bool(shutil.which(os.path.expanduser(name))))
