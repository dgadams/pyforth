# Copyright (c) 2026 D.G. Adams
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
MODULAR = ROOT / 'modular'
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(MODULAR))

def load_content(name):
    return json.loads((ROOT / 'docs' / 'content' / name).read_text(encoding='utf-8'))

LIBRARY_WORDS = load_content('library-words.json')
PRIMER = load_content('primer.json')
guides = load_content('guides.json')
lessons = PRIMER + guides
chapters = load_content('chapters.json')
PREFACE = load_content('preface.json')
LICENSE = (ROOT / 'LICENSE').read_text(encoding='utf-8').strip().split('\n\n')
EXTENSION_SOURCE = (ROOT / 'docs' / 'extensions.md').read_text(encoding='utf-8')
from pyforth import VERSION, Forth
from forth.words.core import DOCS
from pfsh import Shell
from shell.words import SHELL_DOCS

def vocabulary_layers():
    """Measure clean sessions without loading personal startup files."""
    core = Forth()
    builtin = set(core._all_word_names())
    core.load_file(MODULAR / 'stdlib.fs')
    library = set(core._all_word_names()) - builtin
    core = Forth()
    core.load_file(MODULAR / 'pyforth.fs')
    common = set(core._all_word_names())
    configured = common - builtin - library
    core.load_file(MODULAR / 'extras.fs')
    extras = set(core._all_word_names()) - common
    extended = Shell()
    extended.load_file(MODULAR / 'pyforth.fs')
    names = set(extended._all_word_names())
    shell = names - common
    if not common <= names or shell != set(SHELL_DOCS):
        raise ValueError("PFSH vocabulary and SHELL_DOCS disagree")
    return builtin, library, configured, common, extras, shell


builtin, library, aliases, common, extras, shell = vocabulary_layers()
counts = dict(builtin=len(builtin), library=len(library), configured=len(aliases),
              shared=len(common), shell=len(shell), total=len(common | shell),
              extras=len(extras))
for guide in lessons:
    for block in guide['sections']:
        block['description'] = re.sub(
            r'@([a-z]+)@', lambda m: str(counts[m[1]]), block['description'])


def entries():
    forth = Shell()
    docs = {**DOCS, **SHELL_DOCS}
    forth.load_file(str(MODULAR / 'pyforth.fs'))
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
    for line in (ROOT / 'docs' / 'content' / 'word-examples.txt').read_text(encoding='utf-8').splitlines():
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
    footer(n)


def footer(n):
    line(36, 42, 576, 42)
    txt(36, 25, 'PyForth  /  Guide and Reference', 'Helvetica', 8, muted)
    for x, key, label in [(360, 'reference', 'Reference'), (442, 'index', 'Index')]:
        txt(x, 25, label, 'Helvetica', 8, teal)
        c.linkRect('', key, (x - 3, 19, x + 45, 36), thickness=0)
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
    descriptions = wrap(description, 'Helvetica', 11, 520)
    diagram = diagram_parts(effect, 'D')
    return_effect = return_effects[word]
    return_diagram = diagram_parts(return_effect, 'R') if return_effect else []
    inline = diagram_width(diagram) <= 381
    if diagram_width(diagram) > 540 or diagram_width(return_diagram) > 540:
        raise ValueError(f'Stack diagram exceeds page width for {word!r}')
    code = code_lines(examples[word])
    height = (56 + 14 * (len(descriptions) - 1) + 14 * (len(code) - 1)
              + (0 if inline else 21) + (21 if return_diagram else 0))
    return (word, descriptions, diagram, return_diagram, inline, code, height)


plans = []
for title, desc, example, words in sections2:
    chunks = []
    chunk, used = [], 0
    for word in words:
        row = reference_row(word)
        # Only the first page needs space for the introduction and example.
        capacity = 552 if chunks else 440
        if chunk and used + row[-1] > capacity:
            chunks.append(chunk)
            chunk, used = [], 0
        chunk.append(row)
        used += row[-1]
    if chunk:
        chunks.append(chunk)
    # Keep each word with its diagram and example. Share a short final
    # page with its predecessor without changing the topic order.
    if len(chunks) > 1:
        left, right = chunks[-2:]
        gap = sum(row[-1] for row in left) - sum(row[-1] for row in right)
        while len(left) > 1 and gap > left[-1][-1]:
            gap -= 2 * left[-1][-1]
            right.insert(0, left.pop())
    plans.append(chunks)

