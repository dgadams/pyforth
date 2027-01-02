#!/usr/bin/env python3
# Copyright (c) 2026 D.G. Adams
# SPDX-License-Identifier: MIT

"""PFSH adds shell vocabulary and POSIX job control to PyForth."""

import atexit
import contextlib
import difflib
import errno
import fnmatch
import glob
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from typing import NamedTuple, Optional

from pyforth import (Forth, WordSpec, _method, _push_from, cli_session,
                     main as run_cli, readline, termios)


# Words without a binding are defined in shell.fs.
_SHELL_VOCABULARY = {
    'cd': WordSpec(
        '( path -- ) Change directory and update PWD and OLDPWD',
        bind=lambda vm: lambda: vm._cd(vm.pop())),
    'glob': WordSpec(
        '( pattern -- list ) Return sorted matching paths, expanding ~',
        bind=_method('_glob')),
    'which': WordSpec(
        '( name -- path ) Find an executable on PATH or return ""',
        bind=_push_from(lambda vm: shutil.which(vm.pop()) or '')),
    'env': WordSpec(
        '( -- dict ) Copy the current environment',
        bind=_push_from(lambda vm: dict(os.environ))),
    'pushd': WordSpec(
        '( path -- ) Change directory and save the previous directory',
        bind=_method('_pushd')),
    'popd': WordSpec(
        '( -- ) Return to the most recently saved directory',
        bind=_method('_popd')),
    'dirs': WordSpec(
        '( -- list ) Current directory, then saved paths newest first',
        bind=_push_from(lambda vm: [os.getcwd(), *reversed(vm._dirs)])),
    'history': WordSpec(
        '( -- list ) Input history, oldest first, or [] if unavailable',
        bind=_method('_history')),
    'history-clear': WordSpec(
        '( -- ) Clear readline history for this session',
        bind=lambda vm: lambda: readline and readline.clear_history()),
    'pipe': WordSpec(
        '( stages -- status ) Run argument lists as a native pipeline',
        bind=_push_from(lambda vm: vm._pipeline(vm.pop(), False))),
    'pipe>': WordSpec(
        '( stages -- text status ) Capture the final stage as UTF-8 text',
        bind=_push_from(lambda vm: vm._pipeline(vm.pop(), True))),
    'pipe&': WordSpec(
        '( stages -- id ) Start a background pipeline (POSIX)',
        bind=_push_from(lambda vm: vm._pipeline(vm.pop(), False, True))),
    'jobs': WordSpec(
        '( -- ) Print tracked jobs and their current states',
        bind=_method('jobs.show')),
    '$!': WordSpec(
        '( -- id ) Most recently assigned job number, initially zero',
        bind=_push_from(lambda vm: vm.jobs.latest)),
    'wait': WordSpec(
        '( id -- status ) Wait for a job to stop or finish (POSIX)',
        bind=_method('_wait_word')),
    'fg': WordSpec(
        '( id -- status ) Resume a job in the foreground and wait (POSIX)',
        bind=lambda vm: lambda: vm._wait_word(foreground=True)),
    'signal': WordSpec(
        '( id name -- ) Send a named signal to a job group (POSIX)',
        bind=lambda vm: lambda: vm.jobs.send(*vm._take(2))),
    'pid': WordSpec(
        '( -- n ) Process ID of this interpreter',
        bind=_push_from(lambda vm: os.getpid())),
    'pwd': WordSpec(
        '( -- ) Print the current directory and a newline'),
    'run': WordSpec(
        '( argv -- status ) Run a program with literal string arguments'),
    'capture': WordSpec(
        '( argv -- text status ) Capture stdout, keeping final newlines'),
    'spawn': WordSpec(
        '( argv -- id ) Start a background process (POSIX)'),
    'bg': WordSpec(
        '( id -- ) Resume a job in the background (POSIX)'),
    'kill': WordSpec(
        '( id -- ) Request termination of a job group with TERM (POSIX)'),
}
SHELL_DOCS = {name: spec.doc for name, spec in _SHELL_VOCABULARY.items()}


class _Builtin(NamedTuple):
    """Name a Shell handler and whether it requires the current session."""

    handler: str
    foreground_only: bool = False


_BUILTINS = {
    'cd': _Builtin('_change_directory'),
    'pwd': _Builtin('_print_directory'),
    'export': _Builtin('_environment'),
    'unset': _Builtin('_environment'),
    'alias': _Builtin('_alias', foreground_only=True),
    'unalias': _Builtin('_alias', foreground_only=True),
    'jobs': _Builtin('_list_jobs', foreground_only=True),
    'fg': _Builtin('_job_command', foreground_only=True),
    'bg': _Builtin('_job_command', foreground_only=True),
    'wait': _Builtin('_job_command', foreground_only=True),
    'kill': _Builtin('_job_command', foreground_only=True),
    'type': _Builtin('_describe'),
    'which': _Builtin('_describe'),
    'source': _Builtin('_source_command'),
    'umask': _Builtin('_umask_command'),
    'exec': _Builtin('_exec'),
    'exit': _Builtin('_exit_command'),
}


