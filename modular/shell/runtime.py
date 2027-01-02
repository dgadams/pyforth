"""PFSH shell.

Exports: Shell and its class metadata
Layout: Initialization and method mixin composition
"""

import atexit
import json
import os
from pathlib import Path

from .jobs import _Jobs
from forth import Forth
from .builtins import ShellBuiltins
from .process import ShellProcess
from .routing import ShellRouting
from .session import ShellSession
from .words import SHELL_DOCS


class Shell(
    ShellSession,
    ShellRouting,
    ShellBuiltins,
    ShellProcess,
    Forth,
):
    """PyForth with optional shell words and terminal job control."""

    program = 'pfsh'
    _bundle_shell = Path(__file__).resolve().parent.parent / 'shell.fs'
    if not _bundle_shell.is_file():
        _bundle_shell = Path(__file__).resolve().parent / 'data' / 'shell.fs'
    protected_libraries = Forth.protected_libraries + (_bundle_shell,)
    default_prompt = ("{green}{user}@{host}{reset} {cyan}{shortcwd}{reset} "
                      "{yellow}[{depth}]{reset} {failure}"
                      "{bright-white}pfsh> {reset}")
    cli_notes = f"""PFSH loads the bundled shell.fs package resource and
~/.config/pyforth/shell.fs (optional).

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
        library = self.protected_libraries[-1]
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


def _exit_status(status):
    """Convert a negative subprocess signal number to a shell exit status."""
    return status if status >= 0 else 128 - status


def _run_child(command):
    """Internal entry point. Do not rerun the user's initialization files."""
    state = json.loads(os.environ.pop('_PFSH_CHILD'))
    shell = Shell(
        args=state['args'], strict=state['strict'], trace=state['trace'])
    shell._worker = True
    shell.aliases = state['aliases']
    shell.status = state['status']
    shell.jobs.latest = state['latest']
    shell._command(command)
    sys.exit(_exit_status(shell.status))
