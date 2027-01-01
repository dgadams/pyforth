# Extending PyForth

## Choose an extension point

This guide is for Python programs that embed PyForth and trusted `py:` blocks
that run inside it. It describes the extension API first, then the internal
hooks used when the public API is not enough. Private names may change between
releases.

| Need | Use |
|---|---|
| Add a Forth word implemented by a Python function | `vm.define(name, action)` |
| Run Python while a Forth definition is being compiled | `vm.define_immediate(name, action)` |
| Put a small Python operation in a Forth library | A named `py:` block |
| Set startup, terminal or command-line behavior | A subclass of `Forth` |

Use the public embedding methods for compiler callbacks. Named `py:` words
cannot be `IMMEDIATE`. Only run Python code you trust: a block has the
interpreter process's full privileges.

## Python blocks

Send each line to `vm.feed_line`, or load a file with `vm.load_file(path)`.
A named block is compiled at `;py` and runs when its Forth name is called.
A bare `py:` block runs immediately at `;py`.

```forth
py: hypotenuse ( a b -- length )
    import math
    b, a = pop(), pop()
    push(math.hypot(a, b))
;py
3 4 hypotenuse . cr
```

The stack diagram is documentation. PyForth does not verify it. `help`, `see`
and managed saves retain the diagram. The shorter `py: hypotenuse` header is
also valid.

Each call to a named block starts with a copy of the current Python namespace.
The copy contains `vm`, `stack`, `vars`, `push` and `pop`. Assignments and
imports are local to that call; changes to shared objects, stack operations,
I/O and other external effects persist, including when the block raises an
exception. Nested functions in a call share that call's namespace.

`SAVE-WORD` checks named block source without running it. Import modules
explicitly. The conservative portability checker can reject usable code and
cannot promise that a dependency exists on another machine. Keep calls to
Forth words in Forth definitions so the save checker can track their
bindings.

## Runtime object reference

Python blocks receive these names:

| Name | Meaning |
|---|---|
| `vm` | The live `Forth` instance. |
| `stack` | The current data stack. It is the same list as `vm.stack`. |
| `vars` | Mapping from Forth variable names to their current values. Assigning an existing name updates its storage cell. |
| `push(value)` | Put a Python object on the data stack without conversion. |
| `pop()` | Remove and return the top data-stack object. |

Python word actions take no Python arguments. Pass inputs and outputs on the
Forth stack:

```forth
py: depth-now ( -- n )
    push(len(stack))
;py
depth-now . cr
```

The embedded namespace is convenient inside `py:`. In an embedding program,
prefer the methods below so the boundary between Python and Forth stays clear.

When no public accessor exists, a block can inspect interpreter module data
through Python function globals. This is private and may change. The bundled
`version` word uses `vm._py_namespace.__globals__` to read `VERSION`:

```forth
py: version ( -- str )
    push(vm._py_namespace.__globals__["VERSION"])
;py
version type cr
```

| Method | Contract |
|---|---|
| `vm.define(name, action)` | Register a zero-operand Python action and return its `Word`. |
| `vm.define_immediate(name, action)` | Register an action that runs when the compiler sees the word. |
| `vm.lookup(name)` | Return the current execution token for a name. |
| `vm.execute_word(name)` | Look up and invoke a zero-operand word now. |
| `vm.feed_line(line)` | Submit one source line; incomplete input may remain buffered. |
| `vm.load_file(path)` | Run a Forth source file and report source locations on errors. |

## Registering words and metadata

`define` expects a callable with no Python parameters. The action reads and
writes the Forth stack. Attach help text and an origin to the returned `Word`.
Put names in `word_groups` to make them available to `WORDS-IN`.

```python
from pyforth import Forth

vm = Forth()
double = vm.define('double', lambda: vm.push(2 * vm.pop()))
double.doc = '( n -- 2n ) Multiply by two'
double.origin = 'example'
vm.word_groups['example'] = ('double',)

vm.feed_line(': quadruple double double ;')
word = vm.lookup('quadruple')
word.doc = '( n -- 4n ) Multiply by four'
word.origin = 'example'
vm.word_groups['example'] += ('quadruple',)

vm.push(3)
vm.execute_word('quadruple')
assert vm.pop() == 12
```

Load a library before adding metadata to its words, and add personal overrides
afterward. A synonym shares its original `Word`; a redefinition has its own
metadata and execution token.

## Compiler callback reference

Register compiler callbacks with `define_immediate`. During the callback,
`vm.next_token()` consumes the next source token. `vm.compile_literal(value)`
emits a value into the definition being compiled. `vm.compile_call(name)`
looks up and binds a call immediately, so later redefinitions do not change
it. `compile_call` rejects parsing words that need operands.

```python
def twice():
    name = vm.next_token()
    vm.compile_call(name)
    vm.compile_call(name)

vm.define_immediate('twice', twice)
vm.feed_line(': triple-copy twice dup ;')
```