# Parse only the simple POSIX subset. Keep quoted spans separate until
# wildcard expansion so "*.txt", \*.txt and *.txt stay distinguishable.
_SHELL_WORDS = frozenset("""
    ! . : break case command continue do done elif else esac eval
    fi for getopts hash if in local read readonly
    return set shift then time times trap ulimit
    until while
""".split())
_NAME = re.compile(r'[a-zA-Z_][a-zA-Z_0-9]*')
_VARIABLE = re.compile(r'\$(?:[a-zA-Z_]\w*|[?!$#0-9])', re.ASCII)
_PART = re.compile(r"""
    [ \t]+                       # separator
  | '[^']*'                      # single quoted
  | \\.                          # escaped character
  | [^ \t'"\\|&;<>()$`{}\n]+    # ordinary text
""", re.VERBOSE)


_OPERATOR = re.compile(r'<<<|2>&1|1?>&2|[12&]?>>?|0?<|&&|\|\||[|;]')
_REDIRECT = {'>': 'w', '>>': 'a', '2>': 'w', '2>>': 'a', '<': 'r',
             '1>': 'w', '1>>': 'a', '0<': 'r', '&>': 'w', '&>>': 'a'}
_CHAIN = ('&&', '||', ';')


@dataclass
class _Stage:
    """One pipeline command with its redirects and optional environment."""

    argv: list
    redirects: list
    environment: Optional[dict] = None


@dataclass
class _Redirect:
    """A redirection operator and its optional parsed operand."""

    operator: str
    operand: Optional[list]


@dataclass
class _Command:
    """A command's quoted word parts and ordered redirects."""

    words: list
    redirects: list


@dataclass
class _CommandGroup:
    """Pipeline stages guarded by one command-chain condition."""

    condition: str
    stages: list


class _UnsupportedSyntax:
    """Marker returned when a line needs the system shell parser."""


_UNSUPPORTED = _UnsupportedSyntax()


def _tokens(command):
    """Words retain their quoted spans. Only unquoted operators are syntax."""
    parts = []
    pos = 0
    while pos < len(command):
        if not parts and command[pos] == '#':
            break
        op = _OPERATOR.match(command, pos)
        if op and not (parts and command[pos] in '012'):
            # Other file descriptor syntax belongs to the system shell.
            if len(parts) == 1 and parts[0].isdigit() and command[pos] in '<>':
                yield None
                return
            if parts:
                yield parts
                parts = []
            yield op[0]
            pos = op.end()
            continue
        if command[pos] == '"' or command.startswith(('$(', '${', '$['), pos):
            try:
                end = _span_end(command, pos + int(command[pos] == '$'))
            except ValueError:
                if '$[' in command[pos:]:
                    raise ValueError('unclosed Forth expression')
                yield None
                return
            span = command[pos:end]
            if ('$[' not in span and re.search(
                    r'(?<!\\)(?:\x60|\$\(\(|\$(?![a-zA-Z_({\[?!$#0-9]))', span.replace('$$', ''))):
                yield None
                return
            parts.append(span)
            pos = end
            continue
        match = _PART.match(command, pos) or _VARIABLE.match(command, pos)
        if not match:
            yield None
            return
        part = match[0]
        pos = match.end()
        if part[0] in ' \t':
            if parts:
                yield parts
                parts = []
        else:
            parts.append(part)
    if parts:
        yield parts


def _parse_commands(command):
    """Parse the supported subset, or mark it for system-shell fallback."""
    groups = []
    stages = []
    words, redirects = [], []
    condition = ';'
    tokens = iter(_tokens(command))
    for token in tokens:
        if token is None:
            return _UNSUPPORTED
        if isinstance(token, list):
            if not words:
                first = token[0]
                if first in _SHELL_WORDS:
                    return _UNSUPPORTED
            words.append(token)
        elif token in ('2>&1', '1>&2', '>&2'):
            redirects.append(_Redirect(token, None))
        elif token == '<<<' or token in _REDIRECT:
            path = next(tokens, None)
            if not isinstance(path, list):
                return _UNSUPPORTED
            redirects.append(_Redirect(token, path))
        else:
            if not words:
                return _UNSUPPORTED
            stages.append(_Command(words, redirects))
            words, redirects = [], []
            if token in _CHAIN:
                groups.append(_CommandGroup(condition, stages))
                condition, stages = token, []
    if words:
        stages.append(_Command(words, redirects))
        groups.append(_CommandGroup(condition, stages))
    elif stages or redirects or condition != ';':
        return _UNSUPPORTED
    return groups or _UNSUPPORTED


