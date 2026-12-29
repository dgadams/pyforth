"""Build the task-based PyForth cheat sheet. Requires ReportLab."""
from pathlib import Path
import argparse
import sys
import textwrap
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas
ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'docs'))
from build_word_glossary import entries, word_examples, split_effect
from primer import PRIMER
from guide_pages import GUIDE_PAGES
from pyforth import VERSION

data = {w: (d, e) for w, d, e, _ in entries()}
data[':'] = ('Start a named definition: : name ... ;', '--')
# Topics determine the order and primary pages of the reference.
sections = [
    (
        'Stack and values',
        'Manipulate the data stack and inspect its contents.',
        '3 4 over .s',
        (
            'dup drop swap over rot nip tuck 2dup 2drop ?dup clear depth .s ?? >r r> r@'
        ),
    ),
    (
        'Numbers and arithmetic',
        'Division with / produces a float. Use // for floor division.',
        '17 5 /mod .s',
        (
            '+ - * / // /mod mod */ */mod ** abs negate 1+ 1- 2* 2/ min max clamp sq '
            'cube gcd lcm'
        ),
    ),
    (
        'Comparisons and logic',
        'Flags are Python truth values. WITHIN includes the lower bound and excludes the upper bound.',
        '7 0 10 within .',
        (
            '== != < <= > >= 0= 0<> 0< 0> and or xor invert within even? odd? in?'
        ),
    ),
    (
        'Math and number formats',
        'Numeric bases range from 2 to 36. Trigonometric functions use radians.',
        '255 16 to-base type cr',
        (
            'base binary octal decimal hex base-to to-base int float floor ceil round '
            'sqrt isqrt sin cos tan asin acos atan atan2 hypot ln log10 exp pi e phi '
            'deg>rad rad>deg lshift rshift'
        ),
    ),
    (
        'Definitions and storage',
        'Names follow defining words. Use @ and ! for variables and data-space cells.',
        ': square dup * ; 7 square .',
        (
            ': ; :noname variable value constant to +! ! @ ? array enum marker defer is '
            'synonym {: :} recurse'
        ),
    ),
    (
        'Control flow',
        'DO excludes the limit. FOR visits each item. BREAK exits and CONTINUE skips the rest of an iteration.',
        ': count 3 0 do i . loop ; count',
        (
            'if else then endif do ?do loop +loop for endfor i j break continue leave unloop begin until again '
            'while repeat case of endof endcase exit'
        ),
    ),
    (
        'Execution and errors',
        'Execution tokens can be obtained with the tick or bracket-tick. CATCH returns an error code.',
        "' + 2 3 rot execute .",
        (
            '\' [\'] execute catch throw abort abort" assert (bye)'
        ),
    ),
    (
        'Strings and text',
        'String operations return Python strings. Prefix and suffix tests are case-sensitive.',
        '"notes.fs" ".fs" ends-with? .',
        (
            's" str nl len get slice substr split join lines unlines strip lower upper '
            'replace starts-with? ends-with? format'
        ),
    ),
    (
        'Lists and dictionaries',
        'APPEND and SET return the collection. MAP, FILTER and REDUCE use execution tokens.',
        "[] 1 append 2 append 0 ' + reduce .",
        (
            '[] {} () append extend insert remove index count pop copy list dict tuple tuple? get set keys values items '
            'has-key? delete update get-default len range range-step reverse sort each map filter reduce sum '
            'prod average empty? first last rest take skip zip enumerate flatten unique merged '
            'any? all? find'
        ),
    ),
    (
        'Input and output',
        'Use TYPE for strings and . for values. EMIT prints a Unicode code point.',
        '42 . cr "hello" type cr',
        (
            '. .r .s ." .( cr emit bl space spaces type println etype ecr accept key '
            'page typeof'
        ),
    ),
    (
        'Files and paths',
        'File words use UTF-8 text. Check the returned I/O result when using file handles.',
        '"notes.txt" file-exists? .',
        (
            'slurp-file write-file append-file read-lines append-line open-file '
            'create-file close-file read-line write-line r/o r/w w/o path-join '
            'file-exists? dir-exists? include require'
        ),
    ),
    (
        'Date, time and timing',
        'TIME and DATE use local time. EPOCH is wall-clock Unix milliseconds. MONO-MS is monotonic and suited to elapsed time. MS waits in milliseconds.',
        'mono-ms 100 ms mono-ms swap - . cr',
        (
            'time date time&date epoch ms mono-ms'
        ),
    ),
    (
        'Arguments, environment and commands',
        'Argument 0 is the program name. SYSTEM returns an exit code; SH> captures output.',
        'argc . cr args . cr',
        (
            'arg argc args next-arg shift-args getenv getenv-or setenv unsetenv system '
            'sh> sh sh? $? ls pwd die bye q quit status-on status-off'
        ),
    ),
    (
        'Source syntax and discovery',
        'Use HELP and SEE with a following word name. Comments start with a backslash or use parentheses.',
        'help mono-ms',
        (
            '( \\ char [char] [defined] [undefined] help see words words-in words-like '
            'evaluate py: ;py py-call py-eval'
        ),
    ),
]
seen = set()
sections2 = []
for title, desc, example, words in sections:
    words = words.split()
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
for chunks in plans:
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
    for i, (title, blocks) in enumerate(PRIMER):
        if i == 0:
            dest('primer', 'Beginner primer', 1)
        frame(4 + i, title, f'Beginner primer  /  {i + 1} of {len(PRIMER)}')
        y = 640
        for heading, description, code in blocks:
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


