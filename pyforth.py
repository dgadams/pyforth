#!/usr/bin/env python3
"""Interactive Forth interpreter in Python with mixed types & shell hooks.

Sections, each under a banner comment you can search for:
  version and vocabulary, strings and tokenizer, operator tables, word help,
  platform helpers, terminal and REPL, exceptions, numbers, the interpreter
  (subdivided by topic), command line.
"""

import atexit
import contextlib
import errno
import io
import math
import operator
import os
import re
import shutil
import signal
import subprocess
import sys
import textwrap
import time
import unittest
import unicodedata
from pathlib import Path

# Optional on some platforms (notably native Windows).
try:
    import readline
except ImportError:
    readline = None
try:
    import termios
    import tty
except ImportError:
    termios = tty = None
    import msvcrt

# ----------------------------------------------------------------------
# Version and parser vocabulary
# ----------------------------------------------------------------------

VERSION = "0.14.0"


# Words that only have meaning inside the parser, for WORDS and completion.
SYNTAX = (
    ':', ';', '(', '\\', '."', 'py:', ';py', "[']", ':noname', 's"',
    'abort"', '.(', 'char', '[char]', 'recurse', 'else', 'then', 'endif',
    'loop', '+loop', 'endfor', 'while', 'repeat', 'until', 'again', 'of', 'endof',
    'endcase', '{:', ':}', '[defined]', '[undefined]',
)


# Block openers and closers for multi-line interactive REPL buffering.
BLOCK_OPENERS = {
    'if': ('then', 'endif'),
    'do': ('loop', '+loop'),
    '?do': ('loop', '+loop'),
    'for': ('endfor',),
    'begin': ('until', 'again', 'repeat'),
    'case': ('endcase',),
}


BLOCK_CLOSERS = {c for closers in BLOCK_OPENERS.values() for c in closers}


# Syntax words that read a following name and are not dictionary entries.
# Dictionary parsing words advertise the same thing with their .names count.
PARSE_SKIP = {
    'char': 1, '[char]': 1, "[']": 1,
    '[defined]': 1, '[undefined]': 1,
}


# The token after one of these is a plain name, even if it looks like a
# comment or string opener.
NAME_WORDS = {*PARSE_SKIP, 'help', 'see', 'words-like'}


# ----------------------------------------------------------------------
# String literals and tokenizer patterns
# ----------------------------------------------------------------------

# A quoted body: a backslash always takes the next character, so \" stays
# inside the string.
QUOTED = r'"(?:\\[\s\S]|[^"\\])*"'

# Match quoted text and comments before ordinary words.
TOKEN_PATTERN = re.compile(
    r'(?<!\S)(?i:\.|s|abort)' + QUOTED
    + r'|(?<!\S)\.\([^)]*\)|' + QUOTED
    + r'|(?<!\S)\(\s[^)]*\)|(?<!\S)\\.*|\S+'
)
WORD_PATTERN = re.compile(r'\S+')
STRING_PATTERN = re.compile(r'(?i:\.|s|abort)?' + QUOTED)

ESCAPES = {'\\': '\\', '"': '"', "'": "'", 'a': '\a', 'b': '\b',
           'f': '\f', 'n': '\n', 'r': '\r', 't': '\t', 'v': '\v'}


def decode_escapes(text):
    """Apply Python's string escapes; unknown ones are kept as written."""
    result = []
    i = 0
    while i < len(text):
        char = text[i]
        i += 1
        if char != '\\' or i == len(text):
            result.append(char)
            continue
        code = text[i]
        i += 1
        if code in ESCAPES:
            result.append(ESCAPES[code])
        elif code in '01234567':
            digits = code
            while i < len(text) and len(digits) < 3 and text[i] in '01234567':
                digits += text[i]
                i += 1
            result.append(chr(int(digits, 8)))
        elif code in 'xuU':
            size = {'x': 2, 'u': 4, 'U': 8}[code]
            digits = text[i:i + size]
            if len(digits) != size or any(c not in '0123456789abcdefABCDEF' for c in digits):
                raise SyntaxError(f'Expected {size} hex digits after \\{code}')
            value = int(digits, 16)
            if value > 0x10ffff or 0xd800 <= value <= 0xdfff:
                raise SyntaxError('Invalid Unicode scalar value in string escape')
            result.append(chr(value))
            i += size
        elif code == 'N':
            end = text.find('}', i + 1)
            if i >= len(text) or text[i] != '{' or end < 0:
                raise SyntaxError('Expected {name} after \\N')
            name = text[i + 1:end]
            try:
                result.append(unicodedata.lookup(name))
            except KeyError:
                raise SyntaxError(f'Unknown Unicode character name: {name}') from None
            i = end + 1
        else:
            result.append('\\' + code)  # as Python does
    return ''.join(result)


def string_value(token):
    """Decoded text of a "..", s", .", abort" or .( token."""
    if token.startswith('"'):
        return decode_escapes(token[1:-1])
    # After a string word, one space is the delimiter, not part of the text.
    start = 2 if token.startswith('.(') else token.index('"') + 1
    return decode_escapes(token[start:-1].removeprefix(' '))


# ----------------------------------------------------------------------
# Stack shuffles and operator tables
# ----------------------------------------------------------------------

# name: (items taken, order they are pushed back; 0 is the deepest)
SHUFFLES = {
    'dup': (1, (0, 0)), 'drop': (1, ()), 'swap': (2, (1, 0)),
    'over': (2, (0, 1, 0)), 'rot': (3, (1, 2, 0)), 'nip': (2, (1,)),
    'tuck': (2, (1, 0, 1)), '2dup': (2, (0, 1, 0, 1)), '2drop': (2, ()),
    
    
}


def _append(lst, item):
    lst.append(item)
    return lst


def _set_item(container, val, key):
    container[key] = val
    return container


def _mutate(container, method, *args):
    """Call a mutating collection method and return the collection."""
    getattr(container, method)(*args)
    return container


def _delete(container, key):
    del container[key]
    return container


def _format(args, tmpl):
    args = args if isinstance(args, (list, tuple)) else [args]
    return str(tmpl).format(*args)


# name: (items taken, function whose result is pushed)
UNARY_OPERATORS = {
    'negate': operator.neg, 'abs': abs, 'invert': operator.not_,
    '0=': lambda x: x == 0, '0<': lambda x: x < 0,
    '0>': lambda x: x > 0,
    '0<>': lambda x: x != 0,
    '1+': lambda x: x + 1, '1-': lambda x: x - 1,
    '2*': lambda x: x * 2, '2/': lambda x: x // 2,
    'sqrt': math.sqrt, 'isqrt': math.isqrt, 'sin': math.sin, 'cos': math.cos,
    'tan': math.tan, 'asin': math.asin, 'acos': math.acos,
    'atan': math.atan, 'exp': math.exp, 'ln': math.log,
    'log10': math.log10, 'floor': math.floor, 'ceil': math.ceil,
    'round': round, 'int': int, 'float': float, 'str': str,
    'len': len, 'keys': list,
    'values': lambda d: list(d.values()), 'items': lambda d: list(d.items()),
    'copy': lambda x: x.copy(), 'list': list, 'dict': dict,
    'tuple': tuple, 'tuple?': lambda x: isinstance(x, tuple),
    'sort': sorted, 'reverse': lambda x: x[::-1],
    'strip': lambda x: str(x).strip(),
    'upper': lambda x: str(x).upper(),
    'lower': lambda x: str(x).lower(),
}

BINARY_OPERATORS = {
    '+': operator.add, '-': operator.sub, '*': operator.mul,
    '/': operator.truediv, '//': operator.floordiv,
    'mod': operator.mod,
    'min': min, 'max': max, 'atan2': math.atan2, 'hypot': math.hypot,
    'xor': operator.xor,
    'lshift': operator.lshift, 'rshift': operator.rshift,
    '**': operator.pow,
#    '=': operator.eq, '<>': operator.ne, 
    '==': operator.eq, '!=': operator.ne, 
    '<': operator.lt, '>': operator.gt, '<=': operator.le, '>=': operator.ge,
    'and': lambda a, b: bool(a and b),
    'or': lambda a, b: bool(a or b),
    'append': _append, 'get': operator.getitem,
    'extend': lambda xs, ys: _mutate(xs, 'extend', ys),
    'remove': lambda xs, x: _mutate(xs, 'remove', x),
    'index': lambda xs, x: xs.index(x),
    'count': lambda xs, x: xs.count(x),
    'pop': lambda xs, i: xs.pop(i),
    'has-key?': lambda d, key: key in d,
    'delete': _delete,
    'update': lambda d, other: _mutate(d, 'update', other),
    'in?': lambda seq, item: item in seq,
    'range': lambda end, start: list(range(int(start), int(end))),
    'split': lambda x, sep: str(x).split(sep),
    'join': lambda xs, sep: str(sep).join(map(str, xs)),
    'format': _format,
    'starts-with?': lambda s, prefix: str(s).startswith(str(prefix)),
    'ends-with?': lambda s, suffix: str(s).endswith(str(suffix)),
    'path-join': os.path.join,
}

TERNARY_OPERATORS = {
    'set': _set_item,
    'insert': lambda xs, i, x: _mutate(xs, 'insert', i, x),
    'get-default': lambda d, key, default: d.get(key, default),
    'range-step': lambda start, stop, step: list(range(start, stop, step)),
    'replace': lambda x, old, new: str(x).replace(str(old), str(new)),
    'substr': lambda x, i, n: str(x)[int(i):int(i) + int(n)],
    'slice': lambda seq, i, j: seq[int(i):int(j)],
}

# All operators use the same stack convention: pop operands deepest first.
OPERATORS = {
    name: (arity, function)
    for arity, table in ((1, UNARY_OPERATORS), (2, BINARY_OPERATORS),
                         (3, TERNARY_OPERATORS))
    for name, function in table.items()
}

# ----------------------------------------------------------------------
# Word help and categories
# ----------------------------------------------------------------------