_PARAMETER = re.compile(
    r'([a-zA-Z_]\w*)(?:(:?[+?=-]|##?|%%?)(.*))?', re.ASCII)
_ASSIGNMENT = re.compile(r'([a-zA-Z_]\w*)=', re.ASCII)


def _span_end(text, start):
    """Find a matching delimiter without evaluating skipped commands."""
    pos = start + 1
    close = {'[': ']', '(': ')', '{': '}', '"': '"', "'": "'"}[text[start]]
    while pos < len(text):
        char = text[pos]
        if char == close:
            return pos + 1
        if close == ']' and char != '"':
            pos = _span_end(text, pos) if char == '[' else pos + 1
        elif close == "'":
            pos += 1
        elif char == '\\':
            pos += 2
        elif text.startswith(('$(', '${', '$['), pos):
            pos = _span_end(text, pos + 1)
        elif close != '"' and (char in "'\"" or (close == ')' and char == '(')):
            pos = _span_end(text, pos)
        else:
            pos += 1
    raise ValueError('unclosed quotation or substitution')


def _parameter(spec, substitute):
    """Expand a parameter, its length or a pattern-based substitution.

    Choose the search direction from the operator so single and doubled prefix
    or suffix operators remove the shortest and longest matches respectively.
    Expand the operand only when the operation needs it.
    """
    if spec.startswith('#') and _NAME.fullmatch(spec[1:]):
        return str(len(os.getenv(spec[1:], '')))
    match = _PARAMETER.fullmatch(spec)
    if not match:
        raise ValueError('unsupported parameter expansion: ' + spec)
    name, op, word = match.groups()
    value = os.getenv(name, '')
    if not op:
        return value
    if op[0] in '#%':
        pattern = _expand_text(word, substitute)
        sizes = range(len(value) + 1)
        for size in reversed(sizes) if len(op) == 2 else sizes:
            cut = size if op[0] == '#' else len(value) - size
            left, right = value[:cut], value[cut:]
            if fnmatch.fnmatchcase(left if op[0] == '#' else right, pattern):
                return right if op[0] == '#' else left
        return value
    missing = name not in os.environ or (op.startswith(':') and not value)
    if op.endswith('+'):
        return '' if missing else _expand_text(word, substitute)
    if not missing:
        return value
    result = _expand_text(word, substitute)
    if op.endswith('?'):
        raise ValueError(f'{name}: {result or "required"}')
    if op.endswith('='):
        os.environ[name] = result
    return result


def _expand_text(text, substitute):
    """Insert each value once, without interpreting the resulting data."""
    result = []
    pos = 0
    while pos < len(text):
        if text.startswith(('$(', '${', '$['), pos):
            end = _span_end(text, pos + 1)
            body = text[pos + 2:end - 1]
            if text[pos + 1] == '{':
                result.append(_parameter(body, substitute))
            else:
                result.append(substitute(text[pos + 1], body))
            pos = end
        elif (text[pos] == '$' and pos + 1 < len(text)
              and text[pos + 1] in '?!$#0123456789'):
            result.append(substitute('$', text[pos + 1]))
            pos += 2
        elif text[pos] == '$' and (match := _NAME.match(text, pos + 1)):
            result.append(os.getenv(match[0], ''))
            pos = match.end()
        elif text[pos] == '\\' and text[pos + 1:pos + 2] in ('"', '\\', '$', '\x60'):
            result.append(text[pos + 1])
            pos += 2
        else:
            result.append(text[pos])
            pos += 1
    return ''.join(result)


def _expand_word(word, substitute, wildcard=True):
    """Expand only when the command runs, after earlier cd/export commands."""
    literal = pattern = ''
    for i, part in enumerate(word):
        if part[0] == "'":
            piece = part[1:-1]
        elif part[0] == '\\':
            piece = part[1:]
        elif part[0] in ('"', '$'):
            piece = _expand_text(part[1:-1] if part[0] == '"' else part, substitute)
        else:
            if not i and part.startswith('~'):
                part = os.path.expanduser(part)
            literal += part
            pattern += part
            continue
        literal += piece
        pattern += glob.escape(piece)
    if wildcard and glob.has_magic(pattern):
        return sorted(glob.glob(pattern)) or [literal]
    return [literal]


