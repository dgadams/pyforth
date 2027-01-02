# PyForth documentation

## Documentation workflow

- [Language reference (Markdown)](pyforth-reference.md)
- [Language reference (PDF)](pyforth-reference.pdf)
- [Release notes](../CHANGELOG.md)

Run the commands below from the repository root. Only the manual build
requires ReportLab. The interpreter and test suite use the standard library.

### Creating a portable copy

Run `python3 tools/make_portable.py` from the repository root after
refreshing the manual. On Windows use `py tools/make_portable.py`.
This uses the checked-in PDF and Markdown reference and the standard library.
It produces a versioned directory and a ZIP under `dist/`. The ZIP contains
one folder with the same eight files. Only the files listed in the packaging
script are included.

If the folder has changed since your last build, choose a new destination
with `--output /path/to/new/builds`. Keep your own Forth libraries outside
the distribution folder.

### Building the reference files

The reference files are generated from the sources in `docs/content/`, the word
metadata in `modular/forth/words/core.py` and `modular/shell/words.py`, `docs/extensions.md`, and the root
`LICENSE`. Build them after changing any of those sources. The Markdown edition
provides searchable text, tables, and direct links to topics and word entries.
The PDF provides paginated reading, stack diagrams, and page links. Both are
shipped in the portable ZIP and as separate release assets, so readers can
choose either format. They keep the same chapter and topic order. The process
refreshes generated vocabulary files and PDF page links before rendering both.

#### Manual rebuild on macOS or Linux

1. Open a terminal and change to the repository root, the directory containing
   `pyforth.py` and `docs/`.
2. Confirm Python 3.9 or newer is available:

   ~~~sh
   python3 --version
   ~~~

3. Check whether ReportLab is installed:

   ~~~sh
   python3 -c 'from reportlab.pdfgen import canvas'
   ~~~

   If this command fails, create and activate a documentation environment,
   then install ReportLab:

   ~~~sh
   python3 -m venv .venv-docs
   . .venv-docs/bin/activate
   python -m pip install reportlab
   ~~~

4. Refresh generated indexes, the vocabulary guide, README page links, and
   the combined source listing:

   ~~~sh
   python3 docs/manual.py --update-index
   ~~~

5. Check that the generated files match the current sources:

   ~~~sh
   python3 docs/manual.py --check-index
   ~~~

6. Render both reference formats:

   ~~~sh
   python3 docs/manual.py
   python3 docs/manual.py --format markdown
   ~~~

   These replace `docs/pyforth-reference.pdf` and
   `docs/pyforth-reference.md`. To render a PDF preview instead,
   pass an output path:

   ~~~sh
   python3 docs/manual.py --output /path/to/preview.pdf
   ~~~

7. Check the Markdown contents and word links, then open the PDF and check its
   contents links, word-reference links, page numbers and any changed section.
   The Extensions section in both formats is generated from `docs/extensions.md`.
8. If you activated `.venv-docs`, leave it with `deactivate` when finished.

The repository script runs the same steps automatically. From the repository
root, use

~~~sh
./docs/build-reference.sh
~~~

It checks Python and ReportLab, installing ReportLab in `.venv-docs` if
needed. That installation requires internet access. It then runs the update,
check, and builds both formats.

For a preview at another path

~~~sh
./docs/build-reference.sh --output /path/to/preview.pdf
~~~

The script also accepts `--output /path/to/preview.pdf`. It still refreshes
generated indexes and documentation before writing the PDF to that path.

#### Manual rebuild on Windows

From PowerShell, change to the repository root, then create and activate a
virtual environment and install ReportLab:

~~~powershell
py -m venv .venv-docs
.venv-docs\Scripts\Activate.ps1
python -m pip install reportlab
~~~

Refresh and check generated files, build both references, and deactivate the
environment:

~~~powershell
python docs/manual.py --update-index
python docs/manual.py --check-index
python docs/manual.py
python docs/manual.py --format markdown
deactivate
~~~

For a preview, add `--output C:\path\to\preview.pdf` to the final command.

### Editing the reference sources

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

`docs/pyforth-reference.pdf` and `docs/pyforth-reference.md` are generated
outputs. Edit the sources above, then rebuild both with
`./docs/build-reference.sh`; do not make content edits directly in either
output because the next build replaces them. `python3 docs/manual.py` builds
the PDF, while `python3 docs/manual.py --format markdown` builds the Markdown.
Use `--output /path/to/preview.pdf` for a PDF preview. Markdown anchors are
generated from the same chapter, topic and word data as the PDF bookmarks and
index links.

Shared built-in word metadata comes from `modular/forth/words/core.py`. PFSH descriptions
come from `SHELL_DOCS` in `modular/shell/words.py`. The manual and availability guide
use both dictionaries without loading personal configuration. The guide
also lists the optional names from `extras.fs`. Edit these sources rather
than the generated `vocabulary.md`. After changing the
vocabulary or layout, rebuild both references and the index. To check the index without
writing it, run `python3 docs/manual.py --check-index`.

The PDF includes the [project license](../LICENSE) from the repository root.
Rebuild it after changing the license or interpreter version.

### Adding material to the Extensions section

Edit `docs/extensions.md` for the reader-facing Extensions section. Each `##` heading becomes a topic in the PDF section directory and a linked topic in Markdown. Use `###` and `####` headings inside a topic; the builder keeps each `###` subsection together when it fits on a page. Long subsections continue onto another page. `docs/README.md` contains contributor instructions and is not included in either reference. Keep examples and tables in the Markdown supported by the builder. Run `./docs/build-reference.sh` from the project root, then check Markdown links and tables and PDF section links and page breaks.

Guide descriptions in `content/guides.json` can use `@builtin@`, `@library@`,
`@configured@`, `@shared@`, `@shell@`, `@extras@` and `@total@` for vocabulary counts.
The builder expands these fields before rendering. Use
`python3 docs/manual.py --check-index` to check the generated
index, vocabulary, combined source listing and README table without writing files.
