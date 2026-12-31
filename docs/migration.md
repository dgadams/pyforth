# Upgrading PyForth

## Moving from 2.6.1 to 2.7.0

Back up shared libraries before extending them. Existing colon records,
including older unchained records, remain readable. Once a managed file
contains Python or constant records, use 2.7.0 or later for every reader
and writer. The 2.6.x index expects colon records even when a constant
could run as plain source. Keep the same startup vocabulary and decimal BASE.

Bare Python blocks and embedding methods keep their behavior. For a saved
named block, import dependencies inside the body and install them wherever
you run the library. The short options `-r`, `-s` and `-v` are aliases for
`--no-repl`, `--script` and `--version` respectively.

## Moving from 2.6.0 to 2.6.1

Keep your startup files and saved libraries. Both launchers use the same
record format as 2.6.0. The documented Python extension methods are unchanged.

Extensions using the internal helpers `takes` or `defining` need review.
Those helpers were removed. Parsing metadata now lives on `WordSpec` and
`Word` as `names` and `defines`. For a zero-argument action, continue to
use `vm.define(name, action)`.

## Moving from 2.5.x to 2.6.0

Keep your existing startup files and saved libraries. The file format,
save commands and documented embedding methods are unchanged. Older
unchained records can still be read and extended.

Python extensions can now call `pyforth.tokenize(line)` directly. The
interpreter still supports `vm.tokenize(line)`. Library indexing uses the
module function, so subclass overrides of the interpreter method apply
to interpreter input only. Private save helpers and tracking fields have
moved into `Library` and `SaveTracker`.

## Moving from 2.4.x to 2.5.0

Existing saved libraries and startup files need no conversion. If you check
the printed type of an execution token, update the expected output of
`' dup typeof` from `_Word` to `Word`.

Plain PyForth now describes only its own startup files in `--help`. It can
append to the adjacent `shell.fs` if explicitly selected as a save destination
and no other restriction applies. Keep your definitions in a separate library.
PFSH still protects its bundled `shell.fs`. Both launchers protect the
configuration directory and files loaded during startup.

### Python extensions

Replace `from pyforth import WORD_INFO` with
`from pyforth import CORE_VOCABULARY`. For a built-in name, use
`spec = CORE_VOCABULARY[name]` and read its frozen `WordSpec` fields.

| Former tuple element | Current field | Meaning |
| --- | --- | --- |
| `[0]` | `spec.doc` | Help text |
| `[1]` | `spec.group` | One group name or `None` in place of a tuple |
| `[2]` | `spec.bind` | Factory or `None` for parser syntax |

Use `vm.lookup(name)` to get a live dictionary entry. Its class is now
`pyforth.Word`. For registration and examples, see [Extending PyForth](extensions.md).

## Moving from 2.3.x to 2.4.0

Existing startup files need no format changes. Check for personal definitions
named `checkpoint`, `changed`, `save-file`, `save-word` or `save-words`.
For example, rename `marker checkpoint` to `marker undo` and use `undo` for
rollback. The new `checkpoint` records a baseline for `changed` and leaves
the dictionary intact.

Choose a separate library with `"./mywords.fs" to save-file` in each
session. Start with a new file if you already keep hand-written definitions
under the same names. Saving does not arrange automatic loading. Use
`require` to load trusted source explicitly.

