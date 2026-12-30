# Copyright (c) 2026 dgadams
# SPDX-License-Identifier: MIT

"""Build the task-based PyForth reference. Requires ReportLab."""
from pathlib import Path
import argparse
import html
import json
import re
import sys
import textwrap
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas
ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))

def load_content(name):
    return json.loads((ROOT / 'docs' / 'content' / name).read_text(encoding='utf-8'))

LIBRARY_WORDS = load_content('library-words.json')
PRIMER = load_content('primer.json')
guides = load_content('guides.json')
GUIDE_PAGES = [g for g in guides if not g.get('group')]
SHELL_GUIDES = [g for g in guides if g.get('group') == 'PFSH']
PREFACE = load_content('preface.json')
LICENSE = (ROOT / 'LICENSE').read_text(encoding='utf-8').strip().split('\n\n')
from pyforth import VERSION, DOCS, Forth
from pfsh import SHELL_DOCS, Shell

def vocabulary_layers():
    """Measure clean sessions without loading personal startup files."""
    core = Forth()
    builtin = set(core._all_word_names())
    core.load_file(ROOT / 'stdlib.fs')
    library = set(core._all_word_names()) - builtin
    core = Forth()
    core.load_file(ROOT / 'pyforth.fs')
    common = set(core._all_word_names())
    configured = common - builtin - library
    core.load_file(ROOT / 'extras.fs')
    extras = set(core._all_word_names()) - common
    extended = Shell()
    extended.load_file(ROOT / 'pyforth.fs')
    names = set(extended._all_word_names())
    shell = names - common
    if not common <= names or shell != set(SHELL_DOCS):
        raise ValueError("PFSH vocabulary and SHELL_DOCS disagree")
    return builtin, library, configured, common, extras, shell


builtin, library, aliases, common, extras, shell = vocabulary_layers()
counts = dict(builtin=len(builtin), library=len(library), configured=len(aliases),
              shared=len(common), shell=len(shell), total=len(common | shell),
              extras=len(extras))
for guide in guides:
    for block in guide['sections']:
        block['description'] = re.sub(
            r'@([a-z]+)@', lambda m: str(counts[m[1]]), block['description'])


def entries():
    forth = Shell()
    docs = {**DOCS, **SHELL_DOCS}
    forth.load_file(str(ROOT / 'pyforth.fs'))
    words = sorted(forth._all_word_names(), key=lambda word: (word.lower(), word))
    result = []
    for word in words:
        target = forth._resolve(word)
        help_text = docs.get(target, '')
        effect_match = re.match(r'^\((.*?)\)', help_text)
        effect = effect_match[1].strip() if effect_match else LIBRARY_WORDS['words'].get(target, {}).get('effect')
        if effect is None:
            raise ValueError(f'Missing stack effect for {word!r}')
        if target != word:
            description = f'Alias for {target}'
        elif word == '{:':
            description = 'Name local values in a definition'
        elif word in docs:
            description = re.sub(r'^\(.*?--.*?\)\s*', '', docs[word]).strip()
        else:
            description = LIBRARY_WORDS['words'].get(word, {}).get('description')
        if not description:
            raise ValueError(f'Missing glossary description for {word!r}')
        result.append((word, description, effect, LIBRARY_WORDS['return_effects'].get(target)))
    return result


def word_examples():
    """Read one example per word. ~NL~ separates source lines."""
    examples = {}
    for line in (ROOT / 'docs' / 'content' / 'word-examples.txt').read_text().splitlines():
        if not line:
            continue
        word, source = line.split('|', 1)
        word = word.strip()
        if word in examples:
            raise ValueError(f'Duplicate example for {word!r}')
        examples[word] = source
    return examples


def split_effect(effect):
    """Separate data stack items from names read from the source."""
    before, after = effect.split('--', 1)
    source_names = re.findall(r'"([^"]+)"', before)
    before = re.sub(r'"[^"]+"', '', before).split()
    alternatives = [part.split() for part in after.split(' | ')]
    return before, alternatives, source_names


