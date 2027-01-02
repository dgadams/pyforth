#!/usr/bin/env python3
"""PFSH command-line entry point.

Exports: main; imports the shared CLI and shell worker interface.
"""

import os
import re
import sys

from pyforth import cli_session, main as run_cli
from forth.terminal import readline
from shell.jobs import _Jobs, _foreground, _terminal_fd
from shell.parser import _parse_commands
from shell import Shell, _exit_status, _run_child
from shell.words import SHELL_DOCS


def main():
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