See [Saving interactive definitions](../README.md#saving-interactive-definitions)
for the workflow and limitations.

## Moving from 2.2.1 to 2.3.0

Existing prompt templates still work. For the previous compact PFSH prompt,
put `"pfsh> " to prompt` in `~/.config/pyforth/shell.fs`. Set `NO_COLOR`
to suppress color. Check personal definitions for collisions with the new
names `[`, `]`, `immediate`, `literal`, `state` and `style`. Python blocks now
receive the interpreter as `vm`. Rename any persistent Python variable
using that name. The optional `colors.fs` adds names only when loaded.

## Moving from 2.2.0 to 2.2.1

Replace `cls` with `page` in scripts that need to keep stack values.
Replace `quit` with `bye`, or add `synonym quit bye` to
`~/.config/pyforth/pyforth.fs` to restore the alias.

## Moving from 2.1.0 to 2.2.0

Move your personal `~/.config/pyforth.conf` to `~/.config/pyforth/pyforth.fs`.
Create the directory if needed. If the destination already exists, merge
your definitions into it. Both programs load this file after the bundled
`pyforth.fs` beside `pyforth.py`. Update any scripts that copy or load
`pyforth.conf`. PFSH still loads `~/.config/pyforth/shell.fs` last.

## Moving from 2.0.0 to 2.1.0

Review PFSH source before running it on POSIX. The following lines can now
change or end the session.

| Previous use | To preserve child-only behavior |
| --- | --- |
| `$ exit 7` | `$$ exit 7` |
| `$ exec program` | `$$ exec program` |
| `$ umask 077` | `$$ umask 077` |

`$ source FILE` reads Forth. For shell source, invoke the appropriate shell.
Use `$$` for the system shell's `type`, arithmetic, special parameters or
control syntax. In PFSH commands `$$` now expands to the PFSH PID and `$!`
is a job number. Quote literal `$[...]` with single quotes to avoid evaluating
Forth. Use the explicit command prefix in scripts as before.

Use `python3 pfsh.py --strict --trace` with trusted sample commands to review
routing. This executes commands, including explicit `$$` lines. It is not
a dry run. Neither flag is required for normal operation. Plain PyForth
keeps its vocabulary and the Windows cmd.exe path remains limited.

## Moving from 1.6.0 to 2.0.0

Update the matching interpreter, launcher and libraries together. Start PFSH
with `python3 pfsh.py`. For one command use `python3 pfsh.py -c 'ls | sort'`.
Keep `$` in Forth scripts. Forth control structures are unchanged.

Review commands using `$(...)`, `NAME=value program`, aliases or parameter
defaults. These now run through PFSH on POSIX. Substitutions preserve spaces,
have empty stdin and do not rerun startup files. Use `$$` to keep /bin/sh
semantics. Unprefixed aliases yield to Forth words. The new `history-clear`
word belongs to PFSH. History files need no conversion.

Use Linux, macOS or WSL for full shell behavior. Native Windows retains
plain PyForth and the limited cmd.exe command path.
See [PFSH examples](../README.md#running-a-command-from-another-shell).

## Moving from 1.2.0 to 1.6.0

Use `pfsh.py` as before. On Linux and macOS the interactive prompt now runs
recognized programs without `$` when Forth has no matching word or literal.
Review pasted commands before pressing Enter. Keep `$` in scripts, piped
input and `-e` expressions. Use `$ date` to bypass a Forth name collision.

Review old `$` lines that use pipes, file redirects, variables or chains.
For example, `$ cd /tmp && pwd` now leaves PFSH in /tmp. Change it to
`$$ cd /tmp && pwd` for the previous child-only behavior. Environment values
are passed as single arguments. Use `$$` for shell field splitting or other
system shell behavior. Windows retains explicit cmd.exe execution.

See [command routing](../README.md#how-pfsh-chooses-where-to-run-a-command).
Plain PyForth and both Forth vocabularies are unchanged.

## Moving to 1.2.0

Replace `python3 pyforth.py --shell` with `python3 pfsh.py` in scripts and
aliases. Only `pfsh.py` starts PFSH. Keep any following options and arguments.

Both programs now support `prompt`. Set it in `~/.config/pyforth/pyforth.fs` for
both, or in `~/.config/pyforth/shell.fs` for PFSH alone.

Review top-level PFSH command lines on Linux and macOS.

- **Check every simple `$ kill` first.** Its argument now identifies a PFSH
  job. Use `$$ kill PID` to address a system process.
- Simple `$ cd`, `$ export` and `$ unset` now persist. Use `$$ ` to isolate
  changes. Complex lines such as `$ cd /tmp && pwd` still run in a child.
- Simple external commands now run directly. Use `$$ ` for shell builtins,
  exact system shell expansion or quoting rules. Keep `$ command &` for
  managed jobs. To manage an explicit shell use `$ /bin/sh -c 'command' &`.

Windows keeps cmd.exe for both prefixes. Plain PyForth, Forth definitions,
`system`, `sh>`, `run` and `pipe` retain their existing behavior.
See [command routing](../README.md#how-pfsh-chooses-where-to-run-a-command).

## Moving to 1.1.0

For ordinary PyForth, keep `pyforth.py`, `pyforth.fs` and `stdlib.fs`.
For PFSH, also install the matching `pfsh.py` and `shell.fs`. Run
`python3 pfsh.py` or `python3 pfsh.py --script task.fs`.

If you manually added `"shell.fs" require` to a Forth startup file, remove
it. The pure Forth library now depends on primitives registered by PFSH.
Move any aliases or startup commands that use shell words to
`~/.config/pyforth/shell.fs`. Keep shared words in `~/.config/pyforth/pyforth.fs`.
Personal files load in the same order as before. History needs no conversion.

For Python integrations use `from pfsh import Shell` and `Shell()` in place
of setting `Forth.shell_mode` or calling private pipeline helpers. The
[availability guide](vocabulary.md) lists the 259 shared names and 23
PFSH additions. In PFSH, run `words-in shell` to see the additions.

## Moving to 1.0.0

From 0.21.0, replace `pyforth.py`, `pyforth.fs`, `stdlib.fs`, `extras.fs`
and `shell.fs` together. Preserve any local edits to the bundled files.
Personal startup files and readline history need no conversion. No Forth
words were renamed or removed in this release.

Interactive POSIX shell sessions restore Ctrl+C when the parent process
ignored it. Only stopped jobs receive a resume signal on foreground handoff.
Run `python3 pyforth.py --test` in the extracted directory to verify the
installation. See [Linux smoke tests](../README.md#testing).

## Moving to 0.21.0

Install the matching `pyforth.py` and `shell.fs`. On POSIX, a separate
trailing `&` on a `$ ` command now starts a tracked background job.
Use `$! wait` to collect its status before leaving the session. The shell
sends HUP and CONT to remaining groups on exit. Scripts that relied on
unmanaged child processes should review their startup and exit behavior.
The job words accept session job IDs only. See the
[job control guide](../README.md#background-jobs-and-signals-in-0210).
Ordinary Forth mode is unchanged.

## Moving to 0.20.0

Install the matching `pyforth.py` and `shell.fs`. Shell mode now defines
`run`, `capture`, `pipe` and `pipe>`. Normal startup is unchanged.
Keep using `$ `, `system` or `sh>` for shell syntax. When migrating to
`capture`, pass one list of arguments, handle the status on top of the
stack and account for trailing newlines in the returned text.
See [direct execution and native pipelines](../README.md#direct-execution-and-native-pipelines-in-0200).

## Moving to 0.19.0

Update `shell.fs` alongside `pyforth.py`. No configuration or history
conversion is needed. The new shell names are `pushd`, `popd`, `dirs`,
`history` and `prompt`. To customize the prompt, put
`"{cwd} [{depth}]> " to prompt` in `~/.config/pyforth/shell.fs`.
Readline is optional. See [interactive shell features](../README.md#interactive-shell-features-in-0190).

## Moving to 0.18.0

Existing scripts need no changes. To use [shell mode](../README.md#optional-shell-mode),
install `shell.fs` beside the interpreter and launch `pfsh.py`. Move personal definitions that should override the five
shell words into `~/.config/pyforth/shell.fs`, loaded last. Shell mode
executes top-level lines beginning with a dollar sign and whitespace,
including lines in loaded files. Review scripts before enabling it.

## Moving to 0.17.0

Update the bundled configuration and standard library with the interpreter.
Remove any old `synonym keys list` line so it cannot override the new
dictionary word. `keys` returns a list in insertion order. Use `list` for
strings and other iterables.

Replace `push` with `append` and `??` with `.s`. The Python helper `push()`
inside `py:` blocks is unchanged. To run older scripts without editing them,
put these lines in `~/.config/pyforth/pyforth.fs`.

~~~forth
synonym push append
synonym ?? .s
~~~

The bundled configuration keeps `q` and `quit` as aliases for `bye`.
The library keeps `sh` and `sh?`.

| Available in | New words |
| --- | --- |
| Interpreter | `pick`, `roll`, `contains?`, `keys`, `sort-by`, `cwd`, `file-size` |
| Standard library | `2over`, `between?`, `partition` |

Both `sort-by` and `partition` call an execution token once per item.
For `sort-by`, leave one sort key. Equal keys retain their input order.
For `partition`, leave one flag. The matching list is pushed first, then
the nonmatching list. Both preserve input order. Unlike the optional
`within`, `between?` includes the upper bound.

## Vocabulary changes

Keep `pyforth.fs` and `stdlib.fs` beside the interpreter for normal startup.
The library now defines `1+`, `1-`, `0==`, `0!=`, `nip`, `tuck`, `2dup` and
`2drop` in Forth. It still provides `phi`, `time` and `date`. Standalone
scripts can load `"stdlib.fs" require` explicitly. Use `append` and `bye`
without the configuration file.

The standard library now includes `sh` and `sh?`. Both run a shell command.
Use `sh` to discard the exit code or `sh?` to get a flag that is true on
success. The Unix shortcuts `ls` and `pwd` have been removed. Use
`"ls -lh" sh` on Unix and `cwd .` to print the working directory.

The standard library also provides `append-line` to append text with a
newline and `getenv-or` to supply a default for an empty or missing
environment variable.

### Optional vocabulary

Eighteen previously available names now require `extras.fs`. Load it once
after the standard library. In a script, relative paths resolve from the
file containing the `require`.

~~~forth
"extras.fs" require
3 4 hypot . cr
"abc" 4 1 range zip . cr
~~~

| Words moved | Purpose |
| --- | --- |
| `asin`, `acos`, `atan`, `atan2` | Inverse trigonometry in radians. Use `y x atan2`. |
| `hypot`, `isqrt`, `exp`, `log10` | Two-dimensional length, integer square root, exponential and base-ten logarithm |
| `array`, `enum` | Define zero-filled lists and sequential constants |
| `zip`, `enumerate` | Pair elements or attach zero-based indices |
| `flatten`, `unique` | Flatten one level or keep first occurrences |
| `any?`, `all?`, `find` | Apply a predicate. `find` returns a value and flag, or `none false`. |
| `prod` | Multiply a sequence, starting at one |

See the [tested examples](content/extras-examples.txt) for each moved word.
Each line gives the word and its example separated by `|`. Replace `~NL~`
with a newline.

## Moving to 0.16

`first` and `last` remain in `stdlib.fs`. The standalone interpreter now
includes `2swap`. Load `"extras.fs" require` after the library to use
`clamp`, `within`, `gcd`, `lcm`, `average` or `merged`.

| Previous spelling | Use in 0.16 |
| --- | --- |
| `2*`, `2/` | `2 *`, `2 //` |
| `0<`, `0>` | `0 <`, `0 >` |
| `' 0>` as a predicate | `:noname 0 > ;` |
| `shift-args` | `next-arg drop` |
| `unlines` | `nl join` |
| `unloop exit` | `exit` (loops clean up automatically) |
| `keys` | `list` (in 0.17, use `keys` for dictionaries) |
| `tuple?` | For Python type checks, use `py:` with `push(isinstance(pop(), tuple))` |

A variable now pushes an address with its own identity. Redefining the
name gives the new variable separate storage. A compiled word or synonym
still sees the original storage. Embedded Python can use `vars["name"]`
for the current value. MARKER restores bindings and cell contents, but
changes made inside lists and other mutable objects persist.

Use `r/o open-file` to read. `create-file` accepts only `w/o` and `r/w`
and truncates the file. It rejects `r/o` before opening the path.

## Moving from 0.14

Use `==` and `!=` for comparisons and `0==` and `0!=` to test against zero.
The library adds `-rot`. The configuration includes `q`
and `quit` as aliases for `bye`.

`append` adds an item to the end of a list
and leaves the list on the stack. `pop` removes an item at an index and
returns that item. Use `dup` to keep the modified list.

~~~forth
[] 10 append 20 append dup -1 pop .s   \ leaves [10] and 20
~~~

The following spellings come from `pyforth.fs`. Use the replacement
when distributing a script with only `pyforth.py`.

| Configured alias | Standalone replacement |
| --- | --- |
| `endif` | `then` |
| `break` | `leave` |
| `0=` | `0 ==` |
| `0<>` | `0 !=` |
| `q`, `quit` | `bye` |

Use `read-lines` for a list of lines or `read-file` (formerly `slurp-file`)
for the entire text. The library includes `phi`, `time` and `date`.

Use `slice` with an exclusive end index. For example, replace
`"abcdef" 2 3 substr` with `"abcdef" 2 5 slice`. For the last character
use `"abc" -1 get`.

Replace `?do`, `[char]` and `has-key?` with `do`, `char` and `in?`.

To restore optional helpers, run `"extras.fs" require` from the project
directory or put it after the library load in the bundled configuration.
It also provides `sq`, `cube`, `even?`, `odd?`, `deg>rad`, `rad>deg`,
`empty?` and `rest`.

Definitions now check control structures at `;`. Redefining a variable,
value or deferred word creates fresh storage. Previously compiled calls
still refer to the original definition. Use `to`, `!` or `is` to update
existing storage. The name `base` is reserved.
