# PyForth documentation

- [Language reference (PDF)](pyforth-reference.pdf)
- [Migration notes](migration.md)
- [Release notes](../CHANGELOG.md)

Run the commands below from the repository root. Only the manual build
requires ReportLab. The interpreter and test suite use the standard library.

## Building the reference PDF

On macOS or Linux, run from the project root

~~~sh
./build-reference.sh
~~~

The script checks Python and ReportLab. If ReportLab is missing, it installs
it in a local `.venv-docs` environment, which requires internet access.
It measures the vocabulary without personal configuration, refreshes the
marked table in the root README, updates `docs/vocabulary.md` and
`docs/word-index.json`, and builds
[`docs/pyforth-reference.pdf`](pyforth-reference.pdf).

For a preview at another path

~~~sh
./build-reference.sh --output /path/to/preview.pdf
~~~

This also updates the JSON index and [vocabulary guide](vocabulary.md). On Windows, install ReportLab in a virtual
environment and run the builder directly from the project root

~~~powershell
py -m venv .venv-docs
.venv-docs\Scripts\Activate.ps1
python -m pip install reportlab
python docs/build_reference.py --update-index
python docs/build_reference.py --check-index
python docs/build_reference.py
deactivate
~~~

### Editing the reference

Documentation sources live in `docs/content/`.

- `preface.json` contains the author preface.
- `primer.json` and `guides.json` contain the introductory pages.
- `sections.json` controls topic order, descriptions and word placement.
- `library-words.json` contains bundled library descriptions and stack effects.
- `word-examples.txt` contains per-word examples. Use `~NL~` for line breaks.

Shared built-in word metadata comes from `pyforth.py`. PFSH descriptions
come from `SHELL_DOCS` in `pfsh.py`. The manual and availability guide
use both dictionaries without loading personal configuration. The guide
also lists the optional names from `extras.fs`. Edit these sources rather
than the generated `vocabulary.md`. After changing the
vocabulary or layout, rebuild the PDF and index. To check the index without
writing it, run `python3 docs/build_reference.py --check-index`.

The PDF includes the [project license](../LICENSE) from the repository root.
Rebuild it after changing the license or interpreter version.

Guide descriptions in `content/guides.json` can use `@builtin@`, `@library@`,
`@configured@`, `@shared@`, `@shell@`, `@extras@` and `@total@` for vocabulary counts.
The builder expands these fields before rendering. Use
`python3 docs/build_reference.py --check-index` to check the generated
index, vocabulary and README table without writing files.