Inside a callback, `vm.compiling` is true and `vm.current_word` is the name
being defined. For an anonymous definition, `current_word` is false. These
fields are useful for compiler extensions; they are internal state.

## Execution and state lifetime

`with vm.private_stacks():` runs code with fresh data, return, loop and local
stacks. Enter it from interpreter mode. On exit, PyForth cancels unfinished
input and restores the previous stacks and pending name. Definitions, cell
writes and external effects remain. This is stack management, not security
isolation.

For a foreground program that takes over the terminal, use
`with vm.lend_display():`. It releases the status row and restores the display
even if the program raises. Pass `False` for background work or when terminal
input is unavailable.

## Internal execution map

Use this map to find an implementation boundary when debugging an extension.
These methods are private implementation details; call the public API above
unless an extension specifically needs an internal hook.

| Stage | Method | Responsibility |
|---|---|---|
| Line input | `Forth.feed_line` | Route a Forth line or collect a complete Python block. |
| Token input | `Forth.feed_tokens` | Keep multiline Forth blocks until their delimiters arrive. |
| Dispatch | `Forth.run_tokens` | Interpret tokens or send them to the compiler. |
| Compilation | `Forth._compile` | Dispatch one token to operand, storage, control or call handling. |
| Invocation | `Forth._invoke` | Supply parsed operands and call the selected `Word`. |
| Definition call | `Forth._call` | Run a compiled body with a fresh local mapping. |
| Python block | `Forth._compile_python` | Compile a named block and attach source locations to runtime errors. |
| Managed save | `Forth._save` | Validate and publish selected source-backed definitions. |

`Terminal.repl` owns prompt display, input interrupts and per-line cleanup.
`Terminal._read_line_input` performs the host input call. A `Terminal` subclass
can override prompt and display hooks without replacing the Forth evaluator.

## Terminal and command-line embedding

Subclass `Forth` to set `program`, `cli_notes` or
`protected_libraries`. Extend `protected_libraries` with absolute paths to
startup files that managed saves must protect. Use `main(MyForth)` for the
standard command line. Use `cli_session(MyForth, argv)` when a host needs
startup and error handling but wants to provide input or decide whether to
enter the REPL itself.

`Terminal` is a mixin. A host supplies the following members before calling
`repl`; subclasses of `Forth` already provide them.

| Host member | Purpose |
|---|---|
| `prompt_template()` | Return the unexpanded prompt string. Override to customize it. |
| `stack`, `status` | Supply values used by prompt fields. |
| `pop()`, `_stack_text()` | Apply a style or format the status-bar stack. |
| `_paused`, `compiling`, `pending_tokens`, `py_lines` | Report whether input is continued; use `None` when no Python block is open. |
| `_all_word_names()` | Supply names for Forth completion. |
| `feed_line(line)` | Execute or accumulate one line. |
| `_cancel_input()`, `_reset()` | Cancel incomplete input or clear state after execution failure. |

Set `status_enabled = True`, `_bar_row = None`, and `_midline = _reading = False`
before the first prompt. Terminal updates these fields while drawing and
reading input. It owns prompt formatting; dictionary lookup stays with the
host.

## PFSH subclass hooks

Ordinary word extensions do not need these hooks. They document the internal
contract between `Shell`, its `Forth` base class and the job manager. Names
starting with `_` are private and can change.

| Hook | Contract |
|---|---|
| `_define(name, action, kind='builtin')` | Install a native built-in and classify it as built-in. |
| `_finish_startup()` | Record startup definitions, required paths and syntax aliases; reset the save checkpoint. |
| `_take(count)` | Check stack depth, then pop `count` values deepest first. |
| `_word_defined(name)` | Check dictionary words, syntax and constants before routing a command. |
| `_all_word_names()` | Return sorted dictionary and syntax names for suggestions. |
| `_mode()` | Return the current input mode. Only `INTERP` permits top-level command routing. |
| `_out(text)`, `_err(text)` | Write normal output or diagnostics in order; output honors redirection. |
| `_prepare_terminal()`, `_setup_readline()` | Initialize the base terminal and line editor before shell customization. |
| `_completion_options(text)` | Supply Forth completions for fallback or merging. |
| `_read_line_input()` | Read one prompt line before shell routing begins. |
| `_shell(command, **options)` | Run a child shell and update command status. |
| `_capture()` | Use the core stack capture operation when shell capture does not apply. |

`_Jobs` receives `_out` and `lend_display` callbacks. It returns an exit code,
a negative signal number, or 128 plus a stop signal. Foreground commands set
`$?`; background launch sets it to zero and stores the job number in `$!`.
`wait` and `fg` also push their result. `Shell._child_changed` refreshes jobs
only while `_reading` is true; foreground waits own child collection during
command execution.
