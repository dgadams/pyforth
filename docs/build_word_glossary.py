#!/usr/bin/env python3
"""Vocabulary descriptions, stack effects and examples for the cheat sheet.

The QDF glossary renderer is retained for the earlier layout."""

import re
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Words defined in stdlib.fs or pyforth.conf have no entry in WORD_INFO.
LIBRARY_HELP = {
    'all?': 'Test whether every item satisfies a predicate',
    'any?': 'Test whether any item satisfies a predicate',
    'empty?': 'Test whether a collection is empty',
    'enumerate': 'Return index/value tuples',
    'find': 'Return the first matching value and a success flag',
    'first': 'Get the first element of a sequence',
    'flatten': 'Flatten one level of iterables into a list',
    'last': 'Get the last element of a sequence',
    'merged': 'Merge dictionaries into a new dictionary',
    'rest': 'Return a sequence without its first element',
    'skip': 'Skip the first n elements',
    'take': 'Take the first n elements',
    'unique': 'Remove duplicates while preserving order',
    'zip': 'Pair elements from two sequences',
    'append-line': 'Append a value and a newline to a text file',
    'args': 'Return script arguments as a list, excluding the program name',
    'array': 'Define a zero-filled list of n items',
    'average': 'Return the arithmetic mean of a nonempty list',
    'clamp': 'Limit a value to the inclusive range from lo to hi',
    'cube': 'Raise a number to the third power',
    'date': 'Return the local date as YYYY-MM-DD',
    'deg>rad': 'Convert degrees to radians',
    'die': 'Print a message to standard error and exit with status 1',
    'enum': 'Define a constant with the current value and return the next value',
    'even?': 'Return whether an integer is even',
    'gcd': 'Return the greatest common divisor of two integers',
    'getenv-or': 'Read an environment variable, using a default if empty or unset',
    'lcm': 'Return the least common multiple of two integers',
    'lines': 'Split a string at line boundaries',
    'ls': 'List the current directory in long format',
    'odd?': 'Return whether an integer is odd',
    'phi': 'Golden ratio constant',
    'println': 'Print a value followed by a newline',
    'prod': 'Multiply the numbers in a list',
    'pwd': 'Print the current working directory',
    'rad>deg': 'Convert radians to degrees',
    'read-lines': 'Read a text file into a list of lines',
    'sh': 'Run a shell command and discard its exit status',
    'sh?': 'Run a shell command and report whether it succeeded',
    'sq': 'Square a number',
    'sum': 'Add the numbers in a list',
    'time': 'Return the local time as HH:MM:SS',
    'unlines': 'Join a list of strings with newlines',
    'within': 'Return whether a value is at least lo and less than hi',
}

# Stack effects for the words in stdlib.fs and pyforth.conf.
LIBRARY_EFFECTS = {
    'all?': 'seq xt -- flag',
    'any?': 'seq xt -- flag',
    'empty?': 'collection -- flag',
    'enumerate': 'seq -- pairs',
    'find': 'seq xt -- value found?',
    'first': 'seq -- x',
    'flatten': 'seq -- list',
    'last': 'seq -- x',
    'merged': 'dict1 dict2 -- dict3',
    'rest': 'seq -- seq2',
    'skip': 'seq n -- seq2',
    'take': 'seq n -- seq2',
    'unique': 'seq -- list',
    'zip': 'a b -- pairs',
    'append-line': 'x path --',
    'args': '-- list',
    'array': 'n "name" --',
    'average': 'list -- mean',
    'clamp': 'x lo hi -- x\u0027',
    'cube': 'n -- n^3',
    'date': '-- s',
    'deg>rad': 'deg -- rad',
    'die': 'message --',
    'enum': 'start -- next',
    'even?': 'n -- flag',
    'gcd': 'n1 n2 -- gcd',
    'getenv-or': 'name default -- value',
    'lcm': 'n1 n2 -- lcm',
    'lines': 'str -- list',
    'ls': '--',
    'odd?': 'n -- flag',
    'phi': '-- x',
    'println': 'x --',
    'prod': 'list -- product',
    'pwd': '--',
    'rad>deg': 'rad -- deg',
    'read-lines': 'path -- list',
    'sh': 'cmd --',
    'sh?': 'cmd -- flag',
    'sq': 'n -- n^2',
    'sum': 'list -- total',
    'time': '-- s',
    'unlines': 'list -- str',
    'within': 'n lo hi -- flag',
}


