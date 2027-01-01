# Changelog

## 2.7.4

PyForth 2.7.4 is a maintenance release focused on readable internals and
updated documentation.

### Improvements

- Split saved Python portability checks into focused validation steps.
- Split PFSH pipeline startup, child cleanup and result handling into helpers.
- Separate PFSH completion context classification from candidate providers.
- Update vocabulary metadata and refresh the language reference.
- Document install, routing, startup and platform behavior in the README.

### Compatibility

No language or command behavior changed. Existing libraries and startup files
remain compatible.

### Verification

All 340 regression tests pass on the development interpreter.

## 2.7.3

PyForth 2.7.3 is a maintenance release focused on internal organization,
reliability and regression coverage.

### Improvements

- Restore single-line colored prompts on macOS when the optional
  `gnureadline` package is installed. Import libedit history once and
  keep the two history files separate.
- Simplified interpreter, compiler and shell command processing.
- Centralized PFSH builtin registration and dispatch.
- Reorganized pipeline execution, tab completion and library validation.
- Documented the extension interface between PyForth and PFSH.
- Preserved recursion depth and saved-library compatibility.

### Testing

- Expanded the regression suite from 329 to 340 tests.
- Added coverage for job control, redirects, completion, command execution
  and recursion.
- Corrected Windows path handling in regression tests.
- Verified colored prompts, Tab completion and line wrapping on macOS
  with the status bar enabled and disabled.

### Compatibility

Existing libraries and startup configurations require no migration.
Without GNU readline, libedit retains the two-line colored prompt.

## 2.7.2

- Prevent Tab completion from overwriting colored prompts under libedit.
  Colored details now appear above a plain input cue. Uncolored prompts
  stay on one line. GNU readline also handles combined ANSI styles.

## 2.7.1

This maintenance release improves the reliability and portability of saved
definitions in PyForth and PFSH.

### Fixes

- `SAVE-WORD` and `SAVE-WORDS` recognize direct aliases of defining words
  and distinguish name operands from declarations. They reject appends
  when handwritten code makes destination bindings uncertain, including
  when a marker can restore earlier bindings.
- Named Python word checks catch modified builtins, indirect namespace
  access and session-dependent references through VM aliases.
- Saving an identical constant again no longer fails or adds a duplicate
  record, even when its name matches its literal value or `CONSTANT`.
- The saver accepts initialized annotated assignments, straightforward
  helper references to later bindings, and calls such as `re.compile`
  and `codecs.lookup` on directly imported modules.

### Compatibility and upgrading

Existing managed libraries need no migration. Back up shared libraries
before extending them. Reload with the same startup vocabulary and decimal
base. Failed saves preserve file contents and pending definitions.

Python 3.9 remains supported. Ambiguous Python constructs still receive
conservative checks. Direct literal rules and `s"` handling are unchanged.

### Verification

All 328 regression tests passed on each of Python 3.9, 3.11, 3.12, 3.13
and 3.14. All 1,600 macOS portability trials passed across both launcher
directions and both save commands, including fresh reload and repeat-save
checks.

## 2.7.0

- Define Python words with `py: name`. They compile at `;py` and run on
  each call with fresh local bindings. Bare blocks still run immediately.
- Save named Python words and direct literal constants alongside colon
  definitions. Save checks flag session dependencies before writing.
  Use 2.7.0 or later for libraries containing the new records.
- Both launchers accept `-r`, `-s` and `-v` for `--no-repl`, `--script`
  and `--version`.

## 2.6.1

- Retry an interrupted save after the library has been written without
  duplicating definitions. PyForth still rejects conflicting external edits.
- Fixed an intermittent macOS error when a stopped job exited during PFSH
  shutdown. Permission errors still surface if children remain alive.
- Made word registration metadata explicit and separated PFSH job tracking
  from terminal input and exit status handling.
- Added a walkthrough for extending a saved library with REQUIRE and
  CHECKPOINT. Existing libraries and startup files need no conversion.
- Expanded regression coverage from 279 to 302 tests and upgraded the
  GitHub Actions checkout and Python setup steps to v7.

## 2.6.0

- Existing saved libraries and startup files need no conversion. PyForth and
  PFSH continue to use the same save commands and record format.
- Each interpreter now has a `Library` that reads saved records, detects
  conflicting edits and writes complete batches atomically.
- A temporary `SaveTracker` collects dependencies and stack usage during
  compilation. Finishing or cancelling a definition discards its tracker.
- Python callers can use `pyforth.tokenize(line)` without creating an
  interpreter. The existing `Forth.tokenize(line)` method remains available.
- Added nine regression tests for legacy records, destination changes,
  compilation recovery, dependency order and stack boundaries.

## 2.5.0

