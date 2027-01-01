#!/usr/bin/env python3
# Copyright (c) 2026 dgadams
# SPDX-License-Identifier: MIT

"""Interactive Forth interpreter in Python with mixed types & shell hooks.

CORE_VOCABULARY groups built-ins in reference manual order.
The Forth class starts with the parser, compiler and execution loop.
Word implementations follow, then the command-line entry point.

Source lines -> tokenize -> feed_tokens -> run_tokens
  Interpreting: look up words and execute them, or push literal values.
  Compiling:    _compile builds a body. At ;, _link_blocks records jumps.
  Calling:      _call runs the saved body with fresh locals.

The dictionary maps names to callable Word objects. Compiled references
and synonyms keep those objects alive even when a name is reused.
"""

import ast
import builtins
import symtable
import atexit
import getpass
import hashlib
import stat
import socket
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
import tempfile
import textwrap
import time
import unittest
from collections.abc import MutableMapping
from dataclasses import dataclass
from typing import Callable, Optional
from weakref import WeakSet
import unicodedata
from pathlib import Path

# Optional on some platforms (notably native Windows).
try:
    import readline
except ImportError:
    readline = None

# Apple libedit emits marked colors before the visible prompt. Load GNU
# readline last so input() and the completer use the same editor.
_libedit_history = None
if (sys.platform == 'darwin' and readline is not None
        and 'libedit' in (readline.__doc__ or '')):
    try:
        import gnureadline
    except ImportError:
        pass
    else:
        _libedit_history = readline
        readline = gnureadline

try:
    import termios
    import tty
except ImportError:
    termios = tty = None
    import msvcrt

VERSION = "2.7.5"

_COLORS = "black red green yellow blue magenta cyan white".split()
_STYLES = dict(reset=0, bold=1, dim=2, underline=4, reverse=7)
for offset, color in enumerate(_COLORS):
    _STYLES[color] = 30 + offset
    _STYLES['bright-' + color] = 90 + offset


def _style(name):
    """Return the ANSI style sequence when this output supports color."""
    if name not in _STYLES:
        raise ValueError(f"Unknown terminal style: {name}")
    if (not sys.stdout.isatty() or 'NO_COLOR' in os.environ
            or os.getenv('TERM') == 'dumb'):
        return ''
    return f"\033[{_STYLES[name]}m"



# ----------------------------------------------------------------------
# Collection helpers for the word table
# ----------------------------------------------------------------------

def _set_item(container, val, key):
    """Replace a keyed item and return its container for further use."""
    container[key] = val
    return container


def _mutate(container, method, *args):
    """Call a mutating collection method and return the collection."""
    getattr(container, method)(*args)
    return container


def _delete(container, key):
    """Delete a keyed item and return the modified container."""
    del container[key]
    return container


def _format(args, tmpl):
    """Format the supplied arguments with the template on top."""
    args = args if isinstance(args, (list, tuple)) else [args]
    return str(tmpl).format(*args)


# ----------------------------------------------------------------------
# Word registration
# ----------------------------------------------------------------------

class Word:
    """One definition. Its original name and source travel with every alias."""

    def __init__(self, name, action, source=None, kind='user', cell=None,
                 *, doc=None, origin='user', names: int = 0,
                 defines: bool = False):
        """Store the binding, its display metadata and its parsing contract.

        A definition retains its identity when another word takes its name.
        Source text is attached only when the interpreter has captured a
        complete declaration that can be replayed.
        """
        self.doc = doc
        self.origin = origin
        self.name = name
        self.action = action
        self.immediate = False
        self.source = source
        self.context = ''
        self.dependencies = {}
        self.absent = set()
        self.save_issue = None
        self.source_text = None  # Original declaration, independent of SEE.
        self.kind = kind
        self.cell = cell
        # Parsing words read names from input. Definers may instead get
        # their name from a caller such as ARRAY or ENUM.
        self.names = names
        self.defines = defines

    @classmethod
    def from_spec(cls, name, spec, vm):
        """Bind a built-in definition to one interpreter."""
        return cls(name, spec.bind(vm), kind='builtin',
                   doc=spec.doc, origin='core',
                   names=spec.names, defines=spec.defines)

    def fingerprint(self):
        """Hash the declaration together with its original binding context."""
        # Equal text can bind different calls after a redefinition.
        text = self.source_text or self.name
        return hashlib.sha256((self.context + text).encode()).hexdigest()

    def __call__(self, *names):
        """Invoke the bound action with any names consumed by the parser."""
        return self.action(*names)

    def __repr__(self):
        """Shown by .S and . when an execution token is on the stack."""
        return f'<xt {self.name}>'


# ----------------------------------------------------------------------
# Built-in vocabulary
# ----------------------------------------------------------------------

@dataclass(frozen=True)
class WordSpec:
    """Shared definition recipe. Parser syntax has no binding factory."""

    doc: str
    bind: Optional[Callable] = None
    group: Optional[str] = None
    names: int = 0
    defines: bool = False


def _method(name):
    """Resolve the bound method on each VM, including subclass overrides."""
    return operator.attrgetter(name)


def _op(arity, fn):
    """Build an action that consumes ordered operands and pushes one result."""
    return lambda vm: lambda: vm.push(fn(*vm._take(arity)))


def _stack(count, order):
    """Build a stack operation from the input count and output positions."""
    return lambda vm: lambda: vm._shuffle(count, order)


def _source(make):
    """A word that takes nothing and pushes make(), called on every use."""
    return lambda vm: lambda: vm.push(make())


def _radix(base):
    """A word that selects a numeric base."""
    return lambda vm: lambda: vm._set_base(base)