def _redirect_files(stack, redirects, source, target, substitute):
    """Apply redirects left to right. 2>&1 copies stdout at that point."""
    error = None
    for redirect in redirects:
        op, word = redirect.operator, redirect.operand
        if op == '2>&1':
            error = target if target is not None else 1
            continue
        if op in ('1>&2', '>&2'):
            target = error if error is not None else (sys.stderr if target is sys.stdout else 2)
            continue
        if op == '<<<':
            source = stack.enter_context(tempfile.TemporaryFile())
            source.write((_expand_word(word, substitute, False)[0] + '\n').encode())
            source.seek(0)
            continue
        paths = _expand_word(word, substitute)
        if len(paths) != 1:
            raise ValueError('ambiguous redirect')
        handle = stack.enter_context(open(paths[0], _REDIRECT[op]))
        if op.startswith('&'):
            target = error = handle
        elif op in ('<', '0<'):
            source = handle
        elif op.startswith('2'):
            error = handle
        else:
            target = handle
    return source, target, error


def _executables(prefix):
    """Find each runnable name once, even if PATH repeats a directory."""
    names = set()
    for folder in os.get_exec_path():
        try:
            with os.scandir(folder or '.') as entries:
                for entry in entries:
                    if (entry.name.startswith(prefix)
                            and entry.name.isprintable()
                            and entry.is_file()
                            and os.access(entry.path, os.X_OK)):
                        names.add(entry.name)
        except OSError:
            continue
    return [shlex.quote(name) + ' ' for name in sorted(names)]


def _path_options(text, shell, directories=False):
    """Preserve typed directories and leave directory matches open."""
    quote = text[:1] if text.startswith(('"', "'")) else ''
    path = text[len(quote):]
    folder, partial = os.path.split(path)
    options = []
    try:
        with os.scandir(os.path.expanduser(folder or '.')) as entries:
            for entry in entries:
                if not entry.name.startswith(partial):
                    continue
                if entry.name.startswith('.') and not partial.startswith('.'):
                    continue
                name = os.path.join(folder, entry.name)
                directory = entry.is_dir()
                if directories and not directory:
                    continue
                if directory:
                    name += os.sep
                if not name.isprintable():
                    continue
                if shell and not quote:
                    name = shlex.quote(os.path.expanduser(name))
                elif quote == "'":
                    name = shlex.quote(name)
                else:
                    if shell:
                        name = re.sub(r'([\\"$`])', r'\\\1', name)
                    else:
                        name = name.replace('\\', '\\\\').replace('"', '\\"')
                    name = '"' + name + ('' if directory else '"')
                options.append(name if directory else name + ' ')
    except OSError:
        return []
    return sorted(options)


# POSIX job control
# ----------------------------------------------------------------------

class _Job:
    """One process group. Only this class waits on its direct children."""

    def __init__(self, children, label):
        """Track each child by PID and retain the last stage for its status."""
        self.children = {child.pid: child for child in children}
        self.group = children[0].pid
        self.last = children[-1]
        self.label = ''.join(c if c.isprintable() else '?' for c in label)
        self.stopped = {}
        self.modes = None

    def update(self, block=False):
        """Collect process-group events and update each child's state.

        When waiting, block only while at least one child can still run. Drain
        pending events after a stop so the caller sees a consistent group state
        before choosing whether to return the terminal.
        """
        flags = os.WUNTRACED | os.WCONTINUED
        while self.children:
            waiting = block and len(self.stopped) < len(self.children)
            pid, status = os.waitpid(
                -self.group, flags if waiting else flags | os.WNOHANG)
            if not pid:
                break
            if os.WIFSTOPPED(status):
                self.stopped[pid] = os.WSTOPSIG(status)
            else:
                self.stopped.pop(pid, None)
                if not os.WIFCONTINUED(status):
                    child = self.children.pop(pid)
                    child.returncode = os.waitstatus_to_exitcode(status)

    @property
    def state(self):
        """Describe the pipeline as running, fully stopped or finished."""
        if not self.children:
            return f'Done ({self.last.returncode})'
        if len(self.stopped) == len(self.children):
            return 'Stopped'
        return 'Running'

    def send(self, sig):
        """Signal the process group and clear stop records on continuation."""
        if not self.children:
            raise ValueError("Job already finished")
        os.killpg(self.group, sig)
        if sig == signal.SIGCONT:
            self.stopped.clear()


def _terminal_fd():
    """Only take over a controlling terminal we currently own."""
    if os.name == 'posix' and sys.stdin.isatty():
        with contextlib.suppress(OSError, ValueError):
            fd = sys.stdin.fileno()
            if os.tcgetpgrp(fd) == os.getpgrp():
                return fd
    return None


