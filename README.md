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

## Stack notation

A stack effect describes the values a word consumes and produces. Values are written from the bottom of the stack to the top. For example, `( a b -- sum )` means that a word takes two values and leaves their sum.

```forth
: add-pair ( a b -- sum ) + ;
3 4 add-pair . cr
```

Running this prints `7`. The dot removes and prints the top value, and `cr` ends the line.

## Arguments

Forth word arguments live on the data stack. For example, `3 4 +` leaves `7`. Operating-system arguments are separate and are read with `arg`, `next-arg`, or `args`.

Run a script and pass its remaining arguments after the filename.

```sh
python3 pyforth.py --script tool.fs red "two words"
```

For example, `tool.fs` can contain

```forth
." Count: " argc . cr
." First: " 1 arg type cr
." Arguments: " args .s cr
```

With the bundled standard library loaded, this prints `Count: 3`, `First: red`, and a stack containing `['red', 'two words']`. Argument 0 is the script path. `argc` includes it.

| Word | Behavior |
| --- | --- |
| `argc` | Push the current argument count, including argument 0. |
| `n arg` | Push argument `n` as a string without consuming it. An invalid index returns `""`. |
| `next-arg` | Return and remove argument 1. Returns `""` when none remains. |
| `shift-args` | Remove argument 1 without returning it. |
| `args` | Return a list of the remaining arguments after argument 0. Defined in `stdlib.fs`. |

After a shift, later arguments move down. Check `argc 1 >` before consuming if an empty argument is meaningful.

You can also pass arguments after `--` when running a file or expression without `--script`.

```sh
python3 pyforth.py --no-repl tool.fs -- red "two words"
```

In this mode, argument 0 is the interpreter name. Unlike `--script`, a file argument alone can be followed by the interactive REPL. With `--script`, everything after the filename is passed literally, including `--`.

## Environment variables

Read a variable with `getenv`. An unset variable returns an empty string. The standard library's `getenv-or` uses a default when the value is unset or empty.

```forth
"HOME" getenv type cr
"APP_MODE" "development" getenv-or type cr
```

Set a value for a single invocation in a POSIX shell.

```sh
APP_MODE=demo python3 pyforth.py --script tool.fs
```

Inside PyForth, `setenv` takes the value first and the name second. `unsetenv` removes the variable.

```forth
"debug" "APP_MODE" setenv
"APP_MODE" getenv type cr
"APP_MODE" unsetenv
```

Changes apply to the running PyForth process and commands it launches. They do not change the parent shell. To distinguish an unset variable from an empty one, use Python's environment mapping.

```forth
"'APP_MODE' in os.environ" py-eval . cr
```

## Differences from Gforth

| Topic | PyForth | Gforth |
| --- | --- | --- |
| Argument count | `argc` pushes the count | `argc @` fetches the count from a variable |
| Argument strings | `arg` and `next-arg` return Python strings | Return address/length pairs; missing arguments return `0 0` |
| Environment lookup | `"HOME" getenv` returns a string | `getenv` takes and returns address/length pairs; missing values have length zero |
| Script execution | `--script FILE [ARGS...]` exits after the script | Files and `-e` expressions are processed in order; `-e bye` exits |
| Source lookup | `include` and `require` resolve relative to the including file | `GFORTHPATH` controls image and source searches |

PyForth also provides `setenv` and `unsetenv`. When porting code, review stack effects and string representations as well as word names.

Gforth references [command-line arguments](https://gforth.org/manual/OS-command-line-arguments.html), [environment lookup](https://gforth.org/manual/Passing-Commands-to-the-OS.html), [environment variables](https://gforth.org/manual/Environment-variables.html), and [invocation](https://gforth.org/manual/1.0/Invoking-Gforth.html).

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

Create `example.fs` with these contents.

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

The compiled tick, `[']`, captures the word's execution token when the definition is compiled. The word must already be defined; later redefinitions do not change that token.

PyForth does not aim for full Gforth or ANS Forth compatibility. For example, `DO` and `?DO` both skip equal bounds, and descending loops require a negative `+LOOP` step. String and file words operate on Python strings and text streams.

Python evaluation and shell words execute with the permissions of the running process. Use scripts and startup files you trust.

### Inspecting words and errors

- `.s` displays the data stack without changing it.
- `help dup` shows a word's stack effect and description.
- `see square` displays the definition of a previously defined word.
- `catch` executes an execution token and returns zero on success or an error value on failure.

```forth
: fail 5 throw ;
' fail catch . cr
```

This prints `5`. On an error, `catch` restores the stack entries. Changes to mutable objects or external files are not rolled back.

## Project files

| File | Purpose |
| --- | --- |
| [pyforth.py](pyforth.py) | Interpreter, REPL, and command-line interface |
| [stdlib.fs](stdlib.fs) | Forth utility library |
| [pyforth.conf](pyforth.conf) | Bundled startup configuration |
| [examples.fs](examples.fs) | Runnable examples and assertions |
| [test_pyforth.py](test_pyforth.py) | Unit and example tests |
| [pyforth-cheat-sheet.pdf](pyforth-cheat-sheet.pdf) | Detailed PyForth quick reference with linked contents and an alphabetical word index |
| `pyforth-examples.pdf` | Generated PDF examples, created on demand |
| `pyforth-examples.html` | Generated HTML examples, created on demand |
| [generate_examples.py](generate_examples.py) | Regenerates the example references |
| [docs/cheat-sheet.qdf](docs/cheat-sheet.qdf) | Editable cheat-sheet PDF source in QDF format |
| [docs/build_cheat_sheet.py](docs/build_cheat_sheet.py) | Builds the cheat sheet, bookmarks and contents links |

## Testing and development

Run the test suite from the project directory.

~~~sh
python3 pyforth.py --test
# or
python3 -m unittest
~~~

The tests generate example references in a temporary directory, so a fresh checkout needs no generated files. If reference copies exist beside the interpreter, the tests also check that they are current.

To create or refresh the HTML and PDF after editing the example cases in `test_pyforth.py`, run the following commands.

~~~sh
python3 generate_examples.py
python3 -m unittest
~~~


## Rebuilding the cheat sheet

The interpreter and tests need only Python. Rebuilding the PDF additionally requires `qpdf` and its `fix-qdf` utility on your `PATH`.

Edit `docs/cheat-sheet.qdf` in a text editor, then run

```sh
python3 docs/build_cheat_sheet.py
```

The QDF file contains PDF drawing commands. Text appears in `(text) Tj` expressions, and coordinates use points measured from the bottom-left of the page. Escape literal parentheses and backslashes inside PDF strings. The build script repairs offsets and adds the bookmarks listed in `BOOKMARKS` and the contents links listed in `CONTENTS_PAGES`. Update the contents, word index and page references in the QDF source when changing the page layout. To preview without replacing the checked-in PDF, pass `--output /path/to/preview.pdf`.
