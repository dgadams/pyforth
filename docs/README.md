# PyForth documentation

## Documentation workflow

- [Language reference (PDF)](pyforth-reference.pdf)
- [Release notes](../CHANGELOG.md)

Run the commands below from the repository root. Only the manual build
requires ReportLab. The interpreter and test suite use the standard library.

### Creating a portable copy

Run `python3 tools/make_portable.py` from the repository root after
refreshing the manual. On Windows use `py tools/make_portable.py`.
This uses the checked-in PDF and the standard library. It produces a
versioned directory and a ZIP under `dist/`. The ZIP contains one folder
with the same seven files. Only the files listed in the packaging script
are included.

If the folder has changed since your last build, choose a new destination
with `--output /path/to/new/builds`. Keep your own Forth libraries outside
the distribution folder.

### Building the reference PDF

The reference is generated from the sources in `docs/content/`, the word
metadata in `pyforth.py` and `pfsh.py`, `docs/extensions.md`, and the root
`LICENSE`. Build it after changing any of those sources. The process refreshes
generated vocabulary files and page links before rendering the PDF.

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

6. Render the reference PDF:

   ~~~sh
   python3 docs/manual.py
   ~~~

   This replaces `docs/pyforth-reference.pdf`. To render a preview instead,
   pass an output path:

   ~~~sh
   python3 docs/manual.py --output /path/to/preview.pdf
   ~~~

7. Open the PDF and check the contents links, word-reference links, page
   numbers, and any section you changed. The Extensions section is generated
   from `docs/extensions.md`.
8. If you activated `.venv-docs`, leave it with `deactivate` when finished.

The repository script runs the same steps automatically. From the repository
root, use

~~~sh
./docs/build-reference.sh
~~~

It checks Python and ReportLab, installing ReportLab in `.venv-docs` if
needed. That installation requires internet access. It then runs the update,
check, and build commands above.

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

Refresh and check generated files, build the PDF, and deactivate the
environment:

~~~powershell
python docs/manual.py --update-index
python docs/manual.py --check-index
python docs/manual.py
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

Shared built-in word metadata comes from `pyforth.py`. PFSH descriptions
come from `SHELL_DOCS` in `pfsh.py`. The manual and availability guide
use both dictionaries without loading personal configuration. The guide
also lists the optional names from `extras.fs`. Edit these sources rather
than the generated `vocabulary.md`. After changing the
vocabulary or layout, rebuild the PDF and index. To check the index without
writing it, run `python3 docs/manual.py --check-index`.

The PDF includes the [project license](../LICENSE) from the repository root.
Rebuild it after changing the license or interpreter version.

### Adding material to the Extensions section

Edit `docs/extensions.md` for the reader-facing Extensions section. Each `##` heading becomes a topic in the PDF section directory. Use `###` and `####` headings inside a topic; the builder keeps each `###` subsection together when it fits on a page. Long subsections continue onto another page. `docs/README.md` contains contributor instructions and is not included in the PDF. Keep examples and tables in the Markdown supported by the builder. Run `./docs/build-reference.sh` from the project root, then check the section links and page breaks.

Guide descriptions in `content/guides.json` can use `@builtin@`, `@library@`,
`@configured@`, `@shared@`, `@shell@`, `@extras@` and `@total@` for vocabulary counts.
The builder expands these fields before rendering. Use
`python3 docs/manual.py --check-index` to check the generated
index, vocabulary, combined source listing and README table without writing files.