# Word help and WORDS-IN categories share one registry.
WORD_INFO = {
    # Stack
    '2drop': ('( a b -- ) Discard top pair of items', ('stack',)),
    '2dup': ('( a b -- a b a b ) Duplicate top pair of items', ('stack',)),
    '>r': ('( a -- ) Move top item onto return stack', ('stack',)),
    'clear': ('( ... -- ) Empty the data stack', ('stack',)),
    'depth': ('( -- n ) Push current stack item count', ('stack',)),
    'drop': ('( a -- ) Discard top stack item', ('stack',)),
    'dup': ('( a -- a a ) Duplicate top stack item', ('stack',)),
    'nip': ('( a b -- b ) Drop second item', ('stack',)),
    'over': ('( a b -- a b a ) Copy second item to top', ('stack',)),
    'r>': ('( -- a ) Move top item from return stack to data stack', ('stack',)),
    'r@': ('( -- a ) Copy top of return stack to data stack', ('stack',)),
    'rot': ('( a b c -- b c a ) Rotate top three items', ('stack',)),
    'swap': ('( a b -- b a ) Swap top two items', ('stack',)),
    'tuck': ('( a b -- b a b ) Copy top item below second item', ('stack',)),

    # Number
    'base': ('( -- addr ) Address of the numeric base (2 through 36)', ('number',)),
    'base-to': ('( s base -- n ) Parse an integer in the given base', ('number',)),
    'binary': ('( -- ) Set numeric base to 2', ('number',)),
    'decimal': ('( -- ) Set numeric base to 10', ('number',)),
    'hex': ('( -- ) Set numeric base to 16', ('number',)),
    'octal': ('( -- ) Set numeric base to 8', ('number',)),
    'to-base': ('( n base -- s ) Format an integer in the given base', ('number',)),

    # Memory
    '!': ('( val addr -- ) Store into variable name or data-space index', ('memory',)),
    '+!': ('( n addr -- ) Increment variable or data-space cell by n', ('memory',)),
    '?': ('( addr -- ) Fetch and print variable or data-space cell', ('memory',)),
    '@': ('( addr -- val ) Fetch from variable name or data-space index', ('memory',)),
    'variable': ('( -- ) Declare variable initialized to 0: variable <name>', ('memory',)),

    # String

    # Input
    'accept': ('( -- s ) Read a line of input', ('input',)),
    'close-file': ('( file -- ior ) Close a file', ('input',)),
    'create-file': ('( path fam -- file ior ) Create or truncate a UTF-8 text file', ('input',)),
    'evaluate': ('( s -- ) Run a string as Forth', ('input',)),
    'include': ('( path -- ) Load and execute a Forth file', ('input',)),
    'key': ('( -- n ) Wait for one keypress', ('input',)),
    'open-file': ('( path fam -- file ior ) Open an existing UTF-8 text file', ('input',)),
    'r/o': ('( -- fam ) Read-only file access mode', ('input',)),
    'r/w': ('( -- fam ) Read/write file access mode', ('input',)),
    'read-line': ('( file -- s flag ior ) Read a line without its terminator; flag is false at EOF', ('input',)),
    'require': ('( path -- ) Include a file only once', ('input',)),
    'w/o': ('( -- fam ) Write-only file access mode', ('input',)),

    # Output
    '.': ('( x -- ) Pop and print item followed by a space', ('output',)),
    '.r': ('( x width -- ) Print right-aligned in the current base', ('output',)),
    '.s': ('( -- ) Non-destructively display stack contents', ('output',)),
    'cr': ('( -- ) Print a newline', ('output',)),
    'emit': ('( n -- ) Print character for Unicode code point n', ('output',)),
    'space': ('( -- ) Print one space', ('output',)),
    'spaces': ('( n -- ) Print n spaces', ('output',)),
    'type': ('( s -- ) Print string without trailing space', ('output',)),
    'typeof': ('( x -- ) Print Python type name of top item', ('output',)),
    'write-line': ('( s file -- ior ) Write a line and newline', ('output',)),

    # System
    '$?': ('( -- n ) Exit status of the last shell command', ('system',)),
    '(bye)': ('( n -- ) Exit with status n', ('system',)),
    'append-file': ('( text path -- ) Append text to a UTF-8 file', ('system',)),
    'arg': ('( n -- s ) Argument n, or an empty string; 0 is the program', ('system',)),
    'argc': ('( -- n ) Argument count, including the program name', ('system',)),
    'bye': ('( -- ) Restore terminal and exit pyforth', ('system',)),
    'ecr': ('( -- ) Newline on standard error', ('system',)),
    'etype': ('( x -- ) Print to standard error', ('system',)),
    'getenv': ('( name -- s ) Environment variable, or an empty string', ('system',)),
    'next-arg': ('( -- s ) Remove and return argument 1, or an empty string', ('system',)),
    'setenv': ('( value name -- ) Set an environment variable', ('system',)),
    'sh>': ('( command -- text ) Run a shell command and capture its output', ('system',)),
    'shift-args': ('( -- ) Remove argument 1', ('system',)),
    'slurp-file': ('( path -- text ) Read a whole file', ('system',)),
    'system': ('( cmd -- code ) Run shell command and push exit code', ('system',)),
    'mono-ms': ('( -- ms ) Monotonic milliseconds for elapsed timing', ('system',)),
    'path-join': ('( dir name -- path ) Join filesystem path components', ('system',)),
    'file-exists?': ('( path -- flag ) True if path is a regular file', ('system',)),
    'dir-exists?': ('( path -- flag ) True if path is a directory', ('system',)),
    'epoch': ('( -- ms ) Current Unix time in integer milliseconds', ('system',)),
    'time&date': ('( -- sec min hour day month year ) Current local time and date', ('system',)),
    'unsetenv': ('( name -- ) Remove an environment variable', ('system',)),
    'write-file': ('( text path -- ) Replace a file', ('system',)),

    # Other words and syntax
    "'": ('( -- xt ) Push execution token of <word>', ()),
    '(': ('( -- ) Comment up to )', ()),
    '*': ('( a b -- a*b ) Multiply or repeat', ()),
    '**': ('( a b -- a**b ) Power', ()),
    '*/': ('( a b c -- a*b//c ) Scale', ()),
    '*/mod': ('( a b c -- rem quot ) Scale with remainder', ()),
    '+': ('( a b -- a+b ) Add or concatenate', ()),
    '+loop': ('( step -- ) Step the index and repeat', ()),
    '-': ('( a b -- a-b ) Subtract', ()),
    '."': ('( -- ) Print the text up to "', ('output',)),
    '.(': ('( -- ) Print text up to ): .( hi)', ()),
    '/': ('( a b -- a/b ) Divide, float result', ()),
    '//': ('( a b -- q ) Floor division', ()),
    '/mod': ('( a b -- rem quot ) Floor division with remainder', ()),
    '0<': ('( n -- f ) Negative', ()),
    '0<>': ('( n -- flag ) True if n is not zero', ()),
    '0=': ('( n -- f ) Equals zero', ()),
    '0>': ('( n -- f ) Positive', ()),
    '1+': ('( n -- n+1 ) Add one', ()),
    '1-': ('( n -- n-1 ) Subtract one', ()),
    '2*': ('( n -- 2n ) Double', ()),
    '2/': ('( n -- n//2 ) Halve, rounding down', ()),
    ':': ('( -- ) name ... ; Start a definition', ()),
    ':noname': ('( -- xt ) Start an anonymous definition', ()),
    ':}': ('( -- ) End a list of locals', ()),
    ';': ('( -- ) End a definition', ()),
    ';py': ('( -- ) End and run a py: block (has stack, push, pop, vars)', ()),
    '<': ('( a b -- f ) Less than', ()),
    '<=': ('( a b -- f ) Less or equal', ()),
#    '<>': ('( a b -- f ) Not equal', ()),
#    '=': ('( a b -- f ) Equal', ()),
    '!=': ('( a b -- f ) Not equal', ()),
    '==': ('( a b -- f ) Equal', ()),
    '>': ('( a b -- f ) Greater than', ()),
    '>=': ('( a b -- f ) Greater or equal', ()),
    '?do': ('( limit start -- ) Same as DO in this dialect', ()),
    '?dup': ('( x -- x x | 0 ) Duplicate only if true', ()),
    "[']": ('( -- xt ) Compile execution token of <word> inside : ... ;', ()),
    '[]': ('( -- list ) Push a new empty Python list', ()),
    '[char]': ('( -- n ) Same as char, for definitions', ()),
    '[defined]': ('( "name" -- flag ) Test whether a word is defined at compile time or interpretation', ()),
    '[undefined]': ('( "name" -- flag ) Inverse of [DEFINED]', ()),
    '\\': ('( -- ) Comment to end of line', ()),
    'abort': ('( -- ) Throw -1', ()),
    'abort"': ('( flag -- ) If true, throw -2 with a message: abort" msg"', ()),
    'abs': ('( n -- |n| ) Absolute value', ()),
    'acos': ('( x -- rad ) Arc cosine', ()),
    'again': ('( -- ) Repeat forever', ()),
    'and': ('( a b -- f ) Logical and', ()),
    'append': ('( list x -- list ) Append x to list and leave list on stack', ()),
    'asin': ('( x -- rad ) Arc sine', ()),
    'assert': ('( flag -- ) Throw -256 if the flag is false', ()),
    'atan': ('( x -- rad ) Arc tangent', ()),
    'atan2': ('( y x -- rad ) Angle of the point (x, y) in radians', ()),
    'begin': ('( -- ) Start an until, again or while/repeat loop', ()),
    'bl': ('( -- 32 ) Code of a space', ()),
    'case': ('( x -- ) case ... of ... endof ... endcase', ()),
    'catch': ('( xt -- 0 | code ) Run xt and trap errors', ()),
    'ceil': ('( x -- n ) Round up', ()),
    'char': ('( -- n ) Code of the next character', ()),
    'constant': ('( x -- ) Define constant: <val> constant <name>', ()),
    'cos': ('( rad -- r ) Cosine', ()),
    'defer': ('( -- ) Declare a forward word; it throws until IS: defer <name>', ()),
    'do': ('( limit start -- ) Loop toward limit, excluding it; equal bounds skip', ()),
    'e': ("( -- x ) Euler's number", ()),
    'each': ('( list xt -- ) Run xt for side effects on each item in list', ()),
    'else': ('( -- ) Alternative branch of IF', ()),
    'endcase': ('( -- ) End of CASE', ()),
    'endof': ('( -- ) End an OF branch', ()),
    'execute': ('( xt -- ) Invoke execution token on top of stack', ()),
    'exit': ('( -- ) Return from the current word', ()),
    'exp': ('( x -- r ) e to the power x', ()),
    'for': ('( iterable -- ) Push each item and run FOR ... ENDFOR', ()),
    'endfor': ('( -- ) End a FOR loop', ()),
    'filter': ('( list xt -- list2 ) Keep items where xt leaves truthy value', ()),
    'float': ('( x -- r ) Convert to float', ()),
    'floor': ('( x -- n ) Round down', ()),
    'format': ('( args tmpl -- s ) Format tmpl using Python str.format', ()),
    'get': ('( seq key -- val ) Fetch key/index from dict, list, or str', ()),
    'help': ('( -- ) Show stack effect & docs: help <word>', ()),
    'hypot': ('( x y -- r ) Euclidean length of a two-dimensional vector', ()),
    'i': ('( -- n ) Current loop index (zero based for FOR)', ()),
    'if': ('( f -- ) if ... else ... then', ()),
    'in?': ('( seq item -- flag ) Push True if item is in seq', ()),
    'int': ('( x -- n ) Convert to integer', ()),
    'invert': ('( a -- f ) Logical not', ()),
    'is': ('( xt -- ) Bind execution token to deferred word: <xt> is <name>', ()),
    'isqrt': ('( n -- r ) Integer square root, rounded down; n must be nonnegative', ()),
    'j': ('( -- n ) Outer loop index', ()),
    'join': ('( list sep -- s ) Join list items into string with sep', ()),
    'values': ('( dict -- list ) Dictionary values in insertion order', ()),
    'items': ('( dict -- list ) Dictionary key/value pairs as tuples', ()),
    'copy': ('( collection -- copy ) Make a shallow copy of a list or dictionary', ()),
    'list': ('( iterable -- list ) Convert an iterable to a list', ()),
    'dict': ('( pairs -- dict ) Convert key/value pairs to a dictionary', ()),
    'tuple': ('( iterable -- tuple ) Convert an iterable to a tuple', ()),
    'tuple?': ('( x -- flag ) Test whether x is a tuple', ()),
    '()': ('( -- tuple ) Push an empty tuple', ()),
    'extend': ('( list iterable -- list ) Extend list in place', ()),
    'insert': ('( list index x -- list ) Insert x at index in place', ()),
    'remove': ('( list x -- list ) Remove the first matching item in place', ()),
    'index': ('( list x -- index ) Find the first matching item', ()),
    'count': ('( list x -- n ) Count matching items', ()),
    'pop': ('( list index -- x ) Remove and return the item at index', ()),
    'has-key?': ('( dict key -- flag ) Test for a dictionary key', ()),
    'delete': ('( collection key -- collection ) Delete a key or list index in place', ()),
    'update': ('( dict other -- dict ) Update a dictionary in place', ()),
    'get-default': ('( dict key default -- value ) Look up a key with a fallback', ()),
    'keys': ('( dict -- list ) Dictionary keys', ()),
    'leave': ('( -- ) Exit the current loop, like BREAK', ()),
    'break': ('( -- ) Exit the current loop', ()),
    'continue': ('( -- ) Skip to the next iteration of the current loop', ()),
    'len': ('( seq -- n ) Length', ()),
    'ln': ('( x -- r ) Natural log', ()),
    'log10': ('( x -- r ) Base 10 log', ()),
    'loop': ('( -- ) Add 1 to the index and repeat', ()),
    'lower': ('( s -- s2 ) Convert string to lowercase', ()),
    'lshift': ('( n u -- n2 ) Shift n left by u bits', ()),
    'map': ('( list xt -- list2 ) Apply xt to each item in list', ()),
    'marker': ('( -- ) Create rollback checkpoint: marker <name>', ()),
    'max': ('( a b -- max ) Larger of two items', ()),
    'min': ('( a b -- min ) Smaller of two items', ()),
    'mod': ('( a b -- r ) Remainder', ()),
    'ms': ('( n -- ) Wait n milliseconds', ()),
    'negate': ('( n -- -n ) Change sign', ()),
    'nl': ('( -- s ) Push a newline string', ()),
    'of': ('( x -- ) Run branch if x equals the selector', ()),
    'or': ('( a b -- f ) Logical or', ()),
    'page': ('( -- ) Clear terminal screen and reset cursor to top', ()),
    'pi': ('( -- x ) Pi', ()),
    'py-call': ('( a1..an n fn -- [res] ) Call Python function with n args', ()),
    'py-eval': ('( expr -- val ) Evaluate Python expression string', ()),
    'py:': ('( -- ) Start a Python block; end it with ;py on its own line', ()),
    'range': ('( end start -- list ) Push list(range(start, end))', ()),
    'range-step': ('( start stop step -- list ) Push a range with the given step', ()),
    'recurse': ('( -- ) Call the word being defined', ()),
    'repeat': ('( -- ) End of BEGIN ... WHILE', ()),
    'reduce': ('( list initial xt -- result ) Fold left using xt', ()),
    'starts-with?': ('( s prefix -- flag ) Check string prefix', ('string',)),
    'ends-with?': ('( s suffix -- flag ) Check string suffix', ('string',)),
    'replace': ('( s old new -- s2 ) Replace occurrences of old with new', ()),
    'reverse': ('( seq -- seq2 ) Reversed copy of a list or string', ()),
    'round': ('( x -- n ) Round, ties to even', ()),
    'rshift': ('( n u -- n2 ) Shift n right by u bits', ()),
    's"': ('( -- s ) Push a string, same as "text"', ('string',)),
    'see': ('( -- ) Decompile word definition: see <word>', ()),
    'set': ('( seq val key -- seq ) Set key/index on dict or list', ()),
    'sin': ('( rad -- r ) Sine', ()),
    'slice': ('( seq i j -- sub ) Slice seq[i:j]', ()),
    'sort': ('( list -- list2 ) Sorted copy', ()),
    'split': ('( s sep -- list ) Split string s by separator sep', ()),
    'sqrt': ('( x -- r ) Square root', ()),
    'status-off': ('( -- ) Disable bottom stack status bar', ()),
    'status-on': ('( -- ) Enable inverted bottom stack status bar', ()),
    'str': ('( x -- s ) Convert to string', ()),
    'strip': ('( s -- s2 ) Strip leading and trailing whitespace', ()),
    'substr': ('( s i n -- sub ) Slice n characters starting at index i', ()),
    'synonym': ('( -- ) Alias an existing word: synonym <new> <old>', ()),
    'tan': ('( rad -- r ) Tangent', ()),
    'then': ('( -- ) End of IF', ()),
    'endif': ('( -- ) End of IF, equivalent to THEN', ()),
    'throw': ('( n -- ) Raise error n unless n is 0', ()),
    'to': ('( x -- ) Update value: <new> to <name>', ()),
    'unloop': ('( -- ) Drop loop index before EXIT', ()),
    'until': ('( f -- ) Repeat until true', ()),
    'upper': ('( s -- s2 ) Convert string to uppercase', ()),
    'value': ('( x -- ) Define mutable value: <val> value <name>', ()),
    'while': ('( f -- ) Continue the loop while true', ()),
    'words': ('( -- ) List all dictionary words in columns', ()),
    'words-in': ('( -- ) List words in a category: words-in <category>', ()),
    'words-like': ('( -- ) Print words matching substring: words-like <pat>', ()),
    'xor': ('( a b -- x ) Bitwise exclusive or', ()),
    '{:': ('( ... -- ) {: a b | c -- :} Name local values in a definition', ()),
    '{}': ('( -- dict ) Push a new empty Python dict', ()),
}

