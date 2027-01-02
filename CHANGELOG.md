# Changelog

## 3.0.1

PyForth 3.0.1 fixes Windows startup and regression coverage for the modular
package layout.

### Fixes

- Make POSIX terminal-mode support optional so PFSH starts on Windows.
- Expose the copied Forth package to the Windows subprocess configuration test.

### Compatibility

No Forth vocabulary or PFSH command interface changes. POSIX job control still
uses terminal modes where available.

### Verification

All 343 regression tests pass. GitHub's eight-job test matrix passes, including
Windows. The portable folder and ZIP were rebuilt and PFSH `-c` mode was
verified.

## 3.0.0

PyForth 3.0.0 reorganizes the interpreter and PFSH into focused Python
modules while preserving the Forth language and shell interfaces.

### Improvements

- Split the interpreter into parsing, compiler, execution, storage, terminal,
  and vocabulary modules, and split PFSH into session, routing, process,
  parser, job, and built-in modules.
- Add `pyproject.toml` console commands so installed users can run `pyforth`
  and `pfsh` directly.
- Include the complete module tree and bundled Forth libraries in the
  portable folder and ZIP.
- Preserve the 2.7.7 source files and libraries under `original/2.7.7/`.
- Document package installation, portable use, aliases, startup order, and
  the release package in the README and reference manual.

### Compatibility

The Forth vocabulary and PFSH command interfaces remain compatible. Python
imports for the split internals now live in the `forth` and `shell` packages.

### Verification

All 343 regression tests pass against the modular implementation. The Markdown
and PDF references, wheel, and portable folder and ZIP were rebuilt. Installed
`pyforth` and `pfsh` commands and PFSH `-c` mode were verified.

## 2.7.7

PyForth 2.7.7 adds practical Python-backed examples and makes PFSH's command
plan easier to follow.

### Improvements

- Add `examples/py-tools.fs` with standard-library tools for JSON, collections,
  statistics, paths and HTTP, plus optional serial-port words.
- Add a runnable Python tools demo and document the examples, stack effects,
  optional dependency and safe use of the HTTP server.
- Represent PFSH parsed commands, redirects and command groups with named
  records while keeping the existing tokenizer and shell fallback behavior.
- Reduce repeated built-in word-binding wrappers and clarify the Forth/PFSH
  subclass boundary.

### Compatibility

No intended Forth language or shell behavior changed.

### Verification

All 343 regression tests pass. Both reference editions and the portable package
were rebuilt for this release.

## 2.7.6

PyForth 2.7.6 updates the Python extension guide and ships the language
reference in Markdown and PDF formats.

### Improvements

- Rewrite the Extensions guide with clearer Python block, embedding and
  compiler callback instructions, plus examples of interpreter internals.
- Add matching contents, topic and word navigation to the Markdown reference.
- Include both reference formats in portable packages and release assets.
- Run documented Python and Forth extension examples in the regression suite.

### Compatibility

No intended language or command behavior changed.

### Verification

All 343 regression tests pass. Both reference formats build, and the portable
package includes the PDF and Markdown references.

## 2.7.5

PyForth 2.7.5 is a maintenance release focused on clearer internals and a more navigable reference.

### Improvements

- Split Python block input and terminal prompt handling into smaller helpers.
- Split token validation and source-span recording into focused tokenizer helpers.
- Place Extensions before the Word reference and keep subsections together when they fit on a page.
- Add a Python extension reference with stack, variable and interpreter-version examples.
- Regenerate the PDF, vocabulary index and README page links.

### Compatibility

No intended language or command behavior changed.

### Verification

The full regression suite passes with 342 tests. The reference index check and PDF build pass.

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