RETURN_EFFECTS = {
    '>r': '-- a',
    'r>': 'a --',
    'r@': 'a -- a',
}


def entries():
    sys.path.insert(0, str(ROOT))
    from pyforth import DOCS, Forth

    forth = Forth()
    forth.load_file(str(ROOT / 'pyforth.conf'))
    words = sorted(forth._all_word_names(), key=lambda word: (word.lower(), word))
    result = []
    for word in words:
        target = forth._resolve(word)
        help_text = DOCS.get(target, '')
        effect_match = re.match(r'^\((.*?)\)', help_text)
        effect = effect_match[1].strip() if effect_match else LIBRARY_EFFECTS.get(target)
        if effect is None:
            raise ValueError(f'Missing stack effect for {word!r}')
        if target != word:
            description = f'Alias for {target}'
        elif word == '{:':
            description = 'Name local values in a definition'
        elif word in DOCS:
            description = re.sub(r'^\(.*?--.*?\)\s*', '', DOCS[word]).strip()
        else:
            description = LIBRARY_HELP.get(word)
        if not description:
            raise ValueError(f'Missing glossary description for {word!r}')
        result.append((word, description, effect, RETURN_EFFECTS.get(target)))
    return result


def word_examples():
    """Read one example per word. ~NL~ separates source lines."""
    examples = {}
    for line in (ROOT / 'docs' / 'word-examples.txt').read_text().splitlines():
        if not line:
            continue
        word, source = line.split('|', 1)
        word = word.strip()
        if word in examples:
            raise ValueError(f'Duplicate example for {word!r}')
        examples[word] = source
    return examples


def example_lines(source):
    lines = []
    for line in source.split('~NL~'):
        lines.extend(textwrap.wrap(line, width=70, break_long_words=False,
                                   break_on_hyphens=False) or [''])
    return lines


def pdf_text(font, size, color, x, y, value):
    value = value.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
    return f'BT /{font} {size} Tf {color} rg 1 0 0 1 {x} {y} Tm ({value}) Tj ET\n'


def text_width(value):
    """Conservative widths for the standard Helvetica font at 10 points."""
    narrow = " ilI.,:;!'|"
    wide = 'MW@%&'
    return sum(3.1 if c in narrow else 9.5 if c in wide else
               7.5 if c.isupper() else 6.1 for c in value)


def wrap_text(value, width=394):
    lines = []
    line = ''
    for word in value.split():
        candidate = f'{line} {word}' if line else word
        if line and text_width(candidate) > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines


def split_effect(effect):
    """Separate data stack items from names read from the source."""
    before, after = effect.split('--', 1)
    source_names = re.findall(r'"([^"]+)"', before)
    before = re.sub(r'"[^"]+"', '', before).split()
    alternatives = [part.split() for part in after.split(' | ')]
    return before, alternatives, source_names


def stack_boxes(items, x, y):
    """Draw stack items from left to right, with the top at the right."""
    out = ''
    if not items:
        return pdf_text('H', 8, '0.32 0.38 0.45', x, y, 'none'), x + 24
    for item in items:
        width = max(17, 4.8 * len(item) + 9)
        out += f'0.94 0.97 0.99 rg 0.68 0.76 0.84 RG 0.5 w {x:.1f} {y-3} {width:.1f} 14 re B\n'
        out += pdf_text('C', 8, '0.1 0.2 0.33', round(x + 4.5, 1), y, item)
        x += width
    return out, x


