"""PFSH command tokenization, parsing, expansion, and lookup.

Exports: command records and parser helpers used by Shell.
"""

import fnmatch
import glob
import os
import re
import shlex
import shutil
import sys
import tempfile
from dataclasses import dataclass
from typing import NamedTuple, Optional


class _Builtin(NamedTuple):
    """Name a Shell handler and whether it requires the current session."""

    handler: str
    foreground_only: bool = False


_BUILTINS = {
    'cd': _Builtin('_change_directory'),
    'pwd': _Builtin('_print_directory'),
    'export': _Builtin('_environment'),
    'unset': _Builtin('_environment'),
    'alias': _Builtin('_alias', foreground_only=True),
    'unalias': _Builtin('_alias', foreground_only=True),
    'jobs': _Builtin('_list_jobs', foreground_only=True),
    'fg': _Builtin('_job_command', foreground_only=True),
    'bg': _Builtin('_job_command', foreground_only=True),
    'wait': _Builtin('_job_command', foreground_only=True),
    'kill': _Builtin('_job_command', foreground_only=True),
    'type': _Builtin('_describe'),
    'which': _Builtin('_describe'),
    'source': _Builtin('_source_command'),
    'umask': _Builtin('_umask_command'),
    'exec': _Builtin('_exec'),
    'exit': _Builtin('_exit_command'),
}




# Parse only the simple POSIX subset. Keep quoted spans separate until
# wildcard expansion so "*.txt", \*.txt and *.txt stay distinguishable.
_SHELL_WORDS = frozenset("""
    ! . : break case command continue do done elif else esac eval
    fi for getopts hash if in local read readonly
    return set shift then time times trap ulimit
    until while
""".split())
_NAME = re.compile(r'[a-zA-Z_][a-zA-Z_0-9]*')
_VARIABLE = re.compile(r'\$(?:[a-zA-Z_]\w*|[?!$#0-9])', re.ASCII)
_PART = re.compile(r"""
    [ \t]+                       # separator
  | '[^']*'                      # single quoted
  | \\.                          # escaped character
  | [^ \t'"\\|&;<>()$`{}\n]+    # ordinary text
""", re.VERBOSE)


_OPERATOR = re.compile(r'<<<|2>&1|1?>&2|[12&]?>>?|0?<|&&|\|\||[|;]')
_REDIRECT = {'>': 'w', '>>': 'a', '2>': 'w', '2>>': 'a', '<': 'r',
             '1>': 'w', '1>>': 'a', '0<': 'r', '&>': 'w', '&>>': 'a'}
_CHAIN = ('&&', '||', ';')


@dataclass
class _Stage:
    """One pipeline command with its redirects and optional environment."""

    argv: list
    redirects: list
    environment: Optional[dict] = None


@dataclass
class _Redirect:
    """A redirection operator and its optional parsed operand."""

    operator: str
    operand: Optional[list]


@dataclass
class _Command:
    """A command's quoted word parts and ordered redirects."""

    words: list
    redirects: list


@dataclass
class _CommandGroup:
    """Pipeline stages guarded by one command-chain condition."""

    condition: str
    stages: list


class _UnsupportedSyntax:
    """Marker returned when a line needs the system shell parser."""


_UNSUPPORTED = _UnsupportedSyntax()


def _tokens(command):
    """Words retain their quoted spans. Only unquoted operators are syntax."""
    parts = []
    pos = 0
    while pos < len(command):
        if not parts and command[pos] == '#':
            break
        op = _OPERATOR.match(command, pos)
        if op and not (parts and command[pos] in '012'):
            # Other file descriptor syntax belongs to the system shell.
            if len(parts) == 1 and parts[0].isdigit() and command[pos] in '<>':
                yield None
                return
            if parts:
                yield parts
                parts = []
            yield op[0]
            pos = op.end()
            continue
        if command[pos] == '"' or command.startswith(('$(', '${', '$['), pos):
            try:
                end = _span_end(command, pos + int(command[pos] == '$'))
            except ValueError:
                if '$[' in command[pos:]:
                    raise ValueError('unclosed Forth expression')
                yield None
                return
            span = command[pos:end]
            if '$[' not in span and re.search(
                r'(?<!\\)(?:\x60|\$\(\(|\$(?![a-zA-Z_({\[?!$#0-9]))',
                span.replace('$$', ''),
            ):
                yield None
                return
            parts.append(span)
            pos = end
            continue
        match = _PART.match(command, pos) or _VARIABLE.match(command, pos)
        if not match:
            yield None
            return
        part = match[0]
        pos = match.end()
        if part[0] in ' \t':
            if parts:
                yield parts
                parts = []
        else:
            parts.append(part)
    if parts:
        yield parts


