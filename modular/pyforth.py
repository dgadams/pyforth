#!/usr/bin/env python3
"""PyForth command-line entry point.

Exports: CLI helpers, startup-file discovery, session handling, and main.
"""

import contextlib
import io
import os
import sys
import unittest
from pathlib import Path

from forth import *
from forth.parsing import ForthThrow
from forth.storage import Library
from forth.terminal import (
    _history_paths, _libedit_history, _load_history, readline, signal,
    term_rows_cols, time,
)
from forth.words.core import CORE_VOCABULARY, DOCS, Word, WordSpec
from forth.terminal import _error_text, _use_utf8
from forth.words.core import Word, WordSpec, _method, _push_from
from forth.terminal import termios


def cli_help(program, notes=''):
    """Describe command-line options and input handling."""
    print(f"""Usage: {program}.py [options] [file | -] ... [-- arg ...]

Run Forth files in order. A single - reads source from stdin.
Piped input is read after the arguments unless - is given.

  -e EXPR        Run a Forth expression
  -h, --help     Show this help
  -r, --no-repl  Exit after running the supplied input
  -s, --script F Run F, pass it the remaining arguments, then exit
  -v, --version  Show version number
  --             Pass the remaining arguments to the program
  --test         Run the built-in unit tests

Strings: "text", s" text", ." text", abort" text" and .( text)
all take Python escapes, such as \\n \\t \\" \\\\ \\x41 \\u00e9.
"..." keeps every space; after s" ." abort" and .( one space is skipped.

Startup files, both optional, loaded in this order:
  bundled pyforth.fs (portable folder or installed package data)
  ~/.config/pyforth/pyforth.fs
{notes}""")


def config_files():
    """Existing startup files: beside the script first, then the user's."""
    paths = (*Forth.protected_libraries,
             Path.home() / '.config' / 'pyforth' / 'pyforth.fs')
    # Keep load order while deduplicating paths that resolve to one file.
    # Relative REQUIRE uses the selected path's directory. A personal
    # symlink to the bundled file must not replace its original path.
    found = {}
    for path in paths:
        if path.is_file():
            found.setdefault(path.resolve(), path)
    return [str(path) for path in found.values()]


def _run_tests(options):
    """Discover regression tests, retaining the 1.0 TestClass.method syntax."""
    tests = Path(__file__).resolve().parent.parent / 'regression'
    if not (tests / 'test_pyforth.py').is_file():
        sys.exit("Error: --test needs regression/test_pyforth.py")
    sys.path.insert(0, str(tests))
    argv = [sys.argv[0]]
    if options and options[0].startswith('Test'):
        from importlib import import_module

        modules = {}
        for path in sorted(tests.glob('test_*.py')):
            module = import_module(path.stem)
            for name, cls in vars(module).items():
                if (isinstance(cls, type)
                        and issubclass(cls, unittest.TestCase)
                        and cls.__module__ == module.__name__):
                    modules[name] = module.__name__
        for arg in options:
            name = arg.partition('.')[0]
            if name in modules:
                arg = f'{modules[name]}.{arg}'
            argv.append(arg)
    else:
        argv.extend(['discover', '-s', str(tests), *options])
    unittest.main(module=None, argv=argv)


@contextlib.contextmanager
def cli_session(interpreter, argv, *, error_prefix='Error', quiet_pipe=True,
                **settings):
    """Load startup files and handle errors while the caller runs input."""
    try:
        yield interpreter(args=argv, startup=True, **settings)
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as err:
        if quiet_pipe and isinstance(err, BrokenPipeError):
            # The reader went away: discard further output and exit quietly.
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
            sys.exit(141)
        sys.exit(f"{error_prefix}: {_error_text(err)}")


def main(interpreter=Forth, *, arguments=None, **settings):
    """Run scripts, expressions or stdin, and enter the REPL on a terminal."""
    _use_utf8()
    program = interpreter.program
    actions = []
    no_repl = False
    script = None
    script_args = []
    args = iter(sys.argv[1:] if arguments is None else arguments)
    for arg in args:
        if arg == '--test':
            _run_tests(list(args))
            return
        if arg in ('-h', '--help'):
            cli_help(program, interpreter.cli_notes)
            return
        if arg in ('-v', '--version'):
            print(f"{program} {VERSION}")
            return
        if arg == '--':
            script_args = list(args)
        elif arg in ('--script', '-s'):
            script = next(args, None)
            if script is None:
                sys.exit("Error: --script requires a file")
            actions.append((script, None))
            script_args = list(args)
            no_repl = True
        elif arg in ('-r', '--no-repl'):
            no_repl = True
        elif arg == '-e':
            expr = next(args, None)
            if expr is None:
                sys.exit("Error: -e requires an expression string")
            actions.append(('-e', expr))
        elif arg.startswith('-') and arg != '-':
            sys.exit(f"Error: unknown option {arg}")
        else:
            actions.append((arg, None))

    explicit_stdin = any(arg == '-' for arg, _ in actions)
    interactive = sys.stdin.isatty() and not explicit_stdin and not no_repl
    argv = [script or sys.argv[0], *script_args]
    with cli_session(interpreter, argv, interactive=interactive,
                     **settings) as forth:
        for arg, expr in actions:
            if arg == '-':
                forth.load_stream(sys.stdin)
            elif arg == '-e':
                forth.load_stream(io.StringIO(expr), '-e')
            else:
                forth.load_file(arg)
        # Piped input is source unless an explicit - already consumed it.
        # A script keeps stdin for its own input.
        if not (script or explicit_stdin or sys.stdin.isatty()):
            forth.load_stream(sys.stdin)
    if interactive:
        if forth._midline:
            forth._out('\n')
        forth.repl()

if __name__ == '__main__':
    main()