@contextlib.contextmanager
def _foreground(job, fd):
    """Lend the terminal to a group and reclaim it even after a stop."""
    if fd is None:
        yield
        return
    modes = termios.tcgetattr(fd)
    # The shell is in the background when it calls tcsetpgrp to reclaim.
    mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTTOU})
    try:
        os.tcsetpgrp(fd, job.group)
        if job.modes is not None:
            termios.tcsetattr(fd, termios.TCSADRAIN, job.modes)
        yield
    finally:
        try:
            os.tcsetpgrp(fd, os.getpgrp())
            if job.stopped:
                job.modes = termios.tcgetattr(fd)
            termios.tcsetattr(fd, termios.TCSADRAIN, modes)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, mask)


class _Jobs:
    """Translate session-local job numbers to owned process groups."""

    def __init__(self, out, lend_display):
        """Initialize the job table with callbacks for output and display
        handoff.
        """
        self._out = out
        self._lend_display = lend_display
        self.table = {}
        self.latest = 0

    def remember(self, job):
        """Assign the next session job number and remember the pipeline."""
        self.latest += 1
        self.table[self.latest] = job
        return self.latest

    def refresh(self):
        """Poll every known job without waiting for further events."""
        for job in self.table.values():
            job.update()

    def show(self):
        """Display the current state and command label for each job."""
        self.refresh()
        for number, job in self.table.items():
            self._out(f'[{number}] {job.state} {job.group} {job.label}\n')

    def get(self, number):
        """Validate the job number and refresh its state before use."""
        if type(number) is not int or number not in self.table:
            raise ValueError(f"Unknown job: {number}")
        job = self.table[number]
        job.update()
        return job

    def send(self, number, name):
        """Resolve a signal name and deliver it to the selected job.

        Resume stopped children after TERM so they can process it. A group that
        exits between signals needs no further action.
        """
        if os.name != 'posix':
            raise NotImplementedError("Job control requires POSIX")
        key = str(name).upper().removeprefix('SIG')
        sig = getattr(signal, 'SIG' + key, None)
        if not isinstance(sig, signal.Signals):
            raise ValueError(f"Unknown signal: {name}")
        job = self.get(number)
        job.send(sig)
        if sig == signal.SIGTERM and job.stopped:
            with contextlib.suppress(ProcessLookupError):
                job.send(signal.SIGCONT)

    def wait(self, number, foreground=False):
        """Wait for a job and remove it only after all children have exited.

        Foreground waits lend the terminal to the process group. A stopped job
        stays in the table so it can be resumed later.
        """
        job = self.get(number)
        if foreground and job.children:
            fd = _terminal_fd()
            with self._lend_display(fd is not None):
                self.foreground(job, fd)
        else:
            job.update(block=True)
        if not job.children:
            del self.table[number]
        return self.result(job)

    def foreground(self, job, fd):
        """Transfer terminal control and continue a job only if stopped."""
        with _foreground(job, fd):
            # A fast reader may have received SIGTTIN before the handoff.
            # Check after the handoff. Sending CONT to a running command
            # can trigger its signal handlers even though it never stopped.
            job.update()
            if job.stopped:
                with contextlib.suppress(ProcessLookupError):
                    job.send(signal.SIGCONT)
            job.update(block=True)

    @staticmethod
    def result(job):
        """Return the stop status or the final stage's exit code."""
        if job.stopped:
            return 128 + next(iter(job.stopped.values()))
        return job.last.returncode

    @staticmethod
    def _finished_after_hangup(job):
        """Allow a bounded delay for exit events after a hangup."""
        # On macOS, SIGCONT can fail with EPERM while the group exits.
        # Allow a bounded interval for waitpid to report every exit.
        for delay in (0, .001, .002, .004, .008, .016):
            if delay:
                time.sleep(delay)
            job.update()
            if not job.children:
                return True
        return False

    def close(self):
        """Hang up remaining jobs and wake stopped groups before shutdown.

        On macOS a group can disappear during SIGCONT. Suppress a permission
        failure only if every child is confirmed to have exited.
        """
        # Wake stopped jobs so they can handle the hangup before exit.
        self.refresh()
        for job in self.table.values():
            if not job.children:
                continue
            try:
                job.send(signal.SIGHUP)
            except ProcessLookupError:
                continue
            try:
                job.send(signal.SIGCONT)
            except ProcessLookupError:
                continue
            except PermissionError:
                if (sys.platform != 'darwin'
                        or not self._finished_after_hangup(job)):
                    raise