data = {w: (d, e) for w, d, e, _ in entries()}
data[':'] = ('Start a named definition: : name ... ;', '--')
# Topics determine the order and primary pages of the reference.
section_content = load_content('sections.json')
sections = [(s['title'], s['description'], s['example'], s['words'])
            for s in section_content]
section_notes = {s['title']: s.get('notes', []) for s in section_content}
seen = set()
sections2 = []
for title, desc, example, words in sections:
    unique = []
    for w in words:
        if w not in data:
            raise ValueError(('unknown', w))
        if w not in seen:
            unique.append(w)
            seen.add(w)
    sections2.append((title, desc, example, unique))
missing = set(data) - seen
if missing:
    raise ValueError(('missing', sorted(missing)))
W, H = (612, 792)
navy = '#18334c'
teal = '#087e83'
ink = '#23384a'
muted = '#506678'
pale = '#eaf3f4'
rule = '#d6e1e6'
c = None

def color(v):
    c.setFillColor(HexColor(v))

def txt(x, y, s, font='Helvetica', size=11, fill=ink):
    color(fill)
    c.setFont(font, size)
    c.drawString(x, y, s)

def line(x, y, x2, y2, col=rule):
    c.setStrokeColor(HexColor(col))
    c.setLineWidth(0.55)
    c.line(x, y, x2, y2)

def wrap(s, font, size, width):
    result = []
    row = ''
    for word in s.split():
        nxt = (row + ' ' + word).strip()
        if row and stringWidth(nxt, font, size) > width:
            result.append(row)
            row = word
        else:
            row = nxt
    if row:
        result.append(row)
    return result

def para(x, y, s, width=520, size=11, leading=16, fill=ink):
    for t in wrap(s, 'Helvetica', size, width):
        txt(x, y, t, size=size, fill=fill)
        y -= leading
    return y

def frame(n, title, kicker):
    color(navy)
    c.rect(0, 744, W, 48, fill=1, stroke=0)
    txt(36, 761, f'PYFORTH  /  {VERSION}', 'Helvetica-Bold', 11, '#ffffff')
    txt(36, 710, kicker.upper(), 'Helvetica-Bold', 9, teal)
    txt(36, 680, title, 'Helvetica-Bold', 24, navy)
    line(36, 42, 576, 42)
    txt(36, 25, 'PyForth  /  Quick reference', 'Helvetica', 8, muted)
    txt(500, 25, 'Contents', 'Helvetica', 8, teal)
    c.linkRect('', 'contents', (496, 20, 535, 35), relative=0, thickness=0)
    txt(550, 25, str(n), 'Helvetica-Bold', 9, muted)

def end():
    c.showPage()

def dest(key, title, level=0):
    c.bookmarkPage(key)
    c.addOutlineEntry(title, key, level=level, closed=False)
# Each word appears once, with its glossary details in the topic reference.
glossary_entries = entries()
examples = word_examples()
names = {w for w, _, _, _ in glossary_entries}
if names != examples.keys():
    raise ValueError(f'Missing examples: {sorted(names - examples.keys())}; '
                     f'obsolete examples: {sorted(examples.keys() - names)}')
return_effects = {w: r for w, _, _, r in glossary_entries}


def code_lines(source):
    lines = []
    for part in source.split('~NL~'):
        lines.extend(textwrap.wrap(part, width=94, break_long_words=False,
                                   break_on_hyphens=False) or [''])
    return lines


def diagram_parts(effect, label):
    """Lay out a stack effect as labeled boxes, an arrow and alternatives."""
    before, alternatives, _ = split_effect(effect)
    parts = [('label', label, 17)]

    def add_stack(items):
        if not items:
            parts.append(('text', 'none', 25))
        for item in items:
            width = max(21, stringWidth(item, 'Courier', 9) + 10)
            parts.append(('box', item, width))

    add_stack(before)
    parts.append(('arrow', '', 24))
    for i, items in enumerate(alternatives):
        if i:
            parts.append(('text', 'or', 17))
        add_stack(items)
    return parts


def diagram_width(parts):
    return sum(width for _, _, width in parts)


