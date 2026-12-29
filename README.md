# PyForth

Version 0.14.0

## Author Preface

PyForth began as a small question: what would it be like to build a Forth-like language in Python? It is a deliberately playful and I'd say stupid project, with roots in a language I wrote for a computer I built as part of my master's thesis in 1983.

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
- [Windows notes](#windows-notes)
- [Command-line usage](#command-line-usage)
- [Stack notation](#stack-notation)
- [Arguments](#arguments)
- [Environment variables](#environment-variables)
- [Differences from Gforth](#differences-from-gforth)
- [Strings and escapes](#strings-and-escapes)
- [Variables, values and lists](#variables-values-and-lists)
- [Local date and time](#local-date-and-time)
- [Paths and strings](#paths-and-strings)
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
- [Reference guide](#reference-guide)
- [Reference development](#reference-development)

## Overview

An interactive Forth-inspired interpreter written in Python. PyForth combines a stack-based language with Python objects, math functions, file handling, and shell commands. It runs interactively or executes `.fs` scripts from the command line.

## Requirements

- Python 3.9 or newer
- macOS, Linux, another Unix-like system, or native Windows

See [Windows notes](#windows-notes) for the differences on Windows.

The interpreter uses the Python standard library. No third-party packages are required.

## Installation

Only `pyforth.py` is required to run PyForth with Python 3.9 or newer on a
supported system. Copy it to any directory and run

~~~sh
python3 pyforth.py
~~~

On Windows, run

~~~powershell
py pyforth.py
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

## Windows notes

PyForth runs natively on Windows; WSL is not required. Where this README shows
`python3`, use `py`.

~~~powershell
py pyforth.py
py pyforth.py -e '2 3 + . cr' --no-repl
py pyforth.py --script test/examples.fs
py pyforth.py --test
~~~

- **Quoting:** `cmd.exe` does not treat single quotes as quotes, so use
  `-e "2 3 + . cr"` there. Quoting a Forth string inside `-e` differs between
  `cmd.exe` and PowerShell; put longer code in a `.fs` file.
- **History and completion:** Windows Python has no `readline` module, so there
  is no Tab completion or saved history. The console's own line editing still
  recalls lines within a session.
- **Leaving the prompt:** type `bye` and press Enter. At an empty prompt in a
  Windows console, press Ctrl+Z and then Enter for end of input. Ctrl+D is the
  Unix and macOS shortcut and generally does not send EOF on Windows.
  Ctrl+C cancels the current input.
- **Status bar:** PyForth keeps a blank line between the prompt and the bar.
  A resized window is picked up at the next prompt.
- **Keys:** `key` reports arrow and function keys as two codes.
- **Shell words:** `system`, `sh`, `sh?` and `sh>` use `cmd.exe`, so Unix
  commands and `;` separators may not work. The `ls` and `pwd` helpers expect
  Unix commands.
- **Scripts:** run them with `--script`; `chmod` and the `env -S` shebang
  line are for Unix-like systems.
- **Startup files:** PyForth loads `pyforth.conf` beside `pyforth.py` first,
  then `%USERPROFILE%\.config\pyforth.conf` if present. The bundled config
  loads `stdlib.fs`. Keep it beside `pyforth.conf`.
- **Redirected output:** add `--no-repl` to an `-e` command, or the prompt
  waits for input. PyForth writes UTF-8, but Windows PowerShell 5.1 may
  re-encode redirected output and garble non-ASCII characters.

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

### Multiple source files

Pass file paths in execution order. All files and `-e` expressions share one
data stack and dictionary. For example, let `defs.fs` contain

~~~forth
: square dup * ;
~~~

and let `main.fs` contain

~~~forth
7 square . cr
~~~

Run both files from the project directory.

~~~sh
python3 pyforth.py defs.fs main.fs --no-repl
~~~

On Windows, use the launcher if installed.

~~~powershell
py pyforth.py defs.fs main.fs --no-repl
~~~

This prints `49`. Without `--no-repl`, a terminal session opens the prompt
after processing the files. Quote paths containing spaces. To pass arguments
to the program, put them after `--`. They are available through `arg` and
`args`.

~~~powershell
py pyforth.py defs.fs main.fs --no-repl -- red "two words"
~~~

For one script, `--script tool.fs red "two words"` passes everything after
`tool.fs` to the script and exits. Standard input remains available to the
script. A lone `-` in the file list reads Forth source from standard input
at that position. Piped input is otherwise read as source after the files and
expressions when `--script` is absent.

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

Set a value for a single invocation in a POSIX shell. On Windows, set
`$env:APP_MODE = "demo"` in PowerShell or `set APP_MODE=demo` in `cmd.exe`
first; the value stays set for that window.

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

PyForth leaves out cell memory (`create`, `does>`, `allot`), pictured numeric
output, address-style string words, and some extra stack and number-conversion
words. Use variables, lists, locals, `to-base`, `base-to` and `format` instead.

PyForth also provides `setenv` and `unsetenv`. When porting code, review stack effects and string representations as well as word names.

Gforth references [command-line arguments](https://gforth.org/manual/OS-command-line-arguments.html), [environment lookup](https://gforth.org/manual/Passing-Commands-to-the-OS.html), [environment variables](https://gforth.org/manual/Environment-variables.html), and [invocation](https://gforth.org/manual/1.0/Invoking-Gforth.html).

## Strings and escapes

`"text"`, `s" text"`, `." text"`, `abort" text"` and `.( text)` all take
Python-style escapes. `"text"` and `s" text"` push a string, `."` and `.(`
print it, and `abort"` uses it as an error message.

`"text"` keeps every space between the quotes. After `s"`, `."`, `abort"`
and `.(`, one space is skipped. Strings must end on the same source line.

~~~forth
"Hello\nWorld" type cr
." Name:\t\"Doug\"\n"
: greeting "Hi\u0021" ;
greeting type cr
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
| `\ooo` | One to three octal digits. `\0` is NUL. |
| `\xHH` | Exactly two hexadecimal digits |
| `\uHHHH` | Exactly four hexadecimal digits |
| `\UHHHHHHHH` | Exactly eight hexadecimal digits |
| `\N{name}` | Unicode character by name, such as `\N{SNOWMAN}` |

Numeric escapes produce Unicode characters. Surrogates and values above
U+10FFFF are rejected. As in Python, an unknown escape such as `\d` is kept
as written. An incomplete escape is a syntax error. Write `\\` for a literal
backslash, especially in Windows paths: `"C:\\new"`.
Python-style line continuation is not supported.

## Variables, values and lists

A `variable` is read with `@` and changed with `!` or `+!`. These three words
work only with variables. A `value` pushes its contents when named and is
changed with `to`. Lists and dictionaries hold collections.

~~~forth
variable total 12 total ! 34 total +! total @ . cr
10 value limit 25 to limit limit . cr
3 array v  v 42 1 set drop  v . cr
~~~

This prints `46`, `25` and `[0, 42, 0]`. `array` is defined in `stdlib.fs`.
It makes a zero-filled list; use `get` and `set` to read and change items.

### Iterating and editing collections

`for ... endfor` consumes an iterable and pushes each item before running
the body. Lists and strings yield elements; dictionaries yield keys.
`i` gives the zero-based position, `j` the enclosing loop index, and
`break` or `leave` exits the current loop. `continue` skips the rest of
the current iteration. Both work with `do`, `for` and `begin` loops.
Use `keys`, `values` or `items` to choose what to visit in a dictionary.

~~~forth
3 0 range for i . . cr endfor
{} 42 "answer" set 7 "other" set keys for type cr endfor
~~~

For example, this prints 0, 1 and 3.

~~~forth
5 0 range for
  dup 2 == if drop continue then
  dup 4 == if drop break then
  .
endfor
~~~

In a `+loop`, put the step on the stack before `continue`. The loop
consumes it as usual. In a `begin ... until` loop, `continue` returns
to the start without evaluating the remaining body or the `until` flag.

| Word | Stack effect | Purpose |
| --- | --- | --- |
| `extend` | `( list iterable -- list )` | Append all items in place |
| `insert` | `( list index x -- list )` | Insert an item in place |
| `remove` | `( list x -- list )` | Remove the first matching item |
| `pop` | `( list index -- x )` | Remove and return an item |
| `index`, `count` | `( list x -- n )` | Find the first position or count matches |
| `keys`, `values`, `items` | `( dict -- list )` | Return keys, values or pairs |
| `has-key?` | `( dict key -- flag )` | Test for a key |
| `get-default` | `( dict key default -- value )` | Look up a key with a fallback |
| `delete` | `( collection key -- collection )` | Delete a key or index in place |
| `update` | `( dict other -- dict )` | Merge entries in place |
| `copy` | `( collection -- copy )` | Make a shallow copy |
| `list`, `dict` | `( iterable -- collection )` | Convert elements or key/value pairs |

### Ranges

`range` takes `( end start -- list )` and excludes the end.
`range-step` takes `( start stop step -- list )`, matching Python's
argument order. A negative step counts down. A zero step raises an error.

~~~forth
20 0 range . cr           \ 0 through 19
0 20 2 range-step . cr     \ Even numbers
1 20 2 range-step . cr     \ Odd numbers
9 -1 -2 range-step . cr    \ 9, 7, 5, 3, 1
~~~

### Collection helpers in the standard library

The bundled `stdlib.fs` adds these words to the built-in collection words.

| Word | Stack effect | Purpose |
| --- | --- | --- |
| `empty?` | `( collection -- flag )` | Test for an empty collection |
| `first`, `last` | `( seq -- x )` | Read an endpoint of a nonempty sequence |
| `rest` | `( seq -- seq2 )` | Slice after the first element |
| `take`, `skip` | `( seq n -- seq2 )` | Take or skip the first n elements |
| `zip` | `( a b -- pairs )` | Pair elements up to the shorter length |
| `enumerate` | `( seq -- pairs )` | Return zero-based index/value tuples |
| `flatten` | `( seq -- list )` | Flatten one level of iterables |
| `unique` | `( seq -- list )` | Keep the first occurrence of each value |
| `merged` | `( dict1 dict2 -- dict3 )` | Merge into a new dictionary |
| `any?`, `all?` | `( seq xt -- flag )` | Test a predicate on items |
| `find` | `( seq xt -- value found? )` | Find the first match or return `none false` |

`take` and `skip` treat negative counts as zero. `merged` gives the second
dictionary precedence for duplicate keys. The predicate words stop as soon
as the result is known. Their execution token should consume one item and
return a truth value.

~~~forth
"abc" enumerate for
  dup 0 get . 1 get . cr
endfor
3 0 range ' 0> find . . cr
~~~

### Tuples

Use `()` for an empty tuple or `tuple` to convert an iterable.
`tuple?` checks the type. Tuples support `get`, `len` and `for`.

~~~forth
[] 10 append 20 append tuple
dup tuple? . cr
dup 0 get . cr
list 1 30 insert . cr
~~~

Tuples are immutable. Convert one to a list to edit its elements.
Dictionary `items` returns a list of key/value tuples.

Parenthesized comments such as `( a comment )` remain supported.
The word `()` has no space after the opening parenthesis and pushes an
empty tuple. Use `tuple` for nonempty tuples.

## Local date and time

The bundled standard library provides two words that return Python strings.

~~~forth
time type cr   \ Local time, e.g. 04:05:06
date type cr   \ Local date, e.g. 2024-02-03
~~~

Both use the host's local time zone. `time` uses 24-hour time with seconds.
`date` uses YYYY-MM-DD. Each word reads the clock independently. Use
`time&date` for seconds, minutes, hours, day, month and year from one instant.

### Timing and delays

| Word | Stack effect | Purpose |
| --- | --- | --- |
| `epoch` | `( -- ms )` | Wall-clock Unix time in integer milliseconds |
| `ms` | `( n -- )` | Wait for n milliseconds |
| `mono-ms` | `( -- ms )` | Read a monotonic clock in milliseconds |

Use `mono-ms` for elapsed time. Its origin is unspecified, so compare readings
from the same clock. The wall clock used by `epoch` can be adjusted while a
program runs.

~~~forth
mono-ms 100 ms mono-ms swap - . cr  \ Elapsed milliseconds
epoch 100 ms epoch swap - . cr      \ Wall-clock difference
~~~

For monotonic nanosecond readings, use `"__import__('time').monotonic_ns()" py-eval`.

## Paths and strings

~~~forth
"." "notes.txt" path-join type cr
"notes.fs" ".fs" ends-with? . cr
[] 1 append 2 append 0 ' + reduce . cr
~~~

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

This applies to Unix-like systems. On Windows, use `--script`.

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

At startup, PyForth loads `pyforth.conf` beside the interpreter, followed by `~/.config/pyforth.conf` if present (on Windows,
`%USERPROFILE%\.config\pyforth.conf`). Both files are optional and contain Forth source. PyForth can run without either file.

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

PyForth supports colon definitions, locals, recursion, conditionals, loops, defining words, execution tokens, and exception handling. Python strings, lists, dictionaries, booleans, and numbers share the data stack. Variables hold any Python object, and integer arithmetic has arbitrary precision.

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
| [docs/primer.py](docs/primer.py) | Beginner primer content |
| [docs/preface.txt](docs/preface.txt) | Author preface, also included in the README and PyForth cheat sheet |
| [pyforth.py](pyforth.py) | Interpreter, REPL, and command-line interface |
| [stdlib.fs](stdlib.fs) | Forth utility library |
| [pyforth.conf](pyforth.conf) | Bundled startup configuration |
| [test/examples.fs](test/examples.fs) | Runnable examples and assertions |
| [test/test_pyforth.py](test/test_pyforth.py) | Unit and example tests |
| [pyforth-reference-0.14.0.pdf](pyforth-reference-0.14.0.pdf) | Versioned cover, author preface, beginner primer, task reference and A–Z index |
| `test/pyforth-examples.pdf` | Generated PDF examples, created on demand |
| `test/pyforth-examples.html` | Generated HTML examples, created on demand |
| [test/generate_examples.py](test/generate_examples.py) | Regenerates the example references |
| [docs/word-examples.txt](docs/word-examples.txt) | Per-word examples for the reference |
| [docs/build_word_glossary.py](docs/build_word_glossary.py) | Vocabulary descriptions, stack effects and examples |
| [docs/cheat-sheet.qdf](docs/cheat-sheet.qdf) | Source for the earlier QDF layout |
| [docs/build_cheat_sheet.py](docs/build_cheat_sheet.py) | Builds the cheat sheet, bookmarks and contents links |
| [docs/build_preface.py](docs/build_preface.py) | Preface renderer for the earlier QDF layout |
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


## Reference guide

The PDF starts with the cover, author preface and linked contents on pages
1–3. The four-page beginner primer on pages 4–7 introduces the data stack,
definitions and control flow, strings and collections, and everyday scripts.

The user guide on pages 8–11 covers startup, Windows, multiple files and practical examples.
The task-based reference begins on page 12. Each word has a description,
data-stack effect, a return-stack effect where applicable, and an example.
D labels the data stack, R the return stack and Ex the example. Blue boxes
show inputs and green boxes show outputs. The arrow points from the stack
before the word runs to the stack afterward. The top item is on the right.

The date, time and timing section begins on page 52 and groups `ms`,
`mono-ms` and `epoch` with the local clock words. The alphabetical index
begins on page 60. Select a word or its page number to open the reference entry.

## Reference development

The task-based PDF is built with Python and ReportLab. Install ReportLab in
your Python environment, then run the following commands from the project root.

~~~sh
python3 -m pip install reportlab
python3 docs/update_word_index.py
python3 docs/update_word_index.py --check
python3 docs/build_cheat_sheet.py
~~~

To preview without replacing the checked-in PDF, use
`python3 docs/build_cheat_sheet.py --output /path/to/preview.pdf`.

Edit `docs/preface.txt` for the PDF preface and keep the README preface in sync.
Topic order, examples and word groupings live in `docs/build_cheat_sheet.py`.
The primer content is in `docs/primer.py`, the user guide is in
`docs/guide_pages.py`, and per-word examples are in
`docs/word-examples.txt`.
The builder reads vocabulary descriptions and stack effects from
`docs/build_word_glossary.py` and the interpreter. After changing the
vocabulary or layout, regenerate `docs/word-index.json` and rebuild the PDF.
The index page numbers are calculated from the layout.

The QDF source and its preface renderer remain in `docs/` for reference to
the earlier layout. They are unused by the current PDF build.