class Shell(Forth):
    """PyForth with optional shell words and terminal job control."""

    program = 'pfsh'
    protected_libraries = Forth.protected_libraries + (
        Path(__file__).resolve().with_name('shell.fs'),)
    default_prompt = ("{green}{user}@{host}{reset} {cyan}{shortcwd}{reset} "
                      "{yellow}[{depth}]{reset} {failure}{bright-white}pfsh> {reset}")
    cli_notes = f"""PFSH additionally loads shell.fs beside pfsh.py (required)
and ~/.config/pyforth/shell.fs (optional).

{program}.py [--strict] [--trace] -c COMMAND
  -c COMMAND  Run a command with stdin available and exit with its status
  --strict    Reject automatic /bin/sh fallback (explicit $$ still works)
  --trace     Show command routing on stderr
Put PFSH flags before other options. Use $[12 3 *] for a Forth expression.
PFSH adds {len(SHELL_DOCS)} words to PyForth. Use words-in shell to list them.
On POSIX, type programs at pfsh> or use $ in scripts. Use $$ for a child shell.
Session commands: cd pwd export unset alias unalias jobs fg bg wait kill
                  type which source umask exec exit
Use RUN or CAPTURE for literal arguments and PIPE or PIPE> for pipelines.
On POSIX, finish a command with " &" to start a job. Type JOBS to list it.
"""

    def __init__(self, *, args=None, startup=False, interactive=False,
                 strict=False, trace=False):
        """Initialize job control and bind the shell vocabulary to one VM.

        Keep routing disabled during core initialization. Load shell words
        before personal overrides, then capture the complete startup baseline
        for saving and dependency checks.
        """
        self.strict = strict
        self.trace = trace
        self._history_limit = None
        self._worker = False
        self._capturing = False
        self._shell_ready = False
        self.jobs = _Jobs(self._out, self.lend_display)
        self._dirs = []
        self.aliases = {}
        super().__init__(args=args, startup=startup, interactive=interactive)
        self._install_words()
        library = Path(__file__).resolve().with_name('shell.fs')
        self.load_file(library)
        for name, doc in SHELL_DOCS.items():
            word = self.words[name]
            word.doc = doc
            word.origin = 'shell'
        self.word_groups['shell'] = tuple(sorted(SHELL_DOCS))
        self._shell_ready = True
        if startup:
            if os.name == 'posix':
                atexit.register(self.jobs.close)
            personal = Path.home() / '.config' / 'pyforth' / 'shell.fs'
            if personal.is_file() and not personal.samefile(library):
                self.load_file(personal)
        self._finish_startup()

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
        return word is not None and word.origin == 'shell' and word.name == 'cd'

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
        if shell or text.startswith('"') or (native and not line and '/' in text):
            paths = _path_options(text, shell or not text.startswith('"'))
            if not shell and not text.startswith('"'):
                return sorted(set(paths).union(super()._completion_options(text)))
            return paths
        return super()._completion_options(text)

    def _completion_context(self, before):
        """Classify the current line and remove an explicit shell prefix."""
        line = before.lstrip()
        top = self._mode() == 'INTERP'
        explicit = top and line.startswith(('$ ', '$\t', '$$ ', '$$\t'))
        native = top and os.name == 'posix' and not line.startswith('$$')
        shell = explicit or (native and (
            self._implicit(line) or (line.startswith('cd ') and self._original_cd())))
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
            return [item[len(head):] for item in _path_options(head + text, shell)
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
        commands = ('add bisect branch checkout cherry-pick clone commit '
                    'diff fetch init log merge pull push rebase remote '
                    'reset restore revert show stash status switch tag').split()
        return [cmd + ' ' for cmd in commands if cmd.startswith(text)]

    def _command_options(self, text, native, shell):
        """Combine runnable names with Forth words on ambiguous lines."""
        options = set(_executables(text))
        if native:
            options.update(w + ' ' for w in _BUILTINS.keys() | self.aliases.keys()
                           if w.startswith(text))
        if not shell:
            options.update(super()._completion_options(text))
        return sorted(options)

    def _read_line_input(self):
        """Record the input before adding an implicit command prefix."""
        self._child_changed()
        line = super()._read_line_input()
        self._remember_line(line)
        if os.name == 'posix' and self._mode() == 'INTERP' and self._implicit(line):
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

    def feed_line(self, line):
        """Route explicit shell prefixes only while the interpreter is idle.

        Pass all lines of an open Python or Forth block to the base interpreter,
        including strings that resemble commands. Resume shell routing after the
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
        matches = difflib.get_close_matches(name, sorted(names), n=1, cutoff=.70)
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
        """A PFSH worker owns the chain, sharing one group with its programs."""
        state = dict(aliases=self.aliases, args=self.args, status=self.status,
                     latest=self.jobs.latest, strict=self.strict, trace=self.trace)
        env = dict(os.environ, _PFSH_CHILD=json.dumps(state))
        code = ('import sys; sys.path.insert(0,sys.argv[1]); '
                'from pfsh import _run_child; _run_child(sys.argv[2])')
        return [sys.executable, '-I', '-c', code,
                str(Path(__file__).resolve().parent), command], env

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
            return str({'?': self.status, '$': os.getpid(), '!': self.jobs.latest,
                        '#': max(0, len(self.args) - 1)}[text])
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
            if (stage.redirects or len(stage.words[0]) != 1 or first in _BUILTINS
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
                if self._mode() != "INTERP" or len(self.stack) != 1 or self.rstack:
                    raise ValueError('expected one result and a balanced return stack')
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
            raise ValueError('temporary assignments require an external program')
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
        """Prepare child interpreters for builtins that can run in pipelines."""
        self._route('pipeline' if len(stages) > 1 else 'direct',
                    ' | '.join(shlex.join(stage.argv) for stage in stages))
        for stage in stages:
            builtin = _BUILTINS.get(stage.argv[0])
            if builtin and builtin.foreground_only:
                raise ValueError('job and alias commands require the foreground')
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
                result = f'{item} is an alias for {shlex.join(self.aliases[item])}'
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
                if not re.fullmatch(r'[\w.-]+', name) or not argv or not argv[0]:
                    raise ValueError('expected name=program')
                self.aliases[name] = argv
            elif name not in self.aliases:
                raise ValueError(f'unknown alias: {name}')
            elif command == 'unalias':
                del self.aliases[name]
            else:
                self._out(f'{name}={shlex.quote(shlex.join(self.aliases[name]))}\n')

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

    def _shell(self, command, **options):
        """Run a shell command with terminal handoff when available."""
        if not options and _terminal_fd() is not None:
            code = self._pipeline([['/bin/sh', '-c', str(command)]], False)
            return subprocess.CompletedProcess(command, code)
        return super()._shell(command, **options)

    def _pipeline(self, stages, capture, background=False, redirects=None,
                  environments=None):
        """Run argv lists concurrently and return the final stage's status."""
        # Validate the entire pipeline before starting any side effects.
        if not isinstance(stages, (list, tuple)) or not stages:
            raise ValueError("Expected a nonempty list of commands")
        for argv in stages:
            if (not isinstance(argv, (list, tuple)) or not argv
                    or not all(isinstance(s, str) and '\0' not in s
                               for s in argv) or not argv[0]):
                raise ValueError("Expected a program and string arguments")

        if background and os.name != 'posix':
            raise NotImplementedError("Job control requires POSIX")
        fd = None if self._worker else _terminal_fd()
        if fd is not None and capture:
            # A stopped writer cannot close a pipe. Spool interactive
            # captures so waitpid can report a stop without waiting for EOF.
            with tempfile.TemporaryFile() as output:
                code = self._run_stages(stages, fd, False, output)
                output.seek(0)
                self.push(output.read().decode('utf-8', errors='replace'))
                return code
        target = subprocess.PIPE if capture else None
        # Release the row before spawning, even for fast terminal writers.
        with self.lend_display(not background and fd is not None):
            return self._run_stages(stages, fd, background, target, redirects,
                                    environments)

    def _run_stages(self, stages, fd, background, output_target,
                    redirects=None, environments=None):
        """Launch a pipeline, then manage its group or collect its output."""
        managed = background or fd is not None
        children = []
        stream = None
        try:
            stream = self._start_pipeline_stages(
                stages, children, fd, background, output_target,
                redirects, environments, managed)
            if managed:
                return self._manage_job(children, stages, environments,
                                        background, fd)
            output = self._collect_output(children)
        except BaseException:
            self._stop_pipeline_children(children)
            raise
        finally:
            if stream is not None:
                stream.close()

        return self._finish_pipeline(children, output, output_target)

    def _start_pipeline_stages(self, stages, children, fd, background,
                               output_target, redirects, environments, managed):
        """Start stages in order and close each parent pipe after handoff."""
        stream = None
        try:
            for index, argv in enumerate(stages):
                last = index == len(stages) - 1
                target = output_target if last else subprocess.PIPE
                options = self._stage_options(children, index, environments,
                                              managed)
                source = stream
                if not index and (self._capturing or background and fd is None):
                    source = subprocess.DEVNULL
                child, reader = self._spawn_stage(
                    argv, source, target, options, last,
                    redirects[index] if redirects else None)
                children.append(child)
                # Only the next child should hold the read end. Otherwise an
                # early reader exit can leave its producer blocked.
                if stream is not None:
                    stream.close()
                stream = reader or child.stdout
        except BaseException:
            if stream is not None:
                stream.close()
            raise
        return stream

    @staticmethod
    def _stage_options(children, index, environments, managed):
        """Build environment and process-group options for one child."""
        options = {}
        if environments:
            options['env'] = environments[index]
        if managed:
            group = children[0].pid if children else 0
            if sys.version_info >= (3, 11):
                options['process_group'] = group
            else:
                options['preexec_fn'] = lambda: os.setpgid(0, group)
        return options

    @staticmethod
    def _stop_pipeline_children(children):
        """Stop and reap children when a later stage fails to launch."""
        for child in children:
            if child.poll() is None:
                with contextlib.suppress(OSError):
                    child.kill()
        for child in children:
            child.wait()

    def _finish_pipeline(self, children, output, output_target):
        """Publish the final status and any captured output."""
        self.status = children[-1].returncode
        if output_target == subprocess.PIPE:
            self.push(output.decode('utf-8', errors='replace'))
        return self.status

    def _spawn_stage(self, argv, source, target, options, last, redirects):
        """Start one child and transfer its optional pipe reader to the caller.

        Close the reader on redirect or launch failure before unwinding the
        stage's temporary files. The caller owns the previous stage's stream.
        """
        # With redirection we need both pipe ends before opening
        # files, since either end can be overridden by the command.
        reader = None
        with contextlib.ExitStack() as stack:
            if redirects is not None:
                if not last:
                    read_fd, write_fd = os.pipe()
                    reader = os.fdopen(read_fd, 'rb')
                    target = stack.enter_context(os.fdopen(write_fd, 'wb'))
                try:
                    source, target, options['stderr'] = _redirect_files(
                        stack, redirects, source, target,
                        self._substitute)
                except BaseException:
                    self.status = 1
                    if reader:
                        reader.close()
                    raise
            try:
                child = subprocess.Popen(argv, stdin=source,
                                         stdout=target, **options)
            except OSError as err:
                if reader:
                    reader.close()
                self.status = 127 if err.errno == errno.ENOENT else 126
                raise
        return child, reader

    def _manage_job(self, children, stages, environments, background, fd):
        """Register a background group or wait for a foreground group.

        Keep stopped jobs available for resumption. Display the original
        command instead of the interpreter arguments for child shells.
        """
        label = ' | '.join(
            argv[-1] if environments and environments[i]
            and '_PFSH_CHILD' in environments[i] else shlex.join(argv)
            for i, argv in enumerate(stages))
        job = _Job(children, label)
        if background:
            self.status = 0
            return self.jobs.remember(job)
        self.jobs.foreground(job, fd)
        if job.stopped:
            number = self.jobs.remember(job)
            self._out(f'[{number}] Stopped {job.label}\n')
        self.status = self.jobs.result(job)
        return self.status

    @staticmethod
    def _collect_output(children):
        """Drain the final pipe before waiting so a full pipe cannot block."""
        output, _ = children[-1].communicate()
        for child in children[:-1]:
            child.wait()
        return output

    def _capture(self):
        """Capture shell output with job control on a controlling terminal."""
        if _terminal_fd() is None:
            return super()._capture()
        self._pipeline([['/bin/sh', '-c', str(self.pop())]], True)
        self.push(self.pop().rstrip('\n'))


def _exit_status(status):
    """Convert a negative subprocess signal number to a shell exit status."""
    return status if status >= 0 else 128 - status


def _run_child(command):
    """Internal entry point. Do not rerun the user's initialization files."""
    state = json.loads(os.environ.pop('_PFSH_CHILD'))
    shell = Shell(args=state['args'], strict=state['strict'], trace=state['trace'])
    shell._worker = True
    shell.aliases = state['aliases']
    shell.status = state['status']
    shell.jobs.latest = state['latest']
    shell._command(command)
    sys.exit(_exit_status(shell.status))


def main():
    """Parse PFSH options and dispatch command mode or the shared CLI.

    Command mode owns a single shell command and returns its process status.
    File, expression and interactive invocations use the same argument handling
    as PyForth.
    """
    args = sys.argv[1:]
    options = {}
    while args and args[0] in ('--strict', '--trace'):
        options[args.pop(0)[2:]] = True
    if options.get('strict') and os.name != 'posix':
        sys.exit('pfsh: --strict requires POSIX')
    if args[:1] != ['-c']:
        return run_cli(Shell, arguments=args, **options)
    if len(args) != 2:
        sys.exit('Usage: pfsh.py [--strict] [--trace] -c COMMAND')
    with cli_session(Shell, [sys.argv[0]], error_prefix=Shell.program,
                     quiet_pipe=False, **options) as shell:
        if os.name == 'posix':
            if re.match(r'^[ \t]*\$\$?[ \t]+', args[1]):
                shell.feed_line(args[1])
            else:
                shell._command(args[1])
        else:
            shell._route('shell', args[1])
            shell._shell(args[1])
        sys.exit(_exit_status(shell.status))


if __name__ == '__main__':
    main()