DOCS = {name: info[0] for name, info in WORD_INFO.items()}
WORD_GROUPS = {
    group: tuple(sorted(
        name for name, (_, groups) in WORD_INFO.items() if group in groups
    ))
    for group in sorted({group for _, groups in WORD_INFO.values() for group in groups})
}


# ----------------------------------------------------------------------
# Platform helpers
# ----------------------------------------------------------------------

def term_rows_cols():
    cols, rows = shutil.get_terminal_size((80, 24))
    return rows, cols


def _history_paths():
    """History file to write, and an older location to read if it is absent."""
    state = os.environ.get('XDG_STATE_HOME') or os.path.expanduser('~/.local/state')
    return (os.path.join(state, 'pyforth', 'history'),
            os.path.expanduser('~/.pyforth_history'))


def _enable_ansi():
    """Let the older Windows console interpret escape codes; no-op elsewhere."""
    if os.name != 'nt':
        return
    import ctypes
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.GetStdHandle(-11)  # standard output
    mode = ctypes.c_ulong()
    if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
        # 0x0004: ENABLE_VIRTUAL_TERMINAL_PROCESSING
        kernel32.SetConsoleMode(handle, mode.value | 0x0004)


def _use_utf8():
    """Windows may default to a legacy code page for redirected streams."""
    if os.name != 'nt':
        return
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors=stream.errors)


# ----------------------------------------------------------------------
# Terminal, status bar and REPL
# ----------------------------------------------------------------------

