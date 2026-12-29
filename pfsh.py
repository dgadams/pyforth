#!/usr/bin/env python3
# Copyright (c) 2026 dgadams
# SPDX-License-Identifier: MIT

"""PFSH adds shell vocabulary and POSIX job control to PyForth."""

import atexit
import contextlib
import errno
import glob
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile

from pyforth import Forth, main as run_cli, readline, termios


# The same descriptions drive HELP, the printed glossary and its index.
SHELL_DOCS = {
    'cd': '( path -- ) Change directory and update PWD and OLDPWD',
    'pwd': '( -- ) Print the current directory and a newline',
    'glob': '( pattern -- list ) Return sorted matching paths, expanding ~',
    'which': '( name -- path ) Find an executable on PATH or return ""',
    'env': '( -- dict ) Copy the current environment',
    'pushd': '( path -- ) Change directory and save the previous directory',
    'popd': '( -- ) Return to the most recently saved directory',
    'dirs': '( -- list ) Current directory, then saved paths newest first',
    'history': '( -- list ) Input history, oldest first, or [] if unavailable',
    'pipe': '( stages -- status ) Run argument lists as a native pipeline',
    'pipe>': '( stages -- text status ) Capture the final stage as UTF-8 text',
    'run': '( argv -- status ) Run a program with literal string arguments',
    'capture': '( argv -- text status ) Capture stdout, keeping final newlines',
    'spawn': '( argv -- id ) Start a background process (POSIX)',
    'pipe&': '( stages -- id ) Start a background pipeline (POSIX)',
    'jobs': '( -- ) Print tracked jobs and their current states',
    '$!': '( -- id ) Most recently assigned job number, initially zero',
    'wait': '( id -- status ) Wait for a job to stop or finish (POSIX)',
    'fg': '( id -- status ) Resume a job in the foreground and wait (POSIX)',
    'bg': '( id -- ) Resume a job in the background (POSIX)',
    'signal': '( id name -- ) Send a named signal to a job group (POSIX)',
    'kill': '( id -- ) Request termination of a job group with TERM (POSIX)',
    'pid': '( -- n ) Process ID of this interpreter',
}


# Parse only the simple POSIX subset. Keep quoted spans separate until
# wildcard expansion so "*.txt", \*.txt and *.txt stay distinguishable.
_BUILTINS = frozenset('cd pwd export unset jobs fg bg wait kill'.split())
_SHELL_WORDS = frozenset("""
    ! . : alias break case command continue do done elif else esac eval
    exec exit fi for getopts hash if in local read readonly
    return set shift then time times trap type ulimit umask unalias
    until while
""".split())
_NAME = re.compile(r'[a-zA-Z_][a-zA-Z_0-9]*')
_VARIABLE = re.compile(r'\$(?:([a-zA-Z_]\w*)|\{([a-zA-Z_]\w*)\})', re.ASCII)
_PART = re.compile(r"""
    [ \t]+                       # separator
  | '[^']*'                      # single quoted
  | "(?:[^"\\]|\\.)*"            # double quoted
  | \\.                          # escaped character
  | [^ \t'"\\|&;<>()$`{}\n]+    # ordinary text
""", re.VERBOSE)


_OPERATOR = re.compile(r'2>&1|2>>?|>>?|<|&&|\|\||[|;]')
_REDIRECT = {'>': 'w', '>>': 'a', '2>': 'w', '2>>': 'a', '<': 'r'}
_CHAIN = ('&&', '||', ';')


def _tokens(command):
    """Words retain their quoted spans. Only unquoted operators are syntax."""
    parts = []
    pos = 0
    while pos < len(command):
        if not parts and command[pos] == '#':
            break
        op = _OPERATOR.match(command, pos)
        if op and not (parts and command[pos] == '2'):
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
        elif part.startswith('"') and re.search(
                r'[$\x60]', _VARIABLE.sub('', re.sub(r'\\.', '', part))):
            yield None
            return
        else:
            parts.append(part)
    if parts:
        yield parts


