"""Short guides for running PyForth and combining its words."""

GUIDE_PAGES = [
    (
        'Running PyForth',
        [
            (
                'Start the interpreter',
                'Run pyforth.py with Python 3 to open the interactive prompt. '
                'Use -e for an expression and --no-repl to exit afterward. '
                'A lone - reads Forth source from standard input.',
                ["python3 pyforth.py",
                 "python3 pyforth.py -e '2 3 + . cr' --no-repl",
                 "python3 pyforth.py - --no-repl"],
            ),
            (
                'Run files and pass arguments',
                'Files and expressions run in order and share a stack and dictionary. '
                'Use --script to run one file and pass the remaining arguments to it. '
                'ARG reads an argument by index and ARGS returns the arguments after index 0.',
                ['python3 pyforth.py setup.fs -e "2 3 + . cr" --no-repl',
                 'python3 pyforth.py --script tool.fs notes.txt'],
            ),
            (
                'Startup and the prompt',
                'The interpreter loads pyforth.conf beside pyforth.py, then '
                '~/.config/pyforth.conf if present. The bundled configuration loads '
                'stdlib.fs. At the prompt, use HELP for a word description and SEE '
                'for its definition. Ctrl+C cancels unfinished input.',
                ['help zip', 'see enumerate', 'words-like range', 'bye'],
            ),
        ],
    ),
    (
        'Windows startup and exit',
        [
            (
                'Open the interpreter',
                'In PowerShell or Command Prompt, change to the project folder. '
                'Use the Python launcher if installed. If py is unavailable, use '
                'python in the same commands.',
                [r'cd "C:\path\to\pyforth"', 'py pyforth.py',
                 'py pyforth.py --version'],
            ),
            (
                'Exit the prompt',
                'Type BYE and press Enter on any platform. At an empty prompt, '
                'Windows console input normally uses Ctrl+Z followed by Enter for EOF. '
                'Ctrl+D is the Unix and macOS convention. Ctrl+C cancels input.',
                ['bye'],
            ),
            (
                'Startup files',
                'PyForth first loads pyforth.conf beside pyforth.py, then the user '
                'config if present. On Windows the user file is '
                '%USERPROFILE%\\.config\\pyforth.conf. The bundled config loads '
                'stdlib.fs. Keep the files together and keep startup output silent.',
                ['py pyforth.py --help'],
            ),
        ],
    ),
    (
        'Multiple files and arguments',
        [
            (
                'Load files in order',
                'List source files in the order they should run. They share the '
                'stack and dictionary, so later files can use earlier definitions. '
                'Use --no-repl to exit when all input has run.',
                ['python3 pyforth.py defs.fs main.fs --no-repl',
                 'py pyforth.py defs.fs main.fs --no-repl'],
            ),
            (
                'Pass arguments to a script',
                'With --script, everything after the filename is passed to the '
                'script. ARG 0 is the script path, ARG 1 is the first argument, '
                'and ARGS returns the remaining arguments as a list.',
                ['py pyforth.py --script tool.fs red "two words"',
                 '1 arg type cr  \\ Example code inside tool.fs'],
            ),
            (
                'Separate files from arguments',
                'Use -- after files or expressions to pass program arguments. '
                'Argument 0 is the interpreter name in this mode. Piped input '
                'is read as source after the actions unless --script or - is used.',
                ['python3 pyforth.py defs.fs main.fs --no-repl -- red',
                 'py pyforth.py defs.fs main.fs --no-repl -- red'],
            ),
        ],
    ),
    (
        'Practical examples',
        [
            (
                'Handle a failed operation',
                'CATCH runs an execution token and returns zero on success. '
                'On error it restores the stack entries and pushes an error code '
                'or message. The example drops the restored inputs on failure.',
                [': safe-div {: a b :} b 0= abort" Division by zero" a b // ;',
                 ": try-div ['] safe-div catch",
                 '  ?dup if . 2drop else . then cr ;',
                 '20 4 try-div', '20 0 try-div'],
            ),
            (
                'Pair and visit values',
                'ZIP pairs elements up to the shorter sequence. Each pair is a tuple. '
                'FOR pushes each pair, and FORMAT expands the tuple into the fields.',
                ['"abc" 1 4 range zip',
                 'for "{} -> {}" format println endfor'],
            ),
            (
                'Use Python for a calculation',
                'A py: block runs Python with access to the data stack. '
                'End the block with ;py on its own line.',
                ['10 20', 'py:', 'b, a = pop(), pop()',
                 'push(f"Distance is {math.hypot(a, b):.2f}")',
                 ';py', 'println'],
            ),
        ],
    ),
]
