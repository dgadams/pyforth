# PyForth 2.7.0 development handoff

**Next session · implement the complete 2.7.0 scope in `~/work/pyforth`.**
Deliver named Python words, saving and reloading those words **and literal
constants**, mixed libraries, regression tests, documentation and a verified
portable release candidate. Treat the stages below as checkpoints within one
session. Continue through packaging after each green checkpoint. If a defect
blocks a stage, preserve the failing example and record what remains.

This is a plan. The examples below describe proposed behavior. Keep
`docs/next-steps-2.6.0.md` as the historical handoff. The owner normally
handles pushes through GitHub Desktop. Leave the release tag, push and
publication for explicit approval after review.

## Starting point

The published annotated tag `v2.6.1` resolves to `192e668`. Both local
launchers passed 302 tests. [Run 34](https://github.com/dgadams/pyforth/actions/runs/52989758978)
passed all nine jobs on that commit. The release includes the Word refactor,
7A and 7B, interrupted-save recovery, the macOS shutdown fix and Actions v7.
Do not repeat those projects. The earlier library review exercised seven
successive edit cycles, not seven calendar days.

~~~sh
cd ~/work/pyforth
git status -sb
git log -1 --oneline --decorate
git rev-parse 'v2.6.1^{}'
python3 pyforth.py --test
python3 pfsh.py --test
~~~

Check for intervening work. Preserve unrelated edits and stage files
explicitly. Use temporary homes and library paths. Never exercise saves
against personal configuration, real user libraries or earlier distributions.
Read `docs/extensions.md`, `docs/README.md` and the saving and Python lessons.
Keep the documented embedding API and Python 3.9 compatibility.

## Acceptance example

Start in an empty disposable directory with either launcher. Enter the lines
in order. The Python body runs only when the word is called.

~~~forth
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
changed
save-words
changed
save-words
~~~

Expect 25 and 50. The first CHANGED lists square, scale-factor, sum-squares
and scaled-sum in order. The first save writes four records. The second
CHANGED is empty and the second save writes zero words without changing any
bytes. Repeat separately with SAVE-WORD in dependency order.

Start the other launcher in the same directory. Load only trusted files.

~~~forth
"./math.fs" require
"./math.fs" to save-file
checkpoint
see square
help scale-factor
6 8 scaled-sum . cr
: next-result scaled-sum 1 + ;
changed
save-words
~~~

Expect the original Python block, the constant declaration, 200 and only
next-result pending. Save one record. In a third fresh session require the
same file and check that `6 8 next-result .` prints 201. Reverse the launcher
order. Verify loading alone leaves the data stack unchanged.

## Implementation sequence for the next session

### A. Parse, compile and execute named Python words

Start with failing tests in `regression/test_pyforth.py`. Implement in
`pyforth.py`. Keep the existing bare PY: behavior intact.

- Accept a standalone `py:` or `py: name` header at top level. Apply the
  same case normalization and reserved-name rules as Forth. Reject extra
  tokens and headers inside a definition, paused compilation or open block.
  End on a line whose stripped text is `;py`, using existing case rules.
- Preserve the original header, indentation, blank lines, comments and
  terminator. Compile a dedented copy once at the terminator. Include file,
  word and useful source line information in errors. Do not execute the
  named body during registration, inspection, saving or reload.
- Bare blocks still execute at the terminator in the shared Python namespace.
  A named call gets a fresh dictionary seeded from the current VM namespace,
  used for both globals and locals. Provide `vm`, `stack`, `vars`, `push`
  and `pop`. Use `push` for results. Assignments and imports stay local.
  Mutations to referenced objects remain visible. This is trusted Python,
  with no sandbox or automatic rollback of side effects.
- Bind through the existing Word path only after successful compilation.
  Clear all collection state on syntax failure, Ctrl+C, cancellation and
  unexpected EOF. Preserve any prior definition and pending list. Check
  recovery via feed_line, load_stream, REQUIRE and interactive input.
- Confirm PFSH keeps the entire block in Python mode. Cover shell-looking
  lines in multiline strings, completion and routing after the terminator.
  Keep the implementation in the interpreter unless a routing test fails.

**Pass when** a side-effect counter increments once per call, nested functions
see call-local names, repeated calls and separate VMs are isolated, syntax
errors leave old bindings usable and runtime exceptions allow the next word
to run. Until stage E, reject saves of new kinds deliberately.

### B. Integrate dictionary behavior and source inspection

- Use a distinct Word kind such as `python`. Keep the compiled action separate
  from `source_text`. Word.source currently represents Forth display content.
  Teach SEE and HELP to display Python source without formatting it as a colon
  definition. Preserve synonym and detached-alias behavior.
- Exercise WORDS, completion, tick, EXECUTE, SYNONYM, MARKER, CHECKPOINT,
  CHANGED and redefinition. Existing compiled calls and execution tokens
  retain their original targets. Recompiled callers use the replacement.
- Reject IMMEDIATE on named Python words for 2.7.0. Never append text to
  `;py` or accidentally mark an earlier colon word immediate. Keep ordinary
  colon IMMEDIATE behavior and bare Python blocks compatible.
- Initialize save metadata for each eligible definition. Today SaveTracker
  supplies dependencies, absent names, save_issue and a nonempty context
  digest for colon words. Do not assume plain Word objects have these.
  Preserve the existing colon fingerprint and record layout.

**Pass when** a Forth caller of a Python word follows normal early binding,
source inspection has no effects and rejected definitions do not dirty the
dictionary.

### C. Validate portability of Python source before saving

Use a separate Python scope checker alongside the existing Forth SaveTracker.
Analyze source without running the body or importing its dependencies.
Use standard-library AST and symbol-table facilities available on Python 3.9.
Test on each supported Python version because scope details vary.

| Reference | Proposed save policy |
| --- | --- |
| Five VM bindings, unshadowed builtins, local variables | Allow |
| In-block imports, aliases and self-contained nested functions | Allow. Dependencies must exist on the receiving machine |
| Session-only globals, helper functions, shadowed builtins | Reject with word, offending name and source location |
| Preloaded math or os used without an import | Require an explicit in-block import |
| Dynamic namespace access or untracked Forth calls | Reject detectable uses such as globals(), eval(), exec() or vm.execute_word() |

Check nested scopes, comprehensions, shadowing, reads before assignment,
conditional imports and aliases. Reject ambiguous cases conservatively.
Recheck session-dependent assumptions at save time. Preserve interactive
execution even when a word is ineligible for saving. Suggest an explicit
import or a Forth wrapper for dictionary dependencies. Do not claim that
static analysis proves portability or makes untrusted code safe.

**Pass when** a local math import round-trips, a nested reference to a
session-only multiplier fails before writing and a rejected batch leaves
both bytes and pending names intact. No pickled objects, bytecode or captured
Python namespace belongs in an .fs file.

### D. Save literal constants in 2.7.0

**Include this in the release.** Use declaration-based persistence. The
proposed boundary is one directly executed, top-level literal followed by
the core CONSTANT and a valid name. Preserve ordinary execution for all
other constants. Limit the first implementation to a single source line
with an unambiguous literal and name. Capture only that declaration even
when the line contains other commands.

~~~forth
42 constant answer
-7 constant offset
$ff constant byte-mask
3.14159 constant pi-approx
"hello world" constant greeting
true constant enabled
none constant missing-value
~~~

- Allow exact built-in integers, finite floats, strings, booleans and None
  where the original Forth literal round-trips with the same type and value.
  Include false, zero, signed zero, escaped quotes and Unicode in tests.
  Use the usual decimal reload environment. Require an explicit numeric
  prefix for integers entered in a nondecimal base. Never change BASE as
  a side effect of loading a library.
- Today `_constant` pops a value and keeps `repr(val)` for display. Capture
  literal provenance in the source interpreter and invocation path before
  it is lost. Verify that the token actually executed as a literal, the
  binding was the core CONSTANT, and the literal supplied the consumed
  value. Keep token spans and provenance local to that execution. Clear
  them on intervening operations or cancellation. Comparing equal values,
  looking at the previous token alone or evaluating repr is insufficient.
- Keep source for SEE, HELP, fingerprinting and reload. Use the original
  quoted Forth spelling, including escapes. Treat literal constants as
  source-backed leaves. A colon caller records the constant binding and
  must pass the same order, identity and redefinition checks as other words.
- Reject saving computed expressions such as `6 7 * constant answer`,
  earlier stack values, generated definitions and unsupported objects.
  No mutable lists or dictionaries, nonfinite floats, Python objects,
  VARIABLE, VALUE, DEFER or snapshot serialization. Report the offending
  word and suggest a direct literal declaration. Do not break their existing
  interactive behavior.
- Update `TestSaving.test_invalid_batch_leaves_everything_pending`. Its
  current `2 constant k` rejection becomes a positive save/reload case.
  Substitute an unsupported computed constant for the negative batch case.
  Retain the tests for maker words and aliases. Check help text, examples
  and any assertions that still say only colon definitions can be saved.

**Pass when** supported constants survive a fresh process with correct
types and no stack residue. Redefine a constant after saving its caller.
The old caller must keep the original value after reload. A newly compiled
caller must use the new value. Reject a pending caller bound to an unsaved
older definition. Repeat this test for a named Python word.

### E. Integrate mixed libraries and conflict recovery

- Extend `Forth._save_candidate` with explicit eligibility for supported
  colon, named Python and literal constant definitions. Anonymous blocks,
  arbitrary registered callables and unsupported kinds remain ineligible.
  Share dependency checks, batch validation and the existing atomic writer.
- Keep the current record envelope, line count, context, source fingerprint
  and history chain. Include each complete declaration in the fingerprint.
  Supply a valid nonempty context field for leaf records. Retain support for
  legacy unchained and 2.6.x records. Confirm unchanged colon records remain
  byte-identical after a no-op save.
- Update `Library._index` to identify managed declaration kinds and names,
  verify one complete declaration per record and reject truncation,
  mismatched delimiters, reordered records and edited source. Parse without
  executing destination contents. Share header and literal rules where useful.
- For handwritten files, recognize named Python headers and constants as
  occupied names. Skip both bare and named Python bodies through their
  standalone terminator. Python comments or strings containing `: fake ;`,
  `constant x` or a record-looking line must not affect the Forth index.
  Reject an unclosed Python block before appending anything.
- Validate all pending names before writing. Keep source order, manual
  name protection, duplicate suppression, external change detection,
  interrupted-save recovery and startup-path restrictions. Verify empty,
  incomplete and failed batches preserve the pending list and file bytes.
  Never silently copy or clear unrelated pending definitions on a switch.
- Existing 2.6.x libraries must load and accept new records under 2.7.0.
  Advise users to keep a backup before extending a shared library. Require
  2.7.0 for managed libraries containing either new record kind. Older
  interpreters might execute ordinary constant source but their indexer
  expects colon records. Do not promise backward writing by 2.6.x.

**Pass when** the acceptance example works in both directions through real
CLI processes. Test SAVE-WORD out of order, SAVE-WORDS with a bad final
member, repeated REQUIRE, manual conflicts, paths with spaces, destination
changes and interrupted writes before and after publication. Use a genuine
2.6.1 fixture from the tag plus an older unchained fixture. Confirm a failed
retry after an external edit preserves the user's bytes.

### F. Documentation, packaging and release candidate

1. Update the vocabulary descriptions in `pyforth.py`, README, CHANGELOG,
   migration notes, extension guidance and lessons under `docs/content/`.
   Include bare versus named Python, trusted source, explicit imports,
   literal constants, mixed saves, version limits and useful failure examples.
   Add a runnable mixed example under `examples/`. Test the printed walkthrough
   across fresh sessions, following `TestReference.test_saving_walkthrough`.
2. Keep `pyforth.py` as the shared version source. Bump to 2.7.0 during
   release preparation. Run the repository builder, review the generated
   manual visually and verify vocabulary, word index, README page links and
   source bundle. Check that code examples and headings still fit.
3. Run both suites after each stage. Run the full release checks below on
   macOS. Record the interpreter versions, pass and skip counts, failures
   and any outstanding hosted checks. Do not hard-code a future test count.
4. Make focused local commits for coherent, passing milestones. Include
   generated changes where required. End with the verified release candidate,
   a clean accounting of unrelated files and a concise report for review.

~~~sh
./docs/build-reference.sh
python3 pyforth.py --version
python3 pfsh.py --version
python3 pyforth.py --test
python3 pfsh.py --test
python3 -m unittest discover -s regression -q
python3 pyforth.py --script examples/compiler.fs
python3 pfsh.py --script examples/compiler.fs
python3 pfsh.py --strict --trace -c 'printf blue | tr a-z A-Z'
python3 docs/manual.py --check-index
tail -n +1 pyforth.py pfsh.py pyforth.fs stdlib.fs shell.fs extras.fs colors.fs | cmp - docs/pyforth_sources.txt
git diff --check
git diff --cached --check
python3 tools/make_portable.py --output "$(mktemp -d)"
~~~

Expect both launchers to report 2.7.0, compiler outputs 7200, 2 and 512,
and BLUE with a pipeline trace on stderr. Run discovery with local Python
3.11, 3.13 and 3.14 where available. Repeat controlling-terminal tests for
completion, history, resize, pipelines, suspend, resume, Ctrl+C and prompt
recovery. Preserve 24 × 80 PTY initialization and the older process-group
fallback. Confirm the interrupted-save and macOS cleanup regressions pass.

Extract the fresh ZIP under a path containing spaces, verify its contents
and run both packaged launchers outside the checkout. Repeat the mixed
library walkthrough. Build the final ignored `dist/pyforth-2.7.0.zip` with
`python3 tools/make_portable.py` and record its SHA-256. Preserve prior builds.

**Release review after the owner pushes.** Match the remote SHA and verify
the Run tests step for each job. Keep checkout and setup-python v7, read-only
permissions and the existing matrix. Ubuntu latest runs 3.11–3.14, Ubuntu
24.04 runs 3.9, macOS latest runs 3.11, 3.13 and 3.14, and Windows runs 3.13.
Distinguish runner cancellations from test failures. Report unexecuted jobs
explicitly. After approval, tag the tested commit with annotated v2.7.0,
verify the remote tag and tag run, prepare a draft with compatibility notes
and ZIP, then verify the public download against the checksum after publication.

## After 2.7.0

| Order | Work | Evidence and completion criteria |
| --- | --- | --- |
| 1 · 2.7.x reliability | Use disposable mixed libraries over a real week. Alternate launchers, edit externally, move destinations, interrupt saves and reload in fresh processes. | Compare source, execution results and CHANGED after each session. Capture every reproducible discrepancy in a regression test. Prioritize data loss and changed behavior. |
| 2 · Portability review | Collect examples of rejected Python scopes and computed constants. Check for accidental acceptance of session-only dependencies. | Relax a rule only with a reproducible portable example, explicit dependency semantics and round-trip tests. Keep mutable snapshots and arbitrary object serialization excluded. |
| 3 · Startup diagnostics | If recurring configuration questions warrant it, prototype a read-only startup report for both launchers. | Show working directory, resolved paths, symlinks, load order and skipped files. Separate a dry inspection from an actual load trace. Test missing, duplicate and broken personal startup files without modifying them. |
| 4 · Completion | Revisit 7C only if named-word completion adds substantial complexity. First extract a pure rule with independent tests. | Preserve readline position, quoting, aliases, environment, job numbers, Forth precedence and original cd identity. Introduce a class only if it owns useful state. |
| 5 · Dictionary syntax | Keep Phase 8 optional. If a concrete parser problem emerges, prototype syntax entries on an isolated branch. | Compare complexity against SYNTAX, PARSE_SKIP and syntax aliases. Cover nested blocks, SYNONYM of THEN, MARKER, protected names and save tracking. Keep the prototype only if simpler. |

Review Python support and hosted runner availability separately from language
changes. Retain the nine jobs until an explicit support decision. Update this
handoff after the release with the final commit, tag, CI links, portable
checksum and any unresolved issues before choosing the next feature cycle.