starts = []
chapter_pages = {}
lesson_pages = {}
page = 4
for lesson in lessons:
    chapter = lesson['chapter']
    if chapter not in chapter_pages:
        chapter_pages[chapter] = page
        page += 1
    lesson_pages[lesson['title']] = page
    page += 1
if list(chapter_pages) != list(chapters) or len(lesson_pages) != len(lessons):
    raise ValueError('Check chapter order and unique lesson titles')
shell_page = chapter_pages['PFSH']


def nav_row(x, y, width, title, number, key):
    size = min(11, (width - 29) / stringWidth(title, 'Helvetica', 1))
    txt(x, y, title, 'Helvetica', size, navy)
    c.setFont('Helvetica-Bold', 10)
    color(teal)
    c.drawRightString(x + width, y, str(number))
    line(x, y - 6, x + width, y - 6)
    c.linkRect('', key, (x, y - 5, x + width, y + 13), thickness=0)


def part_header(n, number, title, subtitle):
    """A common opening page for teaching chapters and lookup sections."""
    color(navy)
    c.rect(0, 595, W, 197, fill=1, stroke=0)
    txt(42, 749, f'PYFORTH  /  {VERSION}', 'Helvetica-Bold', 10, '#a9d9d7')
    txt(477, 685, f'{number:02d}', 'Helvetica-Bold', 78, '#395b73')
    txt(42, 680, title, 'Helvetica-Bold', 30, '#ffffff')
    txt(43, 636, subtitle, 'Helvetica', 13, '#c5e8e6')
    footer(n)


def chapter_key(name):
    return 'pfsh' if name == 'PFSH' else f'chapter{chapter_pages[name]}'


def extension_sections(source):
    sections = []
    title = 'Extensions'
    body = []
    for line_text in source.splitlines():
        if line_text.startswith('## '):
            if any(item.strip() for item in body):
                sections.append((title, body))
            title, body = line_text.lstrip('#').strip(), []
        elif line_text.startswith('# '):
            continue
        else:
            body.append(line_text)
    if any(item.strip() for item in body):
        sections.append((title, body))
    return sections


EXTENSION_SECTIONS = extension_sections(EXTENSION_SOURCE)


def extension_operations(lines):
    """Convert a Markdown topic to simple text, code and spacing operations."""
    operations = []
    in_code = False
    code = []
    for source_line in lines:
        line_text = source_line.rstrip()
        if line_text.lstrip().startswith(('```', '~~~')):
            if in_code:
                operations.append(('code', code))
                code = []
            in_code = not in_code
            continue
        if in_code:
            code.append(line_text)
            continue
        if not line_text:
            operations.append(('gap', 7))
            continue
        if line_text.startswith(('### ', '#### ', '##### ', '###### ')):
            depth = len(line_text) - len(line_text.lstrip('#'))
            operations.append(('heading', (depth, line_text[depth:].strip())))
            continue
        if line_text.startswith('|'):
            line_text = '  '.join(part.strip().strip('`')
                                  for part in line_text.strip('|').split('|'))
            if set(line_text.replace(' ', '')) <= {'-', '|', ':'}:
                continue
        line_text = re.sub(r'`([^`]+)`', r'\1', line_text)
        line_text = re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', line_text)
        if line_text.startswith('- '):
            line_text = '- ' + line_text[2:]
        operations.append(('text', wrap(line_text, 'Helvetica', 9.5, 520)))
    if code:
        operations.append(('code', code))
    return operations


def extension_operation_height(operation):
    """Estimate a rendered Markdown operation's vertical space."""
    kind, value = operation
    if kind == 'gap':
        return value
    if kind == 'heading':
        return 24
    if kind == 'code':
        return 5 + 11 * len(value)
    return 3 + 13 * len(value)


