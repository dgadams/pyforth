"""Forth dictionary and storage words.

Exports: Saving, definitions, variables, execution tokens, and list words
Layout: Bindings -> definitions -> storage and list words
"""

import ast
import builtins
import contextlib
import errno
import getpass
import hashlib
import io
import math
import operator
import os
import re
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import textwrap
import time
import unicodedata
from collections.abc import MutableMapping
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional
from weakref import WeakSet

from .core import (
    BLOCK_CLOSERS, BLOCK_OPENERS, CORE_VOCABULARY, DOCS, NAME_WORDS,
    PARSE_SKIP, SYNTAX, WORD_GROUPS, Word, WordSpec, _control_words,
    _delete, _format, _method, _mutate, _operand_count, _op, _push_from,
    _radix, _set_item, _source, _stack,
)
from ..parsing import (
    CONSTANTS, DIGITS, ESCAPE, NUMBER_PREFIXES, QUOTED, STRING, TOKEN,
    WORD as TOKEN_WORD, ForthThrow, _Block, _Delimiter, _ForthContinue,
    _ForthExit, _ForthLeave, _InputTokens, _Ref, _check_base,
    _check_python, _format_integer, _record_token_span, _scan_comment,
    _scan_string, _token_pattern, decode_escapes, string_value, tokenize,
)
from ..storage import (
    Library, SaveTracker, _Cell, _SaveFile, _Variables, _literal_value,
    _portable_literal, _valid_py_header,
)
from ..terminal import (
    Terminal, VERSION, _enable_ansi, _error_text, _history_paths,
    _load_history, _style, _use_utf8, readline, term_rows_cols, termios, tty,
)


class ForthDictionary:
    """Method family mixed into Forth."""

    def _get_save_file(self):
        """Push the selected path or the initial empty string."""
        self.push(self._save_file.value)

    def _save_candidate(self, name, saved, manual):
        """Validate one binding against the destination at its replay position.

        The saved mapping includes earlier batch members. Check identity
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

    def _check_binding(self, name):
        """Reject protected names during collection and publication."""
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
            """Invoke the deferred action or report an unset binding."""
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
