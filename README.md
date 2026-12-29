# PyForth

PyForth is a Forth-inspired interpreter written in Python. It runs interactively
or executes `.fs` scripts. It uses Python objects on the data stack and does
not aim for full ANS Forth or Gforth compatibility.

See the [PyForth reference PDF](pyforth-reference-0.14.0.pdf) for language
details, word descriptions, examples and the alphabetical index.

## Requirements

- Python 3.9 or newer
- macOS, Linux or Windows

The interpreter uses only the Python standard library. ReportLab is needed
only to build the reference PDF.

## Installation

Keep `pyforth.py`, `pyforth.conf` and `stdlib.fs` together in a directory.
The configuration loads the bundled library. The interpreter can also run
with just `pyforth.py`, using its built-in words.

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

Type `bye` to exit. Use `.s` to inspect the stack or `help dup` for help
on a word. See the reference PDF for the language and vocabulary.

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

From the project root, run

~~~sh
python3 -m unittest discover -s regression
~~~

On Windows, use `py` in place of `python3`. To regenerate the optional HTML
and PDF example references after editing the tests, run
`python3 regression/generate_examples.py`.

## Building the reference PDF

On macOS or Linux, run from the project root

~~~sh
./build-reference.sh
~~~

The script checks Python and ReportLab. If ReportLab is missing, it installs
it in a local `.venv-docs` environment, which requires internet access.
It updates and checks `docs/word-index.json` and builds the versioned PDF.

For a preview at another path

~~~sh
./build-reference.sh --output /path/to/preview.pdf
~~~

This also updates the JSON index. On Windows, install ReportLab in a virtual
environment and run the builder directly from the project root

~~~powershell
py -m venv .venv-docs
.venv-docs\Scripts\Activate.ps1
python -m pip install reportlab
python docs/build_reference.py --update-index
python docs/build_reference.py --check-index
python docs/build_reference.py
deactivate
~~~

### Editing the reference

Documentation sources live in `docs/content/`.

- `preface.json` contains the author preface.
- `primer.json` and `guides.json` contain the introductory pages.
- `sections.json` controls topic order, descriptions and word placement.
- `library-words.json` contains bundled library descriptions and stack effects.
- `word-examples.txt` contains per-word examples. Use `~NL~` for line breaks.

Built-in word metadata comes from the interpreter. After changing the
vocabulary or layout, rebuild the PDF and index. To check the index without
writing it, run `python3 docs/build_reference.py --check-index`.

See [CHANGELOG.md](CHANGELOG.md) for release notes.
