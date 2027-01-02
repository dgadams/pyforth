"""Forth parsing, literals, source markers, and Python source checks.

Exports: tokenize, decode_escapes, string_value, and Forth control signals.
"""

import ast
import builtins
import math
import re
import symtable
import textwrap
import unicodedata

from .words.core import BLOCK_OPENERS, NAME_WORDS

_ORIGINAL_BUILTINS = vars(builtins).copy()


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

DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
NUMBER_PREFIXES = {'$': 16, '#': 10, '%': 2, '0x': 16, '0b': 2, '0o': 8}
CONSTANTS = {'true': True, 'false': False, 'none': None}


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

