# PyForth 3.0.0

PyForth is a small Forth interpreter written in Python. Define and run Forth
words interactively, use Python code inside Forth words, or choose PFSH for a
Forth-oriented shell with pipelines and job control on POSIX systems. It uses
Python objects on the data stack and does not aim for full ANS Forth or Gforth
compatibility.

## Try it

Download the [portable ZIP from the latest release](https://github.com/dgadams/pyforth/releases/latest),
extract it, and run this from the extracted folder:

~~~sh
python3 pyforth.py -e ': square dup * ; 7 square . cr' --no-repl
~~~

It prints `49`. On Windows, use `py` in place of `python3` and double quotes
around the expression in Command Prompt. To start an interactive Forth prompt,
run `python3 pyforth.py`; to start the Forth-oriented shell, run
`python3 pfsh.py`. If installed from a source checkout, run `pyforth` and
`pfsh` from any directory.

PyForth requires Python 3.9 or newer and uses only the standard library. No
third-party packages are needed to run it.

[Guide and reference (PDF)](docs/pyforth-reference.pdf) ·
[Guide and reference (Markdown)](docs/pyforth-reference.md) ·
[PyForth vs. Gforth and Standard Forth](docs/pyforth-vs-gforth.md) ·
[PFSH guide](docs/pyforth-reference.pdf#page=29) ·
[Extensions](docs/pyforth-reference.pdf#page=42) ·
[Word reference](docs/pyforth-reference.pdf#page=55) ·
[Alphabetical index](docs/pyforth-reference.pdf#page=100) · [Core examples](examples/core.fs) ·
[Examples guide](examples/README.md) · [Python helpers](examples/py-tools.fs) ·
[Helper demo](examples/py-tools-demo.fs) ·
[Extending PyForth](docs/extensions.md) ·
[Changelog](CHANGELOG.md) · [MIT license](LICENSE)

## Choose PyForth or PFSH

| Command | Prompt | Default vocabulary |
| --- | --- | --- |
| `pyforth` (or `python3 pyforth.py` in the portable folder) | `=>` | Shared Forth words |
| `pfsh` (or `python3 pfsh.py` in the portable folder) | `pfsh>` | Shared Forth words plus shell words |

Both programs run Forth. Choose PFSH for interactive commands,
directory changes, argument lists, native pipelines and job control. Plain
PyForth can already run a shell command from a string and capture output.

[Complete vocabulary by program and source file](docs/vocabulary.md) ·
[PyForth startup](#pyforth-startup-order) · [PFSH startup](#pfsh-startup-order) ·
[Upgrade instructions](CHANGELOG.md)

## Requirements

PyForth runs on macOS, Linux and Windows. ReportLab is needed only to build
the reference PDF; the Markdown reference uses no extra package.

PFSH also accepts shell commands and sends unsupported POSIX syntax to `/bin/sh`
unless `--strict` is enabled. Native Windows uses `cmd.exe` for explicit shell
commands; job control is available only on POSIX systems.

On POSIX, PFSH can also serve as a login shell. Install it into a stable Python
environment and configure the account with the full path printed by
`command -v pfsh`. Its `-c COMMAND` mode runs one command and returns its exit
status.

## Installation

Install from a source checkout with Python 3.9 or newer:

~~~sh
python3 -m pip install .
~~~

This installs the `pyforth` and `pfsh` commands, so no aliases are needed.
On Windows, use `py -m pip install .`. From an uninstalled checkout, run
`python3 pyforth.py` and `python3 pfsh.py` (or use `py` on Windows).

The portable folder and ZIP are built from a checkout with
`python3 tools/make_portable.py --output dist` (or `py` on Windows). From the
portable folder, run `python3 pyforth.py` or `python3 pfsh.py`.
The generated folder contains both launchers, the `forth/` and `shell/`
packages, required Forth files, reference formats and license. `dist/`
contains local build output and stays out of git.

Each GitHub release provides the portable ZIP, its SHA-256 checksum, and the
PDF and Markdown references. The tag workflow runs the regression suite and
creates a draft release. Maintainers use GitHub Desktop to commit and tag a
version as `vX.Y.Z`, then push the commit and tag. Review the draft and its
assets before publishing it.

If you use an installed package, no alias is needed. To add aliases for a
portable folder, put these lines in
`~/.zshrc` or `~/.bashrc`, replacing the sample paths with the full paths to
the launcher files:

~~~sh
alias pyforth='/path/to/pyforth/pyforth.py'
alias pfsh='/path/to/pyforth/pfsh.py'
~~~

For PowerShell, add these functions to your profile and update the paths:

~~~powershell
function pyforth { py "C:\path\to\pyforth\pyforth.py" @args }
function pfsh { py "C:\path\to\pyforth\pfsh.py" @args }
~~~

Open the PDF for a paginated copy or Markdown for a searchable, plain-text
copy.

On Linux or macOS, open a terminal in that folder and run

~~~sh
python3 pyforth.py --version
python3 pfsh.py --version
python3 pyforth.py -e '7 dup * . cr' --no-repl
python3 pyforth.py
~~~

The version commands should print `pyforth 3.0.0` and `pfsh 3.0.0`.
The calculation prints `49`. At the `=>` prompt, type `bye` to exit.
Use `python3 pfsh.py` for the shell. On Windows use `py` instead of
`python3`. For full POSIX shell features use WSL.

The optional `extras.fs` and `colors.fs` are available separately in the
checkout. Copy them into the portable folder if you want to run the manual’s
optional library examples. Tests and development tools stay in the checkout.

<!-- vocabulary:start -->

| Startup | PyForth | PFSH |
| --- | ---: | ---: |
| Standalone `pyforth.py` | 234 | N/A |
| Bundled configuration | 270 | 294 |
| With `extras.fs` loaded too | 302 | 326 |

<!-- vocabulary:end -->

Run only trusted scripts and configuration files. PyForth can execute
Python code and shell commands with your account’s permissions.

## Startup configuration

### PyForth startup order

When you run `python3 pyforth.py`, PyForth completes these steps before
processing input or opening the `=>` prompt.

1. Install the built-in Forth words.
2. Load the bundled `pyforth.fs` and `stdlib.fs` package resources. The
   bundled configuration defines compatibility aliases.
3. Load `~/.config/pyforth/pyforth.fs` if present. Put definitions for both
   programs here. On Windows this is `%USERPROFILE%\.config\pyforth\pyforth.fs`.

PyForth stops here. It never loads either `shell.fs` automatically.
See [PFSH startup order](#pfsh-startup-order) for the additional steps.

### Loading Forth files

At the prompt, `"words.fs" include` starts in the working directory shown by
`cwd type cr`. If `app/main.fs` runs that same line, it opens `app/words.fs`.
Loading a file leaves the working directory alone. `require` uses the same
path rule and skips files already loaded in this session. See
[INCLUDE and REQUIRE](docs/pyforth-reference.pdf#page=16) for a worked example.

## Basic usage

At the interactive prompt, enter

~~~forth
2 3 + . cr
: square dup * ;
7 square . cr
~~~

The prompt finishes an open output line before it reappears. To see the
difference between `.`, `type` and `cr`, try the examples in
[Printing values, text, spaces and newlines](docs/pyforth-reference.pdf#page=8).

Use `.s` to inspect the stack and `help dup` to look up a word.
Use `page` to clear the screen while keeping the stack. Use `cls` to clear
both the screen and the data stack. Type `bye` or `q` to exit.

Use `>string` to run an execution token and push its standard output as a
string, preserving spaces and newlines. Any results from the word remain
below the string. Silent words produce an empty string. Errors propagate
normally, and standard error stays separate.

~~~forth
' words >string "words.txt" write-file
~~~

Run an expression or a script from the terminal

~~~sh
python3 pyforth.py -e '2 3 + . cr' --no-repl
python3 pyforth.py --script examples/core.fs
~~~

On Windows, substitute `py` for `python3`. In Command Prompt, use double
quotes around the expression passed to `-e`.

To pass arguments to a script, put them after its filename

~~~sh
python3 pyforth.py --script tool.fs red "two words"
~~~

## Saving interactive definitions

New in 2.4.0. See the [worked example and recovery steps](docs/pyforth-reference.pdf#page=19).

In either launcher, choose a library explicitly for each session. Relative
paths and `~` are expanded when selected. Use a separate file outside the
startup configuration directory.

~~~forth
"./mywords.fs" to save-file
checkpoint
: square dup * ;
: fourth square square ;
changed
save-word square
save-words
~~~

To extend the library, start a fresh session in the same directory.
Load only trusted files. `require` loads the definitions, and `to save-file`
selects where to write. Run `checkpoint` before making new edits because it
marks **all** current definitions as clean, including those just loaded.

~~~forth
"./mywords.fs" require
"./mywords.fs" to save-file
checkpoint
3 fourth . cr
: cube dup square * ;
changed
save-words
~~~

The calculation prints 81. Only `cube` appears in `changed`, and the save
appends one definition. Saving never enables automatic loading.

`checkpoint` marks the current dictionary as clean. `changed` lists new and
redefined names in definition order. Saving clears only the saved names.
Selecting a different file keeps this list. Use `save-word` to copy a named
definition even after a checkpoint. Save dependencies first or together
with `save-words`. Reload with the same startup vocabulary and decimal base.
Use explicit prefixes such as `$10` for hexadecimal numbers. Compute literals
inside the declaration, as in `: answer [ 6 7 * ] literal ;`. A value left
on the stack before compilation will be missing in a fresh interpreter.

Run `python3 pyforth.py -s examples/mixed.fs` to print 25 and 50.
Save the three kinds of definition together in a fresh directory.

```forth
"./math.fs" to save-file
checkpoint
py: square
    n = pop()
    push(n * n)
;py
2 constant scale-factor
: sum-squares square swap square + ;
: scaled-sum sum-squares scale-factor * ;
3 4 sum-squares . cr
3 4 scaled-sum . cr
save-words
```

In another session, `"./math.fs" require 6 8 scaled-sum . cr` prints 200.
Back up shared libraries before extending them. Use 2.7.0 or later for
managed files containing Python or constant records.

Saving again leaves identical records in place, even for declarations such
as `42 constant 42`. The saver scans handwritten names and direct synonyms
without running the file. If a custom defining word makes the destination
uncertain, select a separate managed file. A failed save leaves the file
and pending names unchanged.

Bare `py:` executes at `;py`. A named block runs on each call with a fresh
copy of the Python namespace. Named headers may include a documentation-only
stack diagram, such as `py: square ( n -- n )`; it is preserved by `see`,
`help`, and managed saves but does not check stack behavior. Import modules
inside the word, including
`math` and `os`. Session globals and dynamic calls can prevent saving.
Use the original Python builtins and the supplied stack helpers. The saver
checks for session dependencies, including indirect VM lookups. A helper
can read a later literal assignment, plain helper definition or `import math`
when no intervening statement could call it. For more complex cases, bind
dependencies before defining the helper. These checks are conservative.
Python runs with your privileges. Only load trusted source.

For a constant, put one literal and `constant name` on the same line.
Integers, finite floats, quoted strings, true, false and none work.
Use `42 constant answer` in place of `6 7 * constant answer` for saving.
Named colon definitions still need captured source. Other
declarations, unresolved calls and rebound dependencies can stop a save.
Dynamic code and compile-time side effects can depend on session state.
No session state is serialized. Review the original source before reloading.

Choose a writable regular file without hard links or a final symlink.
On POSIX, both launchers lock the directory during the final file check
and replacement. External editors need not honor that lock. Avoid editing
the library during a save.

New versions are appended using atomic replacement. Leave the generated
`\ pyforth-save` comments with their definitions in the original order.
New records check the sequence of earlier records as well as their own text.
If the file changes externally after a save, review it
and choose a new destination or start a fresh session. Failed saves leave
pending definitions available for retry.

## Vocabulary added in 0.17.0

Use `pick` to copy a stack item or `roll` to move it. Both count from zero
at the top, excluding the depth argument. `2over` copies the second pair.
For text and files, try `contains?`, `cwd` and `file-size`.

~~~forth
10 20 30 2 pick .s clear             \ 10 20 30 10
10 20 30 2 roll .s clear             \ 20 30 10
5 1 5 between? . cr                  \ True (both endpoints included)
[] -3 append 2 append ' abs sort-by . cr    \ [2, -3]
5 0 range :noname 2 mod 0== ; partition .s  \ [0, 2, 4] [1, 3]
~~~

Use `append` for the old `push` alias and `.s` for `??`. Use `keys` on
dictionaries and `list` to convert other iterables. See [Complete vocabulary](docs/vocabulary.md) for current names.

The default library includes `phi`, `time` and `date`. For specialized math
and collection helpers such as `hypot` and `zip`, see the
[optional vocabulary](docs/vocabulary.md).

## Command-line options

| Option | Purpose |
| --- | --- |
| `-e EXPR` | Evaluate an expression |
| `-r`, `--no-repl` | Exit after processing the supplied input |
| `-s`, `--script FILE [ARGS...]` | Run one script with the remaining arguments, then exit |
| `-` | Read Forth source from standard input |
| `-- ARGS...` | Pass remaining arguments to the program |
| `-v`, `--version` | Show the version |
| `-h`, `--help` | Show command-line help |
| `--test` | Run the regression suite (full checkout only) |

Files and `-e` expressions run in order and share a stack and dictionary.
For example,

~~~sh
python3 pyforth.py defs.fs main.fs --no-repl
printf '2 3 + . cr\n' | python3 pyforth.py -
~~~

<a id="optional-shell-mode"></a>

## PFSH

Start the optional shell with `python3 pfsh.py` or `pfsh`. Type `bye` at
the shell prompt (default `pfsh>`) to exit. Use Linux, macOS or WSL for full shell support.

For a single-line colored prompt on macOS, install the optional GNU
readline package with `python3 -m pip install gnureadline` using the same
Python that runs PFSH, then restart PFSH. PyForth selects it automatically
when the standard editor is libedit. No system-wide override is needed.
With libedit alone, colored details appear above a plain input cue so
Tab completion can redraw wrapped commands correctly. Set `NO_COLOR=1`
for an uncolored single-line prompt.

Windows has limited `cmd.exe` support.

### PFSH startup order

1. Install the built-in Forth words.
2. Load the bundled `pyforth.fs` and `stdlib.fs` package resources, including
   the compatibility aliases.
3. Load `~/.config/pyforth/pyforth.fs` if present.
4. Install the native shell words, including `cd` and `glob`.
5. Automatically load the required `shell.fs` package resource.
6. Load `~/.config/pyforth/shell.fs` if present.

Create a separate personal `shell.fs` for shell-only overrides such as
`: home "~" cd ;`. The shared
configuration runs too early to use shell words.

### PFSH command-line options

PFSH adds these options to the [shared options](#command-line-options).

| Option | Purpose |
| --- | --- |
| `--strict` | PFSH on POSIX only. Reject automatic system shell fallback. |
| `--trace` | PFSH only. Show command routing on stderr. |
| `-c COMMAND` | PFSH only. Run one command string and return its status. |

### Which words can I use?

The table lists **all PFSH additions** alongside related words you can
use in either program. Counts assume the supplied configuration and no
personal definitions. The [complete vocabulary](docs/vocabulary.md) lists
every word with its stack effect, purpose and manual page.

| Task | Both PyForth and PFSH | Additional words in PFSH |
| --- | --- | --- |
| Work with files and directories | `cwd` `path-join` `file-size` `file-exists?` `dir-exists?` | `cd` `pwd` `glob` `pushd` `popd` `dirs` |
| Inspect programs and environment | `getenv` `getenv-or` `setenv` `unsetenv` | `which` `env` `pid` |
| Run commands or capture output | `system` `sh` `sh?` `sh>` `$?` | `run` `capture` `pipe` `pipe>` |
| Manage the session | `words` `help` `see` `bye` `q` `prompt` | `history` `history-clear` |
| Manage background jobs on POSIX | No job-control words | `spawn` `pipe&` `jobs` `$!` `wait` `fg` `bg` `signal` `kill` |

In both programs, `words` shows everything currently defined. Try these
lines at either prompt. The first flag is true in both. The second is
true only in PFSH with the supplied configuration.

~~~forth
[defined] cwd . cr
[defined] cd . cr
cwd type cr
"echo hello" sh> type cr
$? . cr
~~~

In PFSH, use `words-in shell` to see just the shell additions. `help`
explains a word's stack effect. `see` shows how a Forth word is defined.

~~~forth
words-in shell
help capture
see run
~~~

**Choosing a command form.** These examples use POSIX programs.

| Input | Available in | Result |
| --- | --- | --- |
| `"echo hello" system` | Both | Prints hello and leaves the exit status. |
| `"echo hello" sh` | Both with stdlib.fs | Prints hello and discards the status. |
| `"echo hello" sh?` | Both with stdlib.fs | Prints hello and leaves a success flag. |
| `"echo hello" sh>` | Both | Leaves the text without trailing newlines. Read `$?` for status. |
| `$ echo hello` | PFSH | Prints hello and leaves the stack unchanged. |
| `[] "echo" append "hello" append capture` | PFSH | Leaves text including the newline, then status. |

The `$ ` prefix is input syntax. The word `$?` and hexadecimal literals
such as `$FF` work in both programs. The job number `$!` belongs to PFSH.

### First shell session

At the `pfsh>` prompt, enter these lines without the prompt itself.

~~~forth
$ echo hello
$? . cr
pwd
"*.fs" glob . cr
"python3" which . cr
"~" cd
pwd
~~~

### How PFSH chooses where to run a command

At `pfsh>` on Linux and macOS, try these lines.

~~~forth
ls -l | sort
10 20 + .
: greet ." Hello" ;
greet
$ date
$$ echo "$HOME"
~~~

**Forth gets the first choice.** Known words (including your definitions),
numbers in the current base, strings and syntax stay in Forth. For example,
`date` and `sort` are Forth words. Use `$ date` or `$ sort file` for the
programs. Inside a command pipeline, `sort` already means the program.

If the first name is an executable on PATH, an executable path, or a session
command without a Forth collision, PFSH runs the line as a command. Unknown
names stay in Forth and report an undefined word. One convenience exception
is `cd /tmp`. Bare `cd` still consumes a Forth path. Use `$ cd` to go home
or `$ cd name` when a directory name conflicts with a Forth word.

Automatic detection applies only to complete, top-level interactive input.
In files, `-e` and piped input, begin each command line with `$ `. This also
works interactively. Use `$$ ` to force the system shell. A tab can replace
the separating space. Neither prefix consumes Forth stack items. Plain
PyForth does not perform command detection.

| Input | Where it runs | Effect |
| --- | --- | --- |
| `$ ls *.fs` | External program, launched directly | Passes sorted matching filenames to ls. |
| `$ cd /tmp` | PFSH | Later commands and Forth words use /tmp. |
| `$ export NOTE="two words"` | PFSH | Later programs inherit NOTE. |
| `$ unset NOTE` | PFSH | Removes NOTE from the session. |
| `$ cd /tmp && ls` | PFSH then a direct program | Lists /tmp on success and stays there. |
| `$$ cd /tmp` | Forced child /bin/sh | The directory change ends with the child. |

Simple commands preserve quoted spaces and empty arguments. A leading
unquoted tilde expands to a home directory. Unquoted `*`, `?` and `[...]`
expand to filenames. Quote or escape them to pass them literally. A pattern
with no matches stays literal. Use `run` for a completely literal argument list.

The session commands are lowercase. Use `$ cd` for home, `$ cd -` for the
previous directory and `$ pwd` to print the current path. Use `$ export NAME=value`
or `$ unset NAME` with one or more names. Simple variable references such as
`$ export PATH="$HOME/bin:$PATH"` expand without splitting the value.
Single quotes protect a literal dollar sign.

### Native pipelines, redirection and chaining

Try this in a scratch directory. The first line sets a variable, the next
writes two sorted lines, and the last prints them in uppercase.

~~~forth
$ export NAME="blue sky"
$ printf '%s\n' red "$NAME" | sort > colors.txt
$ cat < colors.txt | tr a-z A-Z && echo done
~~~

- `|` connects concurrent programs. The last stage sets `$?`. Append ` &` to manage the entire pipeline as one job.
- `<` reads a file. `>` replaces a file and `>>` appends. Use `2>` or `2>>`
  for errors. Redirections apply left to right. `>log 2>&1` sends both
  streams to the file. `2>&1 >log` keeps errors on the original output.
- `$NAME` and `"${NAME}"` expand before each selected pipeline runs.
  Missing variables become empty strings. Each value stays in its argument,
  even with spaces or wildcards. Single quotes and backslashes protect `$`.
- `&&` runs the next pipeline on success, `||` on failure and `;` always.
  PFSH evaluates these left to right after grouping pipelines. Skipped
  commands do not expand arguments or open files. Session changes persist.
  For example, `$ cd /tmp && pwd` changes the PFSH directory.
- Use `$$` for shell-specific syntax. Backtick substitution, shell control
  structures and unsupported forms send the whole line to /bin/sh before
  any native execution. Use `--strict` to reject this fallback.
  Directory and environment changes in child shells stay there.
  Job commands require a standalone foreground stage. On Windows keep
  using explicit prefixes. Both use cmd.exe.

### Commands on Linux and macOS

Try this session in `python3 pfsh.py`. A Forth word and a value defined at
the prompt are immediately available inside a command.

~~~forth
: square dup * ;
12 value side
$ echo "Area is $[side square]"
$ echo $[10 20 +]
$ false
$ echo "Previous status was $?"
~~~

The output is `Area is 144`, `30` and `Previous status was 1`. Each `$[...]`
starts with empty data and return stacks. Leave exactly one result and a
balanced return stack. The result becomes text in the current argument.
The original stacks are restored even after errors. The dictionary, values
and access to files and programs are shared, so use trusted Forth code.
Single quotes protect literal text. Keep loops and conditionals in Forth.

| Inside a command | Meaning |
| --- | --- |
| `$?` | Status of the preceding command or pipeline |
| `$$` | Current PFSH process ID |
| `$!` | Latest PFSH job number, initially 0 |
| `$0` | Script path with `--script`, otherwise launcher name |
| `$1` through `$9` | Positional arguments, empty if missing |
| `$#` | Count of arguments after `$0` |

At the beginning of a line, `$$ ` still forces the system shell. For example,
`$ echo $$` prints the PFSH PID. `$$ echo $$` prints the child shell's PID.
Use `$` explicitly for command names that collide with Forth words.

| Session command | Effect |
| --- | --- |
| `$ type dup ls` | Identify Forth words, aliases, builtins and executables, in that order. |
| `$ which ls` | Search PATH for an executable. |
| `$ source tools.fs` | Load a trusted Forth file into the live session. |
| `$ umask` or `$ umask 027` | Show or set the process file creation mask in octal. |
| `$ exec program args` | Replace PFSH. A successful exec never returns. |
| `$ exit 7` | End PFSH. With no number, use the previous status. |

**Upgrade caution.** Previously `$ exec` and `$ exit` ran in a child.
Use `$$ exec program` and `$$ exit 7` for child-only effects. See the
[changelog](CHANGELOG.md) before running existing scripts.

Place `--strict` and `--trace` before other PFSH options. For example,

~~~sh
python3 pfsh.py --strict --trace -c 'printf blue | tr a-z A-Z'
python3 pfsh.py --strict --script task.fs red blue
~~~

Strict mode rejects unsupported syntax instead of automatically passing it
to /bin/sh. Explicit `$$` and the Forth words `system`, `sh`, `sh?` and `sh>`
still work. Strict mode is not a sandbox. Tracing reports routes such as
`[builtin]`, `[direct]`, `[pipeline]`, `[capture]` and `[shell]` on stderr.
Traces can include expanded values. Avoid tracing secrets. A suggested
spelling for an unknown word or program is never executed automatically.

### Running a command from another shell

On Linux, macOS or inside WSL, run a single command from another shell with
`-c`. Pass one command string without the PFSH prefix. Standard input goes
to the command. The process exits with the final status (128 plus the signal
number for signal termination). Use `-e` for Forth source.

~~~sh
python3 pfsh.py -c 'printf "red\nblue\n" | sort'
printf 'hello\n' | python3 pfsh.py -c 'tr a-z A-Z'
~~~

At `pfsh>`, try the following. Keep the `$ ` prefix in scripts.

~~~forth
$ export COLOR=$(printf blue | tr a-z A-Z)
$ echo "$COLOR"
$ COLOR=temporary printenv COLOR
$ echo "$COLOR"
$ alias greet='echo hello'
$ greet world | tr a-z A-Z
$ unalias greet
~~~

`$(pwd)` reads the directory directly. Simple external programs and pipelines
inside `$(...)` use native capture with empty standard input. More complex
substitutions run in an isolated PFSH worker. Workers inherit the directory,
environment, arguments and aliases. They do not reload startup files or copy
the live Forth dictionary. PFSH strips trailing newlines and inserts stdout as
data in the current argument. Nested substitutions work. Use single quotes
for literal text. The outer command sets `$?`. Use `$$` for legacy backticks.

Leading `NAME=value` assignments apply only to the external program in that
pipeline stage. Use `export` to persist changes. Aliases replace a command
name with a program and fixed arguments once. Operators in alias definitions
are literal arguments. Use `$ alias` to list aliases and `$ unalias -a` to
clear them. Put `$ alias ll='ls -l'` in `~/.config/pyforth/shell.fs` to keep
it across sessions. Forth words still win at the prompt.

| Parameter | Meaning |
| --- | --- |
| `${V:-fallback}` | Use fallback if V is unset or empty. |
| `${V:=fallback}` | Also store the fallback in the session environment. |
| `${V:+other}` | Use other only for a nonempty V. |
| `${V:?message}` | Fail the command with a diagnostic if V is unset or empty. |
| `${#V}` | Count characters. |
| `${V#pattern}` and `${V##pattern}` | Remove the shortest or longest matching prefix. |
| `${V%pattern}` and `${V%%pattern}` | Remove the shortest or longest matching suffix. |

Omit the colon in the first four forms to test only whether V is set.
For example, with `$ export FILE=docs/guide.txt`, `$ echo ${FILE##*/}`
prints `guide.txt`. Only selected alternatives are expanded.

Use `0<`, `1>`, `1>>` for explicit input and output descriptors, `>&2` or
`1>&2` to send stdout to the current stderr, and `&>` or `&>>` to write both streams to one file.
`<<<` supplies one argument followed by a newline as input.

~~~forth
$ tr a-z A-Z <<< "hello world"
$ ls missing &>log
~~~

Use Forth for loops, conditionals and definitions. For a full shell script
invoke its interpreter explicitly, for example `$ /bin/sh task.sh`.
PFSH is an interactive Forth environment, not a POSIX login shell.

Read the last status with `$?`. A failed session command returns 1. A missing
direct program returns 127 and other launch failures return 126. A nonzero
status does not stop a script. Use `$? (bye)` to exit with that status.

These prefixes and session commands belong to PFSH. They add no new Forth
words. The following PFSH Forth words also work inside definitions.

| Word | Stack effect | Behavior |
| --- | --- | --- |
| `cd` | `( path -- )` | Change PyForth's directory and update PWD and OLDPWD. |
| `pwd` | `( -- )` | Print the current directory. Use `cwd` to get it as a string. |
| `glob` | `( pattern -- list )` | Return sorted matches or an empty list. Both `cd` and `glob` expand a leading tilde. |
| `which` | `( name -- path )` | Find an executable on PATH or return an empty string. |
| `env` | `( -- dict )` | Return a snapshot of the environment. Use `setenv` to change it. |

Use `system` or `sh>` inside Forth definitions.
The prefix is inactive inside definitions, unfinished blocks and Python
blocks. Hex numbers such as `$FF` still work.

The prefix also works with piped input, files and `-e`.
For example, from a POSIX terminal run

~~~sh
python3 pfsh.py --no-repl -e '$ echo hello' -e '$? . cr'
~~~

### Background jobs and signals

Run `python3 pfsh.py` on Linux or macOS. Leave a space before
the final `&` to start a managed shell command. PyForth prints its job
number in brackets and its process group ID. The job number is local to
this session. Use that number with the job words or the following commands.

- `$ jobs` lists jobs. `$ fg %1` and `$ bg 1` use job 1. Omit the number
  for the highest job ID still listed.
- `$ wait 1` collects one status in `$?`. `$ wait` waits for all current jobs
  to finish or stop and returns zero.
- `$ kill 1` sends TERM to **job 1**. Use `$ kill -STOP %1` for another
  signal. Use `$$ kill PID` for system process IDs.

Run job commands in the foreground. A trailing ` &` on a simple program
starts it directly. Native pipelines also run as one job. A background chain
such as `$ make && make test &` runs in one managed PFSH process group.
Use `$ jobs` and `$ wait 1` with the printed job number. The worker evaluates
conditions and returns the final status. Session changes stay in that worker. With `$$ `,
the child shell handles any ampersand itself.

~~~forth
$ sleep 10 &
jobs
$! fg .
~~~

While the sleep is in the foreground, press **Ctrl+Z** to stop it. Use
`$! bg` to resume in the background, then `$! fg .` to bring it back.
**Ctrl+C** interrupts the foreground group and returns you to PyForth.
The shell restores the terminal settings when a job stops or finishes.

| Word | Stack effect | Behavior |
| --- | --- | --- |
| `spawn` | `( argv -- id )` | Start one executable with literal arguments. |
| `pipe&` | `( stages -- id )` | Start a native pipeline as one job. |
| `jobs` | `( -- )` | Show IDs, state, process group and command. |
| `$!` | `( -- id )` | Latest assigned job number, initially zero. |
| `fg` | `( id -- status )` | Resume in the foreground and wait. |
| `bg` | `( id -- )` | Send CONT to the group without waiting. |
| `wait` | `( id -- status )` | Wait for completion or a stop without changing terminal ownership. |
| `signal` | `( id name -- )` | Send a named signal such as `"INT"`, `"STOP"` or `"SIGCONT"`. |
| `kill` | `( id -- )` | Send TERM and wake a stopped job so it can respond. |
| `pid` | `( -- n )` | Return PyForth's process ID. |

~~~forth
[] "sleep" append "30" append spawn
dup "STOP" signal dup wait . cr
dup bg dup kill wait . cr
~~~

A successful launch sets `$?` to zero. `wait` and `fg` update it and return
the last stage's exit code, a negative signal number for signal termination,
or 128 plus the stop signal number for a suspended job. For example, TERM
normally gives -15. A stopped job keeps its ID. Completed children are
reaped and listed as Done until `wait` or `fg` collects their status.
`$!` keeps the latest ID even after collection.

Background output shares the terminal. Redirect noisy commands, for example
`$ make >build.log 2>&1 &`. A background terminal read can stop a job.
Use `fg` for input. Without a controlling terminal, background stdin is
the null device. A suspended interactive capture returns the text collected
up to the stop. Later output from that capture is discarded.

The session sends HUP and CONT to remaining groups on normal exit. Wait
for important jobs before leaving. Job control requires POSIX. Existing
foreground commands still work on Windows.

### Direct execution and native pipelines

Start with `python3 pfsh.py`. An **argv** is a list of strings
with the executable first, followed by one entry per argument. A pipeline
is a list of these lists in execution order. The following examples use
the POSIX programs `printf` and `tr` on Linux or macOS.

| Word | Stack effect | Standard output |
| --- | --- | --- |
| `run` | `( argv -- status )` | Inherited |
| `capture` | `( argv -- text status )` | Returned as text |
| `pipe` | `( stages -- status )` | Final stage inherits stdout |
| `pipe>` | `( stages -- text status )` | Final stage returns text |

~~~forth
[] "printf" append "%s\n" append "one argument" append run . cr
[] "printf" append "%s" append "$HOME *" append capture . type cr
~~~

The second line prints `0 $HOME *`. Each argument is passed directly.
PyForth does not expand variables, wildcards, pipes or redirects in these
lists. Use the `$ ` prefix for shell syntax. On Windows use native executables,
since the OS can dispatch batch files through a command interpreter.

~~~forth
: greeting [] "printf" append "hello world\n" append ;
: upper-case [] "tr" append "a-z" append "A-Z" append ;
: stages [] greeting append upper-case append ;
stages pipe . cr
stages pipe> . type
~~~

The two stages run concurrently. The first inherits stdin and each later
stage reads the previous stage's stdout. All stages inherit stderr.
`pipe` prints `HELLO WORLD` followed by the status on the next line.
`pipe>` puts the status on top of the captured text, so `.` prints the
status first. Use `drop` instead of `.` to discard it.

All four words update `$?` and return the **last program's** exit status,
even when an earlier stage fails. A nonzero exit is a normal result.
A missing executable raises an error and sets `$?` to 127. Other launch
errors set it to 126. PyForth checks every argument list before starting,
and stops and reaps already-started children if a later launch fails.

Capture returns stdout in memory, decodes UTF-8 with replacement for invalid
bytes, and keeps trailing newlines. Use `pipe` for large or binary output.
The existing `sh>` still runs a shell command string and trims newlines.

### Customizing the prompt in both programs

PyForth defaults to `=> `. PFSH shows user, host, directory, stack depth and
any nonzero exit status before `pfsh> `. Enter the following in either
program, or put it in `~/.config/pyforth/pyforth.fs` to use it in both.
For a PFSH-only override, put it in `~/.config/pyforth/shell.fs`, which loads last.

~~~forth
"{cwd} [{depth}] ({status})> " to prompt
~~~

For a compact directory prompt, use `"{shortcwd} > " to prompt`.
It shows `~` at home, `~/work/pyforth` inside that project and the full
path outside your home directory. It updates whenever you change directories.

`{cwd}` always shows the full path, `{depth}` the data stack depth and
`{status}` the last shell command's exit status.
Use `{failure}` to show only nonzero status, `{user}` and `{host}` for a short
login label, or `{hostname}` for the system hostname. Other fields include
`{time}`, `{pid}`, `{version}` and `{mode}`. With `{mode}`, the template also
appears during unfinished input. Otherwise you see `.. `. Unknown fields
stay literal. Use `"pfsh> " to prompt` for the old compact shell prompt.

~~~forth
"{green}{user}@{host}{reset} {cyan}{shortcwd}{reset} > " to prompt
"green" style ." Ready" "reset" style cr
"colors.fs" require
bright-yellow bold ." Warning" normal cr
~~~

Load the optional [colors.fs](colors.fs) from the project directory. Set
`NO_COLOR` to disable styling. Redirected output stays plain.

### Extending the compiler

~~~forth
: answer [ 6 7 * ] literal ;
answer . cr
~~~

The brackets run the calculation during compilation. `literal` embeds 42.
Mark a named definition `immediate` to execute it during compilation.
`state` reports whether compilation is active. Python blocks can register
words through the live interpreter `vm`. Only load trusted extensions.

See [the reference](docs/pyforth-reference.pdf#page=26) for the Forth
and Python tutorials and [the compiler words](docs/pyforth-reference.pdf#page=59)
for stack effects. Run [the example](examples/compiler.fs) with either launcher.

~~~sh
python3 pyforth.py --script examples/compiler.fs
python3 pfsh.py --script examples/compiler.fs
~~~

### Interactive features in PFSH

**Directory stack.** Try this from the project directory.

~~~forth
"docs" pushd
"content" pushd
dirs . cr
popd pwd
popd pwd
~~~

| Word | Stack effect | Behavior |
| --- | --- | --- |
| `pushd` | `( path -- )` | Change directory and save the previous one on success. |
| `popd` | `( -- )` | Return to the last saved directory. An empty stack raises an error. |
| `dirs` | `( -- list )` | Return the current directory followed by saved paths, newest first. |
| `history` | `( -- list )` | Return readline entries in order, oldest first. |
| `history-clear` | `( -- )` | Clear in-memory history. Normal exit saves the remaining entries. |

`cd` leaves saved paths alone. A failed `popd` keeps its entry. The directory
stack lasts for one session.

**Tab completion.** At `pfsh>`, Tab offers Forth words, aliases, session
commands and programs on PATH. After `$ ` it offers command names, including
after a pipe or chain operator. Arguments and redirection targets complete
paths. `cd ` offers directories. Try `echo $HO`, `$ wait %` or `git che`
followed by Tab for environment names, job numbers or common Git subcommands.
Readline normally extends a shared prefix and lists matches on another Tab.
Quoted filenames can include spaces. Completion uses the surrounding text
and does not evaluate commands. Plain PyForth retains Forth completion.

**History.** Type a prefix and press Up or Down to search matching lines.
Ctrl+R searches backward. Use `history ' println each` to list entries.
PFSH skips consecutive duplicates. Set `PFSH_HISTSIZE` to a positive integer
before starting PFSH or use `$ export PFSH_HISTSIZE=500` in your personal
shell.fs on POSIX. The default is 1,000 entries.

Interactive sessions share `$XDG_STATE_HOME/pyforth/history` (default
`~/.local/state/pyforth/history`). On macOS, the optional GNU backend
imports existing libedit history on first use and saves to `history.gnu`
in the same directory. The original stays intact. The last session to
exit writes the selected file.
`history-clear` clears the session list immediately. Exit normally to save
the cleared list. History is plain text. Avoid typing secrets. Key bindings
depend on the readline backend. Without readline, completion and search are
unavailable, `history` returns an empty list and `history-clear` does nothing.

### Using PFSH from Python

`shell.Shell` subclasses `pyforth.Forth`. Both constructors skip startup
configuration by default. `Shell()` still installs its native words and
loads the bundled `shell.fs`. Use `startup=True` for the CLI configuration
including personal startup files.

~~~python
from pyforth import Forth
from shell import Shell

forth = Forth()
shell = Shell()
forth.feed_line("6 7 *")
shell.feed_line('"*.fs" glob')
print(forth.stack, shell.stack)
~~~

### Testing PFSH

Run shell regression tests with:

~~~sh
python3 -m unittest discover -s regression -p test_pfsh.py
~~~

This POSIX smoke test starts a background job and checks its exit status:

~~~sh
python3 pfsh.py --no-repl -e '$ exit 0 &' -e '$! wait 0 == assert'
~~~

## Testing

Use the full repository checkout for these commands.

Run the suite from the project root. It checks the word index and
runs reference examples in temporary directories. On Linux and macOS it also
runs local subprocesses, pipelines and a separate pseudo-terminal to test
Ctrl+Z, background resume, foreground resume, Ctrl+C and prompt recovery.
The tests need a working PTY device (`/dev/pts` on Linux). From the project
root, run

~~~sh
python3 -m unittest discover -s regression
~~~

On Windows, use `py` in place of `python3`. To regenerate the optional HTML
and PDF example references after editing the tests, run
`python3 regression/generate_examples.py`.

For manual builds and documentation changes, see the
[documentation guide](docs/README.md).

## License

Copyright (c) 2026 D.G. Adams. PyForth and its documentation are distributed
under the [MIT License](LICENSE).
