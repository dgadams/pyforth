#!/usr/bin/env python3
"""Regenerate the three word-index pages in the editable QDF source.

Add references with --set WORD=PAGE. Use --check to detect vocabulary or
rendering drift without writing files. Page references are maintained in
word-index.json because a word can be explained on more than one page.
"""
import argparse
import json
from pathlib import Path
import re
import sys

DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent
SOURCE = DOCS / 'cheat-sheet.qdf'
REFERENCES = DOCS / 'word-index.json'
INDEX_PAGES = (27, 28, 29)
ROWS = 34
PER_PAGE = ROWS * 3


def page_stream(source, page):
    pattern = rf'(%% Contents for page {page}\n.*?\nstream\n)(.*?)(endstream)'
    match = re.search(pattern, source, re.S)
    if not match:
        raise ValueError(f'Missing QDF content stream for page {page}')
    return match


def replace_stream(source, page, content):
    match = page_stream(source, page)
    return source[:match.start(2)] + content + source[match.end(2):]


def escape(text):
    return text.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')


def text(font, size, color, x, y, value):
    return (f'BT /{font} {size} Tf {color} rg 1 0 0 1 {x} {y} Tm '
            f'({escape(value)}) Tj ET\n')


def index_stream(words, references, part):
    navy, ink, muted = '0.1 0.2 0.33', '0.17 0.22 0.28', '0.32 0.38 0.45'
    out = '0.1 0.2 0.33 rg 0 738 612 54 re f\n'
    out += text('B', 10, '0.8 0.88 0.96', 36, 767, 'PYFORTH  /  QUICK REFERENCE')
    out += text('B', 22, navy, 36, 716, 'Word index')
    out += text('H', 11, ink, 36, 687, 'Built-in words, syntax, bundled library and startup aliases.')
    out += text('H', 10, muted, 36, 672, 'Page numbers point to a primary reference or example.')
    subset = words[part * PER_PAGE:(part + 1) * PER_PAGE]
    for col in range(3):
        x = 36 + col * 184
        out += text('B', 10, navy, x, 646, 'Word')
        out += text('B', 10, navy, x + 133, 646, 'Page')
        out += f'0.85 0.88 0.90 RG 0.6 w {x} 639 m {x+168} 639 l S\n'
        for row, word in enumerate(subset[col * ROWS:(col + 1) * ROWS]):
            y = 624 - row * 16
            out += text('C', 10, ink, x, y, word)
            out += text('H', 10, muted, x + 142, y, str(references[word]))
    out += '0.92 0.95 0.97 rg 36 33 540 0.6 re f\n'
    out += text('H', 8, muted, 36, 19, 'PyForth quick reference')
    out += text('B', 8, muted, 544, 19, f'{INDEX_PAGES[part]} / 29')
    return out


def vocabulary():
    sys.path.insert(0, str(ROOT))
    from pyforth import Forth
    forth = Forth()
    forth.load_file(str(ROOT / 'pyforth.conf'))
    return set(forth._all_word_names())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--set', action='append', default=[], metavar='WORD=PAGE')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    refs = json.loads(REFERENCES.read_text())
    for assignment in args.set:
        word, sep, page = assignment.rpartition('=')
        if not sep or not word or not page.isdigit():
            parser.error(f'Invalid reference: {assignment}')
        refs[word] = int(page)
    names = vocabulary()
    missing, obsolete = names - refs.keys(), refs.keys() - names
    if missing or obsolete:
        parser.error(f'Missing references: {sorted(missing)}; obsolete references: {sorted(obsolete)}')
    if any(type(page) is not int or not 1 <= page <= 30 for page in refs.values()):
        parser.error('Page references must be integers from 1 to 30')
    words = sorted(names, key=lambda word: (word.lower(), word))
    if len(words) > PER_PAGE * len(INDEX_PAGES):
        parser.error('Index is full. Add an index page or adjust the layout.')
    source = SOURCE.read_text('ascii')
    updated = source
    for part, page in enumerate(INDEX_PAGES):
        updated = replace_stream(updated, page, index_stream(words, refs, part))
    if args.check:
        if args.set or updated != source:
            parser.error('Word index is out of date')
    else:
        REFERENCES.write_text(json.dumps(refs, indent=2, sort_keys=True) + '\n')
        SOURCE.write_text(updated, 'ascii')


if __name__ == '__main__':
    main()
