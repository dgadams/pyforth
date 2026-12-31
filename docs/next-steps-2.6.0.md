# PyForth restart after 2.6.0

Prepared December 30 for December 31, 2026. Work in `~/work/pyforth`.
This replaces the planning advice in the local 2.4.0 handoff. Keep that file
for historical detail. The owner handles pushes unless explicitly delegated.
No new version, release or implementation has been authorized.

## Start here tomorrow

**Recommendation — proceed with two small job-control changes if approved.
Defer the completion class.** The first task is to capture current behavior
with focused tests. No product defect requires a rushed change.

At review, HEAD, local origin/main and the annotated v2.6.0 tag resolved to
`12be10a0668e03e76cb0a262ff7389dc49342edc`. Both launchers reported 2.6.0.
The full suite passed all 279 tests on macOS, and the generated index and
whitespace checks passed. The [main run](https://github.com/dgadams/pyforth/actions/runs/52906945340)
and [tag run](https://github.com/dgadams/pyforth/actions/runs/52907200032)
each passed all nine jobs, including Windows.

**Preserve the working tree.** The tracked roadmap was already deleted
locally when this review began. The review used the released copy. Leave
the deletion alone until its intent is known. This new handoff is untracked.
Only the old `docs/next-steps.md` is ignored by name. Stage files explicitly.

~~~sh
cd ~/work/pyforth
git status -sb
git log -1 --oneline --decorate
git rev-parse HEAD origin/main 'v2.6.0^{}'
git show 'v2.6.0:docs/PyForth roadmap PFSH as a clean add-on.md' | sed -n '/^## Phase 7/,$p'
python3 pyforth.py --version
python3 pfsh.py --version
python3 pyforth.py --test
~~~

Read `pfsh.py`, `shell.fs`, the Terminal REPL in `pyforth.py`,
`docs/extensions.md` and `regression/test_pfsh.py`. Keep the first change
confined to PFSH and tests where possible. Preserve Windows support and
the pre-3.11 process-group fallback. Review each step before continuing.

## Phase 7 decision

### 7A — Move the child notification handler to Shell first

`_Jobs.child_changed` currently reads and writes `vm._reading`. Shell already
installs SIGCHLD in `repl` and calls the handler before reading a line.
Moving those two call sites together removes the job manager's dependency
on REPL state. Shell still needs the inherited flag. Update the private
dependency inventory in `docs/extensions.md` accordingly.

- Keep handler installation POSIX-only and restore the previous handler in
  `finally`. Preserve the pre-read refresh and the guard against reentry.
- Refresh only while waiting for input. Temporarily clear `_reading` and
  restore it even if refresh raises. During command execution the foreground
  wait owns child collection. An unguarded refresh could consume its event.
- Before changing code, test idle versus executing, nested notification,
  refresh failure and handler restoration on REPL exit. Use mocks for
  deterministic cases, then repeat the controlling-terminal test.
- Stop after 7A if the guard or terminal ownership becomes harder to follow.

### 7B — Remove the interpreter reference from _Jobs

`_Jobs` has real state worth isolating. Keep the job table, latest number,
process groups, refresh, wait, signalling and cleanup there. Pass only the
output function and display context manager needed by `show` and `wait`.
Have `result(job)` return a number. Shell must set the visible status.
Exercise the manager with fake jobs and callbacks without constructing Forth.

**Trace each caller before removing the current status assignment.**

| Path | Behavior to preserve |
| --- | --- |
| Forth `wait` and `fg` in `_install_words` | Push the result and set `$?`. Test both after a nonzero exit. |
| Native commands in `_job_command` | Preserve numbered and default jobs, % notation and bare `wait` returning zero. The built-in dispatcher assigns status. |
| Foreground pipeline in `_run_stages` | Assign status before returning. `_launch` does not assign the returned foreground result. This is the easiest regression to miss. |
| Background launch | Return the job number, set status to zero and maintain `$!`. Never treat the job number as an exit code. |
| Signals and stopped jobs | Keep negative signal results internally, stopped status as 128 plus signal, and CLI conversion in `_exit_status`. Keep stopped jobs available and remove completed jobs after collection. |

Preserve output order, redirection, display restoration, foreground handoff,
SIGCONT only for stopped jobs and SIGHUP cleanup. Avoid adding a broad
adapter just to hide the interpreter. Leave remaining table access alone
unless a specific operation needs encapsulation.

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

## Deferred to the next version — named Python words

Consider `py: name` through `;py` for a reusable Forth word written in Python.
Keep bare `py:` blocks executing immediately. A named block would compile
when defined and run only when the word is called.

Design `SAVE-WORD` and `SAVE-WORDS` to preserve the complete named block in
an `.fs` file. Decide how to handle imports and references to session-only
Python names. Verify `SEE`, redefinition, `CHANGED`, and fresh-session reload
in both PyForth and PFSH. Keep this feature out of the current fixes.

## Carryovers from the earlier handoff

Keep these separate from Phase 7. The Node warning was observed during
2.4.0 work. Confirm it on a current run before scheduling changes.

1. Schedule a separate CI maintenance change for the Node.js 20 warning
   from `actions/checkout@v4` and `actions/setup-python@v5`. Review supported
   versions and verify all nine jobs, including Ubuntu 24.04 with Python 3.9.
2. Use a disposable library for a week of edits. Try repeated saves, manual
   edits, switching destinations and interrupted writes. Prioritize lost
   source, changed behavior after reload and stale pending lists. Add a
   failing regression for each reproducible issue before fixing it.
3. Consider a read-only startup diagnostic if configuration questions persist.
   Show the working directory, resolved startup paths, symlinks and which
   files ran. It should remain usable with a broken personal startup file.
4. If users need to save more than named colon definitions, start with
   immutable constants. Decide what to do with dependencies and distinguish
   declarations from mutable snapshots before expanding the format.
   Avoid serializing arbitrary Python objects.

### Historical portability notes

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