class Terminal:
    """Terminal output, status bar and REPL, mixed into Forth."""

    def _out(self, text):
        """Write program output, remembering whether a line is left open."""
        text = str(text)
        if text:
            try:
                print(text, end='', flush=True)
            except OSError as err:
                # Windows reports a closed pipe as EINVAL.
                if os.name == 'nt' and err.errno == errno.EINVAL:
                    raise BrokenPipeError from err
                raise
            self._midline = not text.endswith('\n')

    def _layout(self):
        """Scroll everything above the bottom row; put the cursor there."""
        rows, _ = term_rows_cols()
        if self.status_enabled and sys.stdout.isatty() and rows > 1:
            sys.stdout.write(f"\033[1;{rows - 1}r\033[{rows - 1};1H")
            self._bar_row = rows
            sys.stdout.flush()

    def _page(self):
        if sys.stdout.isatty():
            sys.stdout.write("\033[2J")
            self._layout()
            sys.stdout.write("\033[H")
            sys.stdout.flush()
            self._midline = False

    def _clear_status(self):
        """Erase the bar and restore full-screen scrolling, cursor unmoved."""
        if self._midline:
            print()
            self._midline = False
        if self._bar_row is None:
            return
        row = min(self._bar_row, term_rows_cols()[0])
        sys.stdout.write(f"\0337\033[r\033[{row};1H\033[2K\0338")
        sys.stdout.flush()
        self._bar_row = None

    def _status_off(self):
        self.status_enabled = False
        self._clear_status()

    def _status_on(self):
        if not self.status_enabled:
            self.status_enabled = True
            print()
            self._layout()

    def _draw_status(self):
        """Draw the stack on the reserved bottom row."""
        if not self.status_enabled or not sys.stdout.isatty():
            return
        rows, cols = term_rows_cols()
        if rows <= 1:
            return
        mode = self._mode()
        stack, tail = self._stack_text(), f" [{mode}]"
        room = max(0, cols - len(tail) - 1)
        if len(stack) > room:
            stack = "..." + stack[len(stack) - max(0, room - 3):]
        bar = f" {stack}{tail}"[:cols].ljust(cols)
        sys.stdout.write(f"\0337\033[{rows};1H\033[7m{bar}\033[0m\0338")
        sys.stdout.flush()
        self._bar_row = rows

    def _make_room_for_prompt(self):
        """Windows: keep the line being typed off the status bar."""
        if os.name != 'nt' or not self.status_enabled or not sys.stdout.isatty():
            return
        if self._bar_row != term_rows_cols()[0]:  # no resize signal here
            self._clear_status()
            self._layout()
        # Scroll if on the last free row, then step back up: one spare line.
        sys.stdout.write("\n\033[A")
        sys.stdout.flush()

    def _completer(self, text, state):
        """Readline tab-completer for Forth dictionary words."""
        if self.py_lines is not None and not text:
            return '    ' if state == 0 else None  # Tab indents Python
        low = text.lower()
        matches = [w for w in self._all_word_names() if w.startswith(low)]
        return matches[state] + ' ' if state < len(matches) else None

    def _setup_readline(self):
        """Configure tab completion and persistent command history."""
        if readline is None:
            return
        readline.set_completer(self._completer)
        readline.set_completer_delims(' \t\n')
        # macOS Python may use libedit, which has its own binding syntax.
        libedit = 'libedit' in (readline.__doc__ or '')
        readline.parse_and_bind(
            "bind ^I rl_complete" if libedit else "tab: complete")
        hist_file, legacy = _history_paths()
        readline.set_history_length(1000)
        with contextlib.suppress(OSError):
            path = hist_file if os.path.exists(hist_file) else legacy
            readline.read_history_file(path)
        atexit.register(self._save_history, hist_file)

    @staticmethod
    def _save_history(hist_file):
        with contextlib.suppress(OSError):
            os.makedirs(os.path.dirname(hist_file), exist_ok=True)
            readline.write_history_file(hist_file)

    def _mode(self):
        """What the next line of input will be treated as."""
        if self.compiling:
            return "COMPILE"
        if self.pending_tokens:
            return "BLOCK"
        if self.py_lines is not None:
            return "PYTHON"
        return "INTERP"

    def _prompt_str(self):
        return "=> " if self._mode() == "INTERP" else ".. "

    def _on_resize(self, _signum, _frame):
        """Move the status bar and prompt to the new bottom rows."""
        if not self.status_enabled:
            return
        self._clear_status()
        sys.stdout.write("\r\033[2K")
        self._layout()
        buf = readline.get_line_buffer() if readline else ''
        sys.stdout.write("\033[2K" + self._prompt_str() + buf)
        self._draw_status()

    def repl(self):
        """Run interactive REPL with status bar, tab-complete & history."""
        self._setup_readline()
        if hasattr(signal, 'SIGWINCH'):
            signal.signal(signal.SIGWINCH, self._on_resize)
        while True:
            try:
                self._make_room_for_prompt()
                self._draw_status()
                try:
                    line = input(self._prompt_str())
                except EOFError:
                    print()
                    break
                except KeyboardInterrupt:
                    print("^C")
                    self._cancel_input()
                    continue
                self._midline = False
                self.feed_line(line)
                if self._midline:
                    self._out('\n')
            except KeyboardInterrupt:
                print("\nInterrupted")
                self._reset()
            except Exception as err:
                print(f"\nError: {err}")
                self._reset()


# ----------------------------------------------------------------------
# Exceptions and word markers
# ----------------------------------------------------------------------

class _ForthExit(Exception):
    """Internal control-flow signal for EXIT."""


class ForthThrow(Exception):
    """Raised by THROW, ABORT and ABORT"; CATCH turns it into a code."""

    def __init__(self, code, message=None):
        super().__init__(message or f"THROW {code}")
        self.code = code
        self.location = None  # "file:line" where it was first raised

    def __str__(self):
        text = super().__str__()
        return f"{self.location}: {text}" if self.location else text


class _Ref(str):
    """A compiled call, bound to the word that existed at compile time."""
    def __new__(cls, source, word=None):
        obj = super().__new__(cls, source)
        obj.word = word  # RECURSE sets this when its definition ends
        return obj


class _ForthLeave(Exception):
    """Internal control-flow signal for BREAK and LEAVE."""


class _ForthContinue(Exception):
    """Internal control-flow signal for CONTINUE."""


def takes(count, fn):
    """Mark a word that reads `count` names from the input after it."""
    def word(*names):
        fn(*names)

    word.names = count
    word.defines = False
    return word


def defining(fn):
    """Mark a word that creates a new name (CONSTANT, VALUE, ...)."""
    word = takes(1, fn)
    word.defines = True
    return word


# ----------------------------------------------------------------------
# Numbers and literals
# ----------------------------------------------------------------------

DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
NUMBER_PREFIXES = {'$': 16, '#': 10, '%': 2, '0x': 16, '0b': 2, '0o': 8}
CONSTANTS = {'true': True, 'false': False, 'none': None}


def _check_base(base):
    if type(base) is not int or not 2 <= base <= len(DIGITS):
        raise ValueError("Base must be an integer from 2 to 36")
    return base


def _format_integer(value, base):
    """Format an arbitrary precision integer in base 2 through 36."""
    _check_base(base)
    if type(value) is not int:
        raise TypeError("Expected an integer")
    if value == 0:
        return "0"
    sign = "-" if value < 0 else ""
    value = abs(value)
    digits = []
    while value:
        value, digit = divmod(value, base)
        digits.append(DIGITS[digit])
    return sign + "".join(reversed(digits))


# ----------------------------------------------------------------------
# The interpreter
# ----------------------------------------------------------------------