def draw_diagram(parts, x, y):
    """Draw at a text baseline. Blue is input, green is output."""
    output = False
    for kind, value, width in parts:
        if kind == 'box':
            color('#d9f0e7' if output else '#dce9fa')
            c.setStrokeColor(HexColor('#6aa795' if output else '#7298c2'))
            c.setLineWidth(0.6)
            c.roundRect(x, y - 4, width - 2, 16, 3, fill=1, stroke=1)
            txt(x + 5, y, value, 'Courier', 9, navy)
        elif kind == 'arrow':
            output = True
            c.setStrokeColor(HexColor(muted))
            c.setLineWidth(0.8)
            c.line(x + 4, y + 4, x + 19, y + 4)
            c.line(x + 15, y + 7, x + 19, y + 4)
            c.line(x + 15, y + 1, x + 19, y + 4)
        else:
            txt(x + 2, y, value, 'Helvetica-Bold' if kind == 'label' else 'Helvetica',
                8, muted)
        x += width


def reference_row(word):
    description, effect = data[word]
    _, _, source_names = split_effect(effect)
    if source_names:
        description += ' (reads ' + ', '.join(source_names) + ' from source)'
    descriptions = wrap(description, 'Helvetica', 10, 520)
    diagram = diagram_parts(effect, 'D')
    return_effect = return_effects[word]
    return_diagram = diagram_parts(return_effect, 'R') if return_effect else []
    inline = diagram_width(diagram) <= 381
    if diagram_width(diagram) > 540 or diagram_width(return_diagram) > 540:
        raise ValueError(f'Stack diagram exceeds page width for {word!r}')
    code = code_lines(examples[word])
    height = (56 + 13 * (len(descriptions) - 1) + 12 * (len(code) - 1)
              + (0 if inline else 21) + (21 if return_diagram else 0))
    return (word, descriptions, diagram, return_diagram, inline, code, height)


plans = []
for title, desc, example, words in sections2:
    chunks = []
    chunk, used = [], 0
    for word in words:
        row = reference_row(word)
        if chunk and used + row[-1] > 440:
            chunks.append(chunk)
            chunk, used = [], 0
        chunk.append(row)
        used += row[-1]
    if chunk:
        chunks.append(chunk)
    plans.append(chunks)

starts = []
page = 4 + len(PRIMER) + len(GUIDE_PAGES)
shell_start = next(i for i, section in enumerate(sections2)
                   if section[0].startswith('PFSH only /'))
for i, chunks in enumerate(plans):
    if i == shell_start:
        shell_page = page
        page += len(SHELL_GUIDES)
    starts.append(page)
    page += len(chunks)
index_start = page
wordpage = {
    row[0]: starts[i] + j
    for i, chunks in enumerate(plans)
    for j, chunk in enumerate(chunks)
    for row in chunk
}


def render_primer():
    for i, page in enumerate(PRIMER):
        title, blocks = page['title'], page['sections']
        if i == 0:
            dest('primer', 'Beginner primer', 1)
        frame(4 + i, title, f'Beginner primer  /  {i + 1} of {len(PRIMER)}')
        y = 640
        for block in blocks:
            heading, description = block['heading'], block['description']
            code = block['steps'] if 'steps' in block else block['code']
            txt(36, y, heading, 'Helvetica-Bold', 15, navy)
            y = para(36, y - 23, description, size=11, leading=16) - 6
            height = 15 * len(code) + 12
            color(pale)
            c.roundRect(36, y - height + 5, 540, height, 5, fill=1, stroke=0)
            for code_line in code:
                txt(46, y - 10, code_line, 'Courier', 9, navy)
                y -= 15
            y -= 22
        if y < 48:
            raise ValueError(f'Primer page {i + 1} exceeds the page height')
        end()


