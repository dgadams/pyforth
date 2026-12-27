# PyForth

An interactive Forth-inspired interpreter written in Python. PyForth combines a stack-based language with Python objects, math functions, file handling, and shell commands. It runs interactively or executes `.fs` scripts from the command line.

## Requirements

- Python 3.9 or newer
- A Unix-like environment with `readline`, `termios`, and `tty` available

The interpreter uses the Python standard library. No third-party packages are required.

## Quick start

From the project directory, start the REPL.

~~~sh
python3 pyforth.py
~~~

Enter expressions at the prompt.

~~~forth
2 3 + . cr
: square dup * ;
7 square . cr
~~~

The expressions print `5` and `49`. Use `.s` to inspect the data stack without removing its contents. Type `bye` to exit.

Run an expression or a script directly.

~~~sh
python3 pyforth.py -e '2 3 + . cr' --no-repl
python3 pyforth.py --script examples.fs
python3 pyforth.py --help
~~~

## Command-line usage

| Option | Description |
| --- | --- |
| `-e EXPR` | Evaluate a Forth expression. |
| `--no-repl` | Exit after processing the supplied input. |
| `--script FILE [ARGS...]` | Run a script with the remaining arguments, then exit. |
| `--` | Pass the remaining arguments to the program. |
| `-` | Read Forth source from standard input. |
| `--version` | Print the interpreter version. |
| `--test` | Run the unit tests. |
| `--help` | Show command-line help. |

Files and expressions are processed in order. Piped input is also read as source unless a script or explicit `-` is used.

## Language examples

### Definitions and control flow

~~~forth
: factorial ( n -- n! )
  dup 1 > if dup 1- recurse * else drop 1 then ;

5 factorial . cr

: sum-to ( n -- total )
  0 swap 0 ?do i + loop ;

5 sum-to . cr
~~~

### Python objects and math

~~~forth
[] 2 append 4 append average . cr
48 18 gcd . cr
3 4 hypot . cr
"sum(range(10))" py-eval . cr
~~~

The standard library supplies `average` and `gcd` when the bundled startup configuration is loaded.

### Scripting

~~~forth
: greet {: name :}
  ." Hello, " name type cr ;

"world" greet
~~~

Use `--script` to pass command-line arguments. The standard library's `args` returns a list of arguments excluding the script name.

### Executable scripts

Put this on the first line of `example.fs`.

~~~forth
#!/usr/bin/env -S pyforth.py --script
5 sq . cr
~~~

Make it executable and run it.

~~~sh
chmod +x example.fs
./example.fs
~~~

This prints `25`. The `pyforth.py` executable must be on your `PATH`, and the bundled startup configuration must load `stdlib.fs` for `sq`. PyForth skips the first-line shebang when reading the script.

## Startup configuration

At startup, PyForth loads `pyforth.conf` beside the interpreter, followed by `~/.config/pyforth.conf` if present. Both files are optional and contain Forth source.

The bundled configuration loads `stdlib.fs` and defines convenience aliases. Keep `stdlib.fs` beside `pyforth.conf`. Relative `include` and `require` paths are resolved from the including source file. `require` loads a file only once.

## Exploring the vocabulary

At the REPL, try these words.

~~~forth
words
help dup
words-in stack
words-like sqrt
~~~

Use `see square` after defining `square` to inspect its definition.

PyForth supports colon definitions, locals, recursion, conditionals, loops, defining words, execution tokens, and exception handling. Python strings, lists, dictionaries, booleans, and numbers share the data stack. Cells in the data space hold Python objects, and integer arithmetic has arbitrary precision.

PyForth does not aim for full Gforth or ANS Forth compatibility. For example, `DO` and `?DO` both skip equal bounds, and descending loops require a negative `+LOOP` step. String and file words operate on Python strings and text streams.

Python evaluation and shell words execute with the permissions of the running process. Use scripts and startup files you trust.

## Project files

| File | Purpose |
| --- | --- |
| [pyforth.py](pyforth.py) | Interpreter, REPL, and command-line interface |
| [stdlib.fs](stdlib.fs) | Forth utility library |
| [pyforth.conf](pyforth.conf) | Bundled startup configuration |
| [examples.fs](examples.fs) | Runnable examples and assertions |
| [test_pyforth.py](test_pyforth.py) | Unit and example tests |
| [pyforth-cheat-sheet.pdf](pyforth-cheat-sheet.pdf) | Detailed PyForth quick reference |
| [pyforth-examples.pdf](pyforth-examples.pdf) | Generated examples and expected results |
| [pyforth-examples.html](pyforth-examples.html) | HTML version of the generated examples |
| [generate_examples.py](generate_examples.py) | Regenerates the example references |

## Testing and development

Run the test suite from the project directory.

~~~sh
python3 pyforth.py --test
# or
python3 -m unittest
~~~

After changing the example cases in `test_pyforth.py`, regenerate the example references and run the tests.

~~~sh
python3 generate_examples.py
python3 -m unittest
~~~
