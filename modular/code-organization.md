# Modular Code Organization

This directory contains the active PyForth 3.0.0 implementation. The
launchers and portable Forth libraries stay at this level. Runtime
implementation is grouped in the `forth/` and `shell/` packages, each with a
small public facade. Installed commands are defined in the root
`pyproject.toml`.

## Directory layout

```text
modular/
  pyforth.py                 # executable and shared CLI
  pfsh.py                    # executable and PFSH command mode
  pyforth.fs  stdlib.fs  shell.fs  extras.fs  colors.fs
  code-organization.md
  forth/
    __init__.py              # public Forth and VERSION exports
    data/                    # installed pyforth.fs and stdlib.fs resources
    runtime.py               # Forth class and initialization
    input.py
    compiler.py
    execution.py
    parsing.py
    storage.py
    terminal.py
    words/
      __init__.py
      core.py                # Word, WordSpec, and CORE_VOCABULARY
      stack.py
      dictionary.py
      io.py
  shell/
    __init__.py              # public Shell and worker exports
    data/                    # installed shell.fs resource
    runtime.py               # Shell class and initialization
    session.py
    routing.py
    builtins.py
    process.py
    parser.py
    jobs.py
    words.py
```

`original/2.7.7/` at the repository root preserves the original two-script
sources and associated `.fs` libraries. The repository-root originals remain
as a compatibility copy. `docs`, `dist`, `examples`, and `regression` remain at the
repository root.

## Module responsibilities

| Module | Contents and interfaces |
| --- | --- |
| `pyforth.py` | Executable PyForth entry point and shared CLI: `main`, `cli_help`, `config_files`, and `cli_session`. PFSH uses this CLI too. |
| `pfsh.py` | Executable PFSH entry point. Parses PFSH flags, dispatches `-c`, and exports `_run_child` for worker startup. |
| `forth/__init__.py` | Public package facade exporting `Forth` and `VERSION`. |
| `forth/runtime.py` | `Forth` class metadata, initialization, and composition of the Forth method groups. |
| `forth/input.py` | Input buffering, Forth and Python block handling, and token dispatch. |
| `forth/compiler.py` | Word lookup, definition setup, compilation, operands, and control-block linking. |
| `forth/execution.py` | Token evaluation, calls, input recovery, and control-flow execution. |
| `forth/parsing.py` | Forth literal and source parsing, tokenization, markers, control signals, and embedded Python source checks. |
| `forth/storage.py` | Variable cells, `SaveTracker`, portable literal and record validation, and atomic `Library` writes. |
| `forth/terminal.py` | `Terminal`, readline setup, history, terminal output, prompt handling, and shared version metadata. |
| `forth/words/core.py` | `Word`, `WordSpec`, registration helpers, `CORE_VOCABULARY`, documentation, and parser vocabulary metadata. |
| `forth/words/stack.py` | Stack, arithmetic, base conversion, output, inspection, keyboard, and error word methods. |
| `forth/words/dictionary.py` | Save, defining, variable, execution-token, and list word methods. |
| `forth/words/io.py` | Argument, environment, source, file, shell-hook, and Python-interoperability word methods. |
| `shell/__init__.py` | Public facade exporting `Shell`, `_exit_status`, and `_run_child`. |
| `shell/runtime.py` | `Shell` class metadata, initialization, and composition of the shell method groups. |
| `shell/session.py` | Directory stack, history, terminal hooks, and command completion. |
| `shell/routing.py` | Interactive input routing, command dispatch, substitution, and stage expansion. |
| `shell/builtins.py` | Native handlers for builtins such as `cd`, `jobs`, `alias`, and `source`. |
| `shell/process.py` | Native pipeline setup, process launch, output capture, and job tracking. |
| `shell/parser.py` | Shell tokenization, command records, parsing, expansion, redirects, executable lookup, and path completion. |
| `shell/jobs.py` | Process-group state, foreground terminal handoff, and the job table. |
| `shell/words.py` | Shell word specifications and `SHELL_DOCS`; `shell.fs` supplies Forth definitions layered on them. |
| `pyforth.fs` | Bundled aliases and compatibility definitions; requires `stdlib.fs`. |
| `stdlib.fs` | Utility words shared by PyForth and PFSH. |
| `shell.fs` | Forth definitions that compose the native operations supplied by `Shell`. |
| `extras.fs`, `colors.fs` | Optional libraries, available through `REQUIRE`; neither loads automatically. |

The Forth word groups contain actual vocabulary implementations mixed into
`Forth`, plus supporting VM methods. `input.py`, `compiler.py`, and
`execution.py` are language-engine code. This is why only the stack,
dictionary, and IO groups live under `forth/words/`.