def _extension_subsections(operations):
    """Group each level-three subsection with all of its following content."""
    groups = []
    current = []
    for operation in operations:
        kind, value = operation
        starts_subsection = (kind == 'heading' and value[0] == 3)
        if starts_subsection and current:
            groups.append(current)
            current = []
        current.append(operation)
    if current:
        groups.append(current)
    return groups


def paginate_extension(lines):
    """Keep subsections together where possible and split oversized ones."""
    pages = [[]]
    y = 646
    for group in _extension_subsections(extension_operations(lines)):
        height = sum(extension_operation_height(op) for op in group)
        if height <= 594:
            if pages[-1] and y - height < 52:
                pages.append([])
                y = 646
            pages[-1].extend(group)
            y -= height
            continue

        for index, operation in enumerate(group):
            height = extension_operation_height(operation)
            if operation[0] == 'heading' and index + 1 < len(group):
                height += extension_operation_height(group[index + 1])
            if y - height < 52 and pages[-1]:
                pages.append([])
                y = 646
            operation_height = extension_operation_height(operation)
            pages[-1].append(operation)
            y -= operation_height
    return pages


EXTENSION_PAGES = [paginate_extension(lines) for _, lines in EXTENSION_SECTIONS]
EXTENSION_STARTS = []
_extension_next = 1
for _pages in EXTENSION_PAGES:
    EXTENSION_STARTS.append(_extension_next)
    _extension_next += len(_pages)

# Extensions is a standalone section between the lessons and word reference.
extensions_page = page
page += _extension_next
reference_page = page
page += 1
for chunks in plans:
    starts.append(page)
    page += len(chunks)
index_start = page
index_entries = index_start + 1
license_page = index_entries + (len(data) + 110) // 111
wordpage = {
    row[0]: starts[i] + j
    for i, chunks in enumerate(plans)
    for j, chunk in enumerate(chunks)
    for row in chunk
}


def contents(license_page):
    dest('contents', 'Contents')
    frame(3, 'Contents', 'Navigation')
    para(36, 642, 'Select a section title for its opening example, or go straight to a lesson.')
    for col, names in enumerate((list(chapters)[:2], list(chapters)[2:])):
        x, y = 36 + col * 288, 598
        for name in names:
            txt(x, y, name, 'Helvetica-Bold', 13, teal)
            txt(x + 233, y, str(chapter_pages[name]), 'Helvetica-Bold', 10, teal)
            c.linkRect('', chapter_key(name), (x, y - 5, x + 252, y + 14), thickness=0)
            y -= 24
            for i, lesson in enumerate(lessons):
                if lesson['chapter'] == name:
                    title = lesson['title']
                    nav_row(x, y, 252, title, lesson_pages[title], f'lesson{i}')
                    y -= 21
            y -= 14
        if y < 42:
            raise ValueError('Contents exceeds page height')
    txt(x, y, 'Lookup and license', 'Helvetica-Bold', 13, teal)
    for title, n, key in [('Extensions', extensions_page, 'extensions'),
                          ('Word reference', reference_page, 'reference'),
                          ('Alphabetical word index', index_start, 'index'),
                          (LICENSE[0], license_page, 'license')]:
        y -= 23
        if y < 54:
            raise ValueError('Contents links exceed page height')
        nav_row(x, y, 252, title, n, key)
    end()


def chapter_opener(name):
    example = chapters[name]
    topics = [(i, lesson['title']) for i, lesson in enumerate(lessons)
              if lesson['chapter'] == name]
    dest(chapter_key(name), name)
    part_header(chapter_pages[name], list(chapters).index(name) + 1, name,
                f"{len(topics)} lessons    /    Pages {lesson_pages[topics[0][1]]}"
                f" to {lesson_pages[topics[-1][1]]}")
    txt(42, 545, example['heading'], 'Helvetica-Bold', 17, navy)
    y = para(42, 516, example['description'], width=517, size=12, leading=17) - 8
    color(pale)
    c.rect(42, y - 69, 528, 75, fill=1, stroke=0)
    for j, row in enumerate(example['code']):
        txt(56, y - 13 - 16 * j, row, 'Courier', 11, navy)
    txt(56, y - 54, 'OUTPUT', 'Helvetica-Bold', 9, teal)
    txt(116, y - 54, example['expected'], 'Courier-Bold', 11, navy)
    y -= 112
    txt(42, y, 'In this section', 'Helvetica-Bold', 13, teal)
    step = min(32, (y - 64) / len(topics))
    if step < 20:
        raise ValueError(f'Too many lessons in {name}')
    for i, title in topics:
        y -= step
        nav_row(42, y, 528, title, lesson_pages[title], f'lesson{i}')
    end()