def render_guides():
    for i, (title, blocks) in enumerate(GUIDE_PAGES):
        dest(f'guide{i}', title, 1)
        frame(4 + len(PRIMER) + i, title, 'User guide')
        y = 640
        for heading, description, code in blocks:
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


def render_reference_row(row, y):
    word, descriptions, diagram, return_diagram, inline, code, height = row
    txt(36, y - 11, word, 'Courier-Bold', 11, navy)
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
    c.setAuthor('PyForth')
    dest('cover', 'PyForth reference')
    color(navy)
    c.rect(0, 0, 612, 792, fill=1, stroke=0)
    txt(44, 726, 'LANGUAGE REFERENCE', 'Helvetica-Bold', 12, '#a9d9d7')
    txt(44, 610, 'PyForth', 'Helvetica-Bold', 50, '#ffffff')
    txt(44, 560, 'Reference', 'Helvetica', 32, '#ffffff')
    txt(44, 510, f'Version {VERSION}', 'Helvetica-Bold', 16, '#a9d9d7')
    line(44, 471, 568, 471, '#507287')
    txt(44, 425, 'A task-based reference for the interpreter,', 'Helvetica', 15, '#ffffff')
    txt(44, 402, 'bundled library and language syntax.', 'Helvetica', 15, '#ffffff')
    txt(44, 81, 'Primer  /  User guide  /  Word reference  /  A-Z index', 'Helvetica', 11, '#a9d9d7')
    end()
    dest('preface', 'Author Preface')
    frame(2, 'Author Preface', 'Introduction')
    pref = (ROOT / 'docs/preface.txt').read_text().strip().split('\n\n', 1)[1]
    y = 640
    for p in pref.split('\n\n'):
        y = para(36, y, ' '.join(p.split()), size=12, leading=19) - 15
    if y <= 60:
        raise ValueError('Preface exceeds one page')
    end()
    dest('contents', 'Contents')
    frame(3, 'Contents', 'Navigation')
    txt(36, 646, 'Select a topic or use the A-Z index at the end.', 'Helvetica', 11, muted)
    y = 612
    navigation = [('Beginner primer', 4, 'primer')]
    navigation += [(title, 4 + len(PRIMER) + i, f'guide{i}')
                   for i, (title, _) in enumerate(GUIDE_PAGES)]
    navigation += [(title, starts[i], f's{i}')
                   for i, (title, *_) in enumerate(sections2)]
    navigation += [('Alphabetical word index', index_start, 'index')]
    for title, page_number, target in navigation:
        txt(42, y, title, 'Helvetica-Bold', 11, navy)
        txt(539, y, str(page_number), 'Helvetica', 10, teal)
        c.linkRect('', target, (36, y - 6, 576, y + 13), relative=0, thickness=0)
        line(36, y - 9, 576, y - 9)
        y -= 27
    para(36, 105, 'D = data stack, R = return stack, Ex = example. Blue boxes show inputs, green boxes show outputs. The top of each stack is on the right.', size=10, leading=14, fill=muted)
    end()
    render_primer()
    render_guides()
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
            txt(36, y, 'WORD / STACK EFFECT / EXAMPLE', 'Helvetica-Bold', 8, teal)
            y -= 12
            line(36, y, 576, y)
            y -= 5
            for row in chunk:
                y = render_reference_row(row, y)
            if title == 'Date, time and timing' and j == 0:
                y -= 30
                txt(36, y, 'Choosing a clock', 'Helvetica-Bold', 12, navy)
                y = para(36, y - 20, 'Use mono-ms before and after an operation to measure elapsed milliseconds. Its origin is unspecified. Epoch follows the system wall clock, which can change during a run.', size=11, leading=16, fill=muted)
                y = para(36, y - 12, 'For a single local date and time snapshot, use time&date. The six values are seconds, minutes, hours, day, month and year.', size=11, leading=16, fill=muted)
            if y < 48:
                raise ValueError(f'{title} exceeds the page height on page {n}')
            end()
    words = sorted(data, key=lambda x: (x.lower(), x))
    per = 111
    for offset in range(0, len(words), per):
        n = index_start + offset // per
        if offset == 0:
            dest('index', 'Alphabetical word index', 1)
        frame(n, 'Alphabetical word index', 'Lookup' + ('  /  continued' if offset else ''))
        txt(36, 646, 'Select a word or page number to open its reference page.', 'Helvetica', 11, muted)
        for k, w in enumerate(words[offset:offset + per]):
            col = k // 37
            row = k % 37
            x = 36 + col * 182
            y = 619 - row * 15
            txt(x, y, w, 'Courier', 9, navy)
            txt(x + 145, y, str(wordpage[w]), 'Helvetica', 9, teal)
            c.linkRect('', f'page{wordpage[w]}', (x, y - 3, x + 170, y + 10), relative=0, thickness=0)
        end()
    c.save()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / f'pyforth-reference-{VERSION}.pdf')
    args = parser.parse_args()
    build(args.output)
if __name__ == '__main__':
    main()
