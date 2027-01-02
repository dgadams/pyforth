"""Forth variables and saved-library handling.

Exports: Library, SaveTracker, variable cells, and record helpers.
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

from .words.core import (CORE_VOCABULARY, SYNTAX, BLOCK_OPENERS,
                        _operand_count)
from .parsing import (CONSTANTS, NUMBER_PREFIXES, _check_base,
                     string_value, tokenize)

_GENERATED = object()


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
                raise ValueError(
                    "Save conflict: edited saved source") from None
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
        """Write beside the target and check before atomic replacement."""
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
