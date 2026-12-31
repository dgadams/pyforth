# PyForth roadmap: PFSH as a clean add-on

Draft · December 30, 2026

## Goal

Make `pfsh.py` a pure add-on to `pyforth.py` and reduce coupling inside both: no duplicated logic, no mention of PFSH in PyForth, and clear owners for state. Each dictionary entry is a `Word` object in `words`.

Project directory: `~/work/pyforth`

Preserve the saved library format and user-visible behavior except for the two explicit Phase 2 decisions below. Success means easier reading and fewer cross-dependencies. Line count may not drop much and could rise slightly.

## Sequence and stopping points

Keep the original phase numbers for cross-references. Follow the order below.

| Milestone | Phases | Review point |
|---|---|---|
| 1. Establish the baseline | 0 | Record behavior, known failures and performance. |
| 2. Consolidate metadata | 1 | Verify help, synonyms, categories and command routing. |
| 3. Make PyForth independent | 2 | Verify standalone operation and review compatibility changes. |
| 4. Document and prove the extension interface | 3, then 6 and 6A | Run the release checks and stop for review. |
| 5. Simplify persistence separately | 4, then reassess 5 | Compare saved bytes, error handling and execution speed. |

The PFSH project ends at milestone 4. Release it after review, independently of persistence work. Defer Phase 7. Revisit Phase 8 only if a concrete language or maintenance problem warrants it.

## Instructions for the AI doing the work

- Read `pyforth.py`, `pfsh.py`, `shell.fs`, any `pyforth.fs` and the `regression/` folder before editing. This plan was written from the two `.py` files only, so check its claims against the rest.
- Run `python3 pyforth.py --test` before any change and record the results. Run it again after each phase.
- Do one phase at a time, in small reviewable changes. Stop after each phase and report what changed and what failed.
- Keep `pyforth.py` as one file, with sections marked by comments.
- Keep Windows support, the pre-3.11 process group fallback and the existing code style.
- Keep the public methods usable from embedded Python: `define`, `define_immediate`, `lookup`, `execute_word`, `next_token`, `compile_literal` and `compile_call`.
- If tests or `shell.fs` contradict this plan, say so before working around it.

## Design rules

- `Word` (today `_Word`) describes one entry: name, action, doc, origin, kind, flags, cell, source and save-tracking data.
- Metadata belongs to the definition. Ordinary synonyms share the same `Word`. Rebinding a name leaves the old definition and its documentation intact.
- Keep `kind` independent of `origin`. For example, `cd` is a built-in and `pwd` is a colon definition in `shell.fs`. Both originate in the shell. A personal redefinition gets its own metadata.
- `Forth` owns the dictionary, stacks, compiler and core implementations. `Shell` owns shell implementations, aliases and the directory stack.
- Core words stay as `Forth` methods. Do not move them to a class that only calls back into `vm`.
- Add a class only when it takes over its own state and has a small interface.
- `_Cell` stays separate from `Word`, because variables can exist without a dictionary entry.
- The built-in table stays a shared recipe. Each interpreter builds its own `Word` objects.
- Do not merge PyForth’s tokenizer with PFSH’s `_tokens`. They parse different languages.

## Phase 0: baseline

1. Run the tests and note any existing failures.
2. Save the output of `words`, `words-in shell`, `words-in output`, `help` for several words (include `cd`, `pwd`, a synonym and a redefined word), `--help` for both programs and `--version`.
3. Keep a sample library written by `save-words` for comparison.
4. Extend existing coverage in `regression/test_pfsh.py`, especially `test_shell_vocabulary_is_isolated` and `test_standalone_interpreter`. Add focused tests for gaps. Use an isolated home directory and fixed terminal width for reproducible output.
5. Record a repeatable timing baseline for stack operations, a compiled loop and definition compilation. Keep the commands, Python version, inputs and spread across repeated runs.
6. Capture the Phase 2 exceptions before changing them. Test save protection on temporary copies of the programs and startup files, never on the real libraries.

## Phase 1: help and word metadata

