"""Forth interpreter.

Exports: Forth and its public class metadata
Layout: Initialization, state setup, and method mixin composition
"""

import atexit
import math
import os
import sys
from pathlib import Path
from weakref import WeakSet

from .words.core import CORE_VOCABULARY, Word, WORD_GROUPS, _control_words
from .compiler import ForthCompiler
from .words.dictionary import ForthDictionary
from .execution import ForthExecution
from .input import ForthInput
from .words.io import ForthIO
from .words.stack import ForthStackWords
from .storage import Library, _Cell, _SaveFile, _Variables
from .terminal import Terminal, VERSION


class Forth(
    ForthInput,
    ForthCompiler,
    ForthExecution,
    ForthStackWords,
    ForthDictionary,
    ForthIO,
    Terminal,
):
    """Stack-based Forth interpreter supporting arbitrary Python objects."""

    # PFSH subclasses Forth and customizes these command and terminal hooks:
    # __init__, feed_line, repl, _shell, _capture, _completion_options,
    # _prepare_terminal, _setup_readline and _read_line_input.
    # It also uses dictionary/startup methods, evaluator state and terminal
    # output directly. Keep those shared hooks compatible.

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    program = 'pyforth'
    cli_notes = ''
    _bundle_root = Path(__file__).resolve().parent.parent
    _bundle_forth = _bundle_root / 'pyforth.fs'
    if not _bundle_forth.is_file():
        _bundle_forth = Path(__file__).resolve().parent / 'data' / 'pyforth.fs'
    protected_libraries = (_bundle_forth,)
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
            from pyforth import config_files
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