The shell has the same separation: `builtins.py` and `process.py` implement
native shell operations, while `session.py` and `routing.py` manage
interaction and dispatch. Parsing and job control support those groups.

## Package relationships

```mermaid
flowchart TD
    PW[pyforth.py<br/>shared CLI] --> F[Forth facade]
    F --> FR[forth/runtime.py]
    FR --> FI[forth/input.py]
    FR --> FC[forth/compiler.py]
    FR --> FE[forth/execution.py]
    FR --> FS[forth/words/stack.py]
    FR --> FD[forth/words/dictionary.py]
    FR --> FW[forth/words/io.py]
    FR --> FT[forth/terminal.py]
    FI --> FP[forth/parsing.py]
    FC --> FCW[forth/words/core.py]
    FD --> FST[forth/storage.py]
    PF[pfsh.py] --> S[Shell facade]
    PF --> PW
    S --> SR[shell/runtime.py]
    SR --> SS[shell/session.py]
    SR --> SX[shell/routing.py]
    SR --> SB[shell/builtins.py]
    SR --> SP[shell/process.py]
    SR --> SPA[shell/parser.py]
    SR --> SJ[shell/jobs.py]
    SR --> SW[shell/words.py]
    PW --> LIB[pyforth.fs -> stdlib.fs]
    S --> SL[shell.fs]
```

Imports inside the packages are package-relative. The two launchers import
their public facades. This keeps module names scoped to the Forth and Shell
packages while retaining simple launcher commands.

## PyForth execution

1. Running `pyforth.py` calls the CLI `main()`.
2. `main()` applies platform text settings, parses options, and opens a
   `cli_session` for `Forth`.
3. `Forth.__init__` builds stacks, state, and bindings from
   `CORE_VOCABULARY`. Its parser, compiler, execution, word, and IO methods
   come from the method groups mixed into the public class.
4. Startup file discovery loads the bundled `pyforth.fs`, then
   `~/.config/pyforth/pyforth.fs`, when present. The bundled file requires
   `stdlib.fs`. The interpreter records a startup baseline before user input.
5. CLI files and expressions run through the same input and execution path.
   Piped input is consumed when appropriate; terminal sessions enter the
   `Terminal` REPL.

`-e` feeds an expression through the normal stream loader. File arguments
load in order. `-` reads explicit source from stdin. `--script` passes the
remaining arguments to a script and exits without entering the REPL. Help and
version return before VM construction.

## PFSH execution

`pfsh.py` reads leading `--strict` and `--trace` flags. Without `-c`, it calls
the shared PyForth CLI with `Shell` as the interpreter. Shell construction
initializes the Forth VM and PyForth startup files, installs the native shell
word bindings, loads bundled `shell.fs`, and then loads the optional
`~/.config/pyforth/shell.fs` for startup sessions.

With `-c COMMAND`, PFSH creates a shell through `cli_session`. On POSIX,
`shell/parser.py` parses supported command syntax and the routing and process
groups run it. Unsupported syntax can use the system shell unless `--strict`
rejects the fallback. The command mode exits with its shell-style status.

Some commands launch a worker with serialized state in `_PFSH_CHILD`. The
worker imports `pfsh._run_child`, restores the session state, runs one
command, and exits without reloading user startup files. It adds the package
directory to `sys.path`, so package imports resolve in portable and installed
environments.

## Bundled file resolution

| Program | Automatic bundled files | Optional user file |
| --- | --- | --- |
| PyForth | `pyforth.fs`, which requires `stdlib.fs` | `~/.config/pyforth/pyforth.fs` |
| PFSH | PyForth files, then `shell.fs` | `~/.config/pyforth/shell.fs` |

The portable folder keeps launchers and `.fs` files together at its root.
Installed packages use matching copies in `forth/data/` and `shell/data/`.
Nested `REQUIRE` loads resolve relative to the active source file. `extras.fs`
and `colors.fs` remain opt-in.

## Regression and verification

The regression suite remains in the repository-root `regression/` directory.
Run it from the modular directory:

```sh
python3 -m unittest discover -s ../regression
```

The suite runs against the modular packages and reported 343 passing tests.
The root builder uses the same modules for the standalone folder and ZIP.
`python3 -m pip install .` installs `pyforth` and `pfsh` console commands.

Quick launcher checks from the repository root:

```sh
python3 modular/pyforth.py --version
python3 modular/pyforth.py -e '2 3 + . cr' --no-repl
python3 modular/pfsh.py --version
python3 modular/pfsh.py -c 'printf ok'
```
