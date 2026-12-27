#!/usr/bin/env python3
"""Build the cheat sheet from its editable QDF source.

Requires qpdf and fix-qdf on PATH. The source contains PDF drawing commands;
fix-qdf repairs lengths and offsets after edits.
"""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

BOOKMARKS = [
    'Title page',
    'Contents',
    'Primer: The data stack',
    'Primer: Words and control flow',
    'Primer: Strings and collections',
    'Primer: Everyday scripts',
    'Getting started',
    'Values and bases',
    'Arithmetic and logic',
    'Comparison and stacks',
    'Output and number conversion',
    'Definitions and names',
    'Control flow',
    'Memory and collections',
    'Strings and higher-order words',
    'Errors, files and Python',
    'Reference and library',
    'Arguments and environment',
    'Scripting and locals',
    'Stack and memory additions',
    'Strings and word discovery',
    'Text files, date and time',
    'Script arguments',
    'Environment variables',
    'Differences from Gforth',
    'Additional library and REPL words',
    'Word index (1 of 3)',
    'Word index (2 of 3)',
    'Word index (3 of 3)',
]

# Contents rows in the same order and spacing as page 2.
CONTENTS_PAGES = [1, 3, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]


def add_bookmarks(source):
    """Attach one outline entry to each page in the QDF source."""
    page_ids = []
    for number in range(1, len(BOOKMARKS) + 1):
        pattern = (rb'%% Page ' + str(number).encode() +
                   rb'\n%% Original object ID: \d+ \d+\n(\d+) 0 obj')
        match = re.search(pattern, source)
        if not match:
            raise ValueError(f'Missing QDF page {number}')
        page_ids.append(int(match.group(1)))

    root = max(map(int, re.findall(rb'(?m)^(\d+) 0 obj$', source))) + 1
    source = source.replace(b'/Type /Catalog',
                            f'/Outlines {root} 0 R\n  /Type /Catalog'.encode(), 1)
    objects = [
        f'{root} 0 obj\n<< /Type /Outlines /First {root+1} 0 R '
        f'/Last {root+len(page_ids)} 0 R /Count {len(page_ids)} >>\nendobj\n'
    ]
    for index, (title, page) in enumerate(zip(BOOKMARKS, page_ids), 1):
        number = root + index
        links = f'/Prev {number-1} 0 R ' if index > 1 else ''
        if index < len(page_ids):
            links += f'/Next {number+1} 0 R '
        title = title.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
        objects.append(
            f'{number} 0 obj\n<< /Title ({title}) /Parent {root} 0 R '
            f'{links}/Dest [{page} 0 R /Fit] >>\nendobj\n'
        )
    first_link = root + len(page_ids) + 1
    links = ' '.join(f'{first_link+i} 0 R' for i in range(len(CONTENTS_PAGES)))
    page_header = f'{page_ids[1]} 0 obj\n<<'.encode()
    source = source.replace(page_header, page_header + f' /Annots [{links}]'.encode(), 1)
    for i, destination in enumerate(CONTENTS_PAGES):
        y = 656 - 25 * i
        objects.append(
            f'{first_link+i} 0 obj\n<< /Type /Annot /Subtype /Link '
            f'/Rect [36 {y-9} 576 {y+15}] /Border [0 0 0] '
            f'/Dest [{page_ids[destination-1]} 0 R /Fit] >>\nendobj\n'
        )
    xref = source.index(b'\nxref\n')
    source = source[:xref] + b'\n' + ''.join(objects).encode() + source[xref:]
    return re.sub(rb'/Size \d+', f'/Size {first_link+len(CONTENTS_PAGES)}'.encode(), source)


def build(output):
    source = Path(__file__).with_name('cheat-sheet.qdf').read_bytes()
    source = add_bookmarks(source)
    repaired = subprocess.run(['fix-qdf'], input=source, stdout=subprocess.PIPE,
                              check=True).stdout
    with tempfile.TemporaryDirectory() as directory:
        qdf = Path(directory) / 'sheet.qdf'
        pdf = Path(directory) / 'sheet.pdf'
        qdf.write_bytes(repaired)
        subprocess.run(['qpdf', str(qdf), str(pdf)], check=True)
        subprocess.run(['qpdf', '--check', str(pdf)], check=True,
                       stdout=subprocess.DEVNULL)
        output.write_bytes(pdf.read_bytes())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path,
                        default=Path(__file__).resolve().parent.parent / 'pyforth-cheat-sheet.pdf')
    build(parser.parse_args().output)