def lesson_body(lesson, size, draw):
    """Measure and render with the same line breaks and example spacing."""
    x, width, y = 56, 500, 646
    def paragraph(text, intro=False):
        nonlocal y
        point = size + 1 if intro else size
        for row in wrap(text, 'Times-Roman', point, width):
            if draw:
                txt(x, y, row, 'Times-Roman', point, navy if intro else ink)
            y -= point * 1.32
        y -= 9 if intro else 3

    code_step = 13 if sum(len(b.get('code', [])) for b in lesson['sections']) > 15 else 14
    paragraph(lesson['lead'], True)
    for block in lesson['sections']:
        heading = block['heading']
        if stringWidth(heading, 'Helvetica-Bold', 12) > width:
            raise ValueError(f'Example title too wide: {heading}')
        if draw:
            txt(x, y, heading, 'Helvetica-Bold', 12, teal)
        y -= 18
        paragraph(block['description'])
        steps = 'steps' in block
        rows = block['steps'] if steps else block['code']
        font = 'Helvetica' if steps else 'Courier'
        point = min(10.5, 476 / max(stringWidth(t, font, 1) for t in rows))
        if point < 8.5:
            raise ValueError(f"Example too wide in {lesson['title']}")
        height = code_step * len(rows) + 9
        if draw:
            color(pale)
            c.rect(x, y - height + 5, width, height, fill=1, stroke=0)
            color(teal)
            c.rect(x, y - height + 5, 2, height, fill=1, stroke=0)
            for j, row in enumerate(rows):
                txt(x + 12, y - 10 - code_step * j, row, font, point, navy)
        y -= height + 19
        if 'expected' in block:
            output = block['expected'].splitlines()
            if draw:
                txt(x + 10, y + 4, 'OUTPUT', 'Helvetica-Bold', 8, teal)
                for j, row in enumerate(output):
                    txt(x + 64, y + 4 - j * 13, row, 'Courier-Bold', 10, navy)
            y -= 23 + 13 * (len(output) - 1)
    if lesson.get('close'):
        paragraph(lesson['close'])
    return y


def render_lessons():
    chapter = None
    for i, lesson in enumerate(lessons):
        if chapter != lesson['chapter']:
            chapter = lesson['chapter']
            chapter_opener(chapter)
        dest(f'lesson{i}', lesson['title'], 1)
        frame(lesson_pages[lesson['title']], lesson['title'], chapter)
        for size in (13, 12.75, 12.5, 12.25, 12, 11.75, 11.5, 11.25, 11):
            if lesson_body(lesson, size, False) >= 45:
                break
        else:
            raise ValueError(f"Shorten {lesson['title']}")
        lesson_body(lesson, size, True)
        end()