def _parse_commands(command):
    """Validate the entire line before any side effects or expansion."""
    plan = []
    stages = []
    words, redirects = [], []
    condition = ';'
    tokens = iter(_tokens(command))
    for token in tokens:
        if token is None:
            return None
        if isinstance(token, list):
            if not words:
                first = token[0]
                if first in _SHELL_WORDS or re.match(r'[a-zA-Z_]\w*=', first):
                    return None
            words.append(token)
        elif token == '2>&1':
            redirects.append((token, None))
        elif token in _REDIRECT:
            path = next(tokens, None)
            if not isinstance(path, list):
                return None
            redirects.append((token, path))
        else:
            if not words:
                return None
            stages.append((words, redirects))
            words, redirects = [], []
            if token in _CHAIN:
                plan.append((condition, stages))
                condition, stages = token, []
    if words:
        stages.append((words, redirects))
        plan.append((condition, stages))
    elif stages or redirects or condition != ';':
        return None
    return plan or None


def _expand_word(word, wildcard=True):
    """Expand only when the command runs, after earlier cd/export commands."""
    literal = pattern = ''
    for i, part in enumerate(word):
        if part[0] == "'":
            piece = part[1:-1]
        elif part[0] == '\\':
            piece = part[1:]
        elif part[0] == '"':
            # Substitute in a single pass so values cannot become syntax.
            piece = re.sub(r'\\(["\\$\x60])|' + _VARIABLE.pattern,
                           lambda m: m[1] or os.getenv(m[2] or m[3], ''),
                           part[1:-1], flags=re.ASCII)
        elif part[0] == '$':
            match = _VARIABLE.fullmatch(part)
            piece = os.getenv(match[1] or match[2], '')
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


def _redirect_files(stack, redirects, source, target):
    """Apply redirects left to right. 2>&1 copies stdout at that point."""
    error = None
    for op, word in redirects:
        if op == '2>&1':
            error = target if target is not None else 1
            continue
        paths = _expand_word(word)
        if len(paths) != 1:
            raise ValueError('ambiguous redirect')
        handle = stack.enter_context(open(paths[0], _REDIRECT[op]))
        if op == '<':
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


def _path_options(text, shell):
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
        self.children = {child.pid: child for child in children}
        self.group = children[0].pid
        self.last = children[-1]
        self.label = ''.join(c if c.isprintable() else '?' for c in label)
        self.stopped = {}
        self.modes = None

    def update(self, block=False):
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
        if not self.children:
            return f'Done ({self.last.returncode})'
        if len(self.stopped) == len(self.children):
            return 'Stopped'
        return 'Running'

    def send(self, sig):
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

    def __init__(self, vm):
        self.vm = vm
        self.table = {}
        self.latest = 0

    def remember(self, job):
        self.latest += 1
        self.table[self.latest] = job
        return self.latest

    def refresh(self):
        for job in self.table.values():
            job.update()

    def child_changed(self, *_):
        # The foreground wait owns waitpid while a command is executing.
        if self.vm._reading:
            self.vm._reading = False
            try:
                self.refresh()
            finally:
                self.vm._reading = True

    def show(self):
        self.refresh()
        for number, job in self.table.items():
            self.vm._out(f'[{number}] {job.state} {job.group} {job.label}\n')

    def get(self, number):
        if type(number) is not int or number not in self.table:
            raise ValueError(f"Unknown job: {number}")
        job = self.table[number]
        job.update()
        return job

    def send(self, number, name):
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
        job = self.get(number)
        if foreground and job.children:
            self.foreground(job, _terminal_fd())
        else:
            job.update(block=True)
        if not job.children:
            del self.table[number]
        return self.result(job)

    def foreground(self, job, fd):
        with _foreground(job, fd):
            # A fast reader may have received SIGTTIN before the handoff.
            # Check after the handoff. Sending CONT to a running command
            # can trigger its signal handlers even though it never stopped.
            job.update()
            if job.stopped:
                with contextlib.suppress(ProcessLookupError):
                    job.send(signal.SIGCONT)
            job.update(block=True)

    def result(self, job):
        if job.stopped:
            self.vm.status = 128 + next(iter(job.stopped.values()))
        else:
            self.vm.status = job.last.returncode
        return self.vm.status

    def close(self):
        # Wake stopped jobs so they can handle the hangup before exit.
        self.refresh()
        for job in self.table.values():
            if job.children:
                with contextlib.suppress(ProcessLookupError):
                    job.send(signal.SIGHUP)
                    job.send(signal.SIGCONT)