def _parse_commands(command):
    """Parse the supported subset, or mark it for system-shell fallback."""
    groups = []
    stages = []
    words, redirects = [], []
    condition = ';'
    tokens = iter(_tokens(command))
    for token in tokens:
        if token is None:
            return _UNSUPPORTED
        if isinstance(token, list):
            if not words:
                first = token[0]
                if first in _SHELL_WORDS:
                    return _UNSUPPORTED
            words.append(token)
        elif token in ('2>&1', '1>&2', '>&2'):
            redirects.append(_Redirect(token, None))
        elif token == '<<<' or token in _REDIRECT:
            path = next(tokens, None)
            if not isinstance(path, list):
                return _UNSUPPORTED
            redirects.append(_Redirect(token, path))
        else:
            if not words:
                return _UNSUPPORTED
            stages.append(_Command(words, redirects))
            words, redirects = [], []
            if token in _CHAIN:
                groups.append(_CommandGroup(condition, stages))
                condition, stages = token, []
    if words:
        stages.append(_Command(words, redirects))
        groups.append(_CommandGroup(condition, stages))
    elif stages or redirects or condition != ';':
        return _UNSUPPORTED
    return groups or _UNSUPPORTED
_PARAMETER = re.compile(
    r'([a-zA-Z_]\w*)(?:(:?[+?=-]|##?|%%?)(.*))?', re.ASCII)
_ASSIGNMENT = re.compile(r'([a-zA-Z_]\w*)=', re.ASCII)


def _span_end(text, start):
    """Find a matching delimiter without evaluating skipped commands."""
    pos = start + 1
    close = {'[': ']', '(': ')', '{': '}', '"': '"', "'": "'"}[text[start]]
    while pos < len(text):
        char = text[pos]
        if char == close:
            return pos + 1
        if close == ']' and char != '"':
            pos = _span_end(text, pos) if char == '[' else pos + 1
        elif close == "'":
            pos += 1
        elif char == '\\':
            pos += 2
        elif text.startswith(('$(', '${', '$['), pos):
            pos = _span_end(text, pos + 1)
        elif close != '"' and (
            char in "'\"" or (close == ')' and char == '(')
        ):
            pos = _span_end(text, pos)
        else:
            pos += 1
    raise ValueError('unclosed quotation or substitution')


def _parameter(spec, substitute):
    """Expand a parameter, its length or a pattern-based substitution.

    Choose the search direction from the operator so single and doubled prefix
    or suffix operators remove the shortest and longest matches respectively.
    Expand the operand only when the operation needs it.
    """
    if spec.startswith('#') and _NAME.fullmatch(spec[1:]):
        return str(len(os.getenv(spec[1:], '')))
    match = _PARAMETER.fullmatch(spec)
    if not match:
        raise ValueError('unsupported parameter expansion: ' + spec)
    name, op, word = match.groups()
    value = os.getenv(name, '')
    if not op:
        return value
    if op[0] in '#%':
        pattern = _expand_text(word, substitute)
        sizes = range(len(value) + 1)
        for size in reversed(sizes) if len(op) == 2 else sizes:
            cut = size if op[0] == '#' else len(value) - size
            left, right = value[:cut], value[cut:]
            if fnmatch.fnmatchcase(left if op[0] == '#' else right, pattern):
                return right if op[0] == '#' else left
        return value
    missing = name not in os.environ or (op.startswith(':') and not value)
    if op.endswith('+'):
        return '' if missing else _expand_text(word, substitute)
    if not missing:
        return value
    result = _expand_text(word, substitute)
    if op.endswith('?'):
        raise ValueError(f'{name}: {result or "required"}')
    if op.endswith('='):
        os.environ[name] = result
    return result