1. Rename `_Word` to `Word`. Give it the fields `doc` and `origin`. Set `doc` on PyForth built-ins from the core table (now `CORE_VOCABULARY`), including `prompt` and `save-file` even though their kind becomes `value`.
2. Make `HELP` print `word.doc` when present. Keep the `DOCS` fallback for syntax words, which have no `Word` yet.
3. In `Shell`, set `doc` and `origin='shell'` on every name in `SHELL_DOCS`, including words defined in `shell.fs`. Do this after `shell.fs` loads and before the personal `shell.fs`.
4. Make categories a per-instance copy of `WORD_GROUPS`, and have `Shell` add `shell` to it.
5. Delete `Shell._show_help`, `Shell._words_in` and `_shell_words`.
6. Replace the other uses of `_shell_words`: use one `Shell._original_cd()` helper in command routing and completion. Check that the current binding exists and has `origin == 'shell'` and `name == 'cd'`. Keep the literal command-name check so synonyms do not acquire shorthand. Use an explicit ready flag in `feed_line`.

Verify baseline help and category output, including these cases.

- Run `synonym old-cd cd`, then `: cd 17 ;`. Check that `help old-cd` retains the original documentation and `help cd` shows the new source. Check routing and completion before and after redefinition.
- Redefine a shell word in personal `shell.fs`. Verify that its help describes the replacement.
- Create two shell instances and then a plain interpreter. Check that metadata and category changes stay local to one instance.

## Phase 2: remove PFSH knowledge from PyForth

1. Give `Forth` a class attribute for the program name, used by `main`, `--version` and help.
2. Let `Shell` supply its own help notes, including the `shell.fs` text now in `cli_help`.
3. Let each class list its protected library files. `Shell` extends the core list. Keep the configuration directory and loaded startup paths protected in both programs.
4. Move the `TestShellMode` mapping out of `_run_tests`, for example by finding the test module that defines the class.

### Two intentional compatibility changes to review before release

- Plain `pyforth.py --help` currently describes PFSH startup. Remove those lines from plain help and retain them in PFSH help.
- Plain PyForth currently rejects saves to the adjacent `shell.fs` even when it never loaded that file. Remove that filename-specific protection in plain PyForth. This permits appending to the bundled shell library if explicitly selected as a save destination and no other guard applies. PFSH must still reject it. Test both programs and document the change in the release notes.

Verify that `pyforth.py` runs alone, contains no PFSH-specific references and still supports targeted tests such as `--test TestShellMode` in the full checkout.

## Phase 3: tidy the boundary between the two files

1. Add a PyForth context manager that runs code on private data, return, loop and local stacks. Use it in `_forth_expression`. Preserve `new_name` and the existing `_cancel_input()` cleanup on success and failure. Keep the live dictionary and the shell’s one-result and balanced-return-stack checks. Test failed and incomplete expressions followed by a valid command.
2. Move the scroll-region handling in `_lend_display` into `Terminal`, so `Shell` no longer touches `_bar_row`.
3. Add one helper for the exit status expression used in `_run_child` and `pfsh.main`.
4. Share startup and error handling between `pfsh.main`’s `-c` path and `pyforth.main` where behavior is the same. The `-c` path does not load files or start a REPL.
5. List every private PyForth member that `Shell` still uses. Give the ones it needs a short documented interface.

Make stack isolation, display handling and CLI cleanup separate reviewable changes. Document how extensions register Python and Forth definitions, attach help, register categories, access the compiler and temporarily release the display. Prefer ordinary inheritance and small methods. Avoid a plugin loader or new class hierarchy.

Keep `_capture`, `_shell`, `repl`, `_setup_readline` and completion as overrides.

## Phase 6: narrow what Terminal reads

1. List the interpreter members that `Terminal` uses, and document them as what a host must provide.
2. Replace its direct lookup of the `prompt` word with a `prompt_template()` method on `Forth`.
3. Keep `Terminal` as a mixin unless composition is clearly simpler.

### Extension acceptance test

Write a small test extension independent of PFSH. Define one Python word and one Forth word that calls it, document both and register a category. Verify execution, `help`, `words-in` and isolation from a plain interpreter. Use only the documented interface, with no edits to the core or overrides of help and category handling.

## Phase 6A — Core vocabulary readability (complete)

Option C replaces `WORD_INFO` and its positional tuples with
`CORE_VOCABULARY`, a dictionary of frozen `WordSpec` instances. The help
string comes first. Supply `bind` and `group` by name only when needed.