class Shell(Forth):
    """PyForth with optional shell words and terminal job control."""

    default_prompt = "pfsh> "
    cli_notes = """PFSH adds 23 words to PyForth. Use words-in shell
to list them. On POSIX, type programs at pfsh> or use $ in scripts. Use $$ to force
a child shell. Session commands: cd pwd export unset jobs fg bg wait kill.
Use RUN or CAPTURE for literal arguments and PIPE or PIPE> for pipelines.
On POSIX, finish a command with " &" to start a job. Type JOBS to list it.
"""

    def __init__(self, *, args=None, startup=False, interactive=False):
        self._shell_words = {}
        self.jobs = _Jobs(self)
        self._dirs = []
        super().__init__(args=args, startup=startup, interactive=interactive)
        self._install_words()
        library = Path(__file__).resolve().with_name('shell.fs')
        self.load_file(library)
        self._shell_words = {name: self.words[name] for name in SHELL_DOCS}
        if startup:
            if os.name == 'posix':
                atexit.register(self.jobs.close)
            personal = Path.home() / '.config' / 'pyforth' / 'shell.fs'
            if personal.is_file() and not personal.samefile(library):
                self.load_file(personal)

    def _install_words(self):
        """Bind OS operations to this interpreter. shell.fs composes them."""
        actions = {
            'cd': lambda: self._cd(self.pop()),
            'glob': self._glob,
            'which': lambda: self.push(shutil.which(self.pop()) or ''),
            'env': lambda: self.push(dict(os.environ)),
            'pushd': self._pushd,
            'popd': self._popd,
            'dirs': lambda: self.push([os.getcwd(), *reversed(self._dirs)]),
            'history': self._history,
            'pipe': lambda: self.push(self._pipeline(self.pop(), False)),
            'pipe>': lambda: self.push(self._pipeline(self.pop(), True)),
            'pipe&': lambda: self.push(self._pipeline(self.pop(), False, True)),
            'jobs': self.jobs.show,
            '$!': lambda: self.push(self.jobs.latest),
            'wait': lambda: self.push(self.jobs.wait(self.pop())),
            'fg': lambda: self.push(self.jobs.wait(self.pop(), True)),
            'signal': lambda: self.jobs.send(*self._take(2)),
            'pid': lambda: self.push(os.getpid()),
        }
        for name, action in actions.items():
            self._define(name, action, kind='builtin')

    def _words_in(self, category):
        if category == 'shell':
            self._print_columns(sorted(SHELL_DOCS))
        else:
            super()._words_in(category)

    def _show_help(self, name):
        word = self.words.get(name)
        if word and self._shell_words.get(word.name) is word:
            self._out(f"{word.name}: {SHELL_DOCS[word.name]}\n")
        else:
            super()._show_help(name)

    @staticmethod
    def _cd(path, *, expand=True):
        previous = os.getcwd()
        os.chdir(os.path.expanduser(path) if expand else path)
        os.environ['OLDPWD'] = previous
        os.environ['PWD'] = os.getcwd()
        return previous

    def _pushd(self):
        self._dirs.append(self._cd(self.pop()))

    def _popd(self):
        if not self._dirs:
            raise IndexError("Directory stack empty")
        self._cd(self._dirs[-1])
        self._dirs.pop()  # Keep inaccessible paths available for a retry.

    def _glob(self):
        self.push(sorted(glob.glob(os.path.expanduser(self.pop()))))

    def _history(self):
        if readline is None:
            self.push([])
            return
        count = readline.get_current_history_length()
        self.push([readline.get_history_item(i) for i in range(1, count + 1)])

    def _prepare_terminal(self):
        # A launcher may ignore interrupts. Restore Ctrl+C for the shell
        # and the foreground programs it starts.
        if (os.name == 'posix'
                and signal.getsignal(signal.SIGINT) == signal.SIG_IGN):
            signal.signal(signal.SIGINT, signal.default_int_handler)
        super()._prepare_terminal()

    def repl(self):
        if os.name != 'posix':
            return super().repl()
        old = signal.signal(signal.SIGCHLD, self.jobs.child_changed)
        try:
            super().repl()
        finally:
            signal.signal(signal.SIGCHLD, old)

    def _read_line_input(self):
        self.jobs.child_changed()
        return super()._read_line_input()

    def _completion_options(self, text):
        if readline is not None and self.py_lines is None:
            before = readline.get_line_buffer()[:readline.get_begidx()]
            command = before.lstrip()
            shell = (self._mode() == "INTERP"
                     and command.startswith(('$ ', '$\t', '$$ ', '$$\t')))
            if shell and not text.startswith(('/', '.', '~', '"', "'")):
                prefix = command.lstrip('$').rstrip()
                if not prefix or prefix.endswith(('|', ';', '&&', '||')):
                    choices = set(_executables(text))
                    if os.name == 'posix' and not command.startswith('$$'):
                        choices.update(w + ' ' for w in _BUILTINS
                                       if w.startswith(text))
                    return sorted(choices)
            # Readline splits on spaces even inside a quoted path. Only
            # replace the suffix it handed us, keeping the earlier text.
            quoted = re.search(r'(?:^|\s)("[^"]*)$', before)
            if quoted:
                head = quoted[1]
                return [item[len(head):]
                        for item in _path_options(head + text, shell)
                        if item.startswith(head)]
            if shell or text.startswith('"'):
                return _path_options(text, shell)
        return super()._completion_options(text)

    def _read_line_input(self):
        # Only keyboard input gets implicit commands. Files, -e and piped
        # input always enter through feed_line without this extra step.
        line = super()._read_line_input()
        if os.name == 'posix' and self._mode() == 'INTERP' and self._implicit(line):
            return '$ ' + line
        return line

    def _implicit(self, line):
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
                    and self.words.get(first) is self._shell_words.get(first)
                    and not self._word_defined(fields[1].split()[0]))
        try:
            self.parse_literal(first)
            return False
        except NameError:
            pass
        name = re.split(r'[|&;<>]', first, maxsplit=1)[0]
        if name != first and self._word_defined(name):
            return False
        return name in _BUILTINS or bool(shutil.which(os.path.expanduser(name)))

    def feed_line(self, line):
        # Leave $?, $!, hex literals, definitions and Python blocks alone.
        if self._shell_words and self._mode() == "INTERP":
            match = re.match(r'^[ \t]*(\$\$?)[ \t]+', line)
            if match:
                command = line[match.end():].rstrip('\r\n')
                if command:
                    if match[1] == '$$' or os.name != 'posix':
                        self._shell(command)
                    else:
                        self._command(command)
                return
        super().feed_line(line)

    def _command(self, command):
        """Dispatch a command list without touching the Forth data stack."""
        background = bool(re.search(r'\s&\s*$', command))
        if background:
            command = command.rstrip()[:-1].rstrip()
        plan = _parse_commands(command)
        if not plan or (background and len(plan) > 1):
            if not background:
                return self._shell(command)
            self._launch([['/bin/sh', '-c', command]], [], True)
            return
        for condition, stages in plan:
            if condition == '&&' and self.status != 0:
                continue
            if condition == '||' and self.status == 0:
                continue
            self.status = 0
            try:
                self._execute(stages, background)
            except (OSError, ValueError) as err:
                self.status = self.status or 1
                self._err(f'pfsh: {err}\n')

    def _execute(self, stages, background):
        commands, redirects = [], []
        for words, files in stages:
            wildcard = words[0][0] != 'export'
            commands.append([arg for word in words
                             for arg in _expand_word(word, wildcard)])
            redirects.append(files)
        name, *args = commands[0]
        if name in _BUILTINS and len(commands) == 1 and not background:
            with contextlib.ExitStack() as stack:
                _, out, err = _redirect_files(stack, redirects[0], None, sys.stdout)
                stack.enter_context(contextlib.redirect_stdout(out))
                if err is not None:
                    stack.enter_context(contextlib.redirect_stderr(err))
                try:
                    self.status = self._builtin(name, args)
                except (OSError, ValueError) as exc:
                    self.status = 1
                    self._err(f'pfsh: {name}: {exc}\n')
            return
        for index, argv in enumerate(commands):
            if argv[0] in ('jobs', 'fg', 'bg', 'wait', 'kill'):
                raise ValueError('job commands require a standalone foreground command')
            if argv[0] in ('cd', 'export', 'unset'):
                commands[index] = ['/bin/sh', '-c', shlex.join(argv)]
        self._launch(commands, redirects, background)

    def _launch(self, commands, redirects, background):
        self.status = 0
        try:
            if any(redirects):
                result = self._pipeline(commands, False, background, redirects)
            else:
                result = self._pipeline(commands, False, background)
        except OSError as err:
            self.status = self.status or 1
            self._err(f'pfsh: {err}\n')
            return
        if background:
            self._out(f'[{result}] {self.jobs.table[result].group}\n')

    def _builtin(self, name, args):
        if name == 'cd':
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
        elif name in ('pwd', 'jobs'):
            if args:
                raise ValueError('expected no arguments')
            if name == 'pwd':
                self._out(os.getcwd() + '\n')
            else:
                self.jobs.show()
        elif name in ('export', 'unset'):
            self._environment(name, args)
        else:
            return self._job_command(name, args)
        return 0

    @staticmethod
    def _environment(name, args):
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

    def _job_command(self, name, args):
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
        if not options and _terminal_fd() is not None:
            code = self._pipeline([['/bin/sh', '-c', str(command)]], False)
            return subprocess.CompletedProcess(command, code)
        return super()._shell(command, **options)

    def _pipeline(self, stages, capture, background=False, redirects=None):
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
        fd = _terminal_fd()
        if fd is not None and capture:
            # A stopped writer cannot close a pipe. Spool interactive
            # captures so waitpid can report a stop without waiting for EOF.
            with tempfile.TemporaryFile() as output:
                code = self._run_stages(stages, fd, False, output)
                output.seek(0)
                self.push(output.read().decode('utf-8', errors='replace'))
                return code
        target = subprocess.PIPE if capture else None
        return self._run_stages(stages, fd, background, target, redirects)

    def _run_stages(self, stages, fd, background, output_target,
                    redirects=None):
        managed = background or fd is not None
        children = []
        stream = None
        try:
            for index, argv in enumerate(stages):
                last = index == len(stages) - 1
                target = output_target if last else subprocess.PIPE
                options = {}
                if managed:
                    group = children[0].pid if children else 0
                    if sys.version_info >= (3, 11):
                        options['process_group'] = group
                    else:
                        options['preexec_fn'] = lambda: os.setpgid(0, group)
                source = stream
                if background and not index and fd is None:
                    source = subprocess.DEVNULL
                # With redirection we need both pipe ends before opening
                # files, since either end can be overridden by the command.
                reader = None
                with contextlib.ExitStack() as stack:
                    if redirects:
                        if not last:
                            read_fd, write_fd = os.pipe()
                            reader = os.fdopen(read_fd, 'rb')
                            target = stack.enter_context(os.fdopen(write_fd, 'wb'))
                        try:
                            source, target, options['stderr'] = _redirect_files(
                                stack, redirects[index], source, target)
                        except BaseException:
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
                children.append(child)
                # Only the next child should hold the read end. Otherwise
                # an early reader exit can leave its producer blocked.
                if stream is not None:
                    stream.close()
                stream = reader or child.stdout
            if managed:
                label = ' | '.join(shlex.join(argv) for argv in stages)
                job = _Job(children, label)
                if background:
                    self.status = 0
                    return self.jobs.remember(job)
                self.jobs.foreground(job, fd)
                if job.stopped:
                    number = self.jobs.remember(job)
                    self._out(f'[{number}] Stopped {job.label}\n')
                return self.jobs.result(job)
            # Drain stdout before waiting, even if it exceeds a pipe buffer.
            output, _ = children[-1].communicate()
            for child in children[:-1]:
                child.wait()
        except BaseException:
            # A later stage can fail to start after producers are running.
            for child in children:
                if child.poll() is None:
                    with contextlib.suppress(OSError):
                        child.kill()
            for child in children:
                child.wait()
            raise
        finally:
            if stream is not None:
                stream.close()

        self.status = children[-1].returncode
        if output_target == subprocess.PIPE:
            self.push(output.decode('utf-8', errors='replace'))
        return self.status

    def _capture(self):
        if _terminal_fd() is None:
            return super()._capture()
        self._pipeline([['/bin/sh', '-c', str(self.pop())]], True)
        self.push(self.pop().rstrip('\n'))


def main():
    run_cli(Shell)


if __name__ == '__main__':
    main()
