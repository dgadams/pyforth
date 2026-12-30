# PyForth documentation

- [Language reference (PDF)](pyforth-reference.pdf)
- [Migration notes](migration.md)
- [Release notes](../CHANGELOG.md)

Run the commands below from the repository root. Only the manual build
requires ReportLab. The interpreter and test suite use the standard library.

## Creating a portable copy

Run `python3 tools/make_portable.py` from the repository root after
refreshing the manual. On Windows use `py tools/make_portable.py`.
This uses the checked-in PDF and the standard library. It produces a
versioned directory and a ZIP under `dist/`. The ZIP contains one folder
with the same seven files. Only the files listed in the packaging script
are included.

If the folder has changed since your last build, choose a new destination
with `--output /path/to/new/builds`. Keep your own Forth libraries outside
the distribution folder.

## Building the reference PDF

On macOS or Linux, run from the project root

~~~sh
./docs/build-reference.sh
~~~

The script checks Python and ReportLab. If ReportLab is missing, it installs
it in a local `.venv-docs` environment, which requires internet access.
It measures the vocabulary without personal configuration, refreshes the
marked table and manual page links in the root README, updates `docs/vocabulary.md` and
`docs/word-index.json`, refreshes the combined source listing in
`docs/pyforth_sources.txt`, and builds
[`docs/pyforth-reference.pdf`](pyforth-reference.pdf).

For a preview at another path

~~~sh
./docs/build-reference.sh --output /path/to/preview.pdf
~~~

This also updates the JSON index and [vocabulary guide](vocabulary.md). On Windows, install ReportLab in a virtual
environment and run the builder directly from the project root

~~~powershell
py -m venv .venv-docs
.venv-docs\Scripts\Activate.ps1
python -m pip install reportlab
python docs/manual.py --update-index
python docs/manual.py --check-index
python docs/manual.py
deactivate
~~~

### Editing the reference

Documentation sources live in `docs/content/`.

- `preface.json` contains the author preface.
- `chapters.json` supplies the title page example for each teaching section.
  Keep its keys in reading order. The builder collects the lesson links
  from the matching `chapter` values. Set `expected` to the printed result
  for examples that show output. Set `exact` to true to check every space
  and newline, including the final newline. The regression suite runs those examples
  in both launchers, or just in PFSH for the shell section.
- `primer.json` starts the book. The programming, compiler and PFSH chapters
  follow in `guides.json`. Each page has a `chapter`, `title` and opening
  `lead`. Each section pairs a paragraph with runnable `code` or explanatory
  `steps`. Use `close` for a final observation or exercise. The PDF prints
  each `heading` above its explanation and example. Pages marked with
  `walkthrough: loading` share a temporary project in the regression suite.
- The builder places the reference directory after PFSH. It calculates
  topic and index pages from the actual number of lessons and word rows.
  Check the PDF links in the main README after reordering chapters.
- `sections.json` controls topic order, descriptions and word placement.
- `library-words.json` contains bundled library descriptions and stack effects.
- `word-examples.txt` contains per-word examples. Use `~NL~` for line breaks.

Shared built-in word metadata comes from `pyforth.py`. PFSH descriptions
come from `SHELL_DOCS` in `pfsh.py`. The manual and availability guide
use both dictionaries without loading personal configuration. The guide
also lists the optional names from `extras.fs`. Edit these sources rather
than the generated `vocabulary.md`. After changing the
vocabulary or layout, rebuild the PDF and index. To check the index without
writing it, run `python3 docs/manual.py --check-index`.

The PDF includes the [project license](../LICENSE) from the repository root.
Rebuild it after changing the license or interpreter version.

Guide descriptions in `content/guides.json` can use `@builtin@`, `@library@`,
`@configured@`, `@shared@`, `@shell@`, `@extras@` and `@total@` for vocabulary counts.
The builder expands these fields before rendering. Use
`python3 docs/manual.py --check-index` to check the generated
index, vocabulary, combined source listing and README table without writing files.