```python
'dup': WordSpec(
    '( a -- a a ) Duplicate top stack item',
    bind=_stack(1, (0, 0)), group='stack'),
```

- Omit `bind` for parser syntax. Keep the existing factories for executable
  definitions. Each interpreter still constructs its own runtime `Word` objects.
- Omit `group` for uncategorized entries. Each specification supports one
  optional group. Of 234 entries, 83 have one group and 151 have none.
- Use named fields in help, group indexing, syntax discovery, dictionary
  construction and tests. Retain source checks for duplicate names and
  duplicate factories. Python consumers of the old table must migrate to
  `CORE_VOCABULARY[name].doc`, `.group` and `.bind`.
- Verified all 234 entries against Phase 6 for order, help, group and factory
  expression. All 269 tests passed and all 17 snapshots matched, including
  both saved libraries. The new layout grew pyforth.py from 3,260 to 3,650
  lines. The release review remains the stopping point.

## Release checks after Phase 6A

- All tests that passed at baseline still pass.
- Try interactively: status bar, resize, tab completion, history, a pipeline, a background job, `fg`, Ctrl+Z and Ctrl+C.
- Check `pfsh.py -c`, `--strict`, `--trace` and `$[ ... ]`.
- Report line counts before and after, behavior differences and anything left undone.

Compare Phase 0 snapshots and saved bytes. Explain any differences beyond the two Phase 2 changes and resolve regressions before release. Review the remaining private dependencies and the extension example. Stop here for release review.

## Separate project — persistence

Repeat the baseline and regression checks against the released interpreter before starting this project.

## Phase 4: a Library class for saving

`Library` owns the save-file format and what was last seen on disk. `Forth` still decides which words may be saved.

Sketch the interface before moving code. Trace a single save, a batch save and a conflict through it. Keep disk state, locking, conflict detection and replacement together in `Library`.

1. Make `tokenize` a module function, since it uses no interpreter state. Keep `Forth.tokenize` as a thin method.
2. Move `_read_library`, `_library_lock`, `_replace_library`, the record parsing in `_library_index` and the `_saved_files` cache into `Library`.
3. Give it a small interface: open and check a path, report saved and manually defined names, add a record, and write atomically.
4. Keep in `Forth`: the `SAVE-FILE` setting, destination protection, `_save_candidate`, the changed-word baseline and the printed message.

Done when saved files are byte-identical to the baseline and existing libraries, including unchained records, still load and save. Include successive saves, mixed manual and generated definitions, and files without a trailing newline. Conflict, symlink, hard link and read-only checks must behave as before.

## Phase 5: separate save tracking from execution (conditional)

After Phase 4, inspect definition startup, completion and cancellation. Proceed only if the tracker simplifies these paths and reduces the save logic required in ordinary execution.

Today `pop`, `_take`, `_rtop`, `parse_literal` and compiler methods write `_save_issue`, `_dependencies` or `_absent` directly.

1. Add a small `SaveTracker` that holds these three and the stack floors.
2. Give it named methods, such as `issue(reason)`, `uses(name, word)` and `expects_absent(name)`.
3. Create a fresh one for each definition and hand its results to the finished `Word`.

Repeat the Phase 0 benchmarks against the pre-tracker revision. Report timing differences and run-to-run variation. Rework or drop the tracker if it adds measurable overhead beyond normal variation or merely replaces assignments with scattered calls.

## Deferred work

## Phase 7: PFSH internals (optional)

1. Pass `_Jobs` the output and display functions it needs, not the whole `vm`. Let `Shell` set `status` from returned values.
2. Move the SIGCHLD handling that reads `_reading` into `Shell`.
3. Move completion logic into a `ShellCompleter` class that receives aliases, job numbers and word lookups.

Keep parsing and expansion as module functions. They already receive substitution as a callback.

## Phase 8: syntax words in the dictionary (optional)

Defer until a specific problem justifies changing the representation. Try this on a branch or a copy, and keep it only if the code is clearly simpler.

- Give syntax words `Word` entries with no action, and replace `SYNTAX`, `PARSE_SKIP` and possibly `syntax_aliases`.
- Check the parser, compiler, block matching, `SYNONYM` of `then`, `MARKER`, redefinition protection and save tracking.