class Forth(Terminal):
    """Stack-based Forth interpreter supporting arbitrary Python objects."""

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    def __init__(self):
        # Runtime stacks and local values
        self.stack = []
        self.rstack = []
        self.loops = []
        self.locals = {}
        self.vars = {'base': 10}
        self.values = {}

        # Compiler and input state
        self.compiling = False
        self.current_word = None
        self.current_def = []
        self.local_names = set()
        self.pending_tokens = []
        self.py_lines = None
        self.new_name = None
        self.source_dirs = []
        self.required = {}

        # Dictionary metadata and control flow
        self.word_sources = {}
        self.synonyms = {}
        self.defers = {}
        self.control = {
            'if': self._exec_if, 'case': self._exec_case,
            'do': self._exec_do, '?do': self._exec_do,
            'for': self._exec_for,
            'begin': self._exec_begin,
        }

        # Python, I/O and terminal state
        self.py_env = {"__builtins__": __builtins__, "math": math, "os": os}
        self.args = ['pyforth']
        self.status = 0
        self.status_enabled = True
        self._bar_row = None
        self._midline = False
        self._init_words()
        self.builtins = dict(self.words)

    def _init_words(self):
        """Populate built-in dictionary words."""
        self.words = {
            'pi': lambda: self.push(math.pi),
            'e': lambda: self.push(math.e),

            # Stacks and loops
            '?dup': self._qdup,
            '/mod': self._divmod,
            'nl': lambda: self.push('\n'),
            'bl': lambda: self.push(32),
            '*/': self._star_slash,
            '*/mod': self._star_slash_mod,
            '.r': self._dot_r,
            'ms': lambda: time.sleep(self.pop() / 1000),
            'key': self._key,
            'accept': self._accept,
            'catch': self._catch,
            'throw': self._throw,
            'abort': self._abort,
            'evaluate': self._evaluate,
            'depth': lambda: self.push(len(self.stack)),
            'assert': self._assert,
            'clear': self.stack.clear,
            '>r': lambda: self.rstack.append(self.pop()),
            'r>': lambda: self.push(self._rtop(remove=True)),
            'r@': lambda: self.push(self._rtop()),
            'i': lambda: self._loop_index(1),
            'j': lambda: self._loop_index(2),
            'unloop': self._unloop,
            'leave': self._leave,
            'break': self._leave,
            'continue': self._continue,
            'exit': self._exit,

            # Numeric conversion
            'base': lambda: self.push('base'),
            'decimal': lambda: self._set_base(10),
            'hex': lambda: self._set_base(16),
            'octal': lambda: self._set_base(8),
            'binary': lambda: self._set_base(2),
            'to-base': self._to_base,
            'base-to': self._base_to,

            # Output and inspection
            '.': self._dot,
            '.s': self._dot_s,
            'cr': lambda: self._out('\n'),
            'space': lambda: self._out(' '),
            'spaces': lambda: self._out(' ' * self.pop()),
            'emit': lambda: self._out(chr(self.pop())),
            'type': lambda: self._out(self.pop()),
            'typeof': self._typeof,
            'words': self._list_words,
            'words-like': takes(1, self._words_like),
            'words-in': takes(1, self._words_in),
            'help': takes(1, self._show_help),
            'see': takes(1, self._show_see),
            'status-on': self._status_on,
            'status-off': self._status_off,

            # Defining words & dictionary rollback
            'marker': takes(1, self._marker),
            'variable': defining(self._variable),
            'constant': defining(self._constant),
            'value': defining(self._value),
            'to': takes(1, self._to),
            'defer': defining(self._defer),
            'is': takes(1, self._is),
            'synonym': takes(2, self._synonym),
            "'": takes(1, self._tick),

            # Memory
            '@': self._fetch,
            '!': self._store,
            '+!': self._add_store,
            '?': self._print_var,
            '[]': lambda: self.push([]),
            '()': lambda: self.push(()),
            '{}': lambda: self.push({}),

            # Python strings

            # Text file handles and local time
            'r/o': lambda: self.push('r/o'),
            'w/o': lambda: self.push('w/o'),
            'r/w': lambda: self.push('r/w'),
            'open-file': lambda: self._open_file(False),
            'create-file': lambda: self._open_file(True),
            'close-file': self._close_file,
            'read-line': self._read_line,
            'write-line': self._write_line,
            'epoch': lambda: self.push(time.time_ns() // 1_000_000),
            'mono-ms': lambda: self.push(time.monotonic_ns() // 1_000_000),
            'file-exists?': lambda: self.push(os.path.isfile(self.pop())),
            'dir-exists?': lambda: self.push(os.path.isdir(self.pop())),
            'time&date': self._time_date,

            # Execution tokens
            'execute': self._execute,
            'map': self._map,
            'filter': self._filter,
            'each': self._each,
            'reduce': self._reduce,

            # Arguments and environment
            'argc': lambda: self.push(len(self.args)),
            'arg': self._arg,
            'next-arg': self._next_arg,
            'shift-args': self._shift_args,
            'getenv': lambda: self.push(os.environ.get(str(self.pop()), '')),
            'setenv': self._setenv,
            'unsetenv': lambda: os.environ.pop(str(self.pop()), None),
            '(bye)': lambda: sys.exit(int(self.pop())),

            # Files, shell and Python
            'include': self._include,
            'require': self._require,
            'system': lambda: self.push(self._shell(self.pop()).returncode),
            'sh>': self._capture,
            '$?': lambda: self.push(self.status),
            'slurp-file': self._slurp_file,
            'write-file': self._write_file,
            'append-file': self._append_file,
            'etype': lambda: self._err(self._display(self.pop())),
            'ecr': lambda: self._err('\n'),
            'py-eval': self._py_eval,
            'py-call': self._py_call,

            # Screen and exit
            'page': self._page,
            'bye': lambda: sys.exit(0),
        }
        for name, (count, order) in SHUFFLES.items():
            self.words[name] = lambda c=count, o=order: self._shuffle(c, o)
        for name, (count, fn) in OPERATORS.items():
            self.words[name] = (
                lambda c=count, f=fn: self.push(f(*self._take(c)))
            )

    # ------------------------------------------------------------------
    # Data and return stacks
    # ------------------------------------------------------------------

    def push(self, val):
        self.stack.append(val)

    def pop(self):
        if not self.stack:
            raise IndexError("Stack underflow")
        return self.stack.pop()

    def _take(self, count):
        """Pop `count` items, returned deepest first."""
        if len(self.stack) < count:
            raise IndexError("Stack underflow")
        start = len(self.stack) - count  # also correct when count is 0
        items = self.stack[start:]
        del self.stack[start:]
        return items

    def _shuffle(self, count, order):
        items = self._take(count)
        self.stack.extend(items[k] for k in order)

    def _qdup(self):
        x = self.pop()
        self.push(x)
        if x:
            self.push(x)

    def _rtop(self, remove=False):
        if not self.rstack:
            raise IndexError("Return stack underflow")
        return self.rstack.pop() if remove else self.rstack[-1]

    # ------------------------------------------------------------------
    # Arithmetic
    # ------------------------------------------------------------------

    def _divmod(self):
        a, b = self._take(2)
        quot, rem = divmod(a, b)
        self.stack += [rem, quot]

    def _star_slash(self):
        a, b, c = self._take(3)
        self.push(a * b // c)

    def _star_slash_mod(self):
        a, b, c = self._take(3)
        quot, rem = divmod(a * b, c)
        self.stack += [rem, quot]

    # ------------------------------------------------------------------
    # Loop indexes, LEAVE and EXIT
    # ------------------------------------------------------------------

    def _loop_index(self, level):
        if len(self.loops) < level:
            raise IndexError("Loop index underflow")
        self.push(self.loops[-level])

    def _unloop(self):
        if not self.loops:
            raise IndexError("Loop index underflow")
        self.loops.pop()

    def _leave(self):
        raise _ForthLeave("BREAK or LEAVE outside a loop")

    def _continue(self):
        raise _ForthContinue("CONTINUE outside a loop")

    def _exit(self):
        raise _ForthExit("EXIT outside a definition")

    # ------------------------------------------------------------------
    # Numeric base and conversion
    # ------------------------------------------------------------------

    def _set_base(self, base):
        self.vars['base'] = _check_base(base)

    def _to_base(self):
        num, base = self._take(2)
        self.push(_format_integer(num, base))

    def _base_to(self):
        text, base = self._take(2)
        self.push(int(str(text), _check_base(base)))

    def _display(self, value):
        """Use the current base for integers; preserve other Python objects."""
        if type(value) is int:
            return _format_integer(value, self.vars['base'])
        return str(value)

    # ------------------------------------------------------------------
    # Pictured numeric output
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Printing and inspection
    # ------------------------------------------------------------------

    def _dot_r(self):
        num, width = self._take(2)
        self._out(self._display(num).rjust(width))

    def _stack_text(self):
        items = ' '.join(self._display(x) if type(x) is int else repr(x)
                         for x in self.stack)
        return f"<{len(self.stack)}> {items}"

    def _dot(self):
        self._out(f"{self._display(self.pop())} ")

    def _dot_s(self):
        self._out(f"{self._stack_text()} ")

    def _typeof(self):
        self._out(f"{type(self.pop()).__name__} ")

    # ------------------------------------------------------------------
    # Word lists, HELP and SEE
    # ------------------------------------------------------------------

    def _all_word_names(self):
        return sorted({*self.words, *self.control, *SYNTAX})

    def _print_columns(self, names):
        """Print word names aligned cleanly into terminal-width columns."""
        if not names:
            return
        _, cols = term_rows_cols()
        width = max(len(w) for w in names) + 2
        per_row = max(1, cols // width)
        for idx in range(0, len(names), per_row):
            chunk = names[idx:idx + per_row]
            line = ''.join(w.ljust(width) for w in chunk).rstrip()
            self._out(line + '\n')

    def _list_words(self):
        """Print all defined dictionary words in aligned columns."""
        self._print_columns(self._all_word_names())

    def _words_like(self, pattern):
        """Print dictionary words containing `pattern`."""
        matches = [w for w in self._all_word_names() if pattern in w]
        self._print_columns(matches)

    def _words_in(self, category):
        """List common words in a named category."""
        if category not in WORD_GROUPS:
            raise NameError(f"Unknown category: {category}")
        self._print_columns(WORD_GROUPS[category])

    def _show_help(self, name):
        """Display stack effect and description for `name`."""
        target = self._resolve(name)
        builtin = self.words.get(target) is self.builtins.get(target)
        if target in DOCS and builtin:
            self._out(f"{target}: {DOCS[target]}\n")
        elif target in self.word_sources:
            body = ' '.join(self.word_sources[target])
            self._out(f": {target} {body} ;\n")
        elif target in self._all_word_names():
            kind = 'built-in' if builtin else 'user-defined'
            self._out(f"{target}: {kind} word\n")
        else:
            raise NameError(f"Undefined word: {name}")

    def _show_see(self, name):
        """Decompile a colon word, variable, value, or built-in primitive."""
        original = self._resolve(name)
        if original != name:
            self._out(f"synonym {name} {original} ")
        elif self._kind(name) == 'defer':
            action = self.defers[name]
            label = getattr(action, 'label', None) or next(
                (w for w, xt in self.words.items() if xt is action),
                'anonymous')
            self._out(f"defer {name} ( action: {label} ) ")
        elif name in self.word_sources:
            body = ' '.join(self.word_sources[name])
            self._out(f": {name} {body} ; ")
        elif self._kind(name) == 'value':
            self._out(f"{self.values[name]!r} value {name} ")
        elif name in self.vars:
            self._out(f"variable {name} ( value: {self.vars[name]!r} ) ")
        elif name in self._all_word_names():
            self._out(f"<built-in word: {name}> ")
        else:
            raise NameError(f"Undefined word: {name}")

    # ------------------------------------------------------------------
    # Keyboard input
    # ------------------------------------------------------------------

    def _key(self):
        """KEY: push the code of one keypress, or -1 at end of input."""
        sys.stdout.flush()
        if sys.stdin.isatty() and termios is None:
            char = msvcrt.getwch()
            if char == '\x03':  # getwch reads Ctrl-C as an ordinary key
                raise KeyboardInterrupt
        elif sys.stdin.isatty():
            saved = termios.tcgetattr(sys.stdin)
            try:
                tty.setcbreak(sys.stdin)
                char = sys.stdin.read(1)
            finally:
                termios.tcsetattr(sys.stdin, termios.TCSADRAIN, saved)
        else:
            char = sys.stdin.read(1)
        self.push(ord(char) if char else -1)

    def _accept(self):
        """ACCEPT: push a line typed by the user."""
        try:
            self.push(input())
        except EOFError:
            self.push('')
        self._midline = False

    # ------------------------------------------------------------------
    # Errors and exceptions
    # ------------------------------------------------------------------

    def _assert(self):
        if not self.pop():
            raise ForthThrow(-256, "Assertion failed")

    def _throw(self):
        code = self.pop()
        if code:
            raise ForthThrow(code)

    def _abort(self):
        raise ForthThrow(-1, "Aborted")

    def _catch(self):
        """( xt -- 0 | code ) Run xt, trapping THROW and other errors."""
        xt = self._pop_xt()
        stack, rstack = self.stack.copy(), self.rstack.copy()
        try:
            xt()
        except (_ForthExit, _ForthLeave, _ForthContinue, BrokenPipeError):
            raise
        except Exception as err:
            # Restore stack entries without replacing the lists exposed to Python.
            # Mutable values and other side effects are not rolled back.
            self.stack[:] = stack
            self.rstack[:] = rstack
            self.push(getattr(err, 'code', str(err)))
        else:
            self.push(0)

    # ------------------------------------------------------------------
    # Defining words and MARKER
    # ------------------------------------------------------------------

    def _define(self, name, word, source=None):
        """Add a word, replacing any earlier definition and its source."""
        if name in self.control or name in SYNTAX:
            raise SyntaxError(f"Cannot redefine: {name}")
        self.words[name] = word
        self.word_sources.pop(name, None)
        if source is not None:
            self.word_sources[name] = source

    def _marker(self, name):
        """MARKER name: snapshot dictionary; running `name` rolls it back."""
        tables = ('words', 'word_sources', 'synonyms', 'defers', 'vars',
                  'values', 'required')
        saved = {attr: dict(getattr(self, attr)) for attr in tables}

        def restore():
            for attr, table in saved.items():
                setattr(self, attr, dict(table))

        self._define(name, restore)

    def _variable(self, name):
        if name == 'base':  # would zero the numeric base
            raise SyntaxError("Cannot redefine: base")
        self._define(name, lambda: self.push(name))
        self.vars[name] = 0

    def _constant(self, name):
        val = self.pop()
        self._define(name, lambda: self.push(val), [repr(val)])

    def _value(self, name):
        val = self.pop()

        def fetch():
            self.push(self.values[name])

        fetch.kind = 'value'
        self._define(name, fetch)
        self.values[name] = val

    def _kind(self, name):
        """'value', 'defer' or None."""
        return getattr(self.words.get(name), 'kind', None)

    def _to(self, name):
        if self._kind(name) != 'value':
            raise NameError(f"Not a VALUE: {name}")
        self.values[self._resolve(name)] = self.pop()

    def _defer(self, name):
        def unset():
            raise NameError(f"DEFER not set: {name}")

        def run():
            self.defers[name]()

        unset.label = 'unset'
        run.kind = 'defer'
        self._define(name, run)
        self.defers[name] = unset

    def _is(self, name):
        if self._kind(name) != 'defer':
            raise NameError(f"Not a DEFER word: {name}")
        self.defers[self._resolve(name)] = self._pop_xt()

    def _resolve(self, name):
        """Return the original name if name is still a live synonym."""
        old, word = self.synonyms.get(name, (name, None))
        return old if self.words.get(name) is word else name

    def _synonym(self, new, old):
        if old not in self.words:
            raise NameError(f"Cannot make a synonym of: {old}")
        original, word = self._resolve(old), self.words[old]
        self._define(new, word)
        self.synonyms[new] = (original, word)

    # ------------------------------------------------------------------
    # Variables
    # ------------------------------------------------------------------

    def _storage(self, name):
        """Return the variable table, checking that `name` is a variable."""
        if name not in self.vars:
            raise NameError(f"Not a variable: {name}")
        return self.vars

    def _fetch(self):
        addr = self.pop()
        self.push(self._storage(addr)[addr])

    def _store(self):
        val, addr = self._take(2)
        if addr == 'base':
            self._set_base(val)
        else:
            self._storage(addr)[addr] = val

    def _add_store(self):
        val, addr = self._take(2)
        if addr == 'base':
            self._set_base(self.vars['base'] + val)
        else:
            self._storage(addr)[addr] += val

    def _print_var(self):
        self._fetch()
        self._dot()

    # ------------------------------------------------------------------
    # Strings
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Execution tokens and list words
    # ------------------------------------------------------------------

    def _tick(self, name):
        if name not in self.words:
            raise NameError(f"Undefined word: {name}")
        self.push(self.words[name])

    def _pop_xt(self):
        xt = self.pop()
        if not callable(xt):
            raise TypeError(f"Not executable: {xt!r}")
        return xt

    def _execute(self):
        self._pop_xt()()

    def _apply(self, xt, item):
        self.push(item)
        xt()

    def _map(self):
        xt = self._pop_xt()
        out = []
        for item in self.pop():
            self._apply(xt, item)
            out.append(self.pop())
        self.push(out)

    def _filter(self):
        xt = self._pop_xt()
        out = []
        for item in self.pop():
            self._apply(xt, item)
            if self.pop():
                out.append(item)
        self.push(out)

    def _reduce(self):
        """Fold items left to right, calling xt with accumulator and item."""
        xt = self._pop_xt()
        items, result = self._take(2)
        for item in items:
            self.push(result)
            self.push(item)
            xt()
            result = self.pop()
        self.push(result)

    def _each(self):
        xt = self._pop_xt()
        for item in self.pop():
            self._apply(xt, item)

    # ------------------------------------------------------------------
    # Arguments and environment
    # ------------------------------------------------------------------

    def _arg(self):
        n = int(self.pop())
        self.push(self.args[n] if 0 <= n < len(self.args) else '')

    def _shift_args(self):
        del self.args[1:2]

    def _next_arg(self):
        self.push(self.args[1] if len(self.args) > 1 else '')
        self._shift_args()

    def _setenv(self):
        value, name = self._take(2)
        os.environ[str(name)] = str(value)

    # ------------------------------------------------------------------
    # Loading source files
    # ------------------------------------------------------------------

    def _source_path(self):
        """Pop a source file name, relative to the including file."""
        path = Path(str(self.pop())).expanduser()
        if self.source_dirs and not path.is_absolute():
            path = Path(self.source_dirs[-1]) / path
        return str(path)

    def _include(self):
        """Load and execute a Forth source file from stack path."""
        self.load_file(self._source_path())

    def _require(self):
        """Like INCLUDE, but skip a file that was already loaded."""
        path = self._source_path()
        if os.path.realpath(path) not in self.required:
            self.load_file(path)

    def load_stream(self, stream, name="<stdin>"):
        """Run a text stream and report errors with source locations."""
        for lineno, line in enumerate(iter(stream.readline, ''), 1):
            if lineno == 1 and line.startswith('#!'):
                continue
            try:
                self.feed_line(line)
            except ForthThrow as err:
                if name != "<stdin>":
                    # Re-raise as is, to keep the code for an enclosing CATCH.
                    err.location = err.location or f"{name}:{lineno}"
                    raise
                self._cancel_input()
                raise RuntimeError(f"{name}:{lineno}: {err}") from err
            except BrokenPipeError:
                raise
            except Exception as err:
                self._cancel_input()
                raise RuntimeError(f"{name}:{lineno}: {err}") from err
        if self.compiling or self.pending_tokens or self.py_lines is not None:
            self._cancel_input()
            raise SyntaxError(f"Unclosed block or definition in {name}")

    def load_file(self, path):
        """Run a Forth source file, reporting the line of any error."""
        with open(path, encoding='utf-8') as handle:
            key = os.path.realpath(path)
            seen = key in self.required
            self.required[key] = True
            # Restore the parent directory even if the file fails.
            self.source_dirs.append(os.path.dirname(os.path.abspath(path)))
            try:
                self.load_stream(handle, path)
            except Exception:
                if not seen:
                    self.required.pop(key, None)  # allow another try
                raise
            finally:
                self.source_dirs.pop()

    # ------------------------------------------------------------------
    # Shell and error output
    # ------------------------------------------------------------------

    def _shell(self, command, **options):
        result = subprocess.run(str(command), shell=True, **options)
        self.status = result.returncode
        return result

    def _capture(self):
        result = self._shell(self.pop(), stdout=subprocess.PIPE, text=True,
                             errors='replace')
        self.push(result.stdout.rstrip('\n'))

    def _err(self, text):
        sys.stdout.flush()
        print(text, end='', file=sys.stderr, flush=True)

    # ------------------------------------------------------------------
    # Files and time
    # ------------------------------------------------------------------

    def _slurp_file(self):
        path = Path(str(self.pop())).expanduser()
        self.push(path.read_text(encoding='utf-8'))

    def _write_file(self):
        text, path = self._take(2)
        Path(str(path)).expanduser().write_text(str(text), encoding='utf-8')

    def _append_file(self):
        text, path = self._take(2)
        with Path(str(path)).expanduser().open('a', encoding='utf-8') as handle:
            handle.write(str(text))

    @staticmethod
    def _file_ior(err):
        return getattr(err, 'errno', None) or errno.EBADF

    def _open_file(self, create):
        path, mode = self._take(2)
        modes = {'r/o': (os.O_RDONLY, 'r'),
                 'w/o': (os.O_WRONLY, 'w'),
                 'r/w': (os.O_RDWR, 'r+')}
        if mode not in modes:
            self.stack.extend((None, errno.EINVAL))
            return
        flags, py_mode = modes[mode]
        if create:
            flags |= os.O_CREAT | os.O_TRUNC
        try:
            fd = os.open(Path(str(path)).expanduser(), flags, 0o666)
            try:
                handle = os.fdopen(fd, py_mode, encoding='utf-8')
            except Exception:
                os.close(fd)
                raise
        except (OSError, ValueError) as err:
            self.stack.extend((None, self._file_ior(err)))
        else:
            self.stack.extend((handle, 0))

    def _push_ior(self, action):
        """Run a file operation and push 0, or an error code."""
        try:
            action()
        except (AttributeError, OSError, ValueError) as err:
            self.push(self._file_ior(err))
        else:
            self.push(0)

    def _close_file(self):
        handle = self.pop()
        self._push_ior(lambda: handle.close())

    def _read_line(self):
        handle = self.pop()
        try:
            line = handle.readline()
        except (AttributeError, OSError, ValueError) as err:
            self.stack.extend(('', False, self._file_ior(err)))
        else:
            self.stack.extend((line.removesuffix('\n'), line != '', 0))

    def _write_line(self):
        line, handle = self._take(2)
        self._push_ior(lambda: handle.write(f"{line}\n"))

    def _time_date(self):
        now = time.localtime()
        self.stack.extend((now.tm_sec, now.tm_min, now.tm_hour,
                           now.tm_mday, now.tm_mon, now.tm_year))

    # ------------------------------------------------------------------
    # Python interop
    # ------------------------------------------------------------------

    def _py_namespace(self):
        """Globals shared by py: blocks, py-eval and py-call."""
        self.py_env.update(stack=self.stack, vars=self.vars,
                           push=self.push, pop=self.pop)
        return self.py_env

    def _eval(self, expr):
        return eval(expr, self._py_namespace())

    def _py_eval(self):
        self.push(self._eval(str(self.pop())))

    def _py_call(self):
        """Call a Python function: arg1 arg2 2 "math.pow" py-call."""
        argc, name = self._take(2)
        res = self._eval(name)(*self._take(argc))
        if res is not None:
            self.push(res)

    # ------------------------------------------------------------------
    # Parser
    # ------------------------------------------------------------------

    def tokenize(self, line):
        """Split a line into tokens, keeping strings and dropping comments."""
        tokens = []
        pos = 0
        name_next = False
        while (match := TOKEN_PATTERN.search(line, pos)) is not None:
            if name_next:  # CHAR ( and HELP s" take the bare word
                match = WORD_PATTERN.match(line, match.start())
            token, pos = match.group(), match.end()
            lower = token.lower()
            if not name_next:
                if token.startswith('\\') or re.match(r'\(\s', token):
                    continue
                if token == '(':
                    raise SyntaxError("Unclosed '(' comment")
                if lower.startswith(('s"', '."', 'abort"', '"')):
                    if not STRING_PATTERN.fullmatch(token):
                        raise SyntaxError('Unclosed string literal')
                    string_value(token)  # Report bad escapes while compiling.
            tokens.append(token)
            name_next = not name_next and lower in NAME_WORDS
        return tokens

    def parse_literal(self, tok):
        """Convert a literal using BASE or an explicit numeric prefix."""
        if len(tok) >= 2 and tok[0] == tok[-1] == '"':
            return string_value(tok)
        if tok.lower() in CONSTANTS:
            return CONSTANTS[tok.lower()]
        base = self.vars['base']
        sign = ''
        number = tok
        if number[:1] in ('+', '-'):
            sign, number = number[0], number[1:]
        prefix = next(
            (p for p in NUMBER_PREFIXES if number.lower().startswith(p)), None
        )
        if prefix is not None:
            base = NUMBER_PREFIXES[prefix]
            number = number[len(prefix):]
        try:
            if sign and number[:1] in ('+', '-'):
                raise ValueError
            return int(sign + number, base)
        except ValueError:
            pass
        if prefix is None and base == 10:
            try:
                return float(tok)
            except ValueError:
                pass
        raise NameError(f"Undefined word: {tok}")

    def feed_line(self, line):
        """Take one source line, collecting py: ... ;py blocks verbatim."""
        word = line.strip().lower()
        if self.py_lines is None:
            if word != 'py:':
                self.feed_tokens(self.tokenize(line))
            elif self.compiling or self.pending_tokens:
                raise SyntaxError("PY: cannot be inside a definition or block")
            else:
                self.py_lines = []
        elif word != ';py':
            self.py_lines.append(line.rstrip('\r\n'))
        else:
            source = textwrap.dedent('\n'.join(self.py_lines))
            self.py_lines = None
            exec(compile(source, '<py:>', 'exec'), self._py_namespace())

    def _structure(self, tokens, start=0):
        """Yield (index, word), skipping names read by parsing words."""
        i = start
        while i < len(tokens):
            tok = tokens[i].lower()
            yield i, tok
            word = getattr(tokens[i], 'word', None) or self.words.get(tok)
            # Defining words may take their name from the caller instead.
            names = 0 if getattr(word, 'defines', False) else getattr(word, 'names', 0)
            i += 1 + PARSE_SKIP.get(tok, names)

    def _open_block_depth(self, tokens):
        """Return nesting depth of unclosed IF/DO/BEGIN/CASE blocks."""
        stack = []
        in_colon = self.compiling
        for _, t in self._structure(tokens):
            if in_colon:
                if t == ';':
                    in_colon = False
                continue
            if t in (':', ':noname'):
                in_colon = True
            elif t in BLOCK_OPENERS:
                stack.append(BLOCK_OPENERS[t])
            elif t in BLOCK_CLOSERS and stack and t in stack[-1]:
                stack.pop()
        return len(stack)

    def feed_tokens(self, tokens):
        """Buffer multi-line interactive blocks until balanced, then run."""
        if not tokens:
            return
        # Keep the entire block until its closing word arrives.
        if self.pending_tokens:
            self.pending_tokens.extend(tokens)
            tokens = self.pending_tokens
            self.pending_tokens = []
        if self._open_block_depth(tokens):
            self.pending_tokens = list(tokens)
        else:
            self.run_tokens(tokens)

    # ------------------------------------------------------------------
    # Compiler
    # ------------------------------------------------------------------

    def _word_defined(self, name):
        name = name.lower()
        return name in CONSTANTS or name in self._all_word_names()

    def _defined_token(self, tok, tokens, i):
        if i >= len(tokens):
            raise SyntaxError(f"Missing name after {tok.upper()}")
        return self._word_defined(tokens[i]) == (tok == '[defined]')

    def _literal(self, source, value):
        """A compiled token that pushes a value fixed at compile time."""
        return _Ref(source, lambda: self.push(value))

    def _compile(self, raw, tokens, i):
        """Add one token to the open definition; return the next index."""
        tok = raw.lower()
        if self.current_word is None:
            self.current_word = tok
            self.local_names = set()
        elif tok in ('[defined]', '[undefined]'):
            flag = self._defined_token(tok, tokens, i)
            self.current_def.append(self._literal(f"{raw} {tokens[i]}", flag))
            i += 1
        elif tok in ('char', '[char]') and i < len(tokens):
            code = ord(tokens[i][0])
            self.current_def.append(self._literal(f"{raw} {tokens[i]}", code))
            i += 1
        elif tok == '{:':
            i = self._compile_locals(tokens, i)
        elif tok in self.local_names:
            self.current_def.append(
                _Ref(raw, lambda: self.push(self.locals[tok])))
        elif (tok == 'to' and i < len(tokens)
                and tokens[i].lower() in self.local_names):
            name = tokens[i].lower()

            def assign():
                self.locals[name] = self.pop()

            self.current_def.append(_Ref(f"{raw} {tokens[i]}", assign))
            i += 1
        elif tok == ';':
            self._finish_definition()
        elif tok == 'recurse':
            if self.current_word is False:
                raise SyntaxError("RECURSE needs a named definition")
            self.current_def.append(_Ref(self.current_word))
        elif tok == "[']":
            if i >= len(tokens):
                raise SyntaxError("Missing name after [']")
            name = tokens[i].lower()
            if name not in self.words:
                raise NameError(f"Undefined word: {name}")
            word = self.words[name]
            self.current_def.append(self._literal(f"{raw} {tokens[i]}", word))
            i += 1
        else:
            item = raw
            # Freeze literals now so later BASE changes do not alter them.
            # Bind known words now; unknown names are looked up when run.
            if tok in self.control or tok in SYNTAX:
                pass
            elif tok in self.words:
                item = _Ref(raw, self.words[tok])
            else:
                try:
                    item = self._literal(raw, self.parse_literal(raw))
                except NameError:
                    pass  # Keep forward references and syntax as words.
            self.current_def.append(item)
        return i

    def _compile_locals(self, tokens, i):
        """{: a b | c -- comment :} on one line; return the next index."""
        end = next((k for k in range(i, len(tokens)) if tokens[k] == ':}'),
                   None)
        if end is None:
            raise SyntaxError("{: needs :} on the same line")
        names = [t.lower() for t in tokens[i:end]]
        if '--' in names:
            names = names[:names.index('--')]
        bar = names.index('|') if '|' in names else len(names)
        args, spare = names[:bar], names[bar + 1:]
        for name in args + spare:
            if name in self.control or name in SYNTAX:
                raise SyntaxError(f"Invalid local name: {name}")

        def bind():
            values = self._take(len(args))
            self.locals.update(zip(args, values))
            self.locals.update(dict.fromkeys(spare, 0))

        source = ' '.join(['{:', *tokens[i:end], ':}'])
        self.current_def.append(_Ref(source, bind))
        self.local_names.update(args + spare)
        return end + 1

    def _finish_definition(self):
        name, body = self.current_word, self.current_def
        if name is False:
            self.push(lambda: self._call(body))
            self.compiling = False
            self.current_word = None
            return
        defines = any(
            getattr(getattr(t, 'word', None) or self.words.get(t.lower()),
                    'defines', False)
            for t in body)
        if defines:
            word = self._defining_word(body)
        else:
            word = lambda: self._call(body)
        self._define(name, word, body)
        for item in body:
            if isinstance(item, _Ref) and item.word is None:
                item.word = word  # RECURSE
        self.compiling = False
        self.current_word = None

    def _defining_word(self, body):
        """A definition that names what it creates from its caller's input."""
        def builder(name):
            outer, self.new_name = self.new_name, name
            try:
                self._call(body)
            finally:
                self.new_name = outer

        return defining(builder)

    # ------------------------------------------------------------------
    # Interpreter
    # ------------------------------------------------------------------

    def _evaluate(self):
        # Evaluate one string as a sequence of Forth tokens.
        self.run_tokens(self.tokenize(str(self.pop())))

    def run_tokens(self, tokens):
        """Interpret or compile a list of tokens."""
        i = 0
        while i < len(tokens):
            raw = tokens[i]
            tok = raw.lower()
            i += 1
            if self.compiling:
                i = self._compile(raw, tokens, i)
            elif tok == ':':
                self.compiling = True
                self.current_word = None
                self.current_def = []
            elif tok.startswith(('."', 's"', 'abort"')) and tok[-1] == '"':
                word, text = tok.split('"', 1)[0], string_value(raw)
                if word == '.':
                    self._out(text)
                elif word == 's':
                    self.push(text)
                elif self.pop():
                    raise ForthThrow(-2, text)
            elif tok.startswith('.(') and tok[-1] == ')':
                self._out(string_value(raw))
            elif tok in ('char', '[char]'):
                if i >= len(tokens):
                    raise SyntaxError(f"Missing character after {tok.upper()}")
                self.push(ord(tokens[i][0]))
                i += 1
            elif tok == ':noname':
                self.compiling = True
                self.current_word = False  # anonymous
                self.local_names = set()
                self.current_def = []
            elif tok in ('[defined]', '[undefined]'):
                self.push(self._defined_token(tok, tokens, i))
                i += 1
            elif tok == "[']":  # inside an interactive IF, DO, ...
                if i >= len(tokens):
                    raise SyntaxError("Missing name after [']")
                self._tick(tokens[i].lower())
                i += 1
            elif tok in self.control:
                i = self.control[tok](tokens, i)
            elif (word := getattr(raw, 'word', None)
                    or self.words.get(tok)) is not None:
                count = getattr(word, 'names', 0)
                if self.new_name and getattr(word, 'defines', False):
                    word(self.new_name)
                    continue
                if i + count > len(tokens):
                    raise SyntaxError(f"Missing name after {tok.upper()}")
                word(*(t.lower() for t in tokens[i:i + count]))
                i += count
            else:
                self.push(self.parse_literal(raw))

    def _call(self, body):
        """Run a definition with its own locals, honouring EXIT."""
        outer_locals, self.locals = self.locals, {}
        try:
            self.run_tokens(body)
        except _ForthExit:
            pass
        finally:
            self.locals = outer_locals

    def _cancel_input(self):
        """Drop an unfinished definition or block; keep the stacks."""
        self.compiling = False
        self.current_word = None
        self.pending_tokens.clear()
        self.py_lines = None

    def _reset(self):
        """Discard interpreter state after an error or interrupt."""
        self.stack.clear()
        self.rstack.clear()
        self._cancel_input()
        self.new_name = None
        self.loops.clear()

    # ------------------------------------------------------------------
    # Control flow
    # ------------------------------------------------------------------

    def _scan(self, tokens, start, opener, closers, middle=None):
        """Find a block's first top-level `middle` word and its closer."""
        depth, mid = 1, None
        for idx, t in self._structure(tokens, start):
            # DO and ?DO share LOOP and +LOOP.
            t = 'do' if t == '?do' else t
            if t == opener:
                depth += 1
            elif t in closers:
                depth -= 1
                if depth == 0:
                    return mid, idx
            elif t == middle and depth == 1 and mid is None:
                mid = idx
        raise SyntaxError(f"Unmatched {opener.upper()}")

    def _exec_if(self, tokens, i):
        other, end = self._scan(tokens, i, 'if', ('then', 'endif'), 'else')
        if self.pop():
            self.run_tokens(tokens[i:end if other is None else other])
        elif other is not None:
            self.run_tokens(tokens[other + 1:end])
        return end + 1

    def _exec_case(self, tokens, i):
        """CASE value OF ... ENDOF ... default ENDCASE."""
        selector = self.pop()
        end = self._scan(tokens, i, 'case', ('endcase',))[1]
        while True:
            of = self._scan(tokens, i, 'case', ('endcase',), 'of')[0]
            if of is None:
                self.run_tokens(tokens[i:end])
                break
            self.run_tokens(tokens[i:of])
            endof = self._scan(tokens, of + 1, 'of', ('endof',))[1]
            if selector == self.pop():
                self.run_tokens(tokens[of + 1:endof])
                break
            i = endof + 1
        return end + 1

    def _exec_do(self, tokens, i):
        """DO and ?DO use Python-style bounds and skip equal bounds.

        LOOP advances by one. +LOOP must step toward the limit and stops
        on reaching or crossing it. Cells do not wrap.
        """
        limit, idx = self._take(2)
        end = self._scan(tokens, i, 'do', ('loop', '+loop'))[1]
        body, stepped = tokens[i:end], tokens[end].lower() == '+loop'
        if not stepped and idx > limit:
            raise ValueError("Descending DO requires +LOOP with a negative step")
        ascending, depth = idx <= limit, len(self.loops)
        while (idx < limit) if ascending else (idx > limit):
            self.loops.append(idx)
            try:
                self.run_tokens(body)
            except _ForthLeave:
                break
            except _ForthContinue:
                pass
            finally:
                del self.loops[depth:]
            step = self.pop() if stepped else 1
            # Python integers do not wrap around at a fixed cell size.
            if type(step) is not int or step == 0:
                raise ValueError("LOOP step must be a nonzero integer")
            if (step > 0) != ascending:
                raise ValueError("LOOP step moves away from the limit")
            idx += step
        return end + 1

    def _exec_for(self, tokens, i):
        """FOR consumes an iterable and pushes each item before running the body."""
        end = self._scan(tokens, i, 'for', ('endfor',))[1]
        iterable = self.pop()
        depth = len(self.loops)
        for index, item in enumerate(iterable):
            self.loops.append(index)
            self.push(item)
            try:
                self.run_tokens(tokens[i:end])
            except _ForthLeave:
                break
            except _ForthContinue:
                pass
            finally:
                del self.loops[depth:]
        return end + 1

    def _exec_begin(self, tokens, i):
        mid, end = self._scan(
            tokens, i, 'begin', ('until', 'again', 'repeat'), 'while')
        kind = tokens[end].lower()
        if kind == 'repeat' and mid is None:
            raise SyntaxError("REPEAT without WHILE")
        while True:
            try:
                if kind == 'repeat':
                    self.run_tokens(tokens[i:mid])
                    if not self.pop():
                        break
                    self.run_tokens(tokens[mid + 1:end])
                else:
                    self.run_tokens(tokens[i:end])
                    if kind == 'until' and self.pop():
                        break
            except _ForthLeave:
                break
            except _ForthContinue:
                continue
        return end + 1


# ----------------------------------------------------------------------
# Command line
# ----------------------------------------------------------------------

def cli_help():
    """Describe command-line options and input handling."""
    print("""Usage: pyforth.py [options] [file | -] ... [-- arg ...]

Run Forth files in order. A single - reads source from stdin.
Piped input is read after the arguments unless - is given.

  -e EXPR      Run a Forth expression
  --no-repl    Exit after running the supplied input
  --script F   Run F, pass it the remaining arguments, then exit
  --           Pass the remaining arguments to the program
  --help       Show this help
  --version    Show the interpreter version
  --test       Run the built-in unit tests

Strings: "text", s" text", ." text", abort" text" and .( text)
all take Python escapes, such as \\n \\t \\" \\\\ \\x41 \\u00e9.
"..." keeps every space; after s" ." abort" and .( one space is skipped.

Startup files, both optional, loaded in this order:
  pyforth.conf beside pyforth.py
  ~/.config/pyforth.conf
""")


def config_files():
    """Existing startup files: beside the script first, then the user's."""
    paths = (Path(__file__).resolve().with_name('pyforth.conf'),
             Path.home() / '.config' / 'pyforth.conf')
    # Keep load order while deduplicating paths that resolve to one file.
    found = {path.resolve(): path for path in paths if path.is_file()}
    return [str(path) for path in found.values()]


def main():
    """Run scripts, expressions or stdin, and enter the REPL on a terminal."""
    _use_utf8()
    if sys.argv[1:2] == ['--test']:
        del sys.argv[1]
        sys.path.insert(0, str(Path(__file__).resolve().parent / "regression"))
        try:
            import test_pyforth
        except ModuleNotFoundError as err:
            if err.name != 'test_pyforth':
                raise
            sys.exit("Error: --test needs regression/test_pyforth.py")
        unittest.main(module=test_pyforth)

    actions = []
    no_repl = False
    script = None
    script_args = []
    args = iter(sys.argv[1:])
    for arg in args:
        if arg == '--help':
            cli_help()
            return
        if arg == '--version':
            print(f"pyforth {VERSION}")
            return
        if arg == '--':
            script_args = list(args)
        elif arg == '--script':
            script = next(args, None)
            if script is None:
                sys.exit("Error: --script requires a file")
            actions.append((script, None))
            script_args = list(args)
            no_repl = True
        elif arg == '--no-repl':
            no_repl = True
        elif arg == '-e':
            expr = next(args, None)
            if expr is None:
                sys.exit("Error: -e requires an expression string")
            actions.append(('-e', expr))
        elif arg.startswith('--'):
            sys.exit(f"Error: unknown option {arg}")
        else:
            actions.append((arg, None))

    explicit_stdin = any(arg == '-' for arg, _ in actions)
    interactive = sys.stdin.isatty() and not explicit_stdin and not no_repl
    forth = Forth()
    atexit.register(forth._clear_status)
    forth.args = [script or sys.argv[0], *script_args]
    if interactive:
        _enable_ansi()
        forth._page()
    try:
        for path in config_files():
            forth.load_file(path)
        for arg, expr in actions:
            if arg == '-':
                forth.load_stream(sys.stdin)
            elif arg == '-e':
                forth.load_stream(io.StringIO(expr), '-e')
            else:
                forth.load_file(arg)
        # Piped input is source unless an explicit - already consumed it.
        # A script keeps stdin for its own input.
        if not (script or explicit_stdin or sys.stdin.isatty()):
            forth.load_stream(sys.stdin)
    except KeyboardInterrupt:
        sys.exit(130)
    except BrokenPipeError:
        # The reader went away: discard further output and exit quietly.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        forth._midline = False
        sys.exit(141)
    except Exception as err:
        sys.exit(f"Error: {err}")
    if interactive:
        if forth._midline:
            forth._out('\n')
        forth.repl()


if __name__ == "__main__":
    main()