def _expand_text(text, substitute):
    """Insert each value once, without interpreting the resulting data."""
    result = []
    pos = 0
    while pos < len(text):
        if text.startswith(('$(', '${', '$['), pos):
            end = _span_end(text, pos + 1)
            body = text[pos + 2:end - 1]
            if text[pos + 1] == '{':
                result.append(_parameter(body, substitute))
            else:
                result.append(substitute(text[pos + 1], body))
            pos = end
        elif (text[pos] == '$' and pos + 1 < len(text)
              and text[pos + 1] in '?!$#0123456789'):
            result.append(substitute('$', text[pos + 1]))
            pos += 2
        elif text[pos] == '$' and (match := _NAME.match(text, pos + 1)):
            result.append(os.getenv(match[0], ''))
            pos = match.end()
        elif (
            text[pos] == '\\'
            and text[pos + 1:pos + 2] in ('"', '\\', '$', '\x60')
        ):
            result.append(text[pos + 1])
            pos += 2
        else:
            result.append(text[pos])
            pos += 1
    return ''.join(result)


def _expand_word(word, substitute, wildcard=True):
    """Expand only when the command runs, after earlier cd/export commands."""
    literal = pattern = ''
    for i, part in enumerate(word):
        if part[0] == "'":
            piece = part[1:-1]
        elif part[0] == '\\':
            piece = part[1:]
        elif part[0] in ('"', '$'):
            source = part[1:-1] if part[0] == '"' else part
            piece = _expand_text(source, substitute)
        else:
            if not i and part.startswith('~'):
                part = os.path.expanduser(part)
            literal += part
            pattern += part
            continue
        literal += piece
        pattern += glob.escape(piece)
    if wildcard and glob.has_magic(pattern):
        return sorted(glob.glob(pattern)) or [literal]
    return [literal]


def _redirect_files(stack, redirects, source, target, substitute):
    """Apply redirects left to right. 2>&1 copies stdout at that point."""
    error = None
    for redirect in redirects:
        op, word = redirect.operator, redirect.operand
        if op == '2>&1':
            error = target if target is not None else 1
            continue
        if op in ('1>&2', '>&2'):
            target = (error if error is not None else
                      (sys.stderr if target is sys.stdout else 2))
            continue
        if op == '<<<':
            source = stack.enter_context(tempfile.TemporaryFile())
            text = _expand_word(word, substitute, False)[0] + '\n'
            source.write(text.encode())
            source.seek(0)
            continue
        paths = _expand_word(word, substitute)
        if len(paths) != 1:
            raise ValueError('ambiguous redirect')
        handle = stack.enter_context(open(paths[0], _REDIRECT[op]))
        if op.startswith('&'):
            target = error = handle
        elif op in ('<', '0<'):
            source = handle
        elif op.startswith('2'):
            error = handle
        else:
            target = handle
    return source, target, error


def _executables(prefix):
    """Find each runnable name once, even if PATH repeats a directory."""
    names = set()
    for folder in os.get_exec_path():
        try:
            with os.scandir(folder or '.') as entries:
                for entry in entries:
                    if (entry.name.startswith(prefix)
                            and entry.name.isprintable()
                            and entry.is_file()
                            and os.access(entry.path, os.X_OK)):
                        names.add(entry.name)
        except OSError:
            continue
    return [shlex.quote(name) + ' ' for name in sorted(names)]


def _path_options(text, shell, directories=False):
    """Preserve typed directories and leave directory matches open."""
    quote = text[:1] if text.startswith(('"', "'")) else ''
    path = text[len(quote):]
    folder, partial = os.path.split(path)
    options = []
    try:
        with os.scandir(os.path.expanduser(folder or '.')) as entries:
            for entry in entries:
                if not entry.name.startswith(partial):
                    continue
                if entry.name.startswith('.') and not partial.startswith('.'):
                    continue
                name = os.path.join(folder, entry.name)
                directory = entry.is_dir()
                if directories and not directory:
                    continue
                if directory:
                    name += os.sep
                if not name.isprintable():
                    continue
                if shell and not quote:
                    name = shlex.quote(os.path.expanduser(name))
                elif quote == "'":
                    name = shlex.quote(name)
                else:
                    if shell:
                        name = re.sub(r'([\\"$`])', r'\\\1', name)
                    else:
                        name = name.replace('\\', '\\\\').replace('"', '\\"')
                    name = '"' + name + ('' if directory else '"')
                options.append(name if directory else name + ' ')
    except OSError:
        return []
    return sorted(options)