def reference_contents():
    dest('reference', 'Word reference')
    part_header(reference_page, 6, 'Word reference',
                f'{len(data)} words    /    {len(sections2)} topics')
    txt(36, 548, 'How to read a stack diagram', 'Helvetica-Bold', 15, navy)
    txt(36, 515, 'swap', 'Courier-Bold', 12, navy)
    draw_diagram(diagram_parts('a b -- b a', 'D'), 107, 515)
    txt(329, 515, 'Ex   3 4 swap .s', 'Courier', 11, navy)
    para(36, 484, 'D marks the data stack and R the return stack. Read each side with the top item '
         'on the right. SWAP takes 3 and 4 from the blue input side and leaves 4 and 3 on the '
         'green output side. The top item is now 3. The example uses .s to show both items.', width=532)
    for i, (title, *_) in enumerate(sections2):
        col, row = divmod(i, (len(sections2) + 1) // 2)
        if row >= 12:
            raise ValueError('Reference directory exceeds page height')
        nav_row(36 + 282 * col, 400 - 29 * row, 258, title, starts[i], f's{i}')
    nav_row(36, 81, 540, 'Alphabetical word index', index_start, 'index')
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
        txt(36, yy, description, 'Helvetica', 11, ink)
        yy -= 14
    txt(36, yy - 2, 'Ex', 'Helvetica-Bold', 9, muted)
    for code_line in code:
        txt(58, yy - 2, code_line, 'Courier', 10, navy)
        yy -= 14
    line(36, y - height + 3, 576, y - height + 3)
    return y - height


def markdown_escape(value):
    return value.replace('\\', '\\\\').replace('|', r'\|')


def markdown_id(prefix, value):
    encoded = ''.join(c.lower() if c.isalnum() else f'-{ord(c):x}-' for c in value)
    return f'{prefix}-{encoded.strip("-")}'


def build_markdown(output):
    """Write a Markdown edition from the same content as the PDF."""
    lines = [f'# PyForth {VERSION}: Guide and Reference', '',
             'PyForth and PFSH, the optional Forth shell.', '',
             f'{len(common)} shared names and {len(shell)} PFSH additions.', '',
             f'License: {LICENSE[1]} / {LICENSE[0]}', '', '<a id="contents"></a>',
             '## Contents', '', f'1. [Introduction](#{markdown_id("chapter", "Introduction")})']
    for chapter in dict.fromkeys(lesson['chapter'] for lesson in lessons):
        lines.append(f'- [{chapter}](#{markdown_id("chapter", chapter)})')
        for lesson in (item for item in lessons if item['chapter'] == chapter):
            lines.append(f'  - [{lesson["title"]}](#{markdown_id("lesson", lesson["title"])})')
    lines += [f'- [Extensions](#{markdown_id("chapter", "Extensions")})']
    for title, _ in EXTENSION_SECTIONS:
        lines.append(f'  - [{title}](#{markdown_id("extension", title)})')
    lines += [f'- [Word reference](#{markdown_id("chapter", "Word reference")})']
    for title, *_ in sections2:
        lines.append(f'  - [{title}](#{markdown_id("topic", title)})')
    lines += [f'- [Alphabetical word index](#{markdown_id("chapter", "Alphabetical word index")})',
              f'- [License](#{markdown_id("chapter", "License")})', '',
             f'<a id="{markdown_id("chapter", "Introduction")}"></a>',
             f'## {PREFACE["title"]}', '']
    lines.extend(p for p in PREFACE['paragraphs'])
    for chapter in dict.fromkeys(lesson['chapter'] for lesson in lessons):
        lines += ['', f'<a id="{markdown_id("chapter", chapter)}"></a>', f'## {chapter}']
        for lesson in (item for item in lessons if item['chapter'] == chapter):
            lines += ['', f'<a id="{markdown_id("lesson", lesson["title"])}"></a>',
                      f'### {lesson["title"]}', '', lesson['lead'], '']
            for block in lesson['sections']:
                lines += [f'#### {block["heading"]}', '', block['description'], '']
                if 'steps' in block:
                    lines += block['steps'] + ['']
                else:
                    lines += ['```forth', *block['code'], '```', '']
                if 'expected' in block:
                    expected = html.escape(block['expected'].rstrip('\n'), quote=False)
                    expected = re.sub(r' +(?=\n|$)',
                                      lambda match: '&#32;' * len(match[0]), expected)
                    lines += ['Output:', '', '<pre>', expected, '</pre>', '']
            if lesson.get('close'):
                lines += [lesson['close'], '']
    lines += ['', f'<a id="{markdown_id("chapter", "Extensions")}"></a>', '## Extensions', '']
    for title, body in EXTENSION_SECTIONS:
        lines += [f'<a id="{markdown_id("extension", title)}"></a>', f'### {title}', '']
        lines.extend(body)
    lines += ['', f'<a id="{markdown_id("chapter", "Word reference")}"></a>', '## Word reference', '',
              'Stack effects show the input and output stacks as `( before -- after )`. '
              'The rightmost item is the top of the stack.', '']
    for title, desc, example, words in sections2:
        lines += [f'<a id="{markdown_id("topic", title)}"></a>', f'### {title}', '', desc, '', '```forth', example, '```', '',
                  '| Word | Stack effect | Description | Example |',
                  '|---|---|---|---|']
        for word in words:
            description, effect = data[word]
            _, _, source_names = split_effect(effect)
            if source_names:
                description += ' (reads ' + ', '.join(source_names) + ' from source)'
            example_text = examples[word].replace('~NL~', '<br>')
            lines.append(f'| <a id="{markdown_id("word", word)}"></a>`{markdown_escape(word)}` | `{markdown_escape(effect)}` '
                         f'| {markdown_escape(description)} | `{markdown_escape(example_text)}` |')
        for note in section_notes[title]:
            lines += ['', f'#### {note["heading"]}', '']
            lines.extend(note['paragraphs'])
    lines += ['', f'<a id="{markdown_id("chapter", "Alphabetical word index")}"></a>',
              '## Alphabetical word index', '']
    lines += [f'[`{w}`](#{markdown_id("word", w)})' for w in
              sorted(data, key=lambda x: (x.lower(), x))]
    lines += ['', f'<a id="{markdown_id("chapter", "License")}"></a>',
              '## License', '', LICENSE[1], '']
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text('\n'.join(lines), encoding='utf-8')


def build(output):
    """Render the task-based reference to a PDF."""
    global c
    per = 111
    c = canvas.Canvas(str(output), pagesize=(W, H), pageCompression=1, invariant=1)
    c.setTitle(f'PyForth {VERSION} | Reference')
    c.setAuthor('dgadams')
    c.setCreator('PyForth documentation builder')
    c.setSubject('Language guide, word reference and MIT License')
    dest('cover', 'PyForth reference')
    color(navy)
    c.rect(0, 0, 612, 792, fill=1, stroke=0)
    txt(44, 726, 'FORTH IN PYTHON', 'Helvetica-Bold', 12, '#a9d9d7')
    txt(44, 610, 'PyForth', 'Helvetica-Bold', 50, '#ffffff')
    txt(44, 560, 'Guide and Reference', 'Helvetica', 32, '#ffffff')
    txt(44, 510, f'Version {VERSION}', 'Helvetica-Bold', 16, '#a9d9d7')
    line(44, 471, 568, 471, '#507287')
    txt(44, 425, 'PyForth and PFSH, the optional Forth shell.', 'Helvetica', 15, '#ffffff')
    txt(44, 402, f'{len(common)} shared names and {len(shell)} PFSH additions.',
        'Helvetica', 15, '#ffffff')
    txt(44, 54, f'{LICENSE[1]}  /  {LICENSE[0]}', 'Helvetica', 10, '#a9d9d7')
    c.linkRect('', 'license', (44, 49, 260, 68), thickness=0)
    txt(44, 81, 'PyForth  /  PFSH  /  Extensions  /  Word reference  /  A-Z index  /  License', 'Helvetica', 10, '#a9d9d7')
    for j, (key, title, n) in enumerate([
            ('contents', 'Contents', 3),
            ('pfsh', 'PFSH', shell_page),
            ('extensions', 'Extensions', extensions_page),
            ('reference', 'Word reference', reference_page),
            ('index', 'Alphabetical word index', index_start)]):
        y = 314 - 38 * j
        txt(44, y, title, 'Helvetica', 13, '#ffffff')
        txt(307, y, str(n), 'Helvetica-Bold', 12, '#a9d9d7')
        line(44, y - 10, 332, y - 10, '#507287')
        c.linkRect('', key, (44, y - 8, 332, y + 16), thickness=0)
    end()
    dest('preface', PREFACE['title'])
    frame(2, PREFACE['title'], 'Introduction')
    y = 640
    for p in PREFACE['paragraphs']:
        y = para(36, y, ' '.join(p.split()), size=12, leading=19) - 15
    if y <= 60:
        raise ValueError('Preface exceeds one page')
    end()
    contents(license_page)
    render_lessons()
    render_extensions()
    reference_contents()
    for si, (title, desc, example, words) in enumerate(sections2):
        for j, chunk in enumerate(plans[si]):
            n = starts[si] + j
            if j == 0:
                dest(f's{si}', title, 1)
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
            txt(36, y, 'WORD / STACK EFFECT / DESCRIPTION / EXAMPLE', 'Helvetica-Bold', 8, teal)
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
            guide = None
            if 'include' in words and j == 0:
                guide = 'INCLUDE and REQUIRE'
            elif any(row[0] in ('.', 'type') for row in chunk):
                guide = 'Printing values, text, spaces and newlines'
            if guide:
                lesson = next(i for i, item in enumerate(lessons)
                              if item['title'] == guide)
                if y < 98:
                    raise ValueError(f'{title} overlaps the lesson link')
                nav_row(36, 74, 540, f'Examples  /  {guide}',
                        lesson_pages[guide], f'lesson{lesson}')
            if y < 48:
                raise ValueError(f'{title} exceeds the page height on page {n}')
            end()
    words = sorted(data, key=lambda x: (x.lower(), x))
    dest('index', 'Alphabetical word index')
    part_header(index_start, 7, 'Alphabetical word index',
                f'{len(words)} names    /    Select a range or a word')
    txt(42, 540, 'Where would you look for a word?', 'Helvetica-Bold', 16, navy)
    para(42, 512, 'Names are sorted without regard to case. For symbols like + and .s, '
         'try the first range. Select a range below, then choose a name to jump to its stack '
         'diagram and example. The PFSH label identifies shell-only words.', size=12, leading=18)
    for j, offset in enumerate(range(0, len(words), per)):
        group = words[offset:offset + per]
        nav_row(42, 415 - 35 * j, 528, f'{group[0]}   through   {group[-1]}',
                index_entries + j, f'range{j}')
    txt(42, 275, 'Try a direct lookup', 'Helvetica-Bold', 15, teal)
    for j, (name, question) in enumerate([
            ('.s', 'How can I see my stack without changing it?'),
            ('require', 'How do I load a file just once?'),
            ('save-words', 'How can I keep my latest definitions?'),
            ('jobs', 'Which background jobs are still running?')]):
        nav_row(42, 239 - 36 * j, 528, f'{name}     /     {question}',
                wordpage[name], f'page{wordpage[name]}')
    end()
    for offset in range(0, len(words), per):
        n = index_entries + offset // per
        c.bookmarkPage(f'range{offset // per}')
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
    part_header(license_page, 8, LICENSE[0], 'Copyright and permissions')
    txt(42, 542, LICENSE[1], 'Helvetica-Bold', 14, teal)
    para(42, 500, 'The next page reproduces the license supplied with PyForth. '
         'You can also find it in the LICENSE file at the top of the project directory.',
         width=500, size=13, leading=20)
    nav_row(42, 370, 528, 'Read the complete license', license_page + 1, 'license-text')
    txt(42, 247, 'Return to the guide', 'Helvetica-Bold', 14, teal)
    nav_row(42, 207, 528, 'Contents', 3, 'contents')
    nav_row(42, 173, 528, 'Extensions', extensions_page, 'extensions')
    nav_row(42, 139, 528, 'Word reference', reference_page, 'reference')
    nav_row(42, 105, 528, 'Alphabetical word index', index_start, 'index')
    end()
    dest('license-text', 'License text', 1)
    frame(license_page + 1, LICENSE[0], 'Redistribution')
    txt(36, 636, LICENSE[1], 'Helvetica-Bold', 12, teal)
    y = 596
    for paragraph in LICENSE[2:]:
        y = para(36, y, paragraph, size=11, leading=17) - 18
    if y < 48:
        raise ValueError('License exceeds one page')
    end()
    c.save()


def render_extensions():
    """Render docs/extensions.md as a linked section before word lookup."""
    dest('extensions', 'Extensions')
    part_header(extensions_page, 5, 'Extensions',
                f'{len(EXTENSION_SECTIONS)} topics    /    Embedding and internals')
    txt(42, 548, 'Extension topics', 'Helvetica-Bold', 16, navy)
    for i, (title, _) in enumerate(EXTENSION_SECTIONS):
        nav_row(42, 514 - 26 * i, 528, title, extensions_page + EXTENSION_STARTS[i],
                f'extension{i}')
    end()
    for i, (title, _) in enumerate(EXTENSION_SECTIONS):
        pages = EXTENSION_PAGES[i]
        start_page = extensions_page + EXTENSION_STARTS[i]
        dest(f'extension{i}', title, 1)
        for page_index, operations in enumerate(pages):
            page_number = start_page + page_index
            frame(page_number, title, 'Extensions' +
                  ('  /  continued' if page_index else ''))
            y = 646
            for kind, value in operations:
                if kind == 'gap':
                    y -= value
                elif kind == 'heading':
                    depth, heading = value
                    y -= 3
                    txt(42, y, heading, 'Helvetica-Bold', 12 if depth == 3 else 10.5, navy)
                    y -= 21
                elif kind == 'code':
                    y -= 5
                    for row in value:
                        txt(48, y, row, 'Courier', 8.5, navy)
                        y -= 11
                else:
                    for row in value:
                        txt(42, y, row, size=9.5, fill=ink)
                        y -= 13
                    y -= 3
            end()

def vocabulary_guide():
    """Show exactly which names each distribution file contributes."""
    lines = [
        f'# PyForth and PFSH {VERSION} vocabulary', '',
        f'With the bundled configuration, **PyForth has {len(common)} names**. '
        f'**PFSH has {len(common | shell)}**, including every PyForth name. '
        'Personal configuration can add or replace words.', '',
        'Run `pfsh` for PFSH. '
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


def readme_reference(path):
    """Refresh the vocabulary table and existing links to manual pages."""
    start, end = '<!-- vocabulary:start -->', '<!-- vocabulary:end -->'
    original = path.read_text(encoding='utf-8')
    links = {
        'Printing values, text, spaces and newlines': lesson_pages['Printing values, text, spaces and newlines'],
        'INCLUDE and REQUIRE': lesson_pages['INCLUDE and REQUIRE'],
        'PFSH guide': shell_page,
        'Extensions': extensions_page,
        'Word reference': reference_page,
        'Alphabetical index': index_start,
        'worked example and recovery steps': lesson_pages['Saving interactive definitions'],
        'the reference': lesson_pages['What runs during compilation?'],
        'the compiler words': wordpage['literal'],
    }
    for label, number in links.items():
        prefix = f'[{label}](docs/pyforth-reference.pdf#page='
        original = re.sub(re.escape(prefix) + r'\d+\)', f'{prefix}{number})', original)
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


def source_bundle():
    """Match tail -n +1 with the same file headers on all platforms."""
    paths = sorted(path for path in MODULAR.rglob('*')
                   if path.is_file() and path.suffix in ('.py', '.fs'))
    return '\n'.join(
        f'==> {path.relative_to(ROOT).as_posix()} <==\n'
        + path.read_text(encoding='utf-8') for path in paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'docs' / 'pyforth-reference.pdf')
    parser.add_argument('--format', choices=('pdf', 'markdown'), default='pdf',
                        help='Output format (default: pdf)')
    index_options = parser.add_mutually_exclusive_group()
    index_options.add_argument('--update-index', action='store_true', help='Update generated text files')
    index_options.add_argument('--check-index', action='store_true', help='Check generated text files')
    args = parser.parse_args()
    if args.update_index or args.check_index:
        index = ROOT / 'docs' / 'word-index.json'
        expected = json.dumps(wordpage, indent=2, sort_keys=True) + '\n'
        vocabulary = ROOT / 'docs' / 'vocabulary.md'
        readme = ROOT / 'README.md'
        for path, text in [(index, expected), (vocabulary, vocabulary_guide()),
                           (ROOT / 'docs' / 'pyforth_sources.txt', source_bundle()),
                           (readme, readme_reference(readme))]:
            if args.update_index:
                if not path.exists() or path.read_text(encoding='utf-8') != text:
                    path.write_bytes(text.encode('utf-8'))
            elif not path.exists() or path.read_text(encoding='utf-8') != text:
                parser.exit(1, f'{path.name} is stale. Run docs/manual.py --update-index.\n')
    else:
        output = args.output
        if args.format == 'markdown' and output == ROOT / 'docs' / 'pyforth-reference.pdf':
            output = ROOT / 'docs' / 'pyforth-reference.md'
        if args.format == 'markdown':
            build_markdown(output)
        else:
            build(output)
if __name__ == '__main__':
    main()
