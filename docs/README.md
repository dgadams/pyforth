# Building the PyForth reference

The builder generates `pyforth-reference-0.14.0.pdf` in the project root.
It requires Python 3.9 or newer and ReportLab.

## Build on macOS or Linux

Run these commands from the PyForth project root:

~~~sh
python3 -m venv .venv-docs
source .venv-docs/bin/activate
python -m pip install reportlab
python docs/update_word_index.py
python docs/update_word_index.py --check
python docs/build_cheat_sheet.py
deactivate
~~~

For later builds, activate `.venv-docs` again and run the last three
Python commands. On Windows, create the environment with
`py -m venv .venv-docs` and activate it with
`.venv-docs\Scripts\Activate.ps1` in PowerShell.

## Preview without replacing the PDF

~~~sh
python docs/build_cheat_sheet.py --output /path/to/preview.pdf
~~~

## Editing the reference

- Edit `preface.txt` for the PDF preface and keep the project README in sync.
- Edit `primer.py` for the four-page beginner primer.
- Edit `guide_pages.py` for the CLI guide and practical examples.
- Edit `word-examples.txt` for the per-word examples. Each line contains a word,
  a pipe and example source. Use `~NL~` for a line break.
- Edit the sections in `build_cheat_sheet.py` to change topic order, examples
  or word placement. The version comes from `pyforth.py`.
- Vocabulary descriptions and stack effects come from the interpreter and
  `build_word_glossary.py`. The builder reports words missing from the sections.
- After changing the layout or vocabulary, run `update_word_index.py` to
  regenerate `word-index.json`. The `--check` option checks it without writing.

The PDF includes a task reference with colored stack diagrams and examples
for each word, followed by an alphabetical index. Blue boxes show inputs and
green boxes show outputs. The top of the stack is on the right. Index entries link to their reference
pages. The glossary content is integrated into the topic sections.

The QDF source and `build_preface.py` belong to the earlier layout. The current
build does not require them or qpdf.
