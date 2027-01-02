"""PFSH builtin commands.

Exports: Builtin handlers for jobs, files, aliases, and environment
Layout: Builtin name -> operation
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


class ShellBuiltins:
    """Method family mixed into Shell."""

    def _run_builtin(self, argv, redirects):
        """Run a foreground builtin with temporary streams.

        EXEC replaces file descriptors itself. Other builtins use Python
        streams, restored on exit even when the handler raises.
        """
        name, *args = argv
        self._route('builtin', shlex.join(argv))
        with contextlib.ExitStack() as stack:
            handler = getattr(self, _BUILTINS[name].handler)
            if name == 'exec':
                streams = _redirect_files(stack, redirects, None, None,
                                          self._substitute)
                return handler(args, streams)
            _, out, err = _redirect_files(stack, redirects, None,
                                          sys.stdout, self._substitute)
            stack.enter_context(contextlib.redirect_stdout(out))
            if err is not None:
                stack.enter_context(contextlib.redirect_stderr(err))
            try:
                self.status = handler(name, args)
            except (OSError, ValueError) as exc:
                self.status = 1
                self._err(f'pfsh: {name}: {exc}\n')

    def _launch_stages(self, stages, background):
        """Prepare child interpreters for piped builtins."""
        self._route('pipeline' if len(stages) > 1 else 'direct',
                    ' | '.join(shlex.join(stage.argv) for stage in stages))
        for stage in stages:
            builtin = _BUILTINS.get(stage.argv[0])
            if builtin and builtin.foreground_only:
                raise ValueError(
                    'job and alias commands require the foreground')
            if builtin and stage.argv[0] != 'pwd':
                stage.argv, stage.environment = self._child_command(
                    shlex.join(stage.argv))
        self._launch(
            [stage.argv for stage in stages],
            [stage.redirects for stage in stages], background,
            [stage.environment for stage in stages])

    def _launch(self, commands, redirects, background, environments=()):
        """Start the pipeline and report any background job number."""
        # Keep the last status visible while expanding redirection paths.
        try:
            result = self._pipeline(
                commands, False, background,
                redirects=redirects if any(redirects) else None,
                environments=environments if any(environments) else None)
        except OSError as err:
            message = (self._unknown(err.filename)
                       if self.status == 127 and err.filename else str(err))
            self._err(f'pfsh: {message}\n')
            return
        if background:
            self._out(f'[{result}] {self.jobs.table[result].group}\n')

    def _describe(self, name, args):
        """Resolve names for TYPE or WHICH and report missing commands."""
        if not args:
            raise ValueError('expected a name')
        status = 0
        for item in args:
            path = shutil.which(item)
            if name == 'type' and self._word_defined(item):
                result = f'{item} is a Forth word'
            elif name == 'type' and item in self.aliases:
                result = (f'{item} is an alias for '
                          f'{shlex.join(self.aliases[item])}')
            elif name == 'type' and item in _BUILTINS:
                result = f'{item} is a PFSH builtin'
            elif path:
                result = path if name == 'which' else f'{item} is {path}'
            else:
                self._err(f'pfsh: {name}: {item} not found\n')
                status = 1
                continue
            self._out(result + '\n')
        return status

    def _exec(self, args, streams):
        """Replace the process with a program, restoring streams on failure."""
        if not args:
            raise ValueError('expected a program')
        # A successful exec never returns. Restore descriptors on failure.
        sys.stdout.flush()
        sys.stderr.flush()
        with contextlib.ExitStack() as stack:
            sources = []
            for dest, stream in enumerate(streams):
                if stream is None:
                    continue
                fd = stream if isinstance(stream, int) else stream.fileno()
                copy = os.dup(fd)
                stack.callback(os.close, copy)
                sources.append((dest, copy))
            for dest, copy in sources:
                old = os.dup(dest)
                stack.callback(os.close, old)
                stack.callback(os.dup2, old, dest)
                os.dup2(copy, dest)
            os.execvp(args[0], args)

    def _exit_command(self, name, args):
        """Exit with an explicit status or the last command status."""
        if len(args) > 1:
            raise ValueError('expected at most one exit status')
        raise SystemExit((int(args[0]) if args else self.status) & 255)

    def _source_command(self, name, args):
        """Load a Forth file and report loader errors as command failures."""
        if len(args) != 1:
            raise ValueError('expected one Forth source file')
        try:
            self.load_file(args[0])
        except Exception as err:
            raise ValueError(str(err)) from err
        return 0

    def _umask_command(self, name, args):
        """Print or set the process file creation mask."""
        if not args:
            mask = os.umask(0o777)
            os.umask(mask)
            self._out(f'{mask:04o}\n')
        elif len(args) == 1 and re.fullmatch(r'0?[0-7]{1,3}', args[0]):
            os.umask(int(args[0], 8))
        else:
            raise ValueError('expected an octal mask from 000 to 777')
        return 0

    def _change_directory(self, name, args):
        """Change directory and print the destination for cd -."""
        if len(args) > 1:
            raise ValueError('expected at most one directory')
        path = args[0] if args else os.environ.get('HOME')
        if path is None:
            raise ValueError('HOME is not set')
        previous = path == '-'
        if previous:
            path = os.environ.get('OLDPWD')
            if not path:
                raise ValueError('OLDPWD is not set')
        self._cd(path, expand=False)
        if previous:
            self._out(os.getcwd() + '\n')
        return 0

    def _print_directory(self, name, args):
        """Print the current directory for a standalone pwd command."""
        if args:
            raise ValueError('expected no arguments')
        self._out(os.getcwd() + '\n')
        return 0

    def _list_jobs(self, name, args):
        """Refresh and list the current session's jobs."""
        if args:
            raise ValueError('expected no arguments')
        self.jobs.show()
        return 0

    def _alias(self, command, args):
        """List, define or remove command aliases in the current session."""
        if command == 'unalias' and args == ['-a']:
            self.aliases.clear()
            return 0
        if command == 'unalias' and not args:
            raise ValueError('expected an alias name')
        for item in args or sorted(self.aliases):
            name, equal, value = item.partition('=')
            if command == 'alias' and equal:
                argv = shlex.split(value)
                if (not re.fullmatch(r'[\w.-]+', name)
                        or not argv or not argv[0]):
                    raise ValueError('expected name=program')
                self.aliases[name] = argv
            elif name not in self.aliases:
                raise ValueError(f'unknown alias: {name}')
            elif command == 'unalias':
                del self.aliases[name]
            else:
                value = shlex.quote(shlex.join(self.aliases[name]))
                self._out(f'{name}={value}\n')

        return 0

    @staticmethod
    def _environment(name, args):
        """Validate all changes before updating the environment."""
        if not args:
            raise ValueError('expected a variable name')
        changes = []
        for arg in args:
            key, equal, value = arg.partition('=')
            if not _NAME.fullmatch(key) or (name == 'unset' and equal):
                raise ValueError(f'invalid variable name: {key}')
            changes.append((key, value if equal else os.environ.get(key, '')))
        if name == 'export':
            os.environ.update(changes)
        else:
            for key, _ in changes:
                os.environ.pop(key, None)
        return 0

    def _job_command(self, name, args):
        """Resolve job numbers and process job control requests."""
        if name == 'wait' and not args:
            for number in list(self.jobs.table):
                self.jobs.wait(number)
            return 0
        sig = 'TERM'
        if name == 'kill' and args and args[0].startswith('-'):
            sig = args.pop(0)[1:]
            if sig.isdecimal():
                sig = signal.Signals(int(sig)).name
        if not args and name in ('fg', 'bg'):
            number = max(self.jobs.table, default=0)
        elif len(args) == 1 and args[0].removeprefix('%').isdecimal():
            number = int(args[0].removeprefix('%'))
        else:
            raise ValueError('expected a job number')
        if name in ('fg', 'wait'):
            return self.jobs.wait(number, foreground=name == 'fg')
        self.jobs.send(number, 'CONT' if name == 'bg' else sig)
        return 0
