#!/usr/bin/env python3
# Copyright (c) 2026 D.G. Adams
# SPDX-License-Identifier: MIT

"""Generate printable HTML and PDF references from tested Forth examples.

Run python3 regression/generate_examples.py from the project directory after editing
the example cases. Run python3 pyforth.py --test to verify the examples and generated files.
"""
from html import escape
from pathlib import Path
import textwrap
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from test_pyforth import PRINTED_EXAMPLES, STACK_EXAMPLES


def examples():
    for title, cases in [('Stack results', STACK_EXAMPLES),
                         ('Printed results', PRINTED_EXAMPLES)]:
        yield title, [(source, repr(result) if title == 'Stack results' else result)
                      for source, result in cases]


def render_reference():
    parts = ["""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>PyForth executable examples</title>
<style>
body { font: 15px/1.45 system-ui, sans-serif; max-width: 960px; margin: 2rem auto; color: #182536; }
h1, h2 { color: #174c78; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: left; vertical-align: top; padding: .45rem; border-bottom: 1px solid #ccd6df; }
pre { white-space: pre-wrap; overflow-wrap: anywhere; margin: 0; font: 13px/1.4 monospace; }
tr { break-inside: avoid; }
@media print { body { margin: 0; font-size: 10pt; } thead { display: table-header-group; } }
</style>
<h1>PyForth executable examples</h1>
<p>Generated from test_pyforth.py. Each example starts with a fresh interpreter in decimal. Stack values are shown from bottom to top.</p>"""]
    for title, cases in examples():
        parts.append(f'<h2>{title}</h2><table><thead><tr><th>Example</th><th>Result</th></tr></thead><tbody>')
        for source, result in cases:
            parts.append(f'<tr><td><pre>{escape(source)}</pre></td><td><pre>{escape(result)}</pre></td></tr>')
        parts.append('</tbody></table>')
    parts.append('</html>\n')
    return '\n'.join(parts)


def render_pdf():
    """Write a small, dependency-free PDF using the standard PDF fonts."""
    pages = []
    lines = []

    def add(text, size=10):
        lines.append((text, size))

    def finish():
        nonlocal lines
        if lines:
            pages.append(lines)
            lines = []

    for title, cases in examples():
        finish()
        add('PyForth executable examples', 16)
        add(title, 13)
        add('Fresh interpreter per example. Stack shown bottom to top.', 9)
        add('')
        for source, result in cases:
            rows = []
            for label, value in [('> ', source), ('= ', result)]:
                for line in value.splitlines() or ['']:
                    rows.extend(textwrap.wrap(label + line, width=88,
                                              subsequent_indent='  ') or [label])
                    label = '  '
            rows.append('')
            if len(lines) + len(rows) > 52:
                finish()
                add('PyForth / ' + title, 13)
                add('')
            for row in rows:
                add(row)
    finish()

    def literal(text):
        return (text.encode('cp1252', 'replace').decode('latin1')
                .replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)'))

    objects = [b'<< /Type /Catalog /Pages 2 0 R >>', b'',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>']
    page_ids = []
    for number, page in enumerate(pages, 1):
        page_id = len(objects) + 1
        stream_id = page_id + 1
        page_ids.append(page_id)
        objects.append((f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] '
                        f'/Resources << /Font << /F1 3 0 R >> >> /Contents {stream_id} 0 R >>').encode())
        commands = ['BT', '42 750 Td']
        for index, (text, size) in enumerate(page):
            if index:
                commands.append('0 -13 Td')
            commands.append(f'/F1 {size} Tf ({literal(text)}) Tj')
        commands.extend(['ET', f'BT /F1 9 Tf 42 24 Td ({number} / {len(pages)}) Tj ET'])
        stream = '\n'.join(commands).encode('latin1')
        objects.append(f'<< /Length {len(stream)} >>\nstream\n'.encode() + stream + b'\nendstream')
    kids = ' '.join(f'{i} 0 R' for i in page_ids)
    objects[1] = f'<< /Type /Pages /Count {len(page_ids)} /Kids [{kids}] >>'.encode()
    output = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
    offsets = [0]
    for i, obj in enumerate(objects, 1):
        offsets.append(len(output))
        output.extend(f'{i} 0 obj\n'.encode() + obj + b'\nendobj\n')
    start = len(output)
    output.extend(f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode())
    for offset in offsets[1:]:
        output.extend(f'{offset:010d} 00000 n \n'.encode())
    output.extend(f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode())
    return bytes(output)


def write_references(directory):
    """Write both generated references to the given directory."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / 'pyforth-examples.html').write_text(render_reference(), encoding='utf-8')
    (directory / 'pyforth-examples.pdf').write_bytes(render_pdf())


if __name__ == '__main__':
    write_references(Path(__file__).resolve().parent)