- PyForth now provides word documentation and categories for extensions.
  PFSH uses this interface for both Python and Forth definitions. See the
  [extension guide](docs/extensions.md).
- Extensions can use `private_stacks()` to evaluate expressions and
  `lend_display()` to release the status row for foreground programs.
  Override `prompt_template()` to customize the prompt.
- Execution tokens now have the Python class name `Word`. For example,
  `' dup typeof` prints `Word` instead of `_Word`.
- Python code that reads the built-in table must migrate from `WORD_INFO`
  to `CORE_VOCABULARY` and its immutable `WordSpec` entries. See the
  [README](README.md). The saved library format is unchanged.
- The terminal regression test now waits for command output before accepting
  a redrawn prompt during libedit completion and history recall.
- Plain PyForth help now lists only its own startup files. PFSH help
  still lists both sets of startup files.
- Plain PyForth can now append definitions to an explicitly selected
  adjacent `shell.fs` unless another save restriction applies. PFSH still
  protects that file. Both programs protect the configuration directory
  and libraries loaded at startup.

## 2.4.0

- Build a portable folder and ZIP with `tools/make_portable.py`. The
  manual build command and combined source listing now live under `docs/`.
- Preserve original source for named colon definitions in PyForth and PFSH.
- Track new and redefined words with CHECKPOINT and CHANGED.
- Choose a session library with TO SAVE-FILE. SAVE-WORD and SAVE-WORDS
  write named colon definitions in source order. Each session starts
  without a destination. Saving never changes startup configuration.
- Preserve unrelated file contents and skip duplicate saves. Check saved
  records for edits and ordering changes before atomic replacement.
  Cooperating POSIX writers serialize the final check and replacement.
- Keep changes pending if saving fails. Report unsupported declarations,
  missing or rebound dependencies, and detected compile-time dependencies
  on the session stacks or numeric base.
- Add a worked save and reload session to the reference manual.

## 2.3.1

- Keep the bundled startup directory when the personal pyforth.fs is a
  symlink to the bundled file. Both launchers can find stdlib.fs again.
- Generate vocabulary counts for the manual, README and PFSH help.
- Expand the reference with examples of flags, numeric types and startup
  file resolution.

## 2.3.0

- Add a colored PFSH prompt, shared prompt fields, STYLE and optional colors.fs.
- Add IMMEDIATE, LITERAL, STATE and bracket interpretation in both launchers.
- Expose vm to Python extensions and document compiler callbacks in the manual.
- Fix EXECUTE in PFSH by separating its internal pipeline method from Forth execution.

## 2.2.1

- Give foreground programs the full terminal in PFSH. Restore the status
  line and scrolling area when an editor exits or suspends, including
  after a terminal resize.
- **Compatibility change** — `cls` now clears the data stack as well as
  the screen. Use `page` to preserve the stack. The bundled configuration
  no longer defines `quit`. Use `bye` or `q` to exit.

## 2.2.0

- Rename the bundled `pyforth.conf` to `pyforth.fs` beside `pyforth.py`.
  Both programs load it first. Move personal settings from
  `~/.config/pyforth.conf` to `~/.config/pyforth/pyforth.fs`. See the
  [README](README.md).
- Add `{shortcwd}` to PyForth and PFSH prompts. It abbreviates the home
  directory as `~` and leaves paths outside it unchanged. Use `{cwd}`
  for the full path.
- Document startup order for both programs and group the PFSH topics
  in the README and [reference manual](docs/pyforth-reference.pdf).

## 2.1.0

- Evaluate `$[Forth]` with private stacks and expand `$?`, `$$`, `$!`,
  `$0` through `$9` and `$#` inside commands.
- Capture simple substitutions directly. Run background chains as a single
  PFSH job. Keep explicit `$$` shell execution and Forth shell words.
- Add `type`, `which`, `source`, `umask`, `exec` and `exit` as session commands.
  **Breaking behavior** applies to `$ exec` and `$ exit`. Use `$$` to isolate them.
- Add `--strict`, `--trace` and spelling suggestions. See the
  [README](README.md).

## 2.0.0

- Run one command with `pfsh.py -c COMMAND`, forwarding stdin and exit status.
- Test interactive editing, job control, shell expansion and script behavior.
  Keep structured programming in Forth. Retain `$$` for system shell syntax.

## 1.9.0

- Add parameter defaults, alternatives, required values, length and pattern
  removal, session aliases, descriptor redirects, combined logs and `<<<`.

## 1.8.0

- Support nested `$(...)` with isolated native PFSH execution and temporary
  environment assignments for individual external pipeline stages.

## 1.7.0

- Complete commands without a prefix, names after operators, aliases, paths,
  variables, jobs and common Git subcommands. Refresh jobs before reading.
- Add history prefix search, Ctrl+R, duplicate suppression, `PFSH_HISTSIZE`
  and `history-clear`.