# _op takes an argument count and a function. _stack uses zero-based positions.
# _source pushes a fresh value; _radix selects a numeric base.
CORE_VOCABULARY = {
    # Stack and values
    'dup': WordSpec(
        '( a -- a a ) Duplicate top stack item',
        bind=_stack(1, (0, 0)), group='stack'),

    'drop': WordSpec(
        '( a -- ) Discard top stack item',
        bind=_stack(1, ()), group='stack'),

    'swap': WordSpec(
        '( a b -- b a ) Swap top two items',
        bind=_stack(2, (1, 0)), group='stack'),

    'over': WordSpec(
        '( a b -- a b a ) Copy second item to top',
        bind=_stack(2, (0, 1, 0)), group='stack'),

    'rot': WordSpec(
        '( a b c -- b c a ) Rotate top three items',
        bind=_stack(3, (1, 2, 0)), group='stack'),

    'pick': WordSpec(
        '( ... u -- ... x ) Copy item u, zero is the top',
        bind=lambda vm: lambda: vm._pick_roll(False), group='stack'),

    'roll': WordSpec(
        '( ... u -- ... ) Move item u to top, zero is the top',
        bind=lambda vm: lambda: vm._pick_roll(True), group='stack'),

    '2swap': WordSpec(
        '( a b c d -- c d a b ) Exchange the top two pairs',
        bind=_stack(4, (2, 3, 0, 1)), group='stack'),

    '?dup': WordSpec(
        '( x -- x x | 0 ) Duplicate only if true',
        bind=_method('_qdup')),

    'clear': WordSpec(
        '( ... -- ) Empty the data stack',
        bind=_method('_clear_stack'), group='stack'),

    'depth': WordSpec(
        '( -- n ) Push current stack item count',
        bind=_method('_depth'), group='stack'),

    '.s': WordSpec(
        '( -- ) Non-destructively display stack contents',
        bind=_method('_dot_s'), group='output'),

    '>r': WordSpec(
        '( a -- ) Move top item onto return stack',
        bind=lambda vm: lambda: vm.rstack.append(vm.pop()), group='stack'),

    'r>': WordSpec(
        '( -- a ) Move top item from return stack to data stack',
        bind=lambda vm: lambda: vm.push(vm._rtop(remove=True)), group='stack'),

    'r@': WordSpec(
        '( -- a ) Copy top of return stack to data stack',
        bind=lambda vm: lambda: vm.push(vm._rtop()), group='stack'),

    # Numbers and arithmetic
    '+': WordSpec(
        '( a b -- a+b ) Add or concatenate',
        bind=_op(2, operator.add)),

    '-': WordSpec(
        '( a b -- a-b ) Subtract',
        bind=_op(2, operator.sub)),

    '*': WordSpec(
        '( a b -- a*b ) Multiply or repeat',
        bind=_op(2, operator.mul)),

    '/': WordSpec(
        '( a b -- a/b ) Divide, float result',
        bind=_op(2, operator.truediv)),

    '//': WordSpec(
        '( a b -- q ) Floor division',
        bind=_op(2, operator.floordiv)),

    '/mod': WordSpec(
        '( a b -- rem quot ) Floor division with remainder',
        bind=_method('_divmod')),

    'mod': WordSpec(
        '( a b -- r ) Remainder',
        bind=_op(2, operator.mod)),

    '*/': WordSpec(
        '( a b c -- a*b//c ) Scale',
        bind=_method('_star_slash')),

    '*/mod': WordSpec(
        '( a b c -- rem quot ) Scale with remainder',
        bind=_method('_star_slash_mod')),

    '**': WordSpec(
        '( a b -- a**b ) Power',
        bind=_op(2, operator.pow)),

    'abs': WordSpec(
        '( n -- |n| ) Absolute value',
        bind=_op(1, abs)),

    'negate': WordSpec(
        '( n -- -n ) Change sign',
        bind=_op(1, operator.neg)),

    'min': WordSpec(
        '( a b -- min ) Smaller of two items',
        bind=_op(2, min)),

    'max': WordSpec(
        '( a b -- max ) Larger of two items',
        bind=_op(2, max)),

    # Comparisons and logic
    '==': WordSpec(
        '( a b -- f ) Equal',
        bind=_op(2, operator.eq)),

    '!=': WordSpec(
        '( a b -- f ) Not equal',
        bind=_op(2, operator.ne)),

    '<': WordSpec(
        '( a b -- f ) Less than',
        bind=_op(2, operator.lt)),

    '<=': WordSpec(
        '( a b -- f ) Less or equal',
        bind=_op(2, operator.le)),

    '>': WordSpec(
        '( a b -- f ) Greater than',
        bind=_op(2, operator.gt)),

    '>=': WordSpec(
        '( a b -- f ) Greater or equal',
        bind=_op(2, operator.ge)),

    'and': WordSpec(
        '( a b -- f ) Logical and',
        bind=_op(2, lambda a, b: bool(a and b))),

    'or': WordSpec(
        '( a b -- f ) Logical or',
        bind=_op(2, lambda a, b: bool(a or b))),

    'xor': WordSpec(
        '( a b -- x ) Bitwise exclusive or',
        bind=_op(2, operator.xor)),

    'invert': WordSpec(
        '( a -- f ) Logical not',
        bind=_op(1, operator.not_)),

    'in?': WordSpec(
        '( seq item -- flag ) Push True if item is in seq',
        bind=_op(2, lambda seq, item: item in seq)),

    # Math and number formats
    'base': WordSpec(
        '( -- addr ) Address of the numeric base (2 through 36)',
        bind=_source(lambda: 'base'), group='number'),

    'binary': WordSpec(
        '( -- ) Set numeric base to 2',
        bind=_radix(2), group='number'),

    'octal': WordSpec(
        '( -- ) Set numeric base to 8',
        bind=_radix(8), group='number'),

    'decimal': WordSpec(
        '( -- ) Set numeric base to 10',
        bind=_radix(10), group='number'),

    'hex': WordSpec(
        '( -- ) Set numeric base to 16',
        bind=_radix(16), group='number'),

    'base-to': WordSpec(
        '( s base -- n ) Parse an integer in the given base',
        bind=_method('_base_to'), group='number'),

    'to-base': WordSpec(
        '( n base -- s ) Format an integer in the given base',
        bind=_method('_to_base'), group='number'),

    'int': WordSpec(
        '( x -- n ) Convert to integer',
        bind=_op(1, int)),

    'float': WordSpec(
        '( x -- r ) Convert to float',
        bind=_op(1, float)),

    'floor': WordSpec(
        '( x -- n ) Round down',
        bind=_op(1, math.floor)),

    'ceil': WordSpec(
        '( x -- n ) Round up',
        bind=_op(1, math.ceil)),

    'round': WordSpec(
        '( x -- n ) Round, ties to even',
        bind=_op(1, round)),

    'sqrt': WordSpec(
        '( x -- r ) Square root',
        bind=_op(1, math.sqrt)),

    'sin': WordSpec(
        '( rad -- r ) Sine',
        bind=_op(1, math.sin)),

    'cos': WordSpec(
        '( rad -- r ) Cosine',
        bind=_op(1, math.cos)),

    'tan': WordSpec(
        '( rad -- r ) Tangent',
        bind=_op(1, math.tan)),

    'ln': WordSpec(
        '( x -- r ) Natural log',
        bind=_op(1, math.log)),

    'pi': WordSpec(
        '( -- x ) Pi',
        bind=_source(lambda: math.pi)),

    'e': WordSpec(
        "( -- x ) Euler's number",
        bind=_source(lambda: math.e)),

    'lshift': WordSpec(
        '( n u -- n2 ) Shift n left by u bits',
        bind=_op(2, operator.lshift)),

    'rshift': WordSpec(
        '( n u -- n2 ) Shift n right by u bits',
        bind=_op(2, operator.rshift)),

    # Definitions and storage
    ':': WordSpec(
        '( -- ) name ... ; Start a definition'),

    ';': WordSpec(
        '( -- ) End a definition'),

    ':noname': WordSpec(
        '( -- xt ) Start an anonymous definition'),

    'variable': WordSpec(
        '( -- ) Declare variable initialized to 0: variable <name>',
        bind=_method('_variable'), names=1, defines=True, group='memory'),

    'value': WordSpec(
        '( x -- ) Define mutable value: <val> value <name>',
        bind=_method('_value'), names=1, defines=True),

    'constant': WordSpec(
        '( x -- ) Define a constant. Save with a direct literal',
        bind=_method('_constant'), names=1, defines=True),

    'to': WordSpec(
        '( x -- ) Update value: <new> to <name>',
        bind=_method('_to'), names=1),

    '+!': WordSpec(
        '( n addr -- ) Increment a variable by n',
        bind=_method('_add_store'), group='memory'),

    '!': WordSpec(
        '( val addr -- ) Store into a variable',
        bind=_method('_store'), group='memory'),

    '@': WordSpec(
        '( addr -- val ) Fetch a variable',
        bind=_method('_fetch'), group='memory'),

    '?': WordSpec(
        '( addr -- ) Fetch and print a variable',
        bind=_method('_print_var'), group='memory'),

    'save-file': WordSpec(
        '( -- path ) Session path, initially empty. Set with TO',
        bind=_method('_get_save_file')),

    'save-word': WordSpec(
        '( -- ) Save a colon word, named Python word or literal constant',
        bind=_method('_save'), names=1),

    'save-words': WordSpec(
        '( -- ) Save pending definitions to SAVE-FILE in order',
        bind=_method('_save')),

    'checkpoint': WordSpec(
        '( -- ) Set the baseline for CHANGED without writing',
        bind=_method('_checkpoint')),

    'changed': WordSpec(
        '( -- ) List new and redefined words in definition order',
        bind=_method('_changed')),

    'marker': WordSpec(
        '( -- ) Create rollback checkpoint: marker <name>',
        bind=_method('_marker'), names=1),

    'defer': WordSpec(
        '( -- ) Declare a forward word; it throws until IS: defer <name>',
        bind=_method('_defer'), names=1, defines=True),

    'is': WordSpec(
        '( xt -- ) Bind execution token to deferred word: <xt> is <name>',
        bind=_method('_is'), names=1),

    'synonym': WordSpec(
        '( -- ) Alias an existing word: synonym <new> <old>',
        bind=_method('_synonym'), names=2),

    '{:': WordSpec(
        '( ... -- ) {: a b | c -- :} Name local values in a definition'),

    ':}': WordSpec(
        '( -- ) End a list of locals'),

    'recurse': WordSpec(
        '( -- ) Call the word being defined'),

    # Control flow
    'if': WordSpec(
        '( f -- ) if ... else ... then'),

    'else': WordSpec(
        '( -- ) Alternative branch of IF'),

    'then': WordSpec(
        '( -- ) End of IF'),

    'do': WordSpec(
        '( limit start -- ) Loop toward limit, excluding it; equal bounds '
        'skip'),

    'loop': WordSpec(
        '( -- ) Add 1 to the index and repeat'),

    '+loop': WordSpec(
        '( step -- ) Step the index and repeat'),

    'for': WordSpec(
        '( iterable -- ) Push each item and run FOR ... ENDFOR'),

    'endfor': WordSpec(
        '( -- ) End a FOR loop'),

    'i': WordSpec(
        '( -- n ) Current loop index (zero based for FOR)',
        bind=lambda vm: lambda: vm._loop_index(1)),

    'j': WordSpec(
        '( -- n ) Outer loop index',
        bind=lambda vm: lambda: vm._loop_index(2)),

    'continue': WordSpec(
        '( -- ) Skip to the next iteration; in +LOOP push the step first',
        bind=_method('_continue')),

    'leave': WordSpec(
        '( -- ) Exit the current loop',
        bind=_method('_leave')),

    'begin': WordSpec(
        '( -- ) Start an until, again or while/repeat loop'),

    'until': WordSpec(
        '( f -- ) Repeat until true'),

    'again': WordSpec(
        '( -- ) Repeat forever'),

    'while': WordSpec(
        '( f -- ) Continue the loop while true'),

    'repeat': WordSpec(
        '( -- ) End of BEGIN ... WHILE'),

    'case': WordSpec(
        '( x -- ) case ... of ... endof ... endcase'),

    'of': WordSpec(
        '( x -- ) Run branch if x equals the selector'),

    'endof': WordSpec(
        '( -- ) End an OF branch'),

    'endcase': WordSpec(
        '( -- ) End of CASE'),

    'exit': WordSpec(
        '( -- ) Return from the current word',
        bind=_method('_exit')),

    # Execution and errors
    "'": WordSpec(
        '( -- xt ) Push execution token of <word>',
        bind=_method('_tick'), names=1),

    "[']": WordSpec(
        '( -- xt ) Compile execution token of <word> inside : ... ;'),

    'execute': WordSpec(
        '( xt -- ) Invoke execution token on top of stack',
        bind=_method('_execute')),

    '>string': WordSpec(
        '( xt -- str ) Run xt and capture standard output as text',
        bind=_method('_to_string'), group='output'),

    'catch': WordSpec(
        '( xt -- 0 | code ) Run xt and trap errors',
        bind=_method('_catch')),

    'throw': WordSpec(
        '( n -- ) Raise error n unless n is 0',
        bind=_method('_throw')),

    'abort': WordSpec(
        '( -- ) Throw -1',
        bind=_method('_abort')),

    'abort"': WordSpec(
        '( flag -- ) If true, throw -2 with a message: abort" msg"'),

    'assert': WordSpec(
        '( flag -- ) Throw -256 if the flag is false',
        bind=_method('_assert')),

    '(bye)': WordSpec(
        '( n -- ) Exit with status n',
        bind=lambda vm: lambda: sys.exit(int(vm.pop())), group='system'),

    # Strings and text
    's"': WordSpec(
        '( -- s ) Push a string, same as "text"',
        group='string'),

    'str': WordSpec(
        '( x -- s ) Convert to string',
        bind=_op(1, str)),

    'nl': WordSpec(
        '( -- s ) Push a newline string',
        bind=_source(lambda: '\n')),

    'len': WordSpec(
        '( seq -- n ) Length',
        bind=_op(1, len)),

    'get': WordSpec(
        '( seq key -- val ) Fetch key/index from dict, list, or str',
        bind=_op(2, operator.getitem)),

    'slice': WordSpec(
        '( seq i j -- sub ) Slice seq[i:j]',
        bind=_op(3, lambda seq, i, j: seq[int(i):int(j)])),

    'split': WordSpec(
        '( s sep -- list ) Split string s by separator sep',
        bind=_op(2, lambda x, sep: str(x).split(sep))),

    'join': WordSpec(
        '( list sep -- s ) Join list items into string with sep',
        bind=_op(2, lambda xs, sep: str(sep).join(map(str, xs)))),

    'strip': WordSpec(
        '( s -- s2 ) Strip leading and trailing whitespace',
        bind=_op(1, lambda x: str(x).strip())),

    'lower': WordSpec(
        '( s -- s2 ) Convert string to lowercase',
        bind=_op(1, lambda x: str(x).lower())),

    'upper': WordSpec(
        '( s -- s2 ) Convert string to uppercase',
        bind=_op(1, lambda x: str(x).upper())),

    'replace': WordSpec(
        '( s old new -- s2 ) Replace occurrences of old with new',
        bind=_op(3, lambda x, old, new: str(x).replace(str(old), str(new)))),

    'contains?': WordSpec(
        '( s part -- flag ) Test for a substring, case sensitive',
        bind=_op(2, str.__contains__), group='string'),

    'starts-with?': WordSpec(
        '( s prefix -- flag ) Check string prefix',
        bind=_op(2, lambda s, prefix: str(s).startswith(str(prefix))),
        group='string'),

    'ends-with?': WordSpec(
        '( s suffix -- flag ) Check string suffix',
        bind=_op(2, lambda s, suffix: str(s).endswith(str(suffix))),
        group='string'),

    'format': WordSpec(
        '( args tmpl -- s ) Format tmpl using Python str.format',
        bind=_op(2, _format)),

    # Lists and dictionaries
    '[]': WordSpec(
        '( -- list ) Push a new empty Python list',
        bind=_source(list)),

    '{}': WordSpec(
        '( -- dict ) Push a new empty Python dict',
        bind=_source(dict)),

    '()': WordSpec(
        '( -- tuple ) Push an empty tuple',
        bind=_source(tuple)),

    'append': WordSpec(
        '( list x -- list ) Add x to the end of the list',
        bind=_op(2, lambda xs, x: _mutate(xs, 'append', x))),

    'extend': WordSpec(
        '( list iterable -- list ) Extend list in place',
        bind=_op(2, lambda xs, ys: _mutate(xs, 'extend', ys))),

    'insert': WordSpec(
        '( list index x -- list ) Insert x at index in place',
        bind=_op(3, lambda xs, i, x: _mutate(xs, 'insert', i, x))),

    'remove': WordSpec(
        '( list x -- list ) Remove the first matching item in place',
        bind=_op(2, lambda xs, x: _mutate(xs, 'remove', x))),

    'index': WordSpec(
        '( list x -- index ) Find the first matching item',
        bind=_op(2, lambda xs, x: xs.index(x))),

    'count': WordSpec(
        '( list x -- n ) Count matching items',
        bind=_op(2, lambda xs, x: xs.count(x))),

    'pop': WordSpec(
        '( list index -- x ) Remove and return the item at index',
        bind=_op(2, lambda xs, i: xs.pop(i))),

    'copy': WordSpec(
        '( collection -- copy ) Make a shallow copy of a list or dictionary',
        bind=_op(1, lambda x: x.copy())),

    'list': WordSpec(
        '( iterable -- list ) Convert an iterable to a list',
        bind=_op(1, list)),

    'dict': WordSpec(
        '( pairs -- dict ) Convert key/value pairs to a dictionary',
        bind=_op(1, dict)),

    'tuple': WordSpec(
        '( iterable -- tuple ) Convert an iterable to a tuple',
        bind=_op(1, tuple)),

    'set': WordSpec(
        '( seq val key -- seq ) Set key/index on dict or list',
        bind=_op(3, _set_item)),

    'keys': WordSpec(
        '( dict -- list ) Dictionary keys in insertion order',
        bind=_op(1, lambda d: list(dict.keys(d)))),

    'values': WordSpec(
        '( dict -- list ) Dictionary values in insertion order',
        bind=_op(1, lambda d: list(d.values()))),

    'items': WordSpec(
        '( dict -- list ) Dictionary key/value pairs as tuples',
        bind=_op(1, lambda d: list(d.items()))),

    'delete': WordSpec(
        '( collection key -- collection ) Delete a key or list index in place',
        bind=_op(2, _delete)),

    'update': WordSpec(
        '( dict other -- dict ) Update a dictionary in place',
        bind=_op(2, lambda d, other: _mutate(d, 'update', other))),

    'get-default': WordSpec(
        '( dict key default -- value ) Look up a key with a fallback',
        bind=_op(3, lambda d, key, default: d.get(key, default))),

    'range': WordSpec(
        '( end start -- list ) Push list(range(start, end))',
        bind=_op(2, lambda end, start: list(range(int(start), int(end))))),

    'range-step': WordSpec(
        '( start stop step -- list ) Push a range with the given step',
        bind=_op(3, lambda start, stop, step: list(range(start, stop, step)))),

    'reverse': WordSpec(
        '( seq -- seq2 ) Reversed copy of a list or string',
        bind=_op(1, lambda x: x[::-1])),

    'sort': WordSpec(
        '( list -- list2 ) Sorted copy',
        bind=_op(1, sorted)),

    'sort-by': WordSpec(
        '( seq xt -- list ) Stable sorted copy using xt ( item -- key )',
        bind=_method('_sort_by')),

    'each': WordSpec(
        '( list xt -- ) Run xt for side effects on each item in list',
        bind=_method('_each')),

    'map': WordSpec(
        '( list xt -- list2 ) Apply xt to each item in list',
        bind=_method('_map')),

    'filter': WordSpec(
        '( list xt -- list2 ) Keep items where xt leaves truthy value',
        bind=_method('_filter')),

    'reduce': WordSpec(
        '( list initial xt -- result ) Fold left using xt',
        bind=_method('_reduce')),

    # Input and output
    '.': WordSpec(
        '( x -- ) Pop and print item followed by a space',
        bind=_method('_dot'), group='output'),

    '.r': WordSpec(
        '( x width -- ) Print right-aligned in the current base',
        bind=_method('_dot_r'), group='output'),

    '."': WordSpec(
        '( -- ) Print the text up to "',
        group='output'),

    '.(': WordSpec(
        '( -- ) Print text up to ): .( hi)'),

    'cr': WordSpec(
        '( -- ) Print a newline',
        bind=lambda vm: lambda: vm._out('\n'), group='output'),

    'emit': WordSpec(
        '( n -- ) Print character for Unicode code point n',
        bind=lambda vm: lambda: vm._out(chr(vm.pop())), group='output'),

    'bl': WordSpec(
        '( -- 32 ) Code of a space',
        bind=_source(lambda: 32)),

    'space': WordSpec(
        '( -- ) Print one space',
        bind=lambda vm: lambda: vm._out(' '), group='output'),

    'spaces': WordSpec(
        '( n -- ) Print n spaces',
        bind=lambda vm: lambda: vm._out(' ' * vm.pop()), group='output'),

    'type': WordSpec(
        '( s -- ) Print string without trailing space',
        bind=lambda vm: lambda: vm._out(vm.pop()), group='output'),

    'etype': WordSpec(
        '( x -- ) Print to standard error',
        bind=lambda vm: lambda: vm._err(vm._display(vm.pop())), group='system'),

    'ecr': WordSpec(
        '( -- ) Newline on standard error',
        bind=lambda vm: lambda: vm._err('\n'), group='system'),

    'accept': WordSpec(
        '( -- s ) Read a line of input',
        bind=_method('_accept'), group='input'),

    'key': WordSpec(
        '( -- n ) Wait for one keypress',
        bind=_method('_key'), group='input'),

    'page': WordSpec(
        '( -- ) Clear terminal screen and reset cursor to top',
        bind=_method('_page')),

    'typeof': WordSpec(
        '( x -- ) Print Python type name of top item',
        bind=_method('_typeof'), group='output'),

    # Files and paths
    'read-file': WordSpec(
        '( path -- text ) Read a whole file',
        bind=_method('_read_file'), group='system'),

    'write-file': WordSpec(
        '( text path -- ) Replace a file',
        bind=_method('_write_file'), group='system'),

    'append-file': WordSpec(
        '( text path -- ) Append text to a UTF-8 file',
        bind=_method('_append_file'), group='system'),

    'open-file': WordSpec(
        '( path fam -- file ior ) Open an existing UTF-8 text file',
        bind=lambda vm: lambda: vm._open_file(False), group='input'),

    'create-file': WordSpec(
        '( path fam -- file ior ) Create or truncate a UTF-8 text file',
        bind=lambda vm: lambda: vm._open_file(True), group='input'),

    'close-file': WordSpec(
        '( file -- ior ) Close a file',
        bind=_method('_close_file'), group='input'),

    'read-line': WordSpec(
        '( file -- s flag ior ) Read a line without its terminator; flag '
        'is false at EOF',
        bind=_method('_read_line'), group='input'),

    'write-line': WordSpec(
        '( s file -- ior ) Write a line and newline',
        bind=_method('_write_line'), group='output'),

    'r/o': WordSpec(
        '( -- fam ) Read-only file access mode',
        bind=_source(lambda: 'r/o'), group='input'),

    'r/w': WordSpec(
        '( -- fam ) Read/write file access mode',
        bind=_source(lambda: 'r/w'), group='input'),

    'w/o': WordSpec(
        '( -- fam ) Write-only file access mode',
        bind=_source(lambda: 'w/o'), group='input'),

    'path-join': WordSpec(
        '( dir name -- path ) Join filesystem path components',
        bind=_op(2, os.path.join), group='system'),

    'cwd': WordSpec(
        '( -- path ) Current working directory',
        bind=_source(os.getcwd), group='system'),

    'file-size': WordSpec(
        '( path -- n ) File size in bytes',
        bind=_op(1, lambda p: Path(str(p)).expanduser().stat().st_size),
        group='system'),

    'file-exists?': WordSpec(
        '( path -- flag ) True if path is a regular file',
        bind=lambda vm: lambda: vm.push(os.path.isfile(vm.pop())),
        group='system'),

    'dir-exists?': WordSpec(
        '( path -- flag ) True if path is a directory',
        bind=lambda vm: lambda: vm.push(os.path.isdir(vm.pop())),
        group='system'),

    'include': WordSpec(
        '( path -- ) Load and execute a Forth file',
        bind=_method('_include'), group='input'),

    'require': WordSpec(
        '( path -- ) Include a file only once',
        bind=_method('_require'), group='input'),

    # Date, time and timing
    'time&date': WordSpec(
        '( -- sec min hour day month year ) Current local time and date',
        bind=_method('_time_date'), group='system'),

    'epoch': WordSpec(
        '( -- ms ) Current Unix time in integer milliseconds',
        bind=_source(lambda: time.time_ns() // 1000000), group='system'),

    'ms': WordSpec(
        '( n -- ) Wait n milliseconds',
        bind=lambda vm: lambda: time.sleep(vm.pop() / 1000)),

    'mono-ms': WordSpec(
        '( -- ms ) Monotonic milliseconds for elapsed timing',
        bind=_source(lambda: time.monotonic_ns() // 1000000), group='system'),

    # Arguments, environment and commands
    'arg': WordSpec(
        '( n -- s ) Argument n, or an empty string; 0 is the program',
        bind=_method('_arg'), group='system'),

    'argc': WordSpec(
        '( -- n ) Argument count, including the program name',
        bind=lambda vm: lambda: vm.push(len(vm.args)), group='system'),

    'next-arg': WordSpec(
        '( -- s ) Remove and return argument 1, or an empty string',
        bind=_method('_next_arg'), group='system'),

    'getenv': WordSpec(
        '( name -- s ) Environment variable, or an empty string',
        bind=lambda vm: lambda: vm.push(os.environ.get(str(vm.pop()), '')),
        group='system'),

    'setenv': WordSpec(
        '( value name -- ) Set an environment variable',
        bind=_method('_setenv'), group='system'),

    'unsetenv': WordSpec(
        '( name -- ) Remove an environment variable',
        bind=lambda vm: lambda: os.environ.pop(str(vm.pop()), None),
        group='system'),

    'system': WordSpec(
        '( cmd -- code ) Run shell command and push exit code',
        bind=lambda vm: lambda: vm.push(vm._shell(vm.pop()).returncode),
        group='system'),

    'style': WordSpec(
        '( name -- ) Apply a terminal style. Use "reset" to finish',
        bind=_method('_apply_style'), group='system'),

    'state': WordSpec(
        '( -- flag ) True while compiling, false when interpreting',
        bind=lambda vm: lambda: vm.push(vm.compiling), group='compiler'),

    'immediate': WordSpec(
        '( -- ) Run the last named definition at compile time',
        bind=_method('_immediate'), group='compiler'),

    'literal': WordSpec(
        '( x -- ) Compile a value for later use (run time -- x)',
        bind=_method('_compile_top'), group='compiler'),

    '[': WordSpec(
        '( -- ) Pause compilation to interpret source',
        bind=_method('_pause_compilation'), group='compiler'),

    ']': WordSpec(
        '( -- ) Resume the current definition after [',
        bind=_method('_resume_compilation'), group='compiler'),

    'prompt': WordSpec(
        '( -- text ) Read the prompt template. Set with TO PROMPT',
        bind=lambda vm: lambda: vm.push(vm._prompt.value)),

    'sh>': WordSpec(
        '( command -- text ) Run a shell command and capture its output',
        bind=_method('_capture'), group='system'),

    '$?': WordSpec(
        '( -- n ) Exit status of the last shell command',
        bind=lambda vm: lambda: vm.push(vm.status), group='system'),

    'bye': WordSpec(
        '( -- ) Restore terminal and exit pyforth',
        bind=lambda vm: lambda: sys.exit(0), group='system'),

    'status-on': WordSpec(
        '( -- ) Enable inverted bottom stack status bar',
        bind=_method('_status_on')),

    'status-off': WordSpec(
        '( -- ) Disable bottom stack status bar',
        bind=_method('_status_off')),

    # Source syntax and discovery
    '(': WordSpec(
        '( -- ) Comment up to )'),

    '\\': WordSpec(
        '( -- ) Comment to end of line'),

    'char': WordSpec(
        '( -- n ) Code of the next character'),

    '[defined]': WordSpec(
        '( "name" -- flag ) Test whether a word is defined at compile '
        'time or interpretation'),

    '[undefined]': WordSpec(
        '( "name" -- flag ) Inverse of [DEFINED]'),

    'help': WordSpec(
        '( -- ) Show stack effect & docs: help <word>',
        bind=_method('_show_help'), names=1),

    'see': WordSpec(
        '( -- ) Decompile word definition: see <word>',
        bind=_method('_show_see'), names=1),

    'words': WordSpec(
        '( -- ) List all dictionary words in columns',
        bind=_method('_list_words')),

    'words-in': WordSpec(
        '( -- ) List words in a category: words-in <category>',
        bind=_method('_words_in'), names=1),

    'words-like': WordSpec(
        '( -- ) Print words matching substring: words-like <pat>',
        bind=_method('_words_like'), names=1),

    'evaluate': WordSpec(
        '( s -- ) Run a string as Forth',
        bind=_method('_evaluate'), group='input'),

    'py:': WordSpec(
        '( -- ) Start Python. Add a name to define a callable word'),

    ';py': WordSpec(
        '( -- ) Run bare Python or compile a named Python word'),

    'py-call': WordSpec(
        '( a1..an n fn -- [res] ) Call Python function with n args',
        bind=_method('_py_call')),

    'py-eval': WordSpec(
        '( expr -- val ) Evaluate Python expression string',
        bind=_method('_py_eval')),
}

DOCS = {name: spec.doc for name, spec in CORE_VOCABULARY.items()}


def _word_groups():
    """Collect named groups for WORDS-IN."""
    groups = {}
    for name, spec in CORE_VOCABULARY.items():
        if spec.group is not None:
            groups.setdefault(spec.group, []).append(name)
    return {key: tuple(sorted(groups[key])) for key in sorted(groups)}


WORD_GROUPS = _word_groups()


# ----------------------------------------------------------------------
# Control words and parser vocabulary
# ----------------------------------------------------------------------

def _control_words(vm):
    """Bind control-flow openers to the handlers of one interpreter."""
    return {
        'if':    vm._exec_if,
        'case':  vm._exec_case,
        'do':    vm._exec_do,
        'for':   vm._exec_for,
        'begin': vm._exec_begin,
    }


# The input buffer and compiler share the same block grammar.
BLOCK_OPENERS = {
    'if': ('then',),
    'do': ('loop', '+loop'),
    'for': ('endfor',),
    'begin': ('until', 'again', 'repeat'),
    'case': ('endcase',),
}


BLOCK_CLOSERS = {c for closers in BLOCK_OPENERS.values() for c in closers}

SYNTAX = tuple(
    name for name, spec in CORE_VOCABULARY.items()
    if spec.bind is None and name not in BLOCK_OPENERS
)


# Syntax words that read a following name and are not dictionary entries.
# Dictionary parsing words advertise the same thing with their .names count.
PARSE_SKIP = {
    'char': 1, "[']": 1,
    '[defined]': 1, '[undefined]': 1,
}


def _operand_count(tok, binding):
    """Count following names in a token stream after resolving the binding.

    Syntax supplies its own count. A live Word and a library WordSpec carry
    the same parsing metadata. Compiled literals and shadowed core names
    supply none. Definers get a name from the caller in compiled bodies,
    and the handwritten scanner handles declarations separately.
    """
    if isinstance(binding, (Word, WordSpec)):
        if binding.defines:
            return 0
        return PARSE_SKIP.get(tok, binding.names)
    return PARSE_SKIP.get(tok, 0)


# The token after one of these is a plain name, even if it looks like a
# comment or string opener.
NAME_WORDS = {*PARSE_SKIP, 'help', 'see', 'words-like', 'save-word'}


# ----------------------------------------------------------------------
# Platform helpers
# ----------------------------------------------------------------------

def term_rows_cols():
    """Return terminal dimensions as rows followed by columns."""
    cols, rows = shutil.get_terminal_size((80, 24))
    return rows, cols


def _history_paths():
    """History file to write, and an older location to read if it is absent."""
    state = (os.environ.get('XDG_STATE_HOME')
             or os.path.expanduser('~/.local/state'))
    return (os.path.join(state, 'pyforth', 'history'),
            os.path.expanduser('~/.pyforth_history'))


def _load_history():
    """Read the selected editor's history and return its save destination.

    On the first GNU session after libedit, let libedit decode its own
    escaped entries. Copy only newly read entries into GNU history and
    never replace the original file with a different format.
    """
    history, legacy = _history_paths()
    path = history if os.path.exists(history) else legacy
    if _libedit_history is None:
        with contextlib.suppress(OSError):
            readline.read_history_file(path)
        return history

    destination = history + '.gnu'
    with contextlib.suppress(OSError):
        if os.path.exists(destination):
            readline.read_history_file(destination)
        else:
            first = _libedit_history.get_current_history_length() + 1
            _libedit_history.read_history_file(path)
            last = _libedit_history.get_current_history_length()
            for index in range(first, last + 1):
                readline.add_history(_libedit_history.get_history_item(index))
    return destination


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

    def _apply_style(self):
        """Apply the style named on the stack to terminal output."""
        sequence = _style(str(self.pop()))
        if sequence:
            sys.stdout.write(sequence)
            sys.stdout.flush()

    def _layout(self):
        """Scroll everything above the bottom row; put the cursor there."""
        rows, _ = term_rows_cols()
        if self.status_enabled and sys.stdout.isatty() and rows > 1:
            sys.stdout.write(f"\033[1;{rows - 1}r\033[{rows - 1};1H")
            self._bar_row = rows
            sys.stdout.flush()

    def _page(self):
        """Clear the terminal and rebuild the display layout."""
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

    @contextlib.contextmanager
    def lend_display(self, foreground=True):
        """Give foreground programs all rows, then restore the scroll region."""
        if not foreground or self._bar_row is None or not sys.stdout.isatty():
            yield
            return
        self._clear_status()
        try:
            yield
        finally:
            rows, _ = term_rows_cols()
            if self.status_enabled and rows > 1:
                # Editors can reset margins or resize the terminal. Index down
                # and move back up to scroll only if on the last row. Save
                # the resulting cursor because setting margins homes it.
                sys.stdout.write(f"\033D\033[A\0337\033[1;{rows - 1}r\0338")
                sys.stdout.flush()
                self._bar_row = rows

    def _status_off(self):
        """Disable the status display and release its reserved row."""
        self.status_enabled = False
        self._clear_status()

    def _status_on(self):
        """Enable the stack display and reserve its terminal row."""
        if not self.status_enabled:
            self.status_enabled = True
            print()  # Intentional: the blank line is needed on Windows.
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
        if (os.name != 'nt' or not self.status_enabled
                or not sys.stdout.isatty()):
            return
        if self._bar_row != term_rows_cols()[0]:  # no resize signal here
            self._clear_status()
            self._layout()
        # Scroll if on the last free row, then step back up: one spare line.
        sys.stdout.write("\n\033[A")
        sys.stdout.flush()

    def _completer(self, text, state):
        """Readline asks for successive matches, starting at state zero."""
        if state == 0:
            self._matches = self._completion_options(text)
        return self._matches[state] if state < len(self._matches) else None

    def _completion_options(self, text):
        """Offer matching words or indentation at the start of a Python line."""
        if self.py_lines is not None and not text:
            return ['    ']  # Tab indents Python
        low = text.lower()
        return [w + ' ' for w in self._all_word_names() if w.startswith(low)]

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
        readline.set_history_length(1000)
        hist_file = _load_history()
        atexit.register(self._save_history, hist_file)

    @staticmethod
    def _save_history(hist_file):
        """Persist readline history when the history file is available."""
        with contextlib.suppress(OSError):
            folder = os.path.dirname(hist_file)
            os.makedirs(folder, mode=0o700, exist_ok=True)
            # Publish a complete, private file even on the first session.
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                path = os.path.join(tmp, 'history')
                readline.write_history_file(path)
                os.chmod(path, 0o600)
                os.replace(path, hist_file)

    def _mode(self):
        """What the next line of input will be treated as."""
        if self._paused:
            return "BRACKET"
        if self.compiling:
            return "COMPILE"
        if self.pending_tokens:
            return "BLOCK"
        if self.py_lines is not None:
            return "PYTHON"
        return "INTERP"

    def _prompt_fields(self, template):
        """Collect prompt values and fetch optional host data on demand."""
        fields = self._prompt_location_fields(template)
        fields.update(mode=self._mode(), version=VERSION, pid=os.getpid(),
                      time=time.strftime('%H:%M'))
        fields.update(self._prompt_identity_fields(template))
        return fields

    def _prompt_location_fields(self, template):
        """Return safe working-directory and interpreter-state values."""
        try:
            cwd = os.getcwd()
        except OSError:
            cwd = '?'
        shortcwd = cwd
        if '{shortcwd}' in template:
            try:
                relative = Path(cwd).relative_to(Path.home())
            except (ValueError, RuntimeError, OSError):
                pass  # Outside home or no home directory available.
            else:
                shortcwd = str(Path('~') / relative)

        return {'cwd': self._printable(cwd),
                'shortcwd': self._printable(shortcwd),
                'depth': len(self.stack), 'status': self.status}

    def _prompt_identity_fields(self, template):
        """Fetch optional account and host values with printable fallbacks."""
        fields = {}
        if '{user}' in template:
            try:
                fields['user'] = self._printable(getpass.getuser())
            except (KeyError, OSError, ImportError):
                fields['user'] = '?'
        if '{host}' in template or '{hostname}' in template:
            try:
                host = self._printable(socket.gethostname())
            except OSError:
                host = '?'
            fields.update(hostname=host, host=host.split('.')[0])
        return fields

    @staticmethod
    def _printable(value):
        """Replace control characters before displaying external text."""
        return ''.join(char if char.isprintable() else '?' for char in value)

    def _prompt_str(self):
        """Render the current prompt without losing the continuation cue.

        A template lacking a mode field falls back to the continuation prompt
        during multiline input, before any fields are collected.
        """
        continuing = self._mode() != "INTERP"
        template = self.prompt_template()
        if continuing and '{mode}' not in template:
            return ".. "
        fields = self._prompt_fields(template)

        def expand(match):
            """Expand a prompt field, preserving unrecognized placeholders."""
            key = match[1]
            if key in _STYLES:
                return _style(key)
            if key == 'failure':
                if not self.status:
                    return ''
                return f"{_style('red')}({self.status}){_style('reset')} "
            return str(fields.get(key, match[0]))

        return re.sub(r'{([a-z-]+)}', expand, template)

    def _prepare_terminal(self):
        """Enable terminal escapes before drawing the first page."""
        _enable_ansi()
        self._page()

    def _read_line_input(self):
        """Read a line while keeping ANSI styling out of cursor calculations."""
        prompt = self._prompt_str()
        if readline and sys.stdin.isatty() and sys.stdout.isatty():
            sgr = r'\033\[[\d;]*m'
            if 'libedit' not in (readline.__doc__ or ''):
                prompt = re.sub(sgr, lambda m: '\001' + m[0] + '\002', prompt)
            elif re.search(sgr, prompt):
                # Apple libedit emits marked escapes before the visible
                # prompt, losing the colors. Print details outside the editor
                # and start editing at column one with a plain, redrawable cue.
                label = re.sub(r'(?:' + sgr + r'|\s)+$', '', prompt)
                header, _, tail = label.rpartition(' ')
                cue = re.sub(sgr, '', tail)
                if not header or not cue:
                    header, cue = prompt, '>'
                if not header.endswith('\033[0m'):
                    header += '\033[0m'
                self._out(header + '\n')
                prompt = cue + ' '
        return input(prompt)

    def _on_resize(self, _signum, _frame):
        """Move the status bar and prompt to the new bottom rows."""
        if not self.status_enabled or not self._reading:
            return
        self._clear_status()
        sys.stdout.write("\r\033[2K")
        self._layout()
        buf = readline.get_line_buffer() if readline else ''
        sys.stdout.write("\033[2K" + self._prompt_str() + buf)
        self._draw_status()

    def _read_repl_line(self):
        """Draw the prompt and read one line while tracking child changes."""
        self._make_room_for_prompt()
        self._draw_status()
        self._reading = True
        try:
            return self._read_line_input()
        finally:
            self._reading = False

    def _run_repl_line(self, line):
        """Execute a line and close any output line it leaves open."""
        self._midline = False
        self.feed_line(line)
        if self._midline:
            self._out('\n')

    def _handle_repl_input_error(self, error):
        """Cancel continued input and report an EOF or prompt interrupt."""
        self._cancel_input()
        if isinstance(error, EOFError):
            print()
            return False
        print("^C")
        return True

    def repl(self):
        """Run interactive REPL with status bar, tab-complete & history."""
        self._setup_readline()
        if hasattr(signal, 'SIGWINCH'):
            signal.signal(signal.SIGWINCH, self._on_resize)
        while True:
            try:
                try:
                    line = self._read_repl_line()
                except (EOFError, KeyboardInterrupt) as error:
                    if self._handle_repl_input_error(error):
                        continue
                    break
                self._run_repl_line(line)
            except KeyboardInterrupt:
                print("\nInterrupted")
                self._reset()
            except Exception as err:
                print(f"\nError: {_error_text(err)}")
                self._reset()


# ----------------------------------------------------------------------
# Exceptions and word markers
# ----------------------------------------------------------------------

def _error_text(err):
    """Include the original Python location when a named call fails."""
    location = getattr(err, 'pyforth_location', None)
    return f"{location}: {err}" if location else str(err)


class _ForthExit(Exception):
    """Internal control-flow signal for EXIT."""


class ForthThrow(Exception):
    """Raised by THROW, ABORT and ABORT"; CATCH turns it into a code."""

    def __init__(self, code, message=None):
        """Retain the throw code separately from its printable explanation."""
        super().__init__(message or f"THROW {code}")
        self.code = code
        self.location = None  # "file:line" where it was first raised

    def __str__(self):
        """Add the innermost recorded file location to the error message."""
        text = super().__str__()
        return f"{self.location}: {text}" if self.location else text


class _InputTokens(list):
    """Keep line coordinates until FEED_TOKENS assembles a source block."""

    def __init__(self, line):
        """Keep the input line and selected token offsets until dispatch."""
        super().__init__()
        self.line = line
        self.spans = {}


class _Delimiter(str):
    """A source position that survives slicing interpreted control blocks."""

    def __new__(cls, text, lines, start, end):
        """Attach a position in the shared source buffer to this token."""
        token = super().__new__(cls, text)
        token.lines = lines
        token.row = len(lines) - 1
        token.start = start
        token.end = end
        return token

    def immediate_suffix(self, previous):
        """Capture IMMEDIATE without copying intervening commands."""
        line = self.lines[self.row]
        if (isinstance(previous, _Delimiter) and previous == ';'
                and previous.row == self.row and previous.lines is self.lines):
            return line[previous.end:self.end]
        # Never copy unrelated commands between the definition and its flag.
        if line[:self.start].strip():
            return '\n' + self
        return '\n' + line[:self.end]

    def through(self, last):
        """Slice the original rows between two related source markers."""
        if not isinstance(last, _Delimiter) or last.lines is not self.lines:
            return None
        rows = self.lines[self.row:last.row + 1]
        rows[-1] = rows[-1][:last.end]
        if rows[0][:self.start].strip():
            rows[0] = rows[0][self.start:]
        return ''.join(rows)


class _Cell:
    """Storage shared by a definition and its readers and writers.

    A variable pushes the cell itself. Two declarations with the same
    spelling have distinct addresses because cells compare by identity.
    """

    def __init__(self, name, value):
        """Allocate storage whose identity survives name rebinding."""
        self.name = name
        self.value = value

    def __repr__(self):
        """Display the variable name without exposing its current value."""
        return f'<variable {self.name}>'


class _SaveFile:
    """A session setting outside the cells rolled back by MARKER."""

    value = ''

    def select(self, path):
        """Resolve the parent now and leave the final path for link checks."""
        if not isinstance(path, str) or not path.strip():
            raise ValueError("SAVE-FILE needs a nonempty path")
        # Resolve the directory now. Keep the final component intact so
        # Library can refuse symlink targets at save time.
        selected = Path(path).expanduser()
        self.value = str(selected.parent.resolve() / selected.name)


class _Variables(MutableMapping):
    """Expose current variable values to embedded Python as vars[name]."""

    def __init__(self):
        """Start a mapping of visible names to stable storage cells."""
        self.bindings = {}

    def __getitem__(self, name):
        """Read the value currently stored in the named cell."""
        return self.bindings[name].value

    def __setitem__(self, name, value):
        """Validate BASE and update an existing cell without changing its
        identity.
        """
        if name == 'base':
            value = _check_base(value)
        if name in self.bindings:
            self.bindings[name].value = value
        else:
            self.bindings[name] = _Cell(name, value)

    def __delitem__(self, name):
        """Remove a binding while preserving the required BASE variable."""
        if name == 'base':
            raise KeyError("Cannot delete base")
        del self.bindings[name]

    def __iter__(self):
        """Iterate over the visible variable names."""
        return iter(self.bindings)

    def __len__(self):
        """Count the visible variable bindings."""
        return len(self.bindings)


class _Block(str):
    """Relative offsets stay valid when a nested block is sliced out."""
    def __new__(cls, token):
        """Create an opener whose branch offsets will be filled by linking."""
        obj = super().__new__(cls, token)
        # Offsets count tokens from the opener. IF and BEGIN have at most
        # one ELSE or WHILE. CASE stores alternating OF and ENDOF offsets.
        obj.marks = []
        obj.end = None
        return obj

    def mark(self, token, offset):
        """CASE alternates OF and ENDOF. IF and BEGIN allow one divider."""
        opener = self.lower()
        if opener == 'case':
            expected = 'endof' if len(self.marks) % 2 else 'of'
        elif self.marks:
            expected = None
        else:
            expected = {'if': 'else', 'begin': 'while'}.get(opener)
        if token != expected:
            raise SyntaxError(f"Unexpected {token.upper()}")
        self.marks.append(offset)

    def close(self, token, offset):
        """Check the closer and record its offset from the opener."""
        opener = self.lower()
        if token not in BLOCK_OPENERS[opener]:
            raise SyntaxError(f"Unexpected {token.upper()}")
        if opener == 'case' and len(self.marks) % 2:
            raise SyntaxError("Missing ENDOF")
        if opener == 'begin' and bool(self.marks) != (token == 'repeat'):
            raise SyntaxError("WHILE and REPEAT must be paired")
        self.end = offset


class _Ref(str):
    """Keep token text for SEE and the bound call for execution.

    Subclassing str lets the same parser scan source and compiled bodies.
    """
    def __new__(cls, source, word=None):
        """Pair source spelling with a call target or pending recursive
        reference.
        """
        obj = super().__new__(cls, source)
        obj.word = word  # RECURSE sets this when its definition ends
        return obj


class _ForthLeave(Exception):
    """Internal control-flow signal for BREAK and LEAVE."""


class _ForthContinue(Exception):
    """Internal control-flow signal for CONTINUE."""


# ----------------------------------------------------------------------
# Numbers and literals
# ----------------------------------------------------------------------

DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
NUMBER_PREFIXES = {'$': 16, '#': 10, '%': 2, '0x': 16, '0b': 2, '0o': 8}
CONSTANTS = {'true': True, 'false': False, 'none': None}


def _check_base(base):
    """Require an integer radix supported by the digit alphabet."""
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
# String literals and tokenizer patterns
# ----------------------------------------------------------------------

QUOTED = r'"(?:\\[\s\S]|[^"\\])*"'
STRING = re.compile(r'(?i:\.|s|abort)?' + QUOTED)
WORD = re.compile(r'\S+')
TOKEN = re.compile(rf'''
    (?<!\S) (?i:\.|s|abort) {QUOTED}  # String word
  | (?<!\S) \.\([^)]*\)               # Printed comment
  | {QUOTED}                          # Plain string
  | (?<!\S) \(\s[^)]*\)               # Parenthesized comment
  | (?<!\S) \\.*                       # Rest of line
  | \S+                               # Ordinary word
''', re.VERBOSE)

# Only decode recognized escapes. Leave Unicode text and backslashes in
# unknown sequences (such as regex \d) alone.
ESCAPE = re.compile(r"""
    \\ (?: [\\'"abfnrtv] | [0-7]{1,3}
       | N\{[^}]*\}
       | x[\da-fA-F]{2} | u[\da-fA-F]{4} | U[\da-fA-F]{8}
       | [NxuU]  # Incomplete escape: report it instead of skipping it.
    )
""", re.VERBOSE | re.ASCII)


def _decode_escape(match):
    """Decode one escape and reject incomplete or invalid Unicode values.

    Named and numeric escapes need explicit validation. Decoding just the
    matched escape leaves adjacent non-ASCII text unchanged.
    """
    raw = match.group()
    code = raw[1]
    if code == 'N':
        if len(raw) == 2:
            raise SyntaxError('Expected {name} after \\N')
        name = raw[3:-1]
        try:
            return unicodedata.lookup(name)
        except KeyError:
            message = f'Unknown Unicode character name: {name}'
            raise SyntaxError(message) from None
    if code in '01234567':
        return chr(int(raw[1:], 8))  # PyForth accepts octal through 777.
    if code in 'xuU':
        if len(raw) == 2:
            size = {'x': 2, 'u': 4, 'U': 8}[code]
            raise SyntaxError(f'Expected {size} hex digits after \\{code}')
        value = int(raw[2:], 16)
        if value > 0x10ffff or 0xd800 <= value <= 0xdfff:
            raise SyntaxError('Invalid Unicode scalar value in string escape')
        return chr(value)
    return raw.encode('ascii').decode('unicode_escape')


def decode_escapes(text):
    """Decode escapes while preserving unescaped Unicode characters."""
    return ESCAPE.sub(_decode_escape, text)


def string_value(token):
    """Decoded text of a "..", s", .", abort" or .( token."""
    if token.startswith('"'):
        return decode_escapes(token[1:-1])
    # After a string word, one space is the delimiter, not part of the text.
    start = 2 if token.startswith('.(') else token.index('"') + 1
    return decode_escapes(token[start:-1].removeprefix(' '))


def _scan_comment(token):
    """Identify discarded comments and report incomplete comment forms."""
    if token.startswith('\\') or re.match(r'\(\s', token):
        return True
    if token == '(':
        raise SyntaxError("Unclosed '(' comment")
    if token.startswith('.(') and not token.endswith(')'):
        raise SyntaxError("Unclosed '.(' comment")
    return False


def _scan_string(token, lower):
    """Validate string-token closure and escapes before execution."""
    if not lower.startswith(('"', 's"', '."', 'abort"')):
        return False
    if not STRING.fullmatch(token):
        raise SyntaxError('Unclosed string literal')
    string_value(token)
    return True


def _token_pattern(token, lower, pattern):
    """Select the scanner for the next token after handling special forms."""
    if pattern is WORD:
        return TOKEN, True
    if _scan_comment(token):
        return pattern, False
    if _scan_string(token, lower):
        return pattern, True
    if lower in NAME_WORDS:
        return WORD, True
    return pattern, True


def _record_token_span(tokens, lower, span, previous_span):
    """Retain source positions needed by defining and immediate words."""
    if (lower in (':', ';', 'immediate', 'constant')
            or tokens and tokens[-1].lower() == 'constant'):
        if lower == 'constant' and tokens:
            tokens.spans[len(tokens) - 1] = previous_span
        tokens.spans[len(tokens)] = span


def tokenize(line):
    """Parsing words like CHAR and HELP take the next word literally."""
    tokens = _InputTokens(line)
    pos = 0
    pattern = TOKEN
    previous_span = None
    while (match := pattern.search(line, pos)) is not None:
        token, pos = match.group(), match.end()
        lower = token.lower()
        pattern, include = _token_pattern(token, lower, pattern)
        if not include:
            continue
        span = match.span()
        _record_token_span(tokens, lower, span, previous_span)
        previous_span = span
        tokens.append(token)
    return tokens


# ----------------------------------------------------------------------
# Python dependency checks for saved source libraries
# ----------------------------------------------------------------------

class _SeparateScopes(ast.NodeTransformer):
    """Normalize reads and comprehension scopes for symbol analysis.

    Some Python versions inline comprehensions. Rewriting them as generator
    expressions gives iteration variables a distinct scope on every version.
    Only the analysis tree changes. Calls still use the original code object.
    """

    def visit_AugAssign(self, node):
        """Expose the implicit read in an augmented assignment.

        Python can report only a write for n += 1. Put a read into the analysis
        tree so a missing initial value cannot silently come from the session.
        The executable code never sees this rewrite.
        """
        self.generic_visit(node)
        if isinstance(node.target, ast.Name):
            read = ast.Name(node.target.id, ast.Load())
            node.value = ast.Tuple([read, node.value], ast.Load())
        return node

    def visit_ListComp(self, node):
        """Give list and set comprehensions a distinct iteration scope."""
        self.generic_visit(node)
        return ast.GeneratorExp(node.elt, node.generators)

    visit_SetComp = visit_ListComp

    def visit_DictComp(self, node):
        """Check both key and value expressions in the iteration scope."""
        self.generic_visit(node)
        pair = ast.Tuple([node.key, node.value], ast.Load())
        return ast.GeneratorExp(pair, node.generators)


_ORIGINAL_BUILTINS = vars(builtins).copy()


class _PythonSourceChecker:
    """Check a saved Python block without importing or running its code."""
    known_vm = {'stack', 'vars', 'push', 'pop'}
    dynamic = {'globals', 'locals', 'eval', 'exec', '__builtins__', 'compile',
               '__import__', 'getattr', 'breakpoint'}
    untracked = {
        'execute_word', 'lookup', 'feed_line', 'feed_tokens', 'load_file',
        'load_stream', 'words', 'py_env', 'run_tokens', 'define',
        'define_immediate', 'compile_call', '_eval', '_py_namespace',
        '_lookup', '_invoke', '_call', '_evaluate',
    }
    safe_methods = {('re', 'compile'), ('codecs', 'lookup')}

    def __init__(self, word, env):
        self.word, self.env = word, env
        body = textwrap.dedent('\n'.join(word.source_text.split('\n')[1:-1]))
        self.tree = ast.parse(body)
        self.known = self.known_vm | {'vm'}
        self.standard = env.get('__builtins__', __builtins__) is __builtins__
        self.vm_names = self._aliases({'vm'})
        self.builtin_modules = self._aliases({
            item.asname or item.name for n in ast.walk(self.tree)
            if isinstance(n, ast.Import) for item in n.names
            if item.name == 'builtins'})
        self.statements = _SeparateScopes().visit(self.tree).body
        self.modules = {}

    def _aliases(self, names):
        """Follow simple assignments while retaining every possible alias."""
        stmts = [n for n in ast.walk(self.tree)
                 if isinstance(n, (ast.Assign, ast.AnnAssign))
                 and isinstance(n.value, ast.Name)]
        while True:
            size = len(names)
            for stmt in stmts:
                if stmt.value.id in names:
                    targets = (stmt.targets if isinstance(stmt, ast.Assign)
                               else [stmt.target])
                    names.update(t.id for t in targets
                                 if isinstance(t, ast.Name))
            if len(names) == size:
                return names

    def _reject(self, name, node):
        raise ValueError(f"Cannot save {self.word.name}: {name} at line "
                         f"{getattr(node, 'lineno', 1) + 1}. Use an import "
                         "or a Forth wrapper")

    @staticmethod
    def _original_builtin(name):
        return (name in _ORIGINAL_BUILTINS and name in vars(builtins)
                and vars(builtins)[name] is _ORIGINAL_BUILTINS[name])

    def _check_scope(self, table, statement, later, module=False,
                     recursive=None):
        """Check global reads in a scope and its nested functions."""
        for symbol in table.get_symbols():
            name = symbol.get_name()
            if (not symbol.is_referenced()
                    or not module and not symbol.is_global()):
                continue
            if (module and name == '__conditional_annotations__'
                    and isinstance(statement, ast.AnnAssign)
                    and not any(isinstance(n, ast.Name) and n.id == name
                                for n in ast.walk(statement))):
                continue
            if name in self.dynamic:
                self._reject(name, statement)
            if (name in self.known or name == recursive
                    or recursive and name in later):
                continue
            if (self.standard and name not in self.env
                    and self._original_builtin(name)
                    and not symbol.is_assigned()):
                continue
            node = next((n for n in ast.walk(statement)
                         if isinstance(n, ast.Name) and n.id == name),
                        statement)
            self._reject(name, node)
        for child in table.get_children():
            delayed = recursive
            if (isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and not statement.decorator_list
                    and child.get_name() == statement.name):
                delayed = statement.name
            self._check_scope(child, statement, later, recursive=delayed)

    def _future_bindings(self, index):
        """Find safe forward names for a helper body, not its header."""
        names = set()
        for item in self.statements[index + 1:]:
            if isinstance(item, ast.FunctionDef) and not (
                    item.decorator_list or item.returns or item.args.defaults
                    or any(item.args.kw_defaults)
                    or getattr(item, 'type_params', ())
                    or any(a.annotation for a in ast.walk(item.args)
                           if isinstance(a, ast.arg))):
                names.add(item.name)
            elif (isinstance(item, ast.Assign)
                  and isinstance(item.value, ast.Constant)
                  and all(isinstance(t, ast.Name) for t in item.targets)):
                names.update(t.id for t in item.targets)
            elif isinstance(item, ast.Import) and all(
                    a.name == 'math' for a in item.names):
                names.update(a.asname or a.name for a in item.names)
            else:
                break
        return names

    def _check_vm_aliases(self):
        """Reject VM aliases passed where their use cannot be tracked."""
        tracked = set()
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Attribute):
                tracked.add(node.value)
            elif isinstance(node, ast.Assign) and all(
                    isinstance(target, ast.Name) for target in node.targets):
                tracked.add(node.value)
            elif (isinstance(node, ast.AnnAssign)
                  and isinstance(node.target, ast.Name)):
                tracked.add(node.value)

        for node in ast.walk(self.tree):
            if (isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
                    and node.id in self.vm_names and node not in tracked):
                self._reject(node.id, node)

    def _check_attribute(self, statement, node):
        """Check attribute reads, including methods captured before calls."""
        direct_vm = (isinstance(node.value, ast.Name)
                     and node.value.id in self.vm_names)
        if (isinstance(node.value, ast.Name)
                and node.value.id in self.builtin_modules
                and (node.attr == 'vars'
                     or not self._original_builtin(node.attr))):
            self._reject(node.attr, node)

        if isinstance(node.value, ast.Name) and not direct_vm:
            module = self.modules.get(node.value.id)
            if (isinstance(statement, ast.Expr)
                    and (module, node.attr) in self.safe_methods):
                return

        if (node.attr in self.dynamic or node.attr.startswith('__')
                or node.attr == 'vars' and not direct_vm
                or node.attr in self.untracked
                or direct_vm and node.attr not in self.known_vm):
            self._reject(node.attr, node)

    def _check_nodes(self, statement):
        """Reject dynamic syntax and attribute access in one statement."""
        for node in ast.walk(statement):
            if isinstance(node, ast.NamedExpr):
                self._reject(node.target.id, node)
            if (isinstance(node, ast.Name) and node.id in self.dynamic
                    and isinstance(node.ctx, ast.Store)):
                self._reject(node.id, node)
            if isinstance(node, ast.Attribute):
                self._check_attribute(statement, node)
            if isinstance(node, (ast.Global, ast.Delete, ast.ClassDef)):
                self._reject(type(node).__name__, node)
            if isinstance(node, ast.ImportFrom) and node.module == 'builtins':
                for item in node.names:
                    if (item.name == 'vars'
                            or not self._original_builtin(item.name)):
                        self._reject(item.name, node)
            if (isinstance(node, ast.alias)
                    and node.name in self.dynamic | {'*'}):
                self._reject(node.name, node)

    def _update_modules(self, stmt):
        for n in ast.walk(stmt):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                self.modules.pop(n.id, None)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.modules.pop(n.name, None)
            if isinstance(n, ast.alias):
                self.modules.pop(n.asname or n.name.split('.')[0], None)
        if isinstance(stmt, ast.Import):
            for item in stmt.names:
                self.modules[item.asname or item.name] = item.name

    def _check_statement(self, index, stmt):
        self._update_modules(stmt)
        self._check_nodes(stmt)
        table = symtable.symtable(ast.unparse(stmt), '<save>', 'exec')
        later = (self._future_bindings(index)
                 if isinstance(stmt, ast.FunctionDef) else set())
        self._check_scope(table, stmt, later, module=True)
        binds = (isinstance(stmt, (ast.Assign, ast.Import, ast.ImportFrom,
                                   ast.FunctionDef, ast.AsyncFunctionDef))
                 or isinstance(stmt, ast.AnnAssign) and stmt.value is not None)
        if binds:
            self.known.update(sym.get_name() for sym in table.get_symbols()
                              if sym.is_imported() or sym.is_assigned())

    def check(self):
        self._check_vm_aliases()
        for i, stmt in enumerate(self.statements):
            self._check_statement(i, stmt)


def _check_python(word, env):
    """Check portability of named Python code without running its body."""
    _PythonSourceChecker(word, env).check()


# ----------------------------------------------------------------------
# Compile-time dependencies and portable literals
# ----------------------------------------------------------------------

class SaveTracker:
    """Collect reload requirements for one definition, including [ ... ]."""

    __slots__ = ('stack_floor', 'return_floor', 'dependencies',
                 'absent', 'reason')

    def __init__(self, stack_depth, return_depth):
        """Record stack boundaries before any compile-time code can run."""
        self.stack_floor = stack_depth
        self.return_floor = return_depth
        self.dependencies = {}
        self.absent = set()
        self.reason = None

    def uses(self, name, word):
        """Keep first-use order for fingerprints. None means unresolved."""
        self.dependencies[name] = word

    def expects_absent(self, name):
        """Require a token to remain unbound when the library is replayed."""
        self.absent.add(name)

    def issue(self, reason):
        """Remember why the current definition cannot be saved safely."""
        self.reason = reason

    def check_stack(self, index, *, clearing=False):
        """Check the lowest data stack position touched during compilation."""
        if index < self.stack_floor:
            if clearing:
                self.issue("clears the session stack at compile time")
            else:
                self.issue("uses the session stack at compile time")

    def check_return_stack(self, index):
        """Detect reads of return-stack entries that predate compilation."""
        if index < self.return_floor:
            self.issue("uses the return stack at compile time")

    def finish(self, word):
        """Hand the completed definition its save metadata."""
        word.dependencies = self.dependencies
        word.absent = self.absent
        word.save_issue = self.reason
        refs = [target.fingerprint() for target in self.dependencies.values()
                if target is not None]
        word.context = hashlib.sha256(''.join(refs).encode()).hexdigest()


def _literal_value(tok, base, tracker=None):
    """Parse a token with an explicit radix and optional compiler tracker.

    Prefixes override BASE for this token alone. Mark unprefixed nondecimal
    integers as session dependent during compilation. The library scanner uses
    the same conversion with decimal input and no live interpreter.
    """
    if len(tok) >= 2 and tok[0] == tok[-1] == '"':
        return string_value(tok)
    if tok.lower() in CONSTANTS:
        return CONSTANTS[tok.lower()]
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
        value = int(sign + number, base)
        if prefix is None and base != 10 and tracker:
            tracker.issue("use an explicit numeric base prefix")
        return value
    except ValueError:
        pass
    if prefix is None and base == 10:
        try:
            return float(tok)
        except ValueError:
            pass
    raise NameError(f"Undefined word: {tok}")


def _portable_literal(raw):
    """Decode a decimal-library literal and reject nonfinite floats."""
    value = _literal_value(raw, 10)
    if type(value) is float and not math.isfinite(value):
        raise ValueError("Nonfinite literal")
    return value


# ----------------------------------------------------------------------
# Managed records and handwritten destination bindings
# ----------------------------------------------------------------------

def _valid_py_header(parts):
    """Accept bare, named, or named Python headers with a stack diagram."""
    return (len(parts) in (1, 2) or
            (len(parts) >= 5 and parts[2] == '(' and parts[-1] == ')'
             and '--' in parts[3:-1]))


def _record_name(rows, saved=(), manual=()):
    """Verify a managed record and return its normalized binding name.

    The record must describe exactly one declaration. Check Python delimiters
    before compiling the dedented body for syntax only. For Forth, skip parsed
    operands so a semicolon used as data cannot close a definition. Never
    execute destination contents.
    """
    header = rows[0].lower().split()
    if header[:1] == ['py:']:
        if (not _valid_py_header(header) or rows[-1].strip().lower() != ';py'
                or any(r.strip().lower() == ';py' for r in rows[1:-1])):
            raise ValueError
        compile(textwrap.dedent('\n'.join(rows[1:-1])), '<library>', 'exec')
        name = header[1]
    else:
        tokens = [t.lower() for row in rows for t in tokenize(row)]
        if tokens[0] == ':':
            name = tokens[1]
            # A previously saved or handwritten replacement may no longer
            # parse names like its core namesake. Local names also take
            # precedence over ordinary words in the compiler.
            local = set()
            i = 2
            while tokens[i] != ';':
                token = tokens[i]
                if token == '{:':
                    end = tokens.index(':}', i + 1)
                    names = tokens[i + 1:end]
                    if '--' in names:
                        names = names[:names.index('--')]
                    local.update(names)
                    i = end + 1
                    continue
                if token in (':', ':noname', 'py:', ';py'):
                    raise ValueError
                shadowed = token in local or token in saved or token in manual
                spec = None if shadowed else CORE_VOCABULARY.get(token)
                i += 1 + _operand_count(token, spec)
            if tokens[i + 1:] not in ([], ['immediate']):
                raise ValueError
        elif len(rows) == 1 and len(tokens) == 3 and tokens[1] == 'constant':
            _portable_literal(tokenize(rows[0])[0])
            name = tokens[2]
        else:
            raise ValueError
    if (name in SYNTAX or name in BLOCK_OPENERS or name == 'base'
            or any(c.isspace() for c in name)):
        raise ValueError
    return name


_GENERATED = object()


def _index_manual(tokens, manual, aliases, saved):
    """Reserve handwritten names without running destination code.

    Consume parsing operands once. SYNONYM captures its target at declaration
    time. A colon word containing a definer may consume input when invoked,
    so refuse to guess which names that invocation creates.
    """
    definers = {':', 'constant', 'variable', 'value',
                'marker', 'synonym', 'defer'}
    uncertain = "Save conflict: uncertain names. Use a separate managed file"
    current = None
    interpreting = False
    stream = iter(tokens)
    for token in stream:
        shadowed = token in manual or token in saved
        action = aliases.get(token, None if shadowed else token)
        if action in ('[', ']'):
            interpreting = action == '['
            continue
        if action in ('evaluate', 'include', 'require', 'execute', _GENERATED):
            if current is None or interpreting:
                raise ValueError(uncertain)
            aliases[current] = _GENERATED
            continue
        if action in definers:
            if current is not None:
                if interpreting:
                    raise ValueError(uncertain)
                aliases[current] = _GENERATED
                continue
            name = next(stream, None)
            if name is None:
                raise ValueError(uncertain)
            target = None
            if action == 'synonym':
                original = next(stream, None)
                if original is None:
                    raise ValueError(uncertain)
                target = aliases.get(original, original)
            elif action == 'marker':
                # Invoking the marker can restore an earlier parser binding.
                # Propagate uncertainty through synonyms and colon wrappers.
                target = _GENERATED
            elif action == ':':
                current = name
            manual.add(name)
            aliases[name] = target
        elif token == ';':
            current = None
        else:
            spec = CORE_VOCABULARY.get(action)
            for _ in range(_operand_count(action, spec)):
                if next(stream, None) is None:
                    raise ValueError(uncertain)
    if current is not None or interpreting:
        raise ValueError(uncertain)
    tokens.clear()


# ----------------------------------------------------------------------
# Library indexing and atomic publication
# ----------------------------------------------------------------------

class Library:
    """Read and append source records, remembering each destination per VM."""

    def __init__(self):
        """Remember the last accepted bytes for each destination."""
        self._saved_files = {}

    def save(self, path, names, candidate):
        """Validate names in order and publish the complete batch once.

        Build records in memory against a provisional index so later words
        can depend on earlier additions. Only a successful replacement or a
        verified interrupted publication establishes new destination bytes.
        The VM owns the pending list and advances it after this returns.
        """
        original = self._read(path)
        if self._saved_files.get(path, original) != original:
            raise ValueError(f"Save conflict: {path} changed on disk")
        data = original or b''
        saved, manual, history = self._index(data)
        additions = []
        for name in names:
            word = candidate(name, saved, manual)
            digest = word.fingerprint()
            if saved.get(name) == digest:
                continue
            additions.append(self._record(word, digest, history))
            # Later words may depend on earlier words in this batch.
            saved[name] = digest
            history.update(digest.encode())
        if additions:
            if data and not data.endswith(b'\n'):
                data += b'\n'
            data += ''.join(additions).encode()
            try:
                self._replace(path, original, data)
                self._saved_files[path] = data
            except KeyboardInterrupt:
                # Publication may have finished before we recorded it.
                # Never adopt an external edit as the new baseline.
                self._saved_files.setdefault(path, original)
                with contextlib.suppress(OSError, ValueError):
                    if self._read(path) == data:
                        self._saved_files[path] = data
                raise
        elif names:
            self._saved_files[path] = data
        return len(additions)

    @staticmethod
    def _record(word, digest, history):
        """Frame source with its line count, digest and prior history."""
        text = word.source_text
        size = text.count('\n') + 1
        header = f"\\ pyforth-save {size} {word.context} {digest}"
        return f"{header} {history.hexdigest()}\n{text}\n"

    @staticmethod
    def _index(data):
        """Read destination bindings without executing any source.

        Return the latest managed digest per name, reserved handwritten
        names and the cumulative record history. Count physical lines in
        managed records. Skip entire handwritten Python bodies so quoted
        text cannot masquerade as a declaration or record header.
        """
        lines = iter(data.decode('utf-8').split('\n'))
        saved, manual = {}, set()
        # Chain record digests so deleting or moving an earlier binding
        # cannot silently change what a later compiled call will use.
        history = hashlib.sha256()
        tokens, aliases = [], {}
        for line in lines:
            if line.rstrip() == '\\ pyforth-save':
                raise ValueError("Save conflict: truncated record header")
            if not line.startswith('\\ pyforth-save '):
                header = line.lower().split()
                if header[:1] == ['py:']:
                    _index_manual(tokens, manual, aliases, saved)
                    if not _valid_py_header(header):
                        raise ValueError("Save conflict: invalid PY: header")
                    if len(header) >= 2:
                        manual.add(header[1])
                        aliases[header[1]] = None
                    for row in lines:
                        if row.strip().lower() == ';py':
                            break
                    else:
                        raise ValueError("Save conflict: unclosed PY: block")
                    continue
                tokens.extend(token.lower() for token in tokenize(line))
                continue
            _index_manual(tokens, manual, aliases, saved)
            try:
                _, _, count, context, digest, *prior = line.split()
                # Original development files used unchained records.
                if prior and prior != [history.hexdigest()]:
                    raise ValueError
                size = int(count)
                if not 0 < size <= len(data):
                    raise ValueError
                rows = [next(lines) for _ in range(size)]
                text = '\n'.join(rows)
                payload = (context + text).encode()
                if hashlib.sha256(payload).hexdigest() != digest:
                    raise ValueError
                if not re.fullmatch('[0-9a-f]{64}', context):
                    raise ValueError
                name = _record_name(rows, saved, manual)
            except (ValueError, StopIteration, IndexError, SyntaxError,
                    NameError):
                raise ValueError("Save conflict: edited saved source") from None
            saved[name] = digest
            aliases.pop(name, None)
            history.update(digest.encode())
        _index_manual(tokens, manual, aliases, saved)
        return saved, manual, history

    @staticmethod
    def _read(path):
        """Distinguish a missing file from a file with no contents."""
        try:
            info = path.lstat()
        except FileNotFoundError:
            return None
        mode = info.st_mode
        if info.st_nlink > 1:
            raise ValueError(f"Cannot replace a hard-linked library: {path}")
        if (not stat.S_ISREG(mode) or not mode & 0o222
                or not os.access(path, os.W_OK)):
            raise PermissionError(f"Not a writable regular file: {path}")
        return path.read_bytes()

    @staticmethod
    @contextlib.contextmanager
    def _lock(directory):
        """Lock the directory so POSIX writers can replace the target inode."""
        if os.name != 'posix':
            yield
            return
        import fcntl
        fd = os.open(directory, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)

    def _replace(self, path, original, data):
        """Write beside the target, checking again before atomic replacement."""
        temp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
        try:
            with temp:
                temp.write(data)
                temp.flush()
                os.fsync(temp.fileno())
            with self._lock(path.parent):
                if self._read(path) != original:
                    raise ValueError(
                        f"Save conflict: {path} changed during save")
                if original is None and os.name == 'posix':
                    # Publish without clobbering a concurrent creator.
                    os.link(temp.name, path)
                    os.unlink(temp.name)
                else:
                    if original is not None:
                        os.chmod(temp.name, path.stat().st_mode & 0o777)
                    os.replace(temp.name, path)
        except BaseException:
            Path(temp.name).unlink(missing_ok=True)
            raise


# ----------------------------------------------------------------------
# The interpreter
# ----------------------------------------------------------------------

class Forth(Terminal):
    """Stack-based Forth interpreter supporting arbitrary Python objects."""

    # PFSH extension boundary (pfsh.Shell). Underscored hooks remain private.
    # Shell overrides these methods and delegates to the base implementation:
    #   __init__, feed_line, repl, _shell, _capture, _completion_options,
    #   _prepare_terminal, _setup_readline, _read_line_input.
    # Shell customizes program, cli_notes, default_prompt, protected_libraries.
    # Dictionary and startup: _define, _finish_startup, _all_word_names,
    #   _word_defined, load_file, words, word_groups. Shell reads Word.name
    #   and sets Word.doc and Word.origin for the shell vocabulary.
    # Evaluation: _mode, tokenize, run_tokens, parse_literal, private_stacks,
    #   push, pop, _take, stack, rstack, py_lines, args, status.
    # Terminal: _out, _err, lend_display, _reading.
    # Imports from this module: Forth, WordSpec (WordSpec.doc, WordSpec.bind),
    #   _method, cli_session, main (as run_cli), readline, termios.

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    program = 'pyforth'
    cli_notes = ''
    protected_libraries = (Path(__file__).resolve().with_name('pyforth.fs'),)
    default_prompt = "=> "

    def __init__(self, *, args=None, startup=False, interactive=False):
        """Initialize independent stacks, dictionary, source buffers and save
        state.

        Bind core actions to this VM before reading startup code. Capture the
        baseline only after startup so bundled and personal definitions are
        available as dependencies without appearing in CHANGED.
        """
        # The right end of each list is the top. Data and return stacks
        # hold Python objects. DO and FOR put indices on a separate stack
        # so I and J still work when a word uses >R or R>.
        self._location = ('<py:>', 0)
        self.stack = []
        self.rstack = []
        self.loops = []
        self.locals = {}  # One name-to-value mapping per active call.

        self.vars = _Variables()
        self.vars['base'] = 10
        # MARKER must also find cells kept alive only by compiled words.
        # Weak references let Python reclaim unused redefinitions.
        self._cells = WeakSet()

        # While compiling, current_word is None until a name is read,
        # False for :NONAME, or the lower-case name of a colon definition.
        # A body mixes plain tokens (late lookup), _Ref strings (bound
        # calls or literals), and _Block strings (branch destinations).
        # All retain their spelling for SEE and HELP.
        self._end_definition()

        # Buffer incomplete interactive blocks as tokens, but keep PY:
        # lines verbatim so Python indentation and comments survive.
        self.pending_tokens = []
        self._pending_lines = []
        self.py_lines = None
        self.new_name = None  # Name passed into a defining word.

        # Nested INCLUDEs resolve paths relative to the innermost file.
        # REQUIRE tracks canonical paths, including files still loading,
        # to avoid loading a file again through a circular reference.
        self.source_dirs = []
        self.required = {}

        # Most aliases share a Word. Parser aliases such as ENDIF
        # translate to control tokens before block matching.
        self.syntax_aliases = {}
        self._bindings = {}
        self._baseline = {}
        self.control = _control_words(self)

        # Python, I/O and terminal state
        self.py_env = {"__builtins__": __builtins__, "math": math, "os": os}
        self.args = args if args is not None else ['pyforth']
        self.status = 0
        self._reading = False
        self.status_enabled = True
        self._bar_row = None
        self._midline = False

        # Each name points to a definition, not a slot that changes when
        # the name is reused. Synonyms simply share the same definition.
        self._save_file = _SaveFile()
        self._library = Library()
        self._startup = {}
        self._startup_paths = set()
        self._startup_aliases = {}
        self._prompt = _Cell('prompt', self.default_prompt)
        self._cells.add(self._prompt)
        self.word_groups = WORD_GROUPS.copy()
        self.words = {
            name: Word.from_spec(name, spec, self)
            for name, spec in CORE_VOCABULARY.items()
            if spec.bind is not None
        }
        self._core_constant = self.words['constant']
        self.words['save-file'].kind = 'value'
        self.words['save-file'].cell = self._save_file
        self.words['prompt'].kind = 'value'
        self.words['prompt'].cell = self._prompt
        self._latest = None
        self._compiler_input = None
        for name in ('[', 'literal'):
            self.words[name].immediate = True
        if startup or interactive:
            atexit.register(self._clear_status)
        if interactive:
            self._prepare_terminal()
        if startup:
            for path in config_files():
                self.load_file(path)
        self._finish_startup()

    def prompt_template(self):
        """Return the current PROMPT string or the interpreter default."""
        if self._kind('prompt') == 'value':
            value = self.words['prompt'].cell.value
            if isinstance(value, str):
                return value
        return self.default_prompt

    def _finish_startup(self):
        """Snapshot startup bindings and protected paths before user input."""
        self._startup = self.words.copy()
        self._startup_paths = set(self.required)
        self._startup_aliases = self.syntax_aliases.copy()
        self._checkpoint()

    # ------------------------------------------------------------------
    # Parser
    # ------------------------------------------------------------------

    def tokenize(self, line):
        """Tokenize one source line using the shared parser."""
        return tokenize(line)

    def parse_literal(self, tok):
        """Convert a literal using BASE or an explicit numeric prefix."""
        return _literal_value(tok, self.vars['base'], self._tracker)

    def feed_line(self, line):
        """Interpret one Forth line or collect a complete Python block.

        Keep the original header, body and terminator for inspection and
        saving. Compile a dedented copy only after leaving collection mode,
        so a syntax error cannot strand the interpreter in Python mode.
        Bare blocks run immediately. Named blocks publish their action only
        after compilation succeeds and run separately on every call.
        """
        line = line.rstrip('\r\n')
        if self.py_lines is None:
            self._feed_forth_line(line)
        elif line.strip().lower() == ';py':
            self._finish_python_block(line)
        else:
            self.py_lines.append(line)

    def _feed_forth_line(self, line):
        """Execute a Forth line or begin collecting a standalone PY: block."""
        parts = line.lower().split()
        if not parts or parts[0] != 'py:':
            self.feed_tokens(self.tokenize(line))
            return
        if self._mode() != 'INTERP':
            self._cancel_input()
            raise SyntaxError("PY: cannot be inside a definition or block")
        if not _valid_py_header(parts):
            message = ("Expected PY:, PY: name, or PY: name "
                       "( inputs -- outputs )")
            raise SyntaxError(message)
        if len(parts) >= 2:
            self._check_binding(parts[1])
        # Keep the header with the body so cancellation drops both.
        self.py_lines = [line]

    def _finish_python_block(self, terminator):
        """Compile and run a collected bare block or publish a named block."""
        lines, self.py_lines = self.py_lines, None
        source = textwrap.dedent('\n'.join(lines[1:]))
        parts = lines[0].lower().split()
        if len(parts) == 1:
            exec(compile(source, '<py:>', 'exec'), self._py_namespace())
            return
        self._compile_python(parts[1], source, lines, terminator)

    def _compile_python(self, name, source, lines, terminator):
        """Compile a named block before publishing its dictionary entry.

        Compile dedented source at its original line offset for diagnostics.
        Keep the unmodified lines, including both delimiters, for SEE and
        library saves. Each invocation receives its own namespace copy.
        """
        filename, number = self._location
        # Align tracebacks with the original file, including its header.
        start = max(1, number - len(lines))
        label = f'{filename} (py: {name})'
        code = compile('\n' * start + source, label, 'exec')

        def call():
            """Execute the body in a fresh copy of the VM namespace.

            Using one mapping for globals and locals lets nested functions
            see assignments made during this call. Referenced objects remain
            shared. Preserve exception types while recording the source line
            for CLI diagnostics.
            """
            try:
                exec(code, self._py_namespace().copy())
            except Exception as err:
                # Prefer the innermost line in this block, even when
                # the failing expression belongs to a nested helper.
                number = start + 1
                trace = err.__traceback__
                while trace:
                    if trace.tb_frame.f_code.co_filename == label:
                        number = trace.tb_lineno
                    trace = trace.tb_next
                if not hasattr(err, 'pyforth_location'):
                    with contextlib.suppress(AttributeError, TypeError):
                        err.pyforth_location = f"{label}:{number}"
                raise

        text = '\n'.join(lines + [terminator])
        word = self._define(name, call, [text], kind='python')
        word.source_text = text
        SaveTracker(0, 0).finish(word)

    def _token_name(self, raw):
        """Normalize a token and resolve parser aliases before dispatch."""
        name = raw.lower()
        return self.syntax_aliases.get(name, name)

    def _structure(self, tokens, start=0):
        """Skip parsed names so HELP IF cannot open a conditional."""
        i = start
        while i < len(tokens):
            tok = self._token_name(tokens[i])
            word = getattr(tokens[i], 'word', None) or self.words.get(tok)
            yield i, tok, word
            i += 1 + _operand_count(tok, word)

    def _open_block_depth(self, tokens):
        """Return nesting depth of unclosed IF/DO/BEGIN/CASE blocks."""
        stack = []
        in_colon = self.compiling or self._paused
        paused = self._paused
        # A new THEN alias can close a block later on the same line.
        closers = set()
        for i, t, word in self._structure(tokens):
            # Validate structural syntax even in a branch that never runs.
            # The compiler handles colon bodies, including locals comments.
            if t in ('py:', ';py') and (not in_colon or paused):
                self._cancel_input()
                raise SyntaxError(f"{t.upper()} requires a standalone line")
            if in_colon:
                if t == ';':
                    in_colon = paused = False
                    continue
                if t in ('[', ']'):
                    paused = t == '['
                    continue
                if not paused:
                    continue
            if t in (':', ':noname'):
                in_colon = True
            elif (getattr(word, 'name', None) == 'synonym'
                  and i + 2 < len(tokens)
                  and (self._token_name(tokens[i + 2]) == 'then'
                       or tokens[i + 2].lower() in closers)):
                closers.add(tokens[i + 1].lower())
            elif t in closers and stack and 'then' in stack[-1]:
                stack.pop()
            elif t in BLOCK_OPENERS:
                stack.append(BLOCK_OPENERS[t])
            elif t in BLOCK_CLOSERS and stack and t in stack[-1]:
                stack.pop()
        return len(stack)

    def feed_tokens(self, tokens):
        """Buffer multi-line interactive blocks until balanced, then run."""
        lines = self._pending_lines
        if self._definition_start is not None:
            lines = self._definition_start.lines
        if isinstance(tokens, _InputTokens):
            line = tokens.line
            lines.append(line if line.endswith(('\n', '\r')) else line + '\n')
            spans = tokens.spans
            tokens = list(tokens)
            for index, span in spans.items():
                tokens[index] = _Delimiter(tokens[index], lines, *span)
        if not tokens:
            if not self.pending_tokens:
                self._pending_lines = []
            return
        # Keep the entire block until its closing word arrives.
        if self.pending_tokens:
            self.pending_tokens.extend(tokens)
            tokens = self.pending_tokens
            self.pending_tokens = []
        if self._open_block_depth(tokens):
            self.pending_tokens = list(tokens)
            self._pending_lines = lines
        else:
            self._pending_lines = []
            self.run_tokens(tokens, direct=True)

    # ------------------------------------------------------------------
    # Compiler
    # ------------------------------------------------------------------

    def _word_defined(self, name):
        """Check dictionary entries, syntax and built-in literal names."""
        name = name.lower()
        return (name in CONSTANTS or name in self.words or name in self.control
                or name in SYNTAX or name in self.syntax_aliases)

    @staticmethod
    def _next_token(tokens, i, tok, what="name"):
        """The token that a parsing word such as CHAR or ['] reads."""
        if i >= len(tokens):
            raise SyntaxError(f"Missing {what} after {tok.upper()}")
        return tokens[i]

    def _lookup(self, name):
        """The dictionary entry for a lower-case name."""
        if name not in self.words:
            raise NameError(f"Undefined word: {name}")
        return self.words[name]

    def _defined_token(self, tok, tokens, i):
        """Evaluate a definition query and track its reload assumptions."""
        name = self._next_token(tokens, i, tok)
        if self._tracker:
            name = name.lower()
            if name in self.words:
                self._tracker.uses(name, self.words[name])
            elif not self._word_defined(name):
                self._tracker.expects_absent(name)
            elif (name in self.syntax_aliases
                  and name not in self._startup_aliases):
                self._tracker.issue(f"unsaved syntax alias {name}")
        return self._word_defined(name) == (tok == '[defined]')

    def _start_definition(self, name=None):
        """Enter compile state. None: read a name next. False: :NONAME."""
        if self._paused or self.compiling:
            raise SyntaxError("Nested definition")
        self._latest = None
        self._tracker = SaveTracker(len(self.stack), len(self.rstack))
        self.compiling = True
        self.current_word = name

    def _end_definition(self):
        """Reset compiler state without mutating a finished word's body."""
        self._tracker = None
        self._definition_start = None
        self.compiling = self._paused = False
        self.current_word = None
        self.current_def = []
        self.local_names = set()

    def lookup(self, name):
        """Return the current execution token for a dictionary word."""
        return self._lookup(name.lower())

    def define(self, name, action):
        """Register a zero-argument Python action and return its token."""
        if not name or any(c.isspace() for c in name):
            raise ValueError("Expected one word name")
        if not callable(action):
            raise TypeError("Expected a callable")
        return self._define(name.lower(), action)

    def define_immediate(self, name, action):
        """Register a Python callback that runs during compilation."""
        word = self.define(name, action)
        word.immediate = True
        return word

    def execute_word(self, name):
        """Resolve a name now and invoke its zero-operand action."""
        self.lookup(name)()

    def next_token(self):
        """Consume one source token from the active compiler callback."""
        if self._compiler_input is None:
            raise SyntaxError("No active compiler input")
        tokens, i = self._compiler_input
        if i >= len(tokens) or tokens[i] == ';':
            raise SyntaxError("Missing compiler operand")
        self._compiler_input = tokens, i + 1
        return tokens[i]

    def _check_compiling(self):
        """Require a definition with an active body before emitting code."""
        if not self.compiling or self.current_word is None:
            raise SyntaxError("Expected an active definition")

    def compile_literal(self, value):
        """Compile a push of the supplied object into the current body."""
        self._check_compiling()
        self.current_def.append(self._literal(repr(value), value))

    def compile_call(self, name):
        """Bind a call now and record the dependency needed during reload."""
        self._check_compiling()
        word = self.lookup(name)
        if word.names:
            raise SyntaxError("Cannot emit a parsing word without operands")
        self._tracker.uses(name.lower(), word)
        self.current_def.append(_Ref(name, word))

    def _compile_top(self):
        """Compile the current top value as a literal."""
        self._check_compiling()
        self.compile_literal(self.pop())

    def _pause_compilation(self):
        """Interpret bracketed input while retaining the unfinished body."""
        self._check_compiling()
        self.compiling, self._paused = False, True

    def _resume_compilation(self):
        """Resume the paused compiler after a matching closing bracket."""
        if not self._paused:
            raise SyntaxError("Unexpected ]")
        self.compiling, self._paused = True, False

    def _immediate(self, suffix=" immediate"):
        """Mark the latest eligible colon definition and retain its suffix."""
        word = self._latest
        if (self.compiling or self._paused or word is None
                or self.words.get(word.name) is not word or word.defines):
            raise SyntaxError("IMMEDIATE needs a completed named definition")
        if word.source_text is not None and not word.immediate:
            word.source_text += suffix
            self._record_binding(word.name)
        word.immediate = True

    def _literal(self, source, value):
        """A compiled token that pushes a value fixed at compile time."""
        return _Ref(source, lambda: self.push(value))

    def _compile(self, raw, tok, tokens, i):
        """Compile one token and return the next unread position.

        Bind known calls immediately so redefinitions cannot change them.
        Leave forward references as strings for lookup when the word runs.
        """
        if self.current_word is None:
            if tok == ';':
                raise SyntaxError("Missing name after :")
            self.current_word = raw.lower()
        elif tok in ('[defined]', '[undefined]', 'char'):
            self._compile_operand(raw, tok, tokens, i)
            i += 1
        elif tok == '{:':
            i = self._compile_locals(tokens, i)
        elif tok in self.local_names:
            self.current_def.append(
                _Ref(raw, lambda: self.push(self.locals[tok])))
        elif (store := self._compile_store(raw, tok, tokens, i)) is not None:
            self.current_def.append(store)
            i += 1
        elif tok == ';':
            self._finish_definition(raw)
        elif tok in ('py:', ';py'):
            # Parsed operands such as HELP PY: have already been consumed.
            # A delimiter here would otherwise become an unusable call.
            self._cancel_input()
            raise SyntaxError(f"{tok.upper()} requires a standalone line")
        elif tok == ']':
            raise SyntaxError('Unexpected ]')
        elif tok == 'recurse':
            self._compile_recurse()
        elif tok == "[']":
            self._compile_operand(raw, tok, tokens, i)
            i += 1
        else:
            return self._compile_call_or_literal(raw, tok, tokens, i)
        return i

    def _compile_operand(self, raw, tok, tokens, i):
        """Bind a literal with one parsed operand, retaining its spelling.

        Definition queries and ticks record the binding needed at reload.
        Keep tick dispatch after local-name resolution in the caller.
        """
        if tok == 'char':
            text = self._next_token(tokens, i, tok, "character")
            value = ord(text[0])
        elif tok == "[']":
            text = self._next_token(tokens, i, tok)
            name = text.lower()
            value = self._lookup(name)
            self._tracker.uses(name, value)
        else:
            value = self._defined_token(tok, tokens, i)
            text = tokens[i]
        self.current_def.append(self._literal(f"{raw} {text}", value))

    def _compile_recurse(self):
        """Leave a reference to the current named definition for linking."""
        if self.current_word is False:
            raise SyntaxError("RECURSE needs a named definition")
        self.current_def.append(_Ref(self.current_word))

    def _compile_call_or_literal(self, raw, tok, tokens, i):
        """Bind known words and numbers now, leaving forward calls for later."""
        if tok in self.control or tok in SYNTAX:
            name = raw.lower()
            if (name in self.syntax_aliases
                    and name not in self._startup_aliases):
                self._tracker.uses(name, None)
            self.current_def.append(self.syntax_aliases.get(name, raw))
        elif tok in self.words:
            word = self.words[tok]
            self._tracker.uses(tok, word)
            if word.immediate:
                outer = self._compiler_input
                self._compiler_input = tokens, i
                try:
                    word()
                    return self._compiler_input[1]
                finally:
                    self._compiler_input = outer
            self.current_def.append(_Ref(raw, word))
            # Arguments such as HELP CHAR are names, not instructions.
            count = _operand_count(tok, word)
            if word.name == "'" and word.kind == "builtin" and i < len(tokens):
                name = tokens[i].lower()
                self._tracker.uses(name, self.words.get(name))
            if count and i + count <= len(tokens):
                self.current_def.extend(tokens[i:i + count])
                return i + count
        else:
            try:
                value = self.parse_literal(raw)
            except NameError:
                self._tracker.uses(tok, None)
                self.current_def.append(raw)
            else:
                self.current_def.append(self._literal(raw, value))
        return i

    def _compile_store(self, raw, tok, tokens, i):
        """Bind TO name or IS name at compile time.

        Return None when this is not a TO or IS on a known local, VALUE
        or DEFER; the caller then compiles it as an ordinary word.
        """
        if tok not in ('to', 'is') or i >= len(tokens):
            return None
        name = tokens[i].lower()
        source = f"{raw} {tokens[i]}"

        if tok == 'to' and name in self.local_names:
            def assign():
                """Store the top value in this invocation's local binding."""
                self.locals[name] = self.pop()

            return _Ref(source, assign)

        # A user word called TO or IS, or a synonym, keeps its own meaning.
        builtin = self._kind(tok) == 'builtin' and self.words[tok].name == tok
        kind = 'value' if tok == 'to' else 'defer'
        if not builtin or self._kind(name) != kind:
            return None
        target = self.words[name]
        self._tracker.uses(name, target)
        read = self.pop if tok == 'to' else self._pop_xt

        def update():
            """Assign through the cell captured when the caller was compiled."""
            self._assign(target.cell, read())

        return _Ref(source, update)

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
            if name in self.local_names:
                raise SyntaxError(f"Duplicate local name: {name}")
            self.local_names.add(name)
            if (name in self.control or name in SYNTAX
                    or name in self.syntax_aliases):
                raise SyntaxError(f"Invalid local name: {name}")

        def bind():
            """Initialize argument and scratch locals for one invocation."""
            values = self._take(len(args))
            self.locals.update(zip(args, values))
            self.locals.update(dict.fromkeys(spare, 0))

        source = ' '.join(['{:', *tokens[i:end], ':}'])
        self.current_def.append(_Ref(source, bind))
        return end + 1

    def _link_blocks(self, body, start=None):
        """Link a definition at compile time or a block on demand.

        IF 10 ELSE 20 THEN has marks=[2] and end=4. All offsets start
        at IF, so they still work when the body is sliced out of a loop.
        """
        # A definition links every block. Interactive execution only
        # needs the block beginning at start and its nested blocks.
        openers = []
        defines = False
        for i, tok, word in self._structure(body, start or 0):
            if isinstance(word, Word) and word.defines:
                defines = True
            if tok in BLOCK_OPENERS:
                body[i] = _Block(body[i])
                openers.append(i)
            elif tok in ('else', 'while', 'of', 'endof'):
                if not openers:
                    raise SyntaxError(f"Unexpected {tok.upper()}")
                pos = openers[-1]
                body[pos].mark(tok, i - pos)
            elif tok in BLOCK_CLOSERS:
                if not openers:
                    raise SyntaxError(f"Unexpected {tok.upper()}")
                pos = openers.pop()
                body[pos].close(tok, i - pos)
                if start is not None and not openers:
                    break
        if openers:
            raise SyntaxError(f"Unmatched {body[openers[-1]].upper()}")
        return defines

    def _finish_definition(self, last):
        """Link the completed body and publish its stable execution target.

        Anonymous bodies leave an execution token. Named bodies also receive the
        captured declaration and dependency metadata. Resolve RECURSE only after
        the final Word exists so later redefinitions cannot redirect it.
        """
        start = self._definition_start
        name, body = self.current_word, self.current_def
        tracker = self._tracker
        defines = self._link_blocks(body)
        self._end_definition()
        if name is False:
            self.push(Word('anonymous', lambda: self._call(body), body))
            return
        if defines:
            word = self._defining_word(body)
        else:
            word = lambda: self._call(body)
        word = self._define(name, word, body, names=int(defines),
                            defines=defines)
        if start is not None:
            word.source_text = start.through(last)
            tracker.finish(word)
        self._latest = word
        for item in body:
            if isinstance(item, _Ref) and item.word is None:
                item.word = word  # RECURSE

    def _defining_word(self, body):
        """A definition that names what it creates from its caller's input."""
        def builder(name):
            """Supply the caller's name until this defining word returns."""
            outer, self.new_name = self.new_name, name
            try:
                self._call(body)
            finally:
                self.new_name = outer

        return builder

    # ------------------------------------------------------------------
    # Execution and input recovery
    # ------------------------------------------------------------------

    def _evaluate(self):
        """Interpret a string without treating it as direct source input."""
        # Evaluate one string as a sequence of Forth tokens.
        self.run_tokens(self.tokenize(str(self.pop())))

    def run_tokens(self, tokens, *, source=True, direct=False):
        """Interpret or compile a list of tokens."""
        i = 0
        while i < len(tokens):
            raw = tokens[i]
            tok = self._token_name(raw)
            i += 1
            if source and self.compiling:
                i = self._compile(raw, tok, tokens, i)
            elif tok == ';' and self._paused:
                raise SyntaxError("Missing ] before ;")
            elif tok == ':':
                self._start_definition()
                if isinstance(raw, _Delimiter):
                    self._definition_start = raw
            elif tok.startswith(('."', 's"', 'abort"')) and tok[-1] == '"':
                self._interpret_string(raw, tok)
            elif tok.startswith('.(') and tok[-1] == ')':
                self._out(string_value(raw))
            elif tok == ':noname':
                self._start_definition(False)
            elif tok in ('char', '[defined]', '[undefined]', "[']"):
                self._interpret_operand(tok, tokens, i)
                i += 1
            elif tok in self.control:
                i = self.control[tok](tokens, i, source)
            else:
                # Compiled calls keep their original binding. Invoke here
                # so recursive words do not retain an extra Python frame.
                word = getattr(raw, 'word', None) or self.words.get(tok)
                if word is None:
                    value = self.parse_literal(raw)
                    self.push(value)
                    if direct and self._direct_constant(tokens, i, value):
                        i += 2
                else:
                    if source and self._paused:
                        self._tracker.uses(tok, word)
                    i = self._invoke(word, tok, tokens, i)

    def _interpret_string(self, raw, tok):
        """Print, push or conditionally throw the decoded string."""
        word, text = tok.split('"', 1)[0], string_value(raw)
        if word == '.':
            self._out(text)
        elif word == 's':
            self.push(text)
        elif self.pop():
            raise ForthThrow(-2, text)

    def _interpret_operand(self, tok, tokens, i):
        """Consume one character, definition query or interactive tick."""
        if tok == 'char':
            text = self._next_token(tokens, i, tok, "character")
            self.push(ord(text[0]))
        elif tok == "[']":
            self._tick(self._next_token(tokens, i, tok).lower())
        else:
            self.push(self._defined_token(tok, tokens, i))

    def _invoke(self, word, tok, tokens, i):
        """Call a word and return the next unread token position."""
        # Compiled literals and locals use plain zero-argument actions.
        if not isinstance(word, Word):
            word()
            return i

        if tok == 'immediate' and word.action == self._immediate:
            raw = tokens[i - 1]
            if isinstance(raw, _Delimiter):
                previous = tokens[i - 2] if i >= 2 else None
                self._immediate(raw.immediate_suffix(previous))
                return i

        # A defining word such as ARRAY supplies the name to CONSTANT.
        if self.new_name and word.defines:
            word(self.new_name)
            return i

        count = word.names
        if not count:
            word()
            return i

        end = i + count
        if end > len(tokens):
            raise SyntaxError(f"Missing name after {tok.upper()}")
        word(*(name.lower() for name in tokens[i:end]))
        return end

    def _call(self, body):
        """Run a definition with its own locals, honouring EXIT."""
        outer_locals, self.locals = self.locals, {}
        try:
            self.run_tokens(body, source=False)
        except _ForthExit:
            pass
        finally:
            self.locals = outer_locals

    @contextlib.contextmanager
    def private_stacks(self):
        """Run from interpreter mode with fresh stacks and a shared dictionary.

        Discard unfinished input on exit. Definitions and cell writes persist.
        """
        saved = self.stack, self.rstack, self.loops, self.locals, self.new_name
        self.stack, self.rstack, self.loops, self.locals = [], [], [], {}
        try:
            yield
        finally:
            self._cancel_input()
            (self.stack, self.rstack, self.loops,
             self.locals, self.new_name) = saved

    def _cancel_input(self):
        """Drop an unfinished definition or block; keep the stacks."""
        self._end_definition()
        self.pending_tokens.clear()
        self._pending_lines = []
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

    def _bounds(self, tokens, i):
        """Link an uncompiled block on demand and locate its delimiters."""
        pos = i - 1
        if not isinstance(tokens[pos], _Block):
            self._link_blocks(tokens, pos)
        block = tokens[pos]
        return block.marks, pos + block.end

    def _exec_if(self, tokens, i, source):
        """Consume the flag and execute only the selected branch."""
        marks, end = self._bounds(tokens, i)
        other = i - 1 + marks[0] if marks else end
        if self.pop():
            self.run_tokens(tokens[i:other], source=source)
        elif marks:
            self.run_tokens(tokens[other + 1:end], source=source)
        return end + 1

    def _exec_case(self, tokens, i, source):
        """selector CASE value OF ... ENDOF ... default ENDCASE.

        The selector is popped on entry, so no branch sees it on the stack.
        """
        marks, end = self._bounds(tokens, i)
        selector = self.pop()
        pos = i - 1
        for k in range(0, len(marks), 2):
            of, endof = pos + marks[k], pos + marks[k + 1]
            self.run_tokens(tokens[i:of], source=source)
            if selector == self.pop():
                self.run_tokens(tokens[of + 1:endof], source=source)
                break
            i = endof + 1
        else:
            self.run_tokens(tokens[i:end], source=source)
        return end + 1

    def _indexed_iteration(self, body, index, source):
        """Restore outer indices on every exit, including LEAVE and THROW."""
        depth = len(self.loops)
        self.loops.append(index)
        try:
            self.run_tokens(body, source=source)
        except _ForthLeave:
            return False
        except _ForthContinue:
            pass
        finally:
            del self.loops[depth:]
        return True

    def _exec_do(self, tokens, i, source):
        """DO excludes the limit, like range(); equal bounds skip the loop.

        LOOP advances by one. +LOOP pops its step after each pass, must
        step toward the limit, and stops on reaching or crossing it.
        CONTINUE jumps straight to that pop, so push the step first.
        Python integers do not wrap.
        """
        limit, idx = self._take(2)
        _, end = self._bounds(tokens, i)
        body, stepped = tokens[i:end], tokens[end].lower() == '+loop'
        if not stepped and idx > limit:
            raise ValueError(
                "Descending DO requires +LOOP with a negative step")
        ascending = idx <= limit
        while (idx < limit) if ascending else (idx > limit):
            if not self._indexed_iteration(body, idx, source):
                break
            step = self.pop() if stepped else 1
            if type(step) is not int or step == 0:
                raise ValueError("LOOP step must be a nonzero integer")
            if (step > 0) != ascending:
                raise ValueError("LOOP step moves away from the limit")
            idx += step
        return end + 1

    def _exec_for(self, tokens, i, source):
        """Push each item of an iterable before running the FOR body."""
        _, end = self._bounds(tokens, i)
        body = tokens[i:end]
        for index, item in enumerate(self.pop()):
            self.push(item)
            if not self._indexed_iteration(body, index, source):
                break
        return end + 1

    def _exec_begin(self, tokens, i, source):
        """Run a BEGIN loop and return the position after its closing word.

        WHILE tests the first part before executing the remainder. UNTIL tests
        after each pass. AGAIN repeats unconditionally. LEAVE and CONTINUE apply
        to the innermost loop.
        """
        marks, end = self._bounds(tokens, i)
        mid = i - 1 + marks[0] if marks else end
        before, after = tokens[i:mid], tokens[mid + 1:end]
        kind = tokens[end].lower()
        while True:
            try:
                self.run_tokens(before, source=source)
                if kind == 'repeat':
                    if not self.pop():
                        break
                    self.run_tokens(after, source=source)
                elif kind == 'until' and self.pop():
                    break
            except _ForthLeave:
                break
            except _ForthContinue:
                continue
        return end + 1

    # ------------------------------------------------------------------
    # Word implementations: data and return stacks
    # ------------------------------------------------------------------

    def _clear_stack(self):
        """Clear the stack and flag any loss of preexisting compiler inputs."""
        if self._tracker:
            self._tracker.check_stack(0, clearing=True)
        self.stack.clear()

    def _depth(self):
        """Push the current depth and track its compile-time dependency."""
        if self._tracker:
            self._tracker.check_stack(0)
        self.push(len(self.stack))

    def push(self, val):
        """Place one Python object on the data stack without conversion."""
        self.stack.append(val)

    def pop(self):
        """Remove the top item and track reads across the compiler boundary."""
        if not self.stack:
            raise IndexError("Stack underflow")
        if self._tracker:
            self._tracker.check_stack(len(self.stack) - 1)
        return self.stack.pop()

    def _take(self, count):
        """Pop `count` items, returned deepest first."""
        if type(count) is not int or count < 0:
            raise ValueError("Argument count must be a nonnegative integer")
        if len(self.stack) < count:
            raise IndexError("Stack underflow")
        start = len(self.stack) - count  # also correct when count is 0
        if self._tracker:
            self._tracker.check_stack(start)
        items = self.stack[start:]
        del self.stack[start:]
        return items

    def _shuffle(self, count, order):
        """Replace the top items using the requested permutation."""
        items = self._take(count)
        self.stack.extend(items[k] for k in order)

    def _pick_roll(self, move):
        """Validate the depth before changing the stack."""
        if not self.stack:
            raise IndexError("Stack underflow")
        depth = self.stack[-1]
        if type(depth) is not int or depth < 0:
            raise ValueError("Stack depth must be a nonnegative integer")
        if depth >= len(self.stack) - 1:
            raise IndexError("Stack underflow")
        self.stack.pop()
        index = -1 - depth
        if self._tracker:
            self._tracker.check_stack(len(self.stack) + index)
        self.push(self.stack.pop(index) if move else self.stack[index])

    def _qdup(self):
        """Duplicate the top item only when it is truthy."""
        x = self.pop()
        self.push(x)
        if x:
            self.push(x)

    def _rtop(self, remove=False):
        """Inspect or remove the return-stack top with compiler tracking."""
        if not self.rstack:
            raise IndexError("Return stack underflow")
        if self._tracker:
            self._tracker.check_return_stack(len(self.rstack) - 1)
        return self.rstack.pop() if remove else self.rstack[-1]

    # ------------------------------------------------------------------
    # Arithmetic
    # ------------------------------------------------------------------

    def _divmod(self):
        """Push the remainder followed by the floor quotient."""
        a, b = self._take(2)
        quot, rem = divmod(a, b)
        self.stack += [rem, quot]

    def _star_slash(self):
        """Multiply two operands and floor-divide by the third."""
        a, b, c = self._take(3)
        self.push(a * b // c)

    def _star_slash_mod(self):
        """Push the product's remainder and quotient in Forth order."""
        a, b, c = self._take(3)
        quot, rem = divmod(a * b, c)
        self.stack += [rem, quot]

    # ------------------------------------------------------------------
    # Loop indexes, LEAVE and EXIT
    # ------------------------------------------------------------------

    def _loop_index(self, level):
        """Push the index of the requested enclosing loop."""
        if len(self.loops) < level:
            raise IndexError("Loop index underflow")
        self.push(self.loops[-level])

    def _leave(self):
        """Signal the innermost loop to stop."""
        raise _ForthLeave("BREAK or LEAVE outside a loop")

    def _continue(self):
        """Signal the innermost loop to begin its next iteration."""
        raise _ForthContinue("CONTINUE outside a loop")

    def _exit(self):
        """Return from the current definition through nested control blocks."""
        raise _ForthExit("EXIT outside a definition")

    # ------------------------------------------------------------------
    # Numeric base and conversion
    # ------------------------------------------------------------------

    def _set_base(self, base):
        """Set the validated radix used for integer input and output."""
        self.vars['base'] = base

    def _to_base(self):
        """Format an integer in the supplied radix without changing BASE."""
        num, base = self._take(2)
        self.push(_format_integer(num, base))

    def _base_to(self):
        """Convert text to an integer using the supplied radix."""
        text, base = self._take(2)
        self.push(int(str(text), _check_base(base)))

    def _display(self, value):
        """Use the current base for integers; preserve other Python objects."""
        if type(value) is int:
            return _format_integer(value, self.vars['base'])
        return str(value)

    # ------------------------------------------------------------------
    # Printing and inspection
    # ------------------------------------------------------------------

    def _dot_r(self):
        """Print the value right-aligned in the requested field."""
        num, width = self._take(2)
        self._out(self._display(num).rjust(width))

    def _stack_text(self):
        """Format the depth and contents without consuming any values."""
        items = ' '.join(self._display(x) if type(x) is int else repr(x)
                         for x in self.stack)
        return f"<{len(self.stack)}> {items}"

    def _dot(self):
        """Print and consume the top item using the current numeric base."""
        self._out(f"{self._display(self.pop())} ")

    def _dot_s(self):
        """Display the whole data stack without consuming it."""
        self._out(f"{self._stack_text()} ")

    def _typeof(self):
        """Print the Python type name of the consumed item."""
        self._out(f"{type(self.pop()).__name__} ")

    # ------------------------------------------------------------------
    # Word lists, HELP and SEE
    # ------------------------------------------------------------------

    def _all_word_names(self):
        """Collect dictionary and syntax names for listing and completion."""
        return sorted({
            *self.words, *self.control, *SYNTAX, *self.syntax_aliases
        })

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
        if category not in self.word_groups:
            raise NameError(f"Unknown category: {category}")
        self._print_columns(self.word_groups[category])

    @staticmethod
    def _definition_text(name, word):
        """Format stored source consistently for HELP and SEE."""
        if word.kind in ('python', 'constant') and word.source_text:
            if name == word.name:
                return word.source_text
            # A detached synonym must display its own callable spelling.
            if word.kind == 'python':
                _, _, body = word.source_text.partition('\n')
                header = word.source_text.splitlines()[0].split()
                diagram = f" {' '.join(header[2:])}" if len(header) > 2 else ''
                return f"py: {name}{diagram}\n{body}"
            return f"{word.source_text.rsplit(None, 1)[0]} {name}"
        if word.kind == 'constant':
            return f"{word.source[0]} constant {name}"
        suffix = " immediate" if word.immediate else ""
        return f": {name} {' '.join(word.source)} ;{suffix}"

    def _show_help(self, name):
        """Display stack effect and description for `name`."""
        word = self.words.get(name)
        target = self._resolve(name)
        if word and word.doc is not None:
            self._out(f"{word.name}: {word.doc}\n")
        elif word is None and target in DOCS:
            self._out(f"{target}: {DOCS[target]}\n")
        elif word and word.source is not None:
            self._out(self._definition_text(name, word) + "\n")
        elif word:
            self._out(f"{name}: user-defined word\n")
        else:
            raise NameError(f"Undefined word: {name}")

    def _show_see(self, name):
        """A detached synonym must describe its own definition."""
        word = self.words.get(name)
        original = self._resolve(name)
        if original != name and (not word or self.words.get(original) is word):
            self._out(f"synonym {name} {original} ")
        elif word and word.kind == 'defer':
            action = word.cell.value
            label = 'unset' if action is None else getattr(
                action, 'name', 'anonymous')
            self._out(f"defer {name} ( action: {label} ) ")
        elif word and word.source is not None:
            self._out(self._definition_text(name, word) + " ")
        elif word and word.kind == 'value':
            self._out(f"{word.cell.value!r} value {name} ")
        elif word and word.kind == 'variable':
            self._out(f"variable {name} ( value: {word.cell.value!r} ) ")
        elif word and word.kind == 'marker':
            self._out(f"marker {name} ")
        elif self._word_defined(name):
            self._out(f"<built-in word: {original}> ")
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
        """Throw the assertion failure code if the flag is false."""
        if not self.pop():
            raise ForthThrow(-256, "Assertion failed")

    def _throw(self):
        """Raise a Forth exception for a nonzero throw code."""
        code = self.pop()
        if code:
            raise ForthThrow(code)

    def _abort(self):
        """Abort the current computation with the standard throw code."""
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
            # Preserve the stack lists exposed to Python.
            # Mutable values and other side effects are not rolled back.
            if (self.compiling or self._paused) and not self._compiler_input:
                self._cancel_input()
            self.stack[:] = stack
            self.rstack[:] = rstack
            self.push(getattr(err, 'code', str(err)))
        else:
            self.push(0)

    # ------------------------------------------------------------------
    # Saving and tracking definitions
    # ------------------------------------------------------------------

    def _get_save_file(self):
        """Push the selected path or the initial empty string."""
        self.push(self._save_file.value)

    def _save_candidate(self, name, saved, manual):
        """Validate one binding against the destination at its replay position.

        The saved mapping includes earlier members of this batch. Check identity
        in the live dictionary and fingerprints in the library so an old caller
        cannot silently bind a replacement. Recheck Python globals here because
        the session can change after registration.
        """
        word, repeat = self._save_eligibility(name, saved, manual)
        self._check_absent_names(word, saved, manual, repeat)
        self._check_dependencies(word, saved, manual)
        return word

    def _save_eligibility(self, name, saved, manual):
        """Return the source-backed word and its constant replay flag.

        Check the defining word and Python namespace at save time, before
        reporting any conflicts with names used by the definition.
        """
        word = self.words.get(name)
        if (not word or word.name != name or word.defines
                or word.kind not in ('user', 'python', 'constant')
                or not word.context or word.source_text is None):
            if word and word.kind == 'constant':
                raise ValueError(f"Cannot save {name}: use a direct literal "
                                 "declaration with a base prefix if needed")
            raise ValueError(f"Cannot save {name}: need source text")
        # An identical record adds no replay step. Ignore only the name
        # introduced by that constant, never a different destination binding.
        repeat = (word.kind == 'constant'
                  and saved.get(name) == word.fingerprint())
        if word.kind == 'constant' and (
                'constant' in manual or
                ('constant' in saved and not (repeat and name == 'constant'))):
            raise ValueError(f"Cannot save {name}: CONSTANT was rebound")
        if word.kind == 'python':
            _check_python(word, self.py_env)
        if word.save_issue:
            raise ValueError(f"Cannot save {name}: {word.save_issue}")
        return word, repeat

    def _check_absent_names(self, word, saved, manual, repeat):
        """Protect literal and undefined names from destination bindings."""
        name = word.name
        for missing in word.absent:
            if ((missing in saved and not (repeat and missing == name))
                    or missing in manual
                    or missing in self._startup):
                raise ValueError(f"{name}: expected {missing} to be undefined")
        if name in manual:
            raise ValueError(f"Save conflict: existing definition of {name}")

    def _check_dependencies(self, word, saved, manual):
        """Require each live dependency to have the same binding on replay."""
        name = word.name
        for dep, target in word.dependencies.items():
            if target is None or self.words.get(dep) is not target:
                raise ValueError(f"{name}: unresolved or rebound dependency "
                                 f"{dep}")
            if dep in manual:
                raise ValueError(f"Save conflict: manual dependency {dep}")
            if dep in saved:
                if saved[dep] == target.fingerprint():
                    continue
            elif self._startup.get(dep) is target:
                continue
            raise ValueError(f"{name}: save dependency {dep} first")

    def _save(self, name=None):
        """Publish one word or all pending bindings to the selected library.

        Reject startup destinations before touching the file. Advance only the
        selected checkpoint entries after the complete write succeeds. On any
        failure the caller can retry with the same pending names.
        """
        if not self._save_file.value:
            raise ValueError('Set SAVE-FILE with "./mywords.fs" to save-file')
        path = Path(self._save_file.value)
        real = path.resolve()
        config = Path.home() / '.config' / 'pyforth'
        if (real.is_relative_to(config.resolve())
                or str(real) in self._startup_paths
                or real in self.protected_libraries):
            raise ValueError(f"Cannot save to startup configuration: {path}")
        names = [name] if name is not None else self._changed_names()
        count = self._library.save(path, names, self._save_candidate)
        for key in names:
            self._baseline[key] = self._bindings[key]
        unit = 'word' if count == 1 else 'words'
        self._out(f"Saved {count} {unit} to {path}\n")

    def _record_binding(self, name):
        """Assign a new binding identity and move the name to the end."""
        # Synonyms share a word but each declaration has its own identity.
        # Reinsertion moves a redefined name to its latest position.
        self._bindings.pop(name, None)
        self._bindings[name] = object()

    def _checkpoint(self):
        """Treat the current binding identities as the clean baseline."""
        self._baseline = self._bindings.copy()

    def _changed_names(self):
        """Return changed names in their latest definition order."""
        return [name for name, binding in self._bindings.items()
                if self._baseline.get(name) is not binding]

    def _changed(self):
        """Print pending names without advancing the checkpoint."""
        self._print_columns(self._changed_names())

    # ------------------------------------------------------------------
    # Defining words and MARKER
    # ------------------------------------------------------------------

    def _check_binding(self, name):
        """Reject protected names before collection and again at publication."""
        if (name == 'base' or name in self.control or name in SYNTAX
                or name in self.syntax_aliases):
            raise SyntaxError(f"Cannot redefine: {name}")

    def _bind(self, name, word):
        """Replace one dictionary binding without changing existing calls."""
        self._check_binding(name)
        if self._kind(name) == 'variable':
            self.vars.bindings.pop(name, None)
        self._latest = None
        self.words[name] = word
        self._record_binding(name)
        if word.kind == 'variable':
            self.vars.bindings[name] = word.cell

    def _define(self, name, action, source=None, kind='user', cell=None,
                *, names=0, defines=False):
        """Create a word and install it through the shared binding checks."""
        word = Word(name, action, source, kind, cell,
                    names=names, defines=defines)
        self._bind(name, word)
        if cell is not None:
            self._cells.add(cell)
        return word

    def _marker(self, name):
        """Roll back names and cell contents, including hidden bindings."""
        words = self.words.copy()
        bindings = self._bindings.copy()
        aliases = self.syntax_aliases.copy()
        required = self.required.copy()
        variables = self.vars.bindings.copy()
        # Shallow snapshots restore assignments, not mutations inside lists.
        cells = {cell: cell.value for cell in self._cells}
        cells.update((cell, cell.value) for cell in variables.values())

        def restore():
            """Restore captured bindings, storage and loaded-file state."""
            self._latest = None
            self.words = words.copy()
            self._bindings = bindings.copy()
            self.syntax_aliases = aliases.copy()
            self.required = required.copy()
            self.vars.bindings = variables.copy()
            for cell, value in cells.items():
                cell.value = value

        self._define(name, restore, kind='marker')

    def _variable(self, name):
        """Bind a new variable that pushes its stable address."""
        cell = _Cell(name, 0)
        self._define(name, lambda: self.push(cell), kind='variable', cell=cell)

    def _direct_constant(self, tokens, i, value):
        """Consume a direct literal declaration if replay preserves its value.

        The outer input loop calls this immediately after pushing a literal.
        Require the original CONSTANT binding and adjacent tokens on the same
        source line. Check the exact object on the stack and the type produced
        under decimal reload rules.

        Return False without consuming anything when provenance is uncertain.
        Normal dispatch then handles computed values and generated definitions
        without granting them savable source.
        """
        if (self._paused or self.new_name or i + 1 >= len(tokens)
                or tokens[i].lower() != 'constant'
                or self.words.get('constant') is not self._core_constant):
            return False
        raw, _, last = tokens[i - 1:i + 2]
        if (not isinstance(raw, _Delimiter) or not isinstance(last, _Delimiter)
                or raw.row != last.row or raw.lines is not last.lines
                or any(c.isspace() for c in last)):
            return False
        text = raw.lines[raw.row][raw.start:last.end]
        try:
            restored = _portable_literal(raw)
        except (ValueError, NameError):
            return False
        if (type(restored) is not type(value) or restored != value
                or self.stack[-1] is not value
                or (type(value) is int and self.vars['base'] != 10
                    and not raw.lower().lstrip('+-').startswith(
                        tuple(NUMBER_PREFIXES)))):
            return False
        self._constant(last.lower(), text, raw.lower())
        return True

    def _constant(self, name, text=None, literal=None):
        """Bind an immutable name to the consumed object.

        Only direct declarations supply original text. Record the literal as an
        absent name so a destination word cannot intercept it on reload. Keep a
        display fallback for values created by other execution paths.
        """
        val = self.pop()
        word = self._define(name, lambda: self.push(val), [repr(val)],
                            kind='constant')
        if text is not None:
            word.source_text = text
            tracker = SaveTracker(0, 0)
            tracker.expects_absent(literal)
            tracker.finish(word)

    def _value(self, name):
        """Allocate a mutable cell and bind a word that reads its value."""
        cell = _Cell(name, self.pop())
        self._define(name, lambda: self.push(cell.value), kind='value',
                     cell=cell)

    def _kind(self, name):
        """Return a binding's kind or None for an unknown name."""
        return getattr(self.words.get(name), 'kind', None)

    def _to(self, name):
        """Assign the top item to a named VALUE."""
        if self._kind(name) != 'value':
            raise NameError(f"Not a VALUE: {name}")
        self._assign(self.words[name].cell, self.pop())

    def _assign(self, cell, value):
        """Validate a new save destination or update an ordinary cell."""
        if cell is self._save_file:
            cell.select(value)
        else:
            cell.value = value

    def _defer(self, name):
        """Bind an action whose execution token can be supplied later."""
        cell = _Cell(name, None)

        def run():
            """Invoke the current deferred action or report an unset binding."""
            if cell.value is None:
                raise NameError(f"DEFER not set: {name}")
            cell.value()

        self._define(name, run, kind='defer', cell=cell)

    def _is(self, name):
        """Install an execution token in a deferred word."""
        if self._kind(name) != 'defer':
            raise NameError(f"Not a DEFER word: {name}")
        self.words[name].cell.value = self._pop_xt()

    def _resolve(self, name):
        """Return the original spelling, even if it now has a new binding."""
        if name in self.syntax_aliases:
            return self.syntax_aliases[name]
        return getattr(self.words.get(name), 'name', name)

    def _synonym(self, new, old):
        """Share the original Word or register a parser alias for THEN."""
        target = self.syntax_aliases.get(old, old)
        if target == 'then':
            if self._word_defined(new):
                raise SyntaxError(f"Cannot redefine: {new}")
            self.syntax_aliases[new] = target
            self._record_binding(new)
            return
        if old not in self.words:
            raise NameError(f"Cannot make a synonym of: {old}")
        self._bind(new, self.words[old])

    # ------------------------------------------------------------------
    # Variables
    # ------------------------------------------------------------------

    def _storage(self, addr):
        """Accept a stable address or look up the current variable by name."""
        if isinstance(addr, _Cell):
            return addr
        if isinstance(addr, str) and addr in self.vars.bindings:
            return self.vars.bindings[addr]
        raise NameError(f"Not a variable: {addr}")

    def _fetch(self):
        """Replace a variable address with the value it contains."""
        self.push(self._storage(self.pop()).value)

    def _store(self):
        """Store through an address and enforce the allowed BASE range."""
        val, addr = self._take(2)
        cell = self._storage(addr)
        cell.value = _check_base(val) if cell.name == 'base' else val

    def _add_store(self):
        """Add to a cell while preserving the radix invariant."""
        val, addr = self._take(2)
        cell = self._storage(addr)
        if cell.name == 'base':
            self._set_base(cell.value + val)
        else:
            cell.value += val

    def _print_var(self):
        """Print the value stored at the supplied address."""
        self._fetch()
        self._dot()

    # ------------------------------------------------------------------
    # Execution tokens and list words
    # ------------------------------------------------------------------

    def _tick(self, name):
        """Look up the named word and push its execution token."""
        word = self._lookup(name)
        if self._paused:
            self._tracker.uses(name, word)
        self.push(word)

    def _pop_xt(self):
        """Pop a callable token or report an invalid execution target."""
        xt = self.pop()
        if not callable(xt):
            raise TypeError(f"Not executable: {xt!r}")
        return xt

    def _execute(self):
        """Invoke the execution token on top of the stack."""
        self._pop_xt()()

    def _to_string(self):
        """Capture stdout without changing the terminal's line state."""
        xt = self._pop_xt()
        output = io.StringIO()
        midline = self._midline
        try:
            with contextlib.redirect_stdout(output):
                xt()
        finally:
            self._midline = midline
        self.push(output.getvalue())

    def _apply(self, xt, item):
        """Supply one collection element to an execution token."""
        self.push(item)
        xt()

    def _sort_by(self):
        """Sort items by the keys produced by a Forth word."""
        xt = self._pop_xt()

        def key(item):
            """Run the key word once and consume its result."""
            self._apply(xt, item)
            return self.pop()

        self.push(sorted(self.pop(), key=key))

    def _map(self):
        """Collect one transformed result per input element."""
        xt = self._pop_xt()
        out = []
        for item in self.pop():
            self._apply(xt, item)
            out.append(self.pop())
        self.push(out)

    def _filter(self):
        """Keep the elements for which the supplied token returns true."""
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
            self._apply(xt, item)
            result = self.pop()
        self.push(result)

    def _each(self):
        """Invoke the supplied word once for each element."""
        xt = self._pop_xt()
        for item in self.pop():
            self._apply(xt, item)

    # ------------------------------------------------------------------
    # Arguments and environment
    # ------------------------------------------------------------------

    def _arg(self):
        """Push an indexed script argument or an empty string if missing."""
        n = int(self.pop())
        self.push(self.args[n] if 0 <= n < len(self.args) else '')

    def _next_arg(self):
        """Remove and push the next argument while retaining the script path."""
        self.push(self.args.pop(1) if len(self.args) > 1 else '')

    def _setenv(self):
        """Set the named environment variable to the supplied text."""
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
        outer = self._location
        try:
            self._read_stream(stream, name)
        except KeyboardInterrupt:
            self._cancel_input()
            raise
        except Exception:
            # A stream can fail between lines, outside the dispatcher's
            # exception handler. Never leave a partial Python header live.
            if self.py_lines is not None:
                self._cancel_input()
            raise
        finally:
            self._location = outer

    def _read_stream(self, stream, name):
        """Feed numbered lines and attach file context to execution errors.

        Skip an initial shebang. Preserve Forth throw codes for an enclosing
        CATCH and discard unfinished input on errors or unexpected EOF. The
        enclosing stream restores its location when a nested load returns.
        """
        for lineno, line in enumerate(iter(stream.readline, ''), 1):
            self._location = name, lineno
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
                detail = _error_text(err)
                raise RuntimeError(f"{name}:{lineno}: {detail}") from err
            except BrokenPipeError:
                raise
            except Exception as err:
                self._cancel_input()
                detail = _error_text(err)
                raise RuntimeError(f"{name}:{lineno}: {detail}") from err
        if self._mode() != "INTERP":
            message = f"Unclosed block or definition in {name}"
            if self.py_lines:
                header = self.py_lines[0].strip()
                first = self._location[1] - len(self.py_lines) + 1
                message = f"{name}:{first}: Unclosed {header}, expected ;py"
            self._cancel_input()
            raise SyntaxError(message)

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
            except (Exception, KeyboardInterrupt):
                if not seen:
                    self.required.pop(key, None)  # allow another try
                raise
            finally:
                self.source_dirs.pop()

    # ------------------------------------------------------------------
    # Shell and error output
    # ------------------------------------------------------------------

    def _shell(self, command, **options):
        """Run a child shell and remember its exit status."""
        result = subprocess.run(str(command), shell=True, **options)
        self.status = result.returncode
        return result

    def _capture(self):
        """Capture shell output and strip trailing newlines."""
        result = self._shell(self.pop(), stdout=subprocess.PIPE, text=True,
                             errors='replace')
        self.push(result.stdout.rstrip('\n'))

    def _err(self, text):
        """Flush normal output before writing a diagnostic to stderr."""
        sys.stdout.flush()
        print(text, end='', file=sys.stderr, flush=True)

    # ------------------------------------------------------------------
    # Files and time
    # ------------------------------------------------------------------

    def _read_file(self):
        """Read a UTF-8 file and push its contents."""
        path = Path(str(self.pop())).expanduser()
        self.push(path.read_text(encoding='utf-8'))

    def _write_file(self):
        """Replace a file with the supplied UTF-8 text."""
        text, path = self._take(2)
        Path(str(path)).expanduser().write_text(str(text), encoding='utf-8')

    def _append_file(self):
        """Append UTF-8 text to the supplied path."""
        text, path = self._take(2)
        with Path(str(path)).expanduser().open('a', encoding='utf-8') as handle:
            handle.write(str(text))

    @staticmethod
    def _file_ior(err):
        """Return the system error number or a bad-handle fallback."""
        return getattr(err, 'errno', None) or errno.EBADF

    def _open_file(self, create):
        """Open or create a UTF-8 stream and push its handle and I/O result.

        Validate access before requesting truncation. If wrapping the descriptor
        fails, close it before reporting the error to Forth.
        """
        path, mode = self._take(2)
        modes = {'r/o': (os.O_RDONLY, 'r'),
                 'w/o': (os.O_WRONLY, 'w'),
                 'r/w': (os.O_RDWR, 'r+')}
        # O_TRUNC can erase an existing file even with O_RDONLY.
        if mode not in modes or (create and mode == 'r/o'):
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
        """Close the supplied handle and push its I/O result."""
        handle = self.pop()
        self._push_ior(lambda: handle.close())

    def _read_line(self):
        """Push line text, a flag distinguishing EOF and the I/O result."""
        handle = self.pop()
        try:
            line = handle.readline()
        except (AttributeError, OSError, ValueError) as err:
            self.stack.extend(('', False, self._file_ior(err)))
        else:
            self.stack.extend((line.removesuffix('\n'), line != '', 0))

    def _write_line(self):
        """Write one line with a trailing newline and push the I/O result."""
        line, handle = self._take(2)
        self._push_ior(lambda: handle.write(f"{line}\n"))

    def _time_date(self):
        """Push local time and date from seconds through year."""
        now = time.localtime()
        self.stack.extend((now.tm_sec, now.tm_min, now.tm_hour,
                           now.tm_mday, now.tm_mon, now.tm_year))

    # ------------------------------------------------------------------
    # Python interop
    # ------------------------------------------------------------------

    def _py_namespace(self):
        """Globals shared by py: blocks, py-eval and py-call."""
        self.py_env.update(vm=self, stack=self.stack, vars=self.vars,
                           push=self.push, pop=self.pop)
        return self.py_env

    def _eval(self, expr):
        """Evaluate an expression in this VM's shared Python namespace."""
        return eval(expr, self._py_namespace())

    def _py_eval(self):
        """Evaluate the top string and push the resulting Python object."""
        self.push(self._eval(str(self.pop())))

    def _py_call(self):
        """Call a Python function: arg1 arg2 2 "math.pow" py-call."""
        argc, name = self._take(2)
        args = self._take(argc)
        res = self._eval(name)(*args)
        if res is not None:
            self.push(res)


# ----------------------------------------------------------------------
# Command line
# ----------------------------------------------------------------------

def cli_help(program, notes=''):
    """Describe command-line options and input handling."""
    print(f"""Usage: {program}.py [options] [file | -] ... [-- arg ...]

Run Forth files in order. A single - reads source from stdin.
Piped input is read after the arguments unless - is given.

  -e EXPR        Run a Forth expression
  -h, --help     Show this help
  -r, --no-repl  Exit after running the supplied input
  -s, --script F Run F, pass it the remaining arguments, then exit
  -v, --version  Show version number
  --             Pass the remaining arguments to the program
  --test         Run the built-in unit tests

Strings: "text", s" text", ." text", abort" text" and .( text)
all take Python escapes, such as \\n \\t \\" \\\\ \\x41 \\u00e9.
"..." keeps every space; after s" ." abort" and .( one space is skipped.

Startup files, both optional, loaded in this order:
  pyforth.fs beside pyforth.py
  ~/.config/pyforth/pyforth.fs
{notes}""")


def config_files():
    """Existing startup files: beside the script first, then the user's."""
    paths = (Path(__file__).resolve().with_name('pyforth.fs'),
             Path.home() / '.config' / 'pyforth' / 'pyforth.fs')
    # Keep load order while deduplicating paths that resolve to one file.
    # Relative REQUIRE uses the selected path's directory. A personal
    # symlink to the bundled file must not replace its original path.
    found = {}
    for path in paths:
        if path.is_file():
            found.setdefault(path.resolve(), path)
    return [str(path) for path in found.values()]


def _run_tests(options):
    """Discover regression tests, retaining the 1.0 TestClass.method syntax."""
    tests = Path(__file__).resolve().parent / 'regression'
    if not (tests / 'test_pyforth.py').is_file():
        sys.exit("Error: --test needs regression/test_pyforth.py")
    sys.path.insert(0, str(tests))
    argv = [sys.argv[0]]
    if options and options[0].startswith('Test'):
        from importlib import import_module

        modules = {}
        for path in sorted(tests.glob('test_*.py')):
            module = import_module(path.stem)
            for name, cls in vars(module).items():
                if (isinstance(cls, type) and issubclass(cls, unittest.TestCase)
                        and cls.__module__ == module.__name__):
                    modules[name] = module.__name__
        for arg in options:
            name = arg.partition('.')[0]
            if name in modules:
                arg = f'{modules[name]}.{arg}'
            argv.append(arg)
    else:
        argv.extend(['discover', '-s', str(tests), *options])
    unittest.main(module=None, argv=argv)


@contextlib.contextmanager
def cli_session(interpreter, argv, *, error_prefix='Error', quiet_pipe=True,
                **settings):
    """Load startup files and handle errors while the caller runs input."""
    try:
        yield interpreter(args=argv, startup=True, **settings)
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as err:
        if quiet_pipe and isinstance(err, BrokenPipeError):
            # The reader went away: discard further output and exit quietly.
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
            sys.exit(141)
        sys.exit(f"{error_prefix}: {_error_text(err)}")


def main(interpreter=Forth, *, arguments=None, **settings):
    """Run scripts, expressions or stdin, and enter the REPL on a terminal."""
    _use_utf8()
    program = interpreter.program
    actions = []
    no_repl = False
    script = None
    script_args = []
    args = iter(sys.argv[1:] if arguments is None else arguments)
    for arg in args:
        if arg == '--test':
            _run_tests(list(args))
            return
        if arg in ('-h', '--help'):
            cli_help(program, interpreter.cli_notes)
            return
        if arg in ('-v', '--version'):
            print(f"{program} {VERSION}")
            return
        if arg == '--':
            script_args = list(args)
        elif arg in ('--script', '-s'):
            script = next(args, None)
            if script is None:
                sys.exit("Error: --script requires a file")
            actions.append((script, None))
            script_args = list(args)
            no_repl = True
        elif arg in ('-r', '--no-repl'):
            no_repl = True
        elif arg == '-e':
            expr = next(args, None)
            if expr is None:
                sys.exit("Error: -e requires an expression string")
            actions.append(('-e', expr))
        elif arg.startswith('-') and arg != '-':
            sys.exit(f"Error: unknown option {arg}")
        else:
            actions.append((arg, None))

    explicit_stdin = any(arg == '-' for arg, _ in actions)
    interactive = sys.stdin.isatty() and not explicit_stdin and not no_repl
    argv = [script or sys.argv[0], *script_args]
    with cli_session(interpreter, argv, interactive=interactive,
                     **settings) as forth:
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
    if interactive:
        if forth._midline:
            forth._out('\n')
        forth.repl()


if __name__ == "__main__":
    # Let the optional shell import this same interpreter and its types.
    sys.modules.setdefault('pyforth', sys.modules[__name__])
    main()
