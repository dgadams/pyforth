# PyForth and PFSH 2.2.0 — maintenance handoff

## Start the next chat here

> Work in `~/work/pyforth`. Read `docs/next-steps.md` and check `git status -sb`,
> `git log -1 --oneline --decorate` and both launchers’ `--version` output.
> Keep the current release stable. We are taking a break from upgrades.
> Please investigate only the issue I describe below. Reproduce it first,
> add a regression test and make the smallest useful fix. If there is no
> reported issue, summarize the current state and stop. Do not bump the
> version, redesign the shell, commit, tag or push unless I ask.
>
> Issue, if any — [paste command, expected behavior, actual output, operating
> system and Python version].

## Current baseline

The working release is **2.2.0**, based on `2.1.0` (`559ec95`). Check Git
rather than assuming anything about release tags, the staging area or origin.
The release workflow is local review, explicit approval for commit and tag,
then a manual push by the owner. Keep historical copies such as
`pyforth_0.16.0.py` out of release packages. Leave unrelated edits alone.

- `pyforth.py` is the standalone interpreter and shared runtime. `stdlib.fs`
  and `pyforth.fs` provide the default configuration. `extras.fs` is optional.
- `pfsh.py` is the only shell launcher. It subclasses the interpreter and
  loads `shell.fs`, a pure Forth library. Do not restore `pyforth.py --shell`.
- Shared settings go in `~/.config/pyforth/pyforth.fs`. PFSH then reads
  `~/.config/pyforth/shell.fs`. Both support `prompt`. The default vocabularies
  have 259 and 283 names respectively.
- Prioritize macOS and Linux. WSL is the recommended Windows environment
  for full PFSH behavior. Native Windows retains plain PyForth and limited
  cmd.exe execution. It is not a current development priority.

## Behavior worth protecting

Forth wins at the prompt. Automatic executable detection is interactive
only. In scripts use `$ ` for PFSH and `$$ ` for a child system shell.
Keep loops, conditionals and definitions in Forth. Keep `system`, `sh`,
`sh?` and `sh>` compatible. Native pipelines, redirection, aliases, directory
changes, history, completion and job control belong in PFSH.

- `$[12 square]` reads live definitions using private stacks. It can still
  change shared values and execute code. Require one result.
- `$(...)` captures simple programs directly. Isolated PFSH workers handle
  complex substitutions and background chains. They do not inherit the
  live Forth dictionary. A chain has one job number and process group.
- Inside commands, `$$` is the process ID and `$!` is a job number.
  `$ kill 1` targets job 1. `$$ kill PID` targets a system process.
- **Review old scripts before running them.** `$ exit` ends PFSH and
  `$ exec` replaces it. Use `$$` for child-only effects. `source` loads Forth.
- `--strict` disables automatic fallback, not explicit shell access.
  `--trace` executes commands and can disclose expanded arguments.
  Neither flag makes untrusted input safe.

## Maintenance checks

Run from the repository root on macOS and Linux when behavior changes.
Use a disposable working directory for examples that create files.

~~~sh
python3 pyforth.py --version
python3 pfsh.py --version
python3 -m unittest discover -s regression -q
python3 pfsh.py --strict --trace -c 'printf blue | tr a-z A-Z'
python3 docs/build_reference.py --check-index
git diff --check
git diff --cached --check
~~~

The trace example should print `BLUE` on stdout and a pipeline route on
stderr. Terminal tests need a working PTY. Check Tab, history search,
Ctrl+C, Ctrl+Z and foreground recovery manually when a terminal issue is
reported. Record the OS, Python version and readline backend.

Tests live in `regression/test_pyforth.py` and `regression/test_pfsh.py`.
Edit reference sources in `docs/content/`. Run `./build-reference.sh` after
documentation or vocabulary changes. Review the generated PDF, word index
and vocabulary together. See [README](../README.md),
[migration notes](migration.md) and [changelog](../CHANGELOG.md).

## During the pause

1. Use the release normally. Collect concrete problems with minimal examples.
2. Prioritize data loss, incorrect command routing, terminal recovery and
   regressions in existing Forth programs. Avoid speculative rewrites.
3. If issues accumulate, review them together before deciding whether a
   maintenance release is warranted. There is no scheduled next version.