def render_guides(pages, first, prefix, label, level):
    for i, page in enumerate(pages):
        title, blocks = page['title'], page['sections']
        dest(f'{prefix}{i}', title, level)
        frame(first + i, title, label)
        y = 640
        for block in blocks:
            heading, description = block['heading'], block['description']
            code = block['steps'] if 'steps' in block else block['code']
            txt(36, y, heading, 'Helvetica-Bold', 15, navy)
            y = para(36, y - 23, description, size=11, leading=16) - 6
            height = 15 * len(code) + 12
            color(pale)
            c.roundRect(36, y - height + 5, 540, height, 5, fill=1, stroke=0)
            for code_line in code:
                txt(46, y - 10, code_line, 'Courier', 9, navy)
                y -= 15
            y -= 22
        if y < 48:
            raise ValueError(f'{title} exceeds the page height')
        end()


def library_source(word):
    return LIBRARY_WORDS['words'][word].get('source', 'stdlib.fs')


def render_reference_row(row, y):
    word, descriptions, diagram, return_diagram, inline, code, height = row
    txt(36, y - 11, word, 'Courier-Bold', 11, navy)
    if word in SHELL_DOCS:
        txt(116, y - 11, 'PFSH only', 'Helvetica-Bold', 9, teal)
    elif word in LIBRARY_WORDS['words']:
        txt(116, y - 11, library_source(word), 'Helvetica-Bold', 9, teal)
    baseline = y - 11
    if inline:
        draw_diagram(diagram, 195, baseline)
    else:
        baseline -= 21
        draw_diagram(diagram, 36, baseline)
    if return_diagram:
        baseline -= 21
        x = 195 if diagram_width(return_diagram) <= 381 else 36
        draw_diagram(return_diagram, x, baseline)
    yy = baseline - 18
    for description in descriptions:
        txt(36, yy, description, 'Helvetica', 10, ink)
        yy -= 13
    txt(36, yy - 2, 'Ex', 'Helvetica-Bold', 8, muted)
    for code_line in code:
        txt(58, yy - 2, code_line, 'Courier', 9, navy)
        yy -= 12
    line(36, y - height + 3, 576, y - height + 3)
    return y - height