## 1.6.0

- Chain pipelines with `&&`, `||` and `;`. Evaluate only selected commands
  and keep session changes for subsequent commands.

## 1.5.0

- Expand `$NAME` and `${NAME}` in command arguments and redirection paths.
  Preserve argument boundaries and expand after earlier session changes.

## 1.4.0

- Add native input, output and error redirection, including append and
  left-to-right `2>&1` handling.

## 1.3.0

- Give Forth priority at the interactive PFSH prompt on Linux and macOS.
  Recognize executable names and `cd path`. Keep explicit `$` and `$$`.
- Parse native pipelines, including managed background jobs. Keep files,
  piped input and `-e` explicit.

## 1.2.0

- Start PFSH exclusively through `pfsh.py`. Remove the `--shell` option.
- Share `prompt` between PyForth and PFSH, keeping their distinct defaults.
- Launch simple PFSH commands directly on Linux and macOS, including
  background jobs. Expand unquoted filenames and keep quoted arguments intact.
- Keep simple `$ cd`, `$ export` and `$ unset` changes in PFSH. Add session
  commands for directory display and job control. See the [README](README.md)
  for the change in how `$ kill` interprets numbers.
- Delegate complex lines to the system shell. Use `$$ ` to force a child.
- Include the configured `cls` synonym for `page` in both programs.

## 1.1.0

- Launch PFSH directly with `pfsh.py` or keep using `pyforth.py --shell`.
  The shell subclasses the standalone interpreter. Its Python operations
  live in `pfsh.py`, and `shell.fs` contains only Forth.
- Keep all 257 configured PyForth names and all 24 PFSH additions.
  List them with `words-in shell` in PFSH. See the
  [README](README.md) for manually loaded shell libraries.
- Document both programs in the [availability guide](docs/vocabulary.md),
  reference pages and alphabetical index. Split the regression suite into
  interpreter and shell tests and run both from either executable.

## 1.0.0

- Keep the 0.21.0 vocabulary and startup defaults. The optional shell uses
  the same `--shell` flag and personal configuration paths.
- Restore Ctrl+C handling in an interactive POSIX shell launched by a parent
  that ignored interrupts. Resume stopped process groups without sending
  redundant CONT signals to running commands.
- Exercise terminal recovery with inherited signal settings and verify the
  example script from outside the source tree. Include Ubuntu with Python
  3.12 in the continuous integration matrix.

## 0.21.0

