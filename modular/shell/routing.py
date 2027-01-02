"""PFSH command routing.

Exports: Input routing, command parsing, and stage expansion
Layout: Input -> route -> command stages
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


class ShellRouting:
    """Method family mixed into Shell."""

    def feed_line(self, line):
        """Route explicit shell prefixes only while the interpreter is idle.

        Pass open Python or Forth blocks to the base interpreter, including
        strings that resemble commands. Resume shell routing after the
        block closes.
        """
        # Leave $?, $!, hex literals, definitions and Python blocks alone.
        if self._shell_ready and self._mode() == "INTERP":
            match = re.match(r'^[ \t]*(\$\$?)[ \t]+', line)
            if match:
                command = line[match.end():].rstrip('\r\n')
                if command:
                    if match[1] == '$$' or os.name != 'posix':
                        self._route('shell', command)
                        self._shell(command)
                    else:
                        self._command(command)
                return
        try:
            super().feed_line(line)
        except NameError as err:
            first = line.strip().split(None, 1)
            if first and str(err) == 'Undefined word: ' + first[0]:
                raise NameError(self._unknown(first[0])) from None
            raise

    def _unknown(self, name):
        """Build an unknown-command diagnostic with relevant suggestions."""
        names = set(self._all_word_names()).union(_BUILTINS, self.aliases)
        if os.sep not in name:
            names.update(item.strip() for item in _executables(''))
        matches = difflib.get_close_matches(
            name, sorted(names), n=1, cutoff=.70)
        hint = f'. Did you mean {matches[0]}?' if matches else ''
        return f'Unknown word or command: {name}{hint}'

    def _route(self, kind, command):
        """Report a routing decision when tracing is enabled."""
        if self.trace:
            self._err(f'[{kind}] {command}\n')

    def _command(self, command):
        """Select a route before expanding any arguments."""
        background = bool(re.search(r'\s&\s*$', command))
        if background:
            command = command.rstrip()[:-1].rstrip()
        try:
            plan = _parse_commands(command)
            if isinstance(plan, _UnsupportedSyntax):
                if self.strict or '$[' in command:
                    self.status = 2
                    self._err('pfsh: unsupported syntax. Use $$ for /bin/sh\n')
                    return
                self._route('shell', command)
                if not background:
                    return self._shell(command)
                self._launch([['/bin/sh', '-c', command]], [], True)
                return
            if background and len(plan) > 1:
                self._route('background', command)
                argv, env = self._child_command(command)
                self._launch([argv], [], True, [env])
                return
            for group in plan:
                if group.condition == '&&' and self.status != 0:
                    continue
                if group.condition == '||' and self.status == 0:
                    continue
                try:
                    self._execute_stages(group.stages, background)
                except (OSError, ValueError) as err:
                    self.status = 1
                    self._err(f'pfsh: {err}\n')
        except (OSError, ValueError) as err:
            self.status = 2
            self._err(f'pfsh: {err}\n')

    def _child_command(self, command):
        """A worker owns the chain and shares one group with its programs."""
        state = dict(aliases=self.aliases, args=self.args, status=self.status,
                     latest=self.jobs.latest, strict=self.strict,
                     trace=self.trace)
        env = dict(os.environ, _PFSH_CHILD=json.dumps(state))
        code = ('import sys; sys.path.insert(0,sys.argv[1]); '
                'from pfsh import _run_child; _run_child(sys.argv[2])')
        return [sys.executable, '-I', '-c', code,
                str(Path(__file__).resolve().parent.parent), command], env

    def _substitute(self, kind, text):
        """Expand a Forth expression, shell parameter or command substitution.

        Capture simple pipelines directly. Use a separate shell worker for
        commands that can mutate session state or need compound syntax.
        """
        if kind == '[':
            return self._forth_expression(text)
        if kind == '$':
            if text.isdigit():
                n = int(text)
                return self.args[n] if n < len(self.args) else ''
            values = {'?': self.status, '$': os.getpid(),
                      '!': self.jobs.latest,
                      '#': max(0, len(self.args) - 1)}
            return str(values[text])
        if not text.strip():
            raise ValueError('empty command substitution')
        if text.strip() == 'pwd' and 'pwd' not in self.aliases:
            self._route('builtin', 'pwd')
            return os.getcwd()
        plan = _parse_commands(text)
        if isinstance(plan, _UnsupportedSyntax) and (
                self.strict or '$[' in text):
            raise ValueError('unsupported syntax in strict substitution')
        if (not isinstance(plan, _UnsupportedSyntax) and len(plan) == 1
                and self._can_capture(plan[0].stages)):
            return self._capture_programs(plan[0].stages)
        # Session changes, assignments and compound commands need isolation.
        self._route('subshell', text)
        argv, env = self._child_command(text)
        result = subprocess.run(argv, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE)
        return result.stdout.decode('utf-8', errors='replace').rstrip('\n')

    def _can_capture(self, stages):
        """Check whether a pipeline can be captured without a shell worker."""
        for stage in stages:
            first = stage.words[0][0]
            if (stage.redirects or len(stage.words[0]) != 1
                    or first in _BUILTINS
                    or first in self.aliases or _ASSIGNMENT.match(first)
                    or not re.fullmatch(r'[\w./+-]+', first)):
                return False
            # Parameter assignments must not alter the parent's environment.
            if any('${' in part or '$[' in part
                   for word in stage.words for part in word):
                return False
        return True

    def _capture_programs(self, stages):
        """Capture a pipeline and restore the caller's status."""
        programs = [[arg for word in stage.words
                     for arg in _expand_word(word, self._substitute)]
                    for stage in stages]
        self._route('capture', ' | '.join(map(shlex.join, programs)))
        previous = self.status
        self._capturing = True
        try:
            self._pipeline(programs, True)
            return self.pop().rstrip('\n')
        except OSError as err:
            self._err(f'pfsh: {err}\n')
            return ''
        finally:
            self.status = previous
            self._capturing = False

    def _forth_expression(self, source):
        """Use the live dictionary, with private data and return stacks."""
        with self.private_stacks():
            try:
                self.run_tokens(self.tokenize(source))
                if (self._mode() != "INTERP" or len(self.stack) != 1
                        or self.rstack):
                    raise ValueError(
                        'expected one result and a balanced return stack')
                return str(self.pop())
            except Exception as err:
                raise ValueError(f'Forth expression: {err}') from err

    def _execute_stages(self, stages, background):
        """Expand stages and dispatch builtins or external programs.

        Keep temporary environment assignments and redirects attached to their
        original stage. Resolve the complete command before launching any child
        process.
        """
        stages = self._expand_stages(stages)
        name = stages[0].argv[0]
        if any(stage.environment and stage.argv[0] in _BUILTINS
               for stage in stages):
            raise ValueError(
                'temporary assignments require an external program')
        if name in _BUILTINS and len(stages) == 1 and not background:
            return self._run_builtin(stages[0].argv, stages[0].redirects)
        self._launch_stages(stages, background)

    def _expand_stages(self, stages):
        """Expand assignments, arguments and aliases without editing the plan.

        Keep redirects attached to their stage until it opens its streams.
        """
        result = []
        for command in stages:
            words, files = command.words, command.redirects
            changes = {}
            first = 0
            while first < len(words) and _ASSIGNMENT.match(words[first][0]):
                item = _expand_word(words[first], self._substitute, False)[0]
                key, value = item.split('=', 1)
                changes[key] = value
                first += 1
            words = words[first:]
            if not words:
                raise ValueError('expected a program after assignments')
            wildcard = words[0][0] not in ('export', 'alias')
            argv = [arg for word in words
                    for arg in _expand_word(word, self._substitute, wildcard)]
            if argv[0] in self.aliases:
                argv[:1] = self.aliases[argv[0]]
            environment = dict(os.environ, **changes) if changes else None
            result.append(_Stage(argv, files, environment))
        return result