def build(output):
    """Render the task-based reference to a PDF."""
    global c
    c = canvas.Canvas(str(output), pagesize=(W, H), pageCompression=1)
    c.setTitle(f'PyForth {VERSION} | Reference')
    c.setAuthor('dgadams')
    c.setCreator('PyForth documentation builder')
    c.setSubject('Language guide, word reference and MIT License')
    dest('cover', 'PyForth reference')
    color(navy)
    c.rect(0, 0, 612, 792, fill=1, stroke=0)
    txt(44, 726, 'LANGUAGE REFERENCE', 'Helvetica-Bold', 12, '#a9d9d7')
    txt(44, 610, 'PyForth', 'Helvetica-Bold', 50, '#ffffff')
    txt(44, 560, 'Reference', 'Helvetica', 32, '#ffffff')
    txt(44, 510, f'Version {VERSION}', 'Helvetica-Bold', 16, '#a9d9d7')
    line(44, 471, 568, 471, '#507287')
    txt(44, 425, 'PyForth and PFSH, the optional Forth shell.', 'Helvetica', 15, '#ffffff')
    txt(44, 402, f'{len(common)} shared names and {len(shell)} PFSH additions.',
        'Helvetica', 15, '#ffffff')
    txt(44, 54, f'{LICENSE[1]}  /  {LICENSE[0]}', 'Helvetica', 10, '#a9d9d7')
    c.linkRect('', 'license', (44, 49, 260, 68), thickness=0)
    txt(44, 81, 'Primer  /  User guide  /  Word reference  /  A-Z index', 'Helvetica', 11, '#a9d9d7')
    end()
    dest('preface', PREFACE['title'])
    frame(2, PREFACE['title'], 'Introduction')
    y = 640
    for p in PREFACE['paragraphs']:
        y = para(36, y, ' '.join(p.split()), size=12, leading=19) - 15
    if y <= 60:
        raise ValueError('Preface exceeds one page')
    end()
    dest('contents', 'Contents')
    frame(3, 'Contents', 'Navigation')
    txt(36, 646, 'Select a topic or use the A-Z index at the end.', 'Helvetica', 11, muted)
    y = 612
    navigation = [('Beginner primer', 4, 'primer')]
    navigation += [(page['title'], 4 + len(PRIMER) + i, f'guide{i}')
                   for i, page in enumerate(GUIDE_PAGES)]
    navigation += [(title, starts[i], f's{i}')
                   for i, (title, *_) in enumerate(sections2)]
    navigation += [(page['title'], shell_page + i, f'shell{i}')
                   for i, page in enumerate(SHELL_GUIDES)]
    navigation.sort(key=lambda entry: entry[1])
    per = 111
    license_page = index_start + (len(data) + per - 1) // per
    navigation += [('Alphabetical word index', index_start, 'index'),
                   (LICENSE[0], license_page, 'license')]
    # Leave room for the stack diagram legend below the last divider.
    spacing = min(23, (y - 108) / len(navigation))
    for title, page_number, target in navigation:
        if page_number == shell_page:
            title = 'PFSH / Startup order'
        indent = 12 if shell_page < page_number < index_start else 0
        txt(42 + indent, y, title, 'Helvetica-Bold', 10, navy)
        txt(539, y, str(page_number), 'Helvetica', 10, teal)
        c.linkRect('', target, (36, y - 4, 576, y + 11), relative=0, thickness=0)
        line(36, y - 5, 576, y - 5)
        y -= spacing
    para(36, 92, 'D = data stack, R = return stack, Ex = example. Blue boxes show inputs, green boxes show outputs. The top of each stack is on the right.', size=10, leading=14, fill=muted)
    end()
    render_primer()
    render_guides(GUIDE_PAGES, 4 + len(PRIMER), 'guide', 'User guide', 1)
    for si, (title, desc, example, words) in enumerate(sections2):
        if si == shell_start:
            dest('pfsh', 'PFSH', 1)
            render_guides(SHELL_GUIDES, shell_page, 'shell', 'PFSH', 2)
        for j, chunk in enumerate(plans[si]):
            n = starts[si] + j
            if j == 0:
                dest(f's{si}', title, 2 if si >= shell_start else 1)
            c.bookmarkPage(f'page{n}')
            frame(n, title, f'Reference  /  {si + 1:02d}' + (f'  /  continued {j + 1}' if j else ''))
            y = 648
            if j == 0:
                y = para(36, y, desc, size=11, leading=15, fill=muted) - 7
                color(pale)
                c.roundRect(36, y - 23, 540, 27, 5, fill=1, stroke=0)
                txt(46, y - 13, example, 'Courier', 10, navy)
                y -= 42
            else:
                y -= 4
            txt(36, y, 'WORD / STACK EFFECT / EXAMPLE', 'Helvetica-Bold', 8, teal)
            y -= 12
            line(36, y, 576, y)
            y -= 5
            for row in chunk:
                y = render_reference_row(row, y)
            if j == 0:
                for note in section_notes[title]:
                    y -= 30
                    txt(36, y, note['heading'], 'Helvetica-Bold', 12, navy)
                    for paragraph in note['paragraphs']:
                        y = para(36, y - 20, paragraph, size=11, leading=16, fill=muted) - 12
            if y < 48:
                raise ValueError(f'{title} exceeds the page height on page {n}')
            end()
    words = sorted(data, key=lambda x: (x.lower(), x))
    for offset in range(0, len(words), per):
        n = index_start + offset // per
        if offset == 0:
            dest('index', 'Alphabetical word index', 1)
        frame(n, 'Alphabetical word index', 'Lookup' + ('  /  continued' if offset else ''))
        txt(36, 646, 'PFSH marks shell-only words. All other entries are shared with configured PyForth.', 'Helvetica', 11, muted)
        for k, w in enumerate(words[offset:offset + per]):
            col = k // 37
            row = k % 37
            x = 36 + col * 182
            y = 619 - row * 15
            txt(x, y, w, 'Courier', 9, navy)
            if w in SHELL_DOCS:
                txt(x + 92, y, 'PFSH', 'Helvetica-Bold', 8, teal)
            elif w in LIBRARY_WORDS['words']:
                txt(x + 92, y, library_source(w), 'Helvetica-Bold', 8, teal)
            txt(x + 145, y, str(wordpage[w]), 'Helvetica', 9, teal)
            c.linkRect('', f'page{wordpage[w]}', (x, y - 3, x + 170, y + 10), relative=0, thickness=0)
        end()
    dest('license', LICENSE[0])
    frame(license_page, LICENSE[0], 'Redistribution')
    txt(36, 636, LICENSE[1], 'Helvetica-Bold', 12, teal)
    y = 596
    for paragraph in LICENSE[2:]:
        y = para(36, y, paragraph, size=11, leading=17) - 18
    if y < 48:
        raise ValueError('License exceeds one page')
    end()
    c.save()

