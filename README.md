# PyForth

## Author Preface

PyForth began as a small question: what would it be like to build a Forth-like language in Python? It is a deliberately playful project, with roots in a language I wrote for a computer I built as part of my master's thesis in 1983.

Python made the experiment a natural fit. Lists can hold objects on a stack, dictionaries can store words, and regular expressions make a useful starting point for tokenizing source. I was particularly interested in using one data stack for different kinds of Python values.

The project also gave me a way to explore AI vibe coding. I could have the AI build on snippets I had already written, experiment with code, and ask AI to create the documentation. It was fun directing the AI to write and then adjust code when I found issues; having help with the less enjoyable documentation work was welcome.

I wanted a Forth-like language to play with on my Mac mini and Linux machines. I have used Gforth and SwiftForth and appreciate both. PyForth takes some inspiration from Gforth, but it is an experiment, not a replacement or a standards-compliant Forth. It uses a universal data stack and does not offer compiler extensions.

I hope you enjoy exploring it.

## Table of Contents

- [Author Preface](#author-preface)
- [Overview](#overview)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Command-line usage](#command-line-usage)
- [Stack notation](#stack-notation)
- [Arguments](#arguments)
- [Environment variables](#environment-variables)
- [Differences from Gforth](#differences-from-gforth)
- [Escaped strings](#escaped-strings)
- [Local date and time](#local-date-and-time)
- [Timing, paths and strings](#timing-paths-and-strings)
- [Language examples](#language-examples)
  - [Definitions and control flow](#definitions-and-control-flow)
  - [Python objects and math](#python-objects-and-math)
  - [Scripting](#scripting)
  - [Executable scripts](#executable-scripts)
- [Startup configuration](#startup-configuration)
- [Exploring the vocabulary](#exploring-the-vocabulary)
  - [Inspecting words and errors](#inspecting-words-and-errors)
- [Project files](#project-files)
- [Testing and development](#testing-and-development)
- [Cheat sheet guide](#cheat-sheet-guide)
- [Rebuilding the cheat sheet](#rebuilding-the-cheat-sheet)

## Overview

An interactive Forth-inspired interpreter written in Python. PyForth combines a stack-based language with Python objects, math functions, file handling, and shell commands. It runs interactively or executes `.fs` scripts from the command line.

## Requirements

- Python 3.9 or newer
- A Unix-like environment with `readline`, `termios`, and `tty` available

PyForth targets macOS, Linux and Unix-like systems with the terminal modules
listed above. Native Windows Python lacks `termios` and `tty`. On Windows,
use a Linux environment such as WSL. Shell shortcuts such as `ls` and `pwd`
also expect Unix commands.

The interpreter uses the Python standard library. No third-party packages are required.

## Installation

Only `pyforth.py` is required to run PyForth with Python 3.9 or newer on a
supported Unix-like system. Copy it to any directory and run

~~~sh
python3 pyforth.py
~~~

For the full bundled experience, I recommend keeping `pyforth.conf` and
`stdlib.fs` beside `pyforth.py`. The configuration loads the standard library
and adds convenience aliases. Without these files, the interpreter starts
with its built-in words. Examples that use library words such as `sq` or
`average` need the library loaded.

All other files in the PyForth directory are optional for running the
interpreter. The README, PDFs, documentation tools, tests and example scripts
are provided for reference and development.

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
python3 pyforth.py --script test/examples.fs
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

## Escaped strings

Ordinary `"text"`, `s" text"` and `." text"` preserve backslashes literally. Use
`s\" text"` to push a string with escapes, or `.\" text"` to print one.
A single space after the opening word is skipped, as with `s"`. Escaped
strings must end on the same source line.

~~~forth
s\" Hello\nWorld" type cr
.\" Name:\t\"Doug\"\n"
: greeting s\" Hi\u0021" ;
greeting type
~~~

| Escape | Meaning |
| --- | --- |
| `\\` | Backslash |
| `\"` | Double quote |
| `\'` | Single quote |
| `\a` | Bell |
| `\b` | Backspace |
| `\f` | Form feed |
| `\n` | Newline |
| `\r` | Carriage return |
| `\t` | Horizontal tab |
| `\v` | Vertical tab |
| `\ooo` | One to three octal digits, value 000–377. `\0` is NUL. |
| `\xHH` | Exactly two hexadecimal digits |
| `\uHHHH` | Exactly four hexadecimal digits |
| `\UHHHHHHHH` | Exactly eight hexadecimal digits |
| `\N{name}` | Unicode character by name, such as `\N{SNOWMAN}` |

Numeric escapes produce Unicode characters. Surrogates and values above
U+10FFFF are rejected. Unknown, incomplete and out-of-range escapes raise a
syntax error, including in definitions. Use `\\` for a literal backslash.
Python-style line continuation is not supported.

## Local date and time

The bundled standard library provides two words that return Python strings.

~~~forth
time type cr   \ Local time, e.g. 04:05:06
date type cr   \ Local date, e.g. 2024-02-03
~~~

Both use the host's local time zone. TIME uses 24-hour time with seconds.
DATE uses YYYY-MM-DD. Each word reads the clock independently. Use
TIME&DATE when you need all six components from one instant.

EPOCH returns integer milliseconds since 1970-01-01 00:00:00 UTC.
It uses the wall clock, which can be adjusted while a program runs.

~~~forth
epoch                  \ Save start time on the stack
100 ms
epoch swap - . cr      \ Elapsed milliseconds
~~~

For monotonic nanosecond readings, use `"__import__('time').monotonic_ns()" py-eval`.

## Timing, paths and strings

~~~forth
mono-ms 100 ms mono-ms swap - . cr
"." "notes.txt" path-join type cr
"notes.fs" ".fs" ends-with? . cr
[] 1 append 2 append 0 ' + reduce . cr
~~~

`mono-ms` returns monotonic milliseconds for elapsed timing. Its origin is
unspecified, so compare readings from the same clock. `epoch` returns
wall-clock Unix milliseconds.

`starts-with?` and `ends-with?` are case-sensitive. `path-join` follows
the host operating system's path rules. `file-exists?` tests for a regular
file and `dir-exists?` tests for a directory. `reduce` folds left using
an initial value and an execution token, returning the initial value for an
empty list. `lines` recognizes Python's Unicode line boundaries, including
LF, CRLF and CR.

## Language examples

Parenthesized comments end at the first closing parenthesis and do not nest.
A backslash starts a comment through the end of the source line. Spaces and
tabs are accepted after the opening parenthesis.

### Definitions and control flow

~~~forth
: factorial ( n -- n! )
  dup 1 > if dup 1- recurse * else drop 1 then ;

5 factorial . cr

: sum-to ( n -- total )
  0 swap 0 ?do i + loop ;

5 sum-to . cr
~~~

Use `endif` anywhere `then` closes an `if` or `if ... else` block.
Both spellings can be used in definitions and at the prompt.

~~~forth
: sign-name ( n -- s ) 0 < if "negative" else "other" endif ;
-2 sign-name type cr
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

At startup, PyForth loads `pyforth.conf` beside the interpreter, followed by `~/.config/pyforth.conf` if present. Both files are optional and contain Forth source. PyForth can run without either file.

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
| [docs/preface.txt](docs/preface.txt) | Author preface, also included in the README and PyForth cheat sheet |
| [pyforth.py](pyforth.py) | Interpreter, REPL, and command-line interface |
| [stdlib.fs](stdlib.fs) | Forth utility library |
| [pyforth.conf](pyforth.conf) | Bundled startup configuration |
| [test/examples.fs](test/examples.fs) | Runnable examples and assertions |
| [test/test_pyforth.py](test/test_pyforth.py) | Unit and example tests |
| [pyforth-cheat-sheet.pdf](pyforth-cheat-sheet.pdf) | PyForth title page, four-page beginner primer, linked contents, alphabetical word index and glossary |
| `test/pyforth-examples.pdf` | Generated PDF examples, created on demand |
| `test/pyforth-examples.html` | Generated HTML examples, created on demand |
| [test/generate_examples.py](test/generate_examples.py) | Regenerates the example references |
| [docs/forth-syntax-cheat-sheet.pdf](docs/forth-syntax-cheat-sheet.pdf) | General Forth syntax reference |
| [docs/word-examples.txt](docs/word-examples.txt) | Examples used in the PyForth glossary |
| [docs/build_word_glossary.py](docs/build_word_glossary.py) | Generates glossary pages |
| [docs/cheat-sheet.qdf](docs/cheat-sheet.qdf) | Editable cheat-sheet PDF source in QDF format |
| [docs/build_cheat_sheet.py](docs/build_cheat_sheet.py) | Builds the cheat sheet, bookmarks and contents links |
| [docs/build_preface.py](docs/build_preface.py) | Renders the author preface for page 2 |
| [docs/update_word_index.py](docs/update_word_index.py) | Regenerates and checks the word index |
| [docs/word-index.json](docs/word-index.json) | Word-to-page references for the index |

## Testing and development

GitHub Actions runs the unit tests on Linux and macOS across supported Python versions. See [CHANGELOG.md](CHANGELOG.md) for release notes.

Run the test suite from the project directory.

~~~sh
python3 pyforth.py --test
# or
python3 -m unittest discover -s test
~~~

The tests generate example references in a temporary directory, so a fresh checkout needs no generated files. If reference copies exist in `test/`, the tests also check that they are current.

To create or refresh the HTML and PDF after editing the example cases in `test/test_pyforth.py`, run the following commands.

~~~sh
python3 test/generate_examples.py
python3 -m unittest discover -s test
~~~


## Cheat sheet guide

The PDF begins with the title page, the author preface from [docs/preface.txt](docs/preface.txt),
and linked contents on pages 1, 2, and 3 respectively. The four-page primer
on pages 4–7 introduces the stack, definitions and control flow, strings and
collections, and everyday scripting. Getting started begins on page 8.
The alphabetical word index appears on pages 28–30. The word glossary starts on
page 31 and gives a short description of every built-in word, syntax form,
bundled library word and startup alias. Each entry includes a stack diagram.
The boxes show items from bottom to top, and the arrow shows the stack before
and after the word runs. D labels the data stack and R labels the return stack.
Ex introduces a short example for each word.

## Rebuilding the cheat sheet

The interpreter and tests need only Python. Rebuilding the PDF additionally requires `qpdf` and its `fix-qdf` utility on your `PATH`.

Edit `docs/cheat-sheet.qdf` in a text editor, then run

```sh
python3 docs/build_cheat_sheet.py
```

The glossary is generated during the build from the interpreter help in
`WORD_INFO` and the library descriptions and stack effects in
`docs/build_word_glossary.py`. Update both when adding bundled words. Examples for every word live in
`docs/word-examples.txt`. Each line contains the word, a pipe, and the example
source. Use `~NL~` for a line break in an example. Run examples from the
project directory. File examples may create or replace `pyforth-example.tmp`,
and exit examples end the interpreter. For argument examples, run a script
with arguments such as `python3 pyforth.py --script test/examples.fs hello world`.

The word index is generated from the bundled vocabulary and
`docs/word-index.json`. After adding a word, assign its reference page with
`python3 docs/update_word_index.py --set 'word=22'`. Edit the JSON to remove
obsolete names or change references. Run `python3 docs/update_word_index.py
--check` to check for drift, then rebuild the PDF. The index currently fits
three pages and reports when it is full.

The build inserts the preface after the title page and adjusts printed page numbers.
The word index references the page numbers in the finished PDF. The QDF file
contains PDF drawing commands for the reference pages. Text appears in `(text) Tj` expressions, and coordinates use points measured from the bottom-left of the page. Escape literal parentheses and backslashes inside PDF strings. The build script repairs offsets and adds the bookmarks listed in `BOOKMARKS` and the contents links listed in `CONTENTS_PAGES`. Update the contents and page references when changing the layout, then regenerate the word index. To preview without replacing the checked-in PDF, pass `--output /path/to/preview.pdf`.
