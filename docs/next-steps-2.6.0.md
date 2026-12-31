# PyForth after 2.6.0

Updated December 31, 2026. Work in `~/work/pyforth`. At review, local
`main` and `origin/main` both pointed to `134b720`. The owner handles pushes
unless explicitly delegated. The 2.7.0 design below is a proposal.

## Start here

**Phase 7A and 7B are complete.** First review the uncommitted change to
`TestShellMode.test_session_jobs` in `regression/test_pfsh.py`. The old
case waited for one successful job, so returning the last job’s exit code
would also have passed. The new case starts jobs that exit with 8 and 9,
checks that bare `wait` returns zero and verifies that `jobs` prints nothing.

~~~sh
cd ~/work/pyforth
git status -sb
git diff -- regression/test_pfsh.py
python3 pyforth.py --test TestShellMode.test_session_jobs TestShellMode.test_terminal_job_control
~~~

## Recommended priorities

Keep 2.6.x focused on reliability. Start the 2.7.0 design and behavior
tests now. Finish the library checks before extending the save format.

| Priority | Work | Next decision or action |
| --- | --- | --- |
| 1 | [Named Python words](#named-python-words-for-270) | Make this the proposed headline feature for 2.7.0. Start with the example and failure cases below. |
| 2 | [Saved-library reliability](#saved-library-reliability) | Exercise existing libraries across launchers before adding Python records. |
| 3 | CI maintenance | Check a current run for the Node.js 20 warning. If it persists, update the affected actions separately and verify all nine jobs, including Ubuntu 24.04 with Python 3.9. |
| 4 | Saving immutable constants | Revisit after named words are stable. Preserve declarations and dependencies. Exclude mutable snapshots and arbitrary Python objects. |
| 5 | Startup diagnostics | If troubleshooting warrants it, show the working directory, resolved paths, symlinks and files run, even with broken personal startup code. |
| 6 | ShellCompleter (7C) | Revisit when completion grows enough to justify a separate class. |
| 7 | Phase 8 | Defer until a concrete use case emerges. |

## Named Python words for 2.7.0

### Proposed behavior

~~~forth
py: square
    n = pop()
    push(n * n)
;py
: sum-squares square swap square + ;
3 4 sum-squares . cr
~~~

Defining or loading these words leaves the stack unchanged. The last line
prints `25`. Bare `py:` still runs at `;py` in the shared Python namespace.

1. In `Forth.feed_line`, accept a standalone `py:` or `py: name` header at
   top level. Apply the usual Forth name normalization. Reject extra tokens
   and headers inside unfinished Forth definitions. Keep the standalone
   `;py` delimiter. Both launchers must route the entire block to Forth.
2. Keep the header, body and terminator as source, including comments,
   blank lines and indentation. Compile a dedented copy once at `;py` with
   the file and word name for diagnostics. Bind only after compilation
   succeeds. Syntax errors, interruption and unexpected EOF must clear
   collection state and leave any previous binding and pending list intact.
3. Register a zero-argument action through the existing word binding path.
   On each call, execute the compiled body with one fresh dictionary for
   globals and locals. Seed it from the current VM’s Python namespace,
   including `vm`, `stack`, `vars`, `push` and `pop`. Assignments and imports
   stay local to the call. Mutations of shared objects remain visible.
   Use `push` for results. Report runtime failures through the normal word
   error path. Python blocks require trusted source.
4. Give the word a distinct kind. Show the original block in `SEE` and
   `HELP`. Follow colon-word semantics for execution tokens, compiled
   callers, redefinition, `CHECKPOINT` and `CHANGED`. An existing compiled
   caller keeps its original target after redefinition.

### Saving and reloading

- Save source only. Extend `_save_candidate` to accept named Python words
  with source. Keep anonymous blocks and arbitrary registered callables
  ineligible. A colon caller must still pass dependency identity and order
  checks. Save `square` before `sum-squares` or save both in definition order.
- Keep the existing record envelope and include the complete block in the
  fingerprint. Teach `Library._index` to recognize named headers, validate
  the closing delimiter and skip Python bodies when scanning both managed
  and handwritten source. A Python string containing `: fake ;` must never
  create a Forth name conflict. Detect manual definitions of the same name.
  Keep reading 2.6.x libraries. Files containing named blocks require 2.7.0.
- For the first release, allow portable references to the five VM bindings,
  unshadowed Python builtins, local names and imports inside the block.
  Require imported packages on the receiving system. Never copy session
  objects or execute imports during save. Use Python scope analysis to flag
  session-only globals, including references inside nested functions.
  Allow interactive use but reject saving unresolved names, dynamic namespace
  lookups and untracked calls through `vm.execute_word`. Explain the offending
  reference and suggest an in-block import or a Forth wrapper. Treat these
  checks as conservative diagnostics, with no guarantee for arbitrary Python.
- Validate the entire batch before writing. On rejection, preserve the file
  and pending definitions. Retain duplicate detection, edit detection,
  interrupted-save recovery and startup-file protections.

### Implementation and acceptance tests

1. Start with parser and execution tests in `regression/test_pyforth.py`.
   Cover the example, bare blocks, mixed-case names, repeated calls, failed
   redefinition, missing terminators and recovery after runtime exceptions.
   Check that a body with a side effect runs once per call and never on load.
2. Test source display, execution tokens and old versus recompiled callers.
   Exercise single and batch saves, rejected session dependencies, local
   imports, edited records, duplicate saves and existing 2.6.x fixtures.
3. In `regression/test_pfsh.py`, save both example definitions, start the
   other launcher in a fresh process and use relative `REQUIRE`. Check
   `SEE square` and the result `25`. Reverse the launcher order. Include
   Python lines that resemble shell commands to catch routing errors.
4. Update vocabulary help and the Python and persistence lessons. Rebuild
   the reference and run the full verification below before release.

## Saved-library reliability

**Exercise saved libraries across both launchers for a week.** The recent
interruption fix covers retries within a session. Check that everyday edits
also preserve source and behavior when a different launcher reloads the file.

1. In a disposable directory, use PyForth to save a word and a dependent
   definition. Redefine the first word, save again and check `CHANGED` after
   each operation. Record the expected results and file contents.
2. Start PFSH in a fresh session, load the file with relative `REQUIRE` and
   run both words. Repeat in the opposite direction with a second file.
3. Try an external edit between saves and a destination change with pending
   definitions. Verify that rejected saves preserve the file and pending
   definitions. Use the interruption tests in `regression/test_pyforth.py`
   to simulate failures before and after publication.

Prioritize lost source, changed results after reload and stale pending
definitions. Capture each reproducible failure in a regression test before
changing the implementation. Keep these 2.6.x checks separate from the proposed 2.7.0 changes.

## Completed work

- **7A · `05a0e00`** — `Shell._child_changed` owns POSIX child notifications
  and the pre-read refresh. It clears `_reading` during refresh to prevent
  reentry and restores it on failure. The REPL restores the previous handler
  on exit. Foreground waits own child collection during command execution.
- **7B · `94dcda8`** — `_Jobs` receives output and display callbacks and
  returns numeric results. `Shell` sets visible status for Forth words,
  native built-ins and foreground pipelines. Background launches set status
  to zero and retain the job number in `$!`. See `docs/extensions.md` for
  the updated dependencies.
- **Save recovery · `6f90a65`** — An interrupted save can be retried after
  publication. External edits still cause rejection.
- **macOS cleanup · `edbd1ea`** — If `SIGCONT` fails with a permission error
  after hangup, cleanup briefly polls for exit and propagates the error if
  children remain.

## Latest local verification

On macOS with Python 3.13.2, all 301 tests passed with the updated bare
`wait` case. The session and controlling-terminal tests also passed on
repeat. The PTY test exercised completion, history, resize, pipelines,
suspend, background and foreground resume, interrupt and prompt recovery.

Both compiler examples, the traced pipeline, index and source bundle checks,
whitespace checks and a fresh portable build passed. This run did not include
Windows or hosted CI. The Windows notes below describe earlier releases.

## Deferred work

### 7C — Defer ShellCompleter

The current override is about 50 lines. It relies on live readline position,
mode, quoting, platform, command precedence, original `cd` identity, aliases,
jobs, environment and inherited Forth completion. The proposed three inputs
would be insufficient. A new class would require several more callbacks
and own little state. If completion grows, first extract a pure helper for
one independently testable rule. Revisit a class when it owns meaningful
state. Keep parsing and expansion as module functions. Phase 8 remains deferred.

## Verification after each change

~~~sh
python3 pyforth.py --test TestShellMode.test_job_controls TestShellMode.test_session_jobs TestShellMode.test_terminal_job_control TestShellMode.test_foreground_resumes_only_stopped_jobs
python3 pyforth.py --test TestShellMode.test_completed_job_and_invalid_ids TestShellMode.test_exit_hangs_up_stopped_jobs TestShellMode.test_command_completion_context TestShellMode.test_tab_completion
~~~

On POSIX, check a live terminal with completion, history, resize, a pipeline,
background work, Ctrl+Z, bg, fg and Ctrl+C. Verify that the prompt and status
row recover, no child is stranded and the next command works. For a terminal
failure, distinguish a prompt redraw from the prompt following actual output.
Keep the 24 × 80 PTY initialization and the 2.5.0 libedit fix.

## Verification from the repository root

~~~sh
python3 pyforth.py --script examples/compiler.fs
python3 pfsh.py --script examples/compiler.fs
python3 -m unittest discover -s regression -q
python3 pfsh.py --strict --trace -c 'printf blue | tr a-z A-Z'
python3 docs/manual.py --check-index
tail -n +1 pyforth.py pfsh.py pyforth.fs stdlib.fs shell.fs extras.fs colors.fs | cmp - docs/pyforth_sources.txt
git diff --check
git diff --cached --check
~~~

Both compiler runs print 7200, 2 and 512. The pipeline prints BLUE with
a pipeline trace on stderr. Run terminal tests with a PTY when available.

After changing runtime or manual sources, run `./docs/build-reference.sh`
before checking generated files. Review the PDF, vocabulary, word index,
README links and source bundle together. Build a fresh portable copy with
`python3 tools/make_portable.py --output "$(mktemp -d)"` on macOS or Linux.
The packager protects an existing modified folder. Keep existing release artifacts intact. Run the POSIX pipeline only on a POSIX host.

## Project and release boundaries

2.5.0 separated PFSH from the interpreter and introduced `CORE_VOCABULARY`
and frozen `WordSpec` entries. Keep the named fields and the extension
interface. 2.6.0 introduced `Library` and per-definition `SaveTracker`.
Saved libraries remain compatible. Preserve the phases already released.
Plain PyForth can explicitly select adjacent `shell.fs` for saving. PFSH
protects it. Use disposable paths for tests and leave startup files alone.

- `pyforth.py` owns the interpreter, compiler, persistence and shared version.
  `pfsh.py` is the shell launcher. Keep Forth precedence and explicit shell
  routing intact. Review scripts before running them, especially exit and exec.
- `pyforth.fs` loads `stdlib.fs`. PFSH adds `shell.fs`. Personal configuration
  lives under `~/.config/pyforth/`.
- SAVE-FILE starts empty. Selection fixes the directory for the session.
  CHECKPOINT sets a baseline. CHANGED lists current pending definitions in
  order. Keep original source separate from SEE. Reject unsafe saves before
  writing and preserve pending changes on failure.
- `docs/content/` holds editable lessons and examples. `docs/manual.py`
  renders the guide. See `docs/README.md` for the workflow. The 91-page
  manual has seven section openers, a printing lesson on page 8, INCLUDE
  and REQUIRE on pages 16–18, PFSH on page 28 and the reference on page 41.
- `docs/pyforth_sources.txt` is tracked. Regenerate it with the documentation.
  `dist/` is ignored. The portable folder and ZIP contain the two launchers,
  three required Forth files, the PDF and LICENSE. Optional extras.fs and
  colors.fs stay in the checkout. Python is required on the destination.

## Windows checks completed

The owner confirmed 2.4.0 passed Windows checks. The old request to finish
them is closed. The VM run on `95f16c8` recorded 210 passes, 47 skips and
zero failures. An older CI run reported 46 skips on a different revision.
This historical discrepancy is not an open release blocker. If a difference
recurs, compare verbose logs for the same commit, OS and Python version.
Both portable 2.4.0 launchers worked from
`C:\Users\doug\PyForth Test\pyforth-2.4.0`, a path containing spaces.
Each exercise used CHECKPOINT and CHANGED, saved the first definition with
SAVE-WORD, then saved the dependent definition with SAVE-WORDS. A fresh
session in the other launcher loaded the file using a relative path.

| Saved in | Loaded in | Input at the receiving Forth prompt | Output |
| --- | --- | --- | --- |
| PyForth | PFSH | `"./review.fs" require 3 fourth . cr` | 81 |
| PFSH | PyForth | `"./reverse.fs" require 5 triple . cr 5 ninefold . cr` | 15 then 45 |

Both launchers also printed 81 when given `review.fs` on the command line.
The initial unknown-word error came from entering a PowerShell pipeline at
`pfsh>`. Label examples by prompt. At `pfsh>`, enter the Forth expression
directly. Use `q` to return to PowerShell before running a pipeline.

For future Windows smoke tests, launch from the parent directory and
use a path containing spaces. Reuse the 2.4.0 fixtures only if still present.
These PowerShell checks read existing libraries without rewriting them.

~~~powershell
$root = Join-Path $HOME 'PyForth Test'
$portable = Join-Path $root 'pyforth-2.4.0'
[Environment]::OSVersion.VersionString
python --version
Set-Location $root
foreach ($launcher in 'pyforth.py', 'pfsh.py') {
    python "$portable\$launcher" "$portable\review.fs" -e '3 fourth . cr' --no-repl
    python "$portable\$launcher" "$portable\reverse.fs" -e '5 ninefold . cr' --no-repl
}
~~~

Next, start each launcher from that parent directory and enter
`"./pyforth-2.4.0/review.fs" require 3 fourth . cr` at its Forth prompt.
Expect 81. This checks how interactive REQUIRE resolves the working directory.
Native Windows has limited shell support. Use WSL for POSIX job control.

## Historical portability notes

- **Ubuntu 3.9** — GitHub had no Python 3.9 build for Ubuntu 26.04.
  `.github/workflows/tests.yml` pins just that job to Ubuntu 24.04.
  A local Linux 3.9 run also exposed a zero-size pseudo-terminal.
  `test_terminal_job_control` in `regression/test_pfsh.py` now starts at
  24 rows by 80 columns before testing the editor resize.
- **Windows 3.13** — In `test_files_shell_and_require`, the backslash in
  `C:\Users` started a Unicode escape inside a quoted Forth string.
  `regression/test_pyforth.py` now uses `Path.as_posix()` for both filenames.
  Keep this convention when embedding paths in Forth source.
- **macOS 3.14** — GitHub cancelled the first attempt before any test ran
  because no hosted ARM64 runner was available. The
  [single-job retry](https://github.com/dgadams/pyforth/actions/runs/52869433299/job/163684984827)
  passed. If this recurs, check the job annotations and whether “Run tests”
  started before investigating the code.

A previous emulated
x86-64 Linux run returned status 127 instead of raising FileNotFoundError
for a missing executable. This also happened on 2.3.1. Check for a native
reproduction before changing pipeline handling.
