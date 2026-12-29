# PyForth

PyForth is a Forth-inspired interpreter written in Python. It runs interactively
or executes `.fs` scripts. It uses Python objects on the data stack and does
not aim for full ANS Forth or Gforth compatibility.

[Reference manual](docs/pyforth-reference.pdf) · [Examples](examples/examples.fs) ·
[Migration notes](docs/migration.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)

## Quick start

From the project directory, run

~~~sh
python3 pyforth.py -e ': square dup * ; 7 square . cr' --no-repl
~~~

This prints `49`. On Windows, use `py` in place of `python3` and double
quotes around the expression in Command Prompt.

## Requirements

- Python 3.9 or newer
- macOS, Linux or Windows

The interpreter uses only the Python standard library. ReportLab is needed
only to build the reference PDF.

## Installation

Keep `pyforth.py`, `pyforth.conf` and `stdlib.fs` together in a directory.
The configuration loads the bundled library. The interpreter can also run
with just `pyforth.py`, using its built-in words. For additional helpers,
keep `extras.fs` alongside the library and run `"extras.fs" require` from
the project directory.

| Startup | Names available |
| --- | ---: |
| Standalone `pyforth.py` | 214 |
| With the bundled library and nine aliases | 249 |
| With `extras.fs` loaded too | 281 |

The default library includes `phi`, `time` and `date`. For specialized math
and collection helpers such as `hypot` and `zip`, see the
[optional vocabulary](docs/migration.md#optional-vocabulary).

Run only trusted scripts and configuration files. PyForth can execute
Python code and shell commands with your account’s permissions.

On Linux or macOS, open a terminal in that directory and run

~~~sh
python3 --version
python3 pyforth.py
~~~

On Windows, install Python 3.9 or newer if necessary, then open PowerShell
in the project directory and run

~~~powershell
py --version
py pyforth.py
~~~

If the `py` launcher is unavailable, use `python` if it points to Python 3.9
or newer. Windows runs natively without WSL.

## Basic usage

At the interactive prompt, enter

~~~forth
2 3 + . cr
: square dup * ;
7 square . cr
~~~

Use `.s` to inspect the stack and `help dup` to look up a word.
Type `bye` to exit. The bundled configuration also accepts `q` and `quit`.

Run an expression or a script from the terminal

~~~sh
python3 pyforth.py -e '2 3 + . cr' --no-repl
python3 pyforth.py --script examples/examples.fs
~~~

On Windows, substitute `py` for `python3`. In Command Prompt, use double
quotes around the expression passed to `-e`.

To pass arguments to a script, put them after its filename

~~~sh
python3 pyforth.py --script tool.fs red "two words"
~~~

## Command-line options

| Option | Purpose |
| --- | --- |
| `-e EXPR` | Evaluate an expression |
| `--no-repl` | Exit after processing the supplied input |
| `--script FILE [ARGS...]` | Run one script with the remaining arguments, then exit |
| `-` | Read Forth source from standard input |
| `-- ARGS...` | Pass remaining arguments to the program |
| `--version` | Show the version |
| `--help` | Show command-line help |
| `--test` | Run the built-in unit tests |

Files and `-e` expressions run in order and share a stack and dictionary.
For example,

~~~sh
python3 pyforth.py defs.fs main.fs --no-repl
printf '2 3 + . cr\n' | python3 pyforth.py -
~~~

## Startup configuration

PyForth loads `pyforth.conf` beside the interpreter, then
`~/.config/pyforth.conf` if present. On Windows the user configuration is
in `%USERPROFILE%\.config\pyforth.conf`. Both files contain Forth source and
are optional. The bundled configuration loads `stdlib.fs`.

## Testing

Run `python3 pyforth.py --test` for the full suite.
The suite checks the word index and runs the reference examples in temporary
directories with simulated input and shell commands. From the project root, run

~~~sh
python3 -m unittest discover -s regression
~~~

On Windows, use `py` in place of `python3`. To regenerate the optional HTML
and PDF example references after editing the tests, run
`python3 regression/generate_examples.py`.

For manual builds and documentation changes, see the
[documentation guide](docs/README.md).

## License

Copyright (c) 2026 dgadams. PyForth and its documentation are distributed
under the [MIT License](LICENSE).