- Add POSIX [job control](README.md#background-jobs-and-signals-in-0210)
  to shell mode. Start jobs with `$ command &`, `spawn` or `pipe&`.
- Inspect jobs with `jobs` and `$!`, resume with `fg` or `bg`, send named
  signals with `signal` or `kill`, and collect exit codes with `wait`.
  Use `pid` for the interpreter process ID.
- Give foreground groups the terminal and restore it after Ctrl+Z or Ctrl+C.

## 0.20.0

- Add `run` and `capture` for direct execution with literal argument lists.
- Add `pipe` and `pipe>` for concurrent native pipelines. Return the last
  stage's status and update `$?`. Preserve trailing newlines on capture.
- See [examples and error handling](README.md#direct-execution-and-native-pipelines-in-0200).

## 0.19.0

- Customize the shell prompt with `to prompt`. Add `pushd`, `popd` and
  `dirs` for a session-local directory stack.
- Complete executables and paths in shell mode. Expose readline history
  with `history` and save the shared history file by private, atomic replacement.
- See the [interactive shell guide](README.md#interactive-shell-features-in-0190).

## 0.18.0

- Add optional [shell mode](README.md#optional-shell-mode) with
  `--shell`, a `pfsh>` prompt and top-level `$ ` command lines. Commands
  share the existing `$?` status and preserve the data stack.
- Load `cd`, `pwd`, `glob`, `which` and `env` from `shell.fs`, followed by
  optional user definitions in `~/.config/pyforth/shell.fs`. Default startup
  and vocabulary are unchanged.

## 0.17.0

- Restore `pick`, `roll` and `2over`. Add inclusive `between?`, substring
  test `contains?`, stable `sort-by`, `partition`, `file-size` and `cwd`.
- Make `keys` dictionary-specific. Replace `push` with `append` and `??` with
  `.s`. Keep `q`, `quit` and `sh`. See [README](README.md).
- Improve execution token display and constant descriptions in `help` and
  `see`. Reject unterminated printed comments and unnamed `: ;` definitions.
  Accept `-h` for help. Simplify compilation and block validation.


- Add `>string` to capture standard output from an execution token.
- Start with 257 names. Keep `phi`, `time` and `date` in the standard library
  and define six aliases in the bundled configuration.
- Include `sh` and `sh?` alongside `append-line` and `getenv-or` in the standard
  library. Remove the Unix shortcuts `ls` and `pwd`.
- Implement eight stack and arithmetic words in Forth. Move 18 helpers to
  [extras.fs](extras.fs).
- Recognize inline aliases for `then`, reject duplicate locals and recover
  from compilation errors caught during `evaluate`.

## 0.16.0

- Store source, behavior and storage together per definition. Preserve old
  addresses, compiled references and alias help across redefinitions.
- Reject read-only creation before touching a file. Check argument counts
  before Python calls and stack depth before exchanging pairs with `2swap`.
- Bind arithmetic in `sum` and `prod` when compiling the library.
- Keep `first` and `last` in the standard library. Move `clamp`, `within`,
  `gcd`, `lcm`, `average` and `merged` to `extras.fs`.
- Remove `2*`, `2/`, `0<`, `0>`, `shift-args`, `tuple?`, `unloop` and
  `unlines`. Configure `keys` as a synonym for `list`. See README for migration.
- Check executable reference examples, dictionary metadata and line lengths.

## 0.15.2

- Use `0==` and `0!=` for zero comparisons. Keep `0=` and `0<>` in pyforth.conf.
- Add `push` as a synonym for `append`. Use `-1 pop` to remove the last item.
- Make `q` and `quit` available without a configuration file.
- Document the interpreter's stacks, dictionary, variable storage and compiler.

## 0.15.1

- Simplify tokenization and escape decoding while preserving string syntax.
- Test adjacent string words, literal names, and Unicode and octal escapes.

## 0.15.0

- Register implementations, stack effects, help and categories together.
- Record branch destinations during compilation and share loop cleanup between DO and FOR.
- Keep `phi`, `time`, `date` and `read-lines` in the standard library. Rename `slurp-file` to `read-file`.
- Keep `q`, `quit`, `??`, `break` and `endif` in the configuration. Use `do`, `char` and `in?` in place of `?do`, `[char]` and `has-key?`.
- Validate control structures at the end of named and anonymous definitions.
- Prevent parsed names such as `help variable` from making a definition consume caller input.
- Preserve compiled bindings for variables, values and deferred words. Reserve `base`.
- Make `all?` use the same truth test as `any?`.
- Keep `==` and `!=`. Add `-rot` and `2swap` to the library.
- Move duplicate spellings to `pyforth.conf` and optional helpers to `extras.fs`.
  Replace `substr` with `slice` using an exclusive end index. See the README for migration examples.
- Add a Windows Python 3.13 CI job and refresh the reference and examples.

## 0.14.0

- Add `for ... endfor` to iterate over Python iterables with `i`, `j` and `leave`.
- Add list and dictionary operations for editing, lookup, conversion and iteration.
- Update the README and rebuild the cheat sheet and word index.


## 0.13.0

### Breaking changes

- Remove extra stack words: `2swap`, `2over`, `2rot`, `2nip`, `2tuck`, `-rot`,
  `pick`, `roll`, `2>r`, `2r>`, `2r@`, `rdepth` and `2constant`.
- Remove cell memory words: `create`, `does>`, `allot`, `,`, `here`, `cell`,
  `cells`, `cell+`, `align`, `aligned`, `2!`, `2@`, `2variable`, `fill`,
  `erase`, `move`, `dump`, `bounds`, `on` and `off`.
- Remove pictured output words: `<#`, `#`, `#s`, `#>`, `hold` and `sign`.
- Remove number conversion words: `>number`, `s>number?`, `environment?`, `u.`
  and `u.r`.
- Remove address-style string words: `compare`, `search`, `/string`,
  `-leading` and `-trailing`.
- `@`, `!` and `+!` work only with variables.
- `array` in `stdlib.fs` now defines a zero-filled list. Use `get` and `set` to
  read and change items.
- Remove `counter` from `stdlib.fs`.

### Other changes

- Update the tests, examples, README and cheat sheet to match.

## 0.12.0

### Breaking changes

- All string forms take Python-style escapes, including `"text"`, `s"`, `."`,
  `abort"` and `.(`. Write `\\` for a literal backslash, as in Windows paths.
- Remove `s\"` and `.\"`, which are no longer needed.
- Unknown escapes such as `\d` are kept as written instead of raising an error.

### Other changes

- Group `pyforth.py` into sections marked by comment banners.

## 0.11.1

- Add `endif` as an alias for `then`.
- Add escaped string literals with Python-style escape sequences.
- Add `mono-ms` for elapsed timing and `epoch` for Unix time in milliseconds.
- Add path, file and directory checks, and string prefix and suffix helpers.
- Expand the cheat sheet with a title page, a four-page primer, linked contents, and an alphabetical word index.
- Expand tests and document the new words and their behavior.

## 0.5.0

- Earlier recorded release of PyForth.