def stack_diagram(effect, label, y):
    before, alternatives, _ = split_effect(effect)
    out = pdf_text('B', 8, '0.32 0.38 0.45', 170, y, label)
    boxes, x = stack_boxes(before, 185, y)
    out += boxes
    out += f'0.32 0.38 0.45 RG 0.8 w {x+5:.1f} {y+3} m {x+20:.1f} {y+3} l S\n'
    out += f'{x+16:.1f} {y+6} m {x+20:.1f} {y+3} l {x+16:.1f} {y} l S\n'
    x += 26
    for index, items in enumerate(alternatives):
        if index:
            out += pdf_text('H', 8, '0.32 0.38 0.45', x + 3, y, 'or')
            x += 17
        boxes, x = stack_boxes(items, x, y)
        out += boxes
    if x > 576:
        raise ValueError(f'Stack diagram exceeds the page width: {effect}')
    return out


def glossary_pages():
    """Return PDF drawing streams, one per page."""
    navy, ink, muted = '0.1 0.2 0.33', '0.17 0.22 0.28', '0.32 0.38 0.45'
    groups = [[]]
    y = 576
    words = entries()
    examples = word_examples()
    names = {word for word, _, _, _ in words}
    if names != examples.keys():
        raise ValueError(f'Missing examples: {sorted(names - examples.keys())}; '
                         f'obsolete examples: {sorted(examples.keys() - names)}')
    for word, description, effect, return_effect in words:
        _, _, source_names = split_effect(effect)
        if source_names:
            description += ' (reads ' + ', '.join(source_names) + ' from source)'
        lines = wrap_text(description)
        code = example_lines(examples[word])
        height = (56 + 12 * (len(lines) - 1) + 11 * (len(code) - 1)
                  + (18 if return_effect else 0))
        if y - height < 48:
            groups.append([])
            y = 630
        groups[-1].append((word, lines, effect, return_effect, code, y, height))
        y -= height

    pages = []
    total = 29 + len(groups)
    for part, group in enumerate(groups, 1):
        out = '0.1 0.2 0.33 rg 0 738 612 54 re f\n'
        out += pdf_text('B', 10, '0.8 0.88 0.96', 36, 767, 'PYFORTH  /  QUICK REFERENCE')
        out += pdf_text('B', 22, navy, 36, 716, 'Word glossary')
        out += pdf_text('H', 10, muted, 36, 698,
                        'D = data stack, R = return stack, Ex = example code.')
        out += pdf_text('H', 9, muted, 36, 683,
                        'Boxes run from bottom to top. The arrow shows before and after. None means no items shown.')
        if part == 1:
            out += '0.94 0.97 0.99 rg 36 620 540 52 re f\n'
            out += pdf_text('B', 10, navy, 46, 654, 'Example')
            out += pdf_text('C', 10, ink, 170, 654, '3 4 + .')
            out += pdf_text('H', 10, muted, 350, 654, 'Prints 7')
            out += stack_diagram('3 4 -- 7', 'D', 632)
            heading_y = 602
        else:
            heading_y = 658
        out += pdf_text('B', 10, navy, 36, heading_y, 'Word')
        out += pdf_text('B', 10, navy, 170, heading_y, 'Description')
        out += f'0.85 0.88 0.90 RG 0.6 w 36 {heading_y-9} m 576 {heading_y-9} l S\n'
        for word, lines, effect, return_effect, code, row_y, height in group:
            out += pdf_text('C', 10, ink, 36, row_y, word)
            for index, line in enumerate(lines):
                out += pdf_text('H', 10, ink, 170, row_y - index * 12, line)
            diagram_y = row_y - 18 - 12 * (len(lines) - 1)
            out += stack_diagram(effect, 'D', diagram_y)
            if return_effect:
                out += stack_diagram(return_effect, 'R', diagram_y - 18)
            code_y = diagram_y - (36 if return_effect else 18)
            out += pdf_text('B', 8, muted, 170, code_y, 'Ex')
            for index, line in enumerate(code):
                out += pdf_text('C', 9, ink, 190, code_y - index * 11, line)
            out += f'0.89 0.92 0.95 RG 0.4 w 36 {row_y-height+8} m 576 {row_y-height+8} l S\n'
        out += '0.92 0.95 0.97 rg 36 33 540 0.6 re f\n'
        out += pdf_text('H', 8, muted, 36, 19, 'PyForth quick reference')
        out += pdf_text('B', 8, muted, 530, 19, f'{29 + part} / {total}')
        pages.append(out)
    return pages
