"""Core word types and vocabulary metadata.

Exports: Word, WordSpec, CORE_VOCABULARY, DOCS, and parser metadata.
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


def _push_from(make):
    """Bind a word that pushes the value returned by make(vm)."""
    return lambda vm: lambda: vm.push(make(vm))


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
        bind=_push_from(lambda vm: vm._rtop(remove=True)), group='stack'),

    'r@': WordSpec(
        '( -- a ) Copy top of return stack to data stack',
        bind=_push_from(lambda vm: vm._rtop()), group='stack'),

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
        bind=lambda vm: lambda: vm._err(
            vm._display(vm.pop())), group='system'),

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
        bind=_push_from(lambda vm: os.path.isfile(vm.pop())),
        group='system'),

    'dir-exists?': WordSpec(
        '( path -- flag ) True if path is a directory',
        bind=_push_from(lambda vm: os.path.isdir(vm.pop())),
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
        bind=_push_from(lambda vm: len(vm.args)), group='system'),

    'next-arg': WordSpec(
        '( -- s ) Remove and return argument 1, or an empty string',
        bind=_method('_next_arg'), group='system'),

    'getenv': WordSpec(
        '( name -- s ) Environment variable, or an empty string',
        bind=_push_from(lambda vm: os.environ.get(str(vm.pop()), '')),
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
        bind=_push_from(lambda vm: vm._shell(vm.pop()).returncode),
        group='system'),

    'style': WordSpec(
        '( name -- ) Apply a terminal style. Use "reset" to finish',
        bind=_method('_apply_style'), group='system'),

    'state': WordSpec(
        '( -- flag ) True while compiling, false when interpreting',
        bind=_push_from(lambda vm: vm.compiling), group='compiler'),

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
        bind=_push_from(lambda vm: vm._prompt.value)),

    'sh>': WordSpec(
        '( command -- text ) Run a shell command and capture its output',
        bind=_method('_capture'), group='system'),

    '$?': WordSpec(
        '( -- n ) Exit status of the last shell command',
        bind=_push_from(lambda vm: vm.status), group='system'),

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