def vocabulary_guide():
    """Show exactly which names each distribution file contributes."""
    lines = [
        f'# PyForth and PFSH {VERSION} vocabulary', '',
        f'With the bundled configuration, **PyForth has {len(common)} names**. '
        f'**PFSH has {len(common | shell)}**, including every PyForth name. '
        'Personal configuration can add or replace words.', '',
        'Run `python3 pfsh.py` for PFSH. '
        'Use `words-in shell` there to list its additions. '
        'Use `[defined] cd .` in either interpreter to check the current session.', '',
        'The [PDF reference](pyforth-reference.pdf) gives stack effects and examples. '
        'The page numbers below refer to that manual.', '',
    ]
    for heading, names in [
            ('PFSH only', shell),
            ('Both programs / built into pyforth.py', builtin),
            ('Both programs / stdlib.fs', library),
            ('Both programs / pyforth.fs', aliases)]:
        lines += [f'## {heading} ({len(names)})', '',
                  '| Word | Stack effect | Meaning | Page |', '|---|---|---|---:|']
        for word in sorted(names):
            desc, effect = data[word]
            effect = effect.replace('|', r'\|')
            desc = html.escape(desc, quote=False)
            lines.append(f'| `{word}` | `{effect.strip()}` | {desc} | {wordpage[word]} |')
        lines.append('')
    lines += [f'## Optional in either program ({len(extras)})', '',
              'Run `"extras.fs" require` from the distribution directory. '
              'These words are absent from both default sessions.', '',
              ' '.join(f'`{name}`' for name in sorted(extras)), '']
    return '\n'.join(lines)


def readme_counts(path):
    """Replace only the marked vocabulary table in the project README."""
    start, end = '<!-- vocabulary:start -->', '<!-- vocabulary:end -->'
    original = path.read_text(encoding='utf-8')
    before, rest = original.split(start)
    _, after = rest.split(end)
    table = [
        '| Startup | PyForth | PFSH |',
        '| --- | ---: | ---: |',
        f'| Standalone `pyforth.py` | {len(builtin)} | N/A |',
        f'| Bundled configuration | {len(common)} | {len(common | shell)} |',
        f'| With `extras.fs` loaded too | {len(common | extras)} | {len(common | extras | shell)} |',
    ]
    return '\n'.join([before + start, '', *table, '', end + after])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'docs' / 'pyforth-reference.pdf')
    index_options = parser.add_mutually_exclusive_group()
    index_options.add_argument('--update-index', action='store_true', help='Write the word index')
    index_options.add_argument('--check-index', action='store_true', help='Check the word index')
    args = parser.parse_args()
    if args.update_index or args.check_index:
        index = ROOT / 'docs' / 'word-index.json'
        expected = json.dumps(wordpage, indent=2, sort_keys=True) + '\n'
        vocabulary = ROOT / 'docs' / 'vocabulary.md'
        readme = ROOT / 'README.md'
        for path, text in [(index, expected), (vocabulary, vocabulary_guide()),
                           (readme, readme_counts(readme))]:
            if args.update_index:
                if not path.exists() or path.read_text(encoding='utf-8') != text:
                    path.write_text(text, encoding='utf-8')
            elif not path.exists() or path.read_text(encoding='utf-8') != text:
                parser.exit(1, f'{path.name} is stale. Run build_reference.py --update-index.\n')
    else:
        build(args.output)
if __name__ == '__main__':
    main()
