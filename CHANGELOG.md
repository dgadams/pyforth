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
