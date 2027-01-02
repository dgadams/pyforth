# Extending PyForth

PyForth supports extensions written in Forth, Python, or both. Use the public
embedding methods for host applications and compiler callbacks. Use `py:` for
small Python operations that belong in a Forth library. The private hooks at
the end of this guide are implementation details and may change between
releases.

Only load Python blocks and extension modules you trust. They run with the
privileges of the interpreter process.

## Examples directory

The source repository's [`examples/` directory](../examples/) contains
runnable programs and reusable libraries. Start with the
[examples guide](../examples/README.md), or browse the
[Python tools library](../examples/py-tools.fs) and its
[demo](../examples/py-tools-demo.fs).

## Python blocks in Forth source

A named `py:` block is compiled when PyForth
reads `;py` and runs when its Forth word is called. A block without a name runs
when PyForth reads `;py`.

```forth
py: hypotenuse ( a b -- length )
    import math
    b, a = pop(), pop()
    push(math.hypot(a, b))
;py
3 4 hypotenuse . cr
```

The call prints `5.0`. The stack diagram is documentation; PyForth does not
check it. `HELP`, `SEE` and managed saves retain the diagram. The shorter
`py: hypotenuse` header is also valid.

Each call to a named block starts with a copy of the current Python namespace.
The namespace contains `vm`, `stack`, `vars`, `push` and `pop`. Imports and
assignments to local names last for that call. Operations on shared objects,
the Forth stack, files, output and other external state persist, even if the
block raises an exception. Nested functions share the namespace for their
current call.

`SAVE-WORD` checks named block source without running it. Import modules
explicitly. The portability checker is conservative: it may reject usable
Python, and it cannot ensure a dependency is installed on another machine.
Keep calls to Forth words in Forth definitions so the save checker can track
their bindings.

## Names available in a Python block

| Name | Meaning |
|---|---|
| `vm` | The live `Forth` instance. |
| `stack` | The data stack, identical to `vm.stack`. |
| `vars` | Mapping of Forth variable names to their storage values. Assigning an existing name updates its storage cell. |
| `push(value)` | Push a Python object without conversion. |
| `pop()` | Remove and return the top data-stack object. |

For example, this word leaves the current stack depth on the stack:

```forth
py: depth-now ( -- n )
    push(len(stack))
;py
depth-now . cr
```

The stack depth includes the inputs to the current word. Here, the word has no
inputs, so it prints the depth that existed before `DEPTH-NOW` was called.

## Embedding PyForth

Use `feed_line` to submit source and `execute_word` to call a word with no
Forth inputs. Use `push` and `pop` to pass values across the boundary.

```python
from pyforth import Forth

vm = Forth()
vm.feed_line(': square dup * ;')
vm.push(7)
vm.execute_word('square')
print(vm.pop())
```

The program prints `49`. The methods below form the supported embedding API.

| Method | Contract |
|---|---|
| `vm.define(name, action)` | Register a Python action with no Python parameters; return its `Word`. |
| `vm.define_immediate(name, action)` | Register a callback that runs when the compiler reads the word. |
| `vm.lookup(name)` | Return the current execution token for a name. |
| `vm.execute_word(name)` | Look up and invoke a word with no parsed operands. |
| `vm.feed_line(line)` | Submit a source line. Incomplete input may remain buffered. |
| `vm.load_file(path)` | Load Forth source and report source locations for errors. |

## Registering words and metadata

A Python word action takes no Python arguments. It reads inputs from the Forth
stack and pushes its outputs. The returned `Word` stores its documentation and
origin. Add the word name to `word_groups` to include it in `WORDS-IN`.

```python
from pyforth import Forth

vm = Forth()
double = vm.define('double', lambda: vm.push(2 * vm.pop()))
double.doc = '( n -- 2n ) Multiply by two'
double.origin = 'example'
vm.word_groups['example'] = ('double',)

vm.feed_line(': quadruple double double ;')
quadruple = vm.lookup('quadruple')
quadruple.doc = '( n -- 4n ) Multiply by four'
quadruple.origin = 'example'
vm.word_groups['example'] += ('quadruple',)

vm.push(3)
vm.execute_word('quadruple')
assert vm.pop() == 12
```

Load libraries before applying metadata to their words. Apply personal
redefinitions afterward. A synonym shares the original `Word`; a redefinition
has its own execution token and metadata.

## Compiler callbacks

Register a callback with `define_immediate`. During the callback,
`vm.next_token()` consumes the next source token. `vm.compile_call(name)`
looks up and binds a word in the definition being compiled. A later
redefinition does not change that bound call. `compile_call` rejects parsing
words that require operands.

```python
def twice():
    name = vm.next_token()
    vm.compile_call(name)
    vm.compile_call(name)

vm.define_immediate('twice', twice)
vm.feed_line(': triple-copy twice dup ;')
vm.feed_line('7 triple-copy')
assert vm.stack == [7, 7, 7]
```

`vm.compiling` is true during the callback. `vm.current_word` contains the
name of the definition under construction; it is false for an anonymous
definition. These fields are internal compiler state.

In this example, `TWICE` reads `DUP` as its operand and compiles two calls to
it. Starting with one `7`, `TRIPLE-COPY` leaves three copies on the stack.

## Stack and display lifetime

`with vm.private_stacks():` runs code with fresh data, return, loop and local
stacks. Enter the context from interpreter mode. On exit, PyForth cancels
unfinished input and restores the previous stacks and pending name. Definitions,
variable writes and external effects remain. This context manages interpreter
state; it is not a security boundary.

For a foreground program that takes over the terminal, use
`with vm.lend_display():`. It releases the status row and restores the display,
even if the program raises. Pass `False` for background work or when terminal
input is unavailable.

## Inspecting private interpreter state

Prefer the public API when it provides the required information. The examples
here use private attributes for debugging and compiler work; these attributes
can change between releases.

A `Word` returned by `lookup` exposes metadata such as `name`, `kind`,
`immediate` and `source_text`. `vm.words` is the current dictionary:

```python
vm.feed_line(': square dup * ;')
word = vm.lookup('square')
print(word.name, word.kind, word.source_text)
print('immediate:', word.immediate)
print('dictionary size:', len(vm.words))
print('first names:', sorted(vm.words)[:5])
```

The built-in `VERSION` constant is not part of the public embedding API. The
following block reads it through the globals of the Python block function;
`_py_namespace` is private:

```forth
py: version ( -- str )
    push(vm._py_namespace.__globals__['VERSION'])
;py
version type cr
```

An immediate callback can inspect the definition currently being compiled.
`current_def` is the list of compiled operations accumulated so far. Treat it
as read-only unless the callback deliberately implements a compiler feature.
Do not retain the list after compilation; PyForth replaces it for each new
definition.

```python
def report_compile_state():
    print('compiling:', vm.compiling)
    print('definition:', vm.current_word)
    print('operations emitted:', len(vm.current_def))

vm.define_immediate('report-compile-state', report_compile_state)
vm.feed_line(': answer report-compile-state 42 ;')
```

The callback reports the partial definition when the compiler reaches
`REPORT-COMPILE-STATE`.

## Internal execution map

These private methods identify implementation boundaries for debugging.
Extensions should call the public API unless a specific requirement needs an
internal hook.

| Stage | Method | Responsibility |
|---|---|---|
| Line input | `Forth.feed_line` | Route Forth input or collect a Python block. |
| Token input | `Forth.feed_tokens` | Buffer multiline input until its delimiters arrive. |
| Dispatch | `Forth.run_tokens` | Interpret tokens or send them to the compiler. |
| Compilation | `Forth._compile` | Dispatch a token to operand, storage, control or call handling. |
| Invocation | `Forth._invoke` | Supply parsed operands and call the selected `Word`. |
| Definition call | `Forth._call` | Run a compiled body with a fresh local mapping. |
| Python block | `Forth._compile_python` | Compile a named block and attach source locations to runtime errors. |
| Managed save | `Forth._save` | Validate and publish selected source-backed definitions. |

## Terminal and command-line embedding

Subclass `Forth` to set `program`, `cli_notes` or `protected_libraries`.
Add absolute startup-file paths to `protected_libraries` when managed saves
must not overwrite them. Use `main(MyForth)` for the standard command line.
Use `cli_session(MyForth, argv)` when the host needs PyForth startup and error
handling but supplies input or decides whether to enter the REPL.

`Terminal` is a mixin. A host must provide these members before calling
`repl`; subclasses of `Forth` already provide them.

| Host member | Purpose |
|---|---|
| `prompt_template()` | Return the unexpanded prompt string. |
| `stack`, `status` | Supply values used by prompt fields. |
| `pop()`, `_stack_text()` | Apply a style or format the status-bar stack. |
| `_paused`, `compiling`, `pending_tokens`, `py_lines` | Report continued input; use `None` when no Python block is open. |
| `_all_word_names()` | Supply Forth completion names. |
| `feed_line(line)` | Execute or accumulate one line. |
| `_cancel_input()`, `_reset()` | Cancel incomplete input or clear state after an execution failure. |

Before the first prompt, set `status_enabled = True`, `_bar_row = None` and
`_midline = _reading = False`. `Terminal` updates these fields while drawing
and reading input. Terminal prompt formatting remains separate from dictionary
lookup.

## PFSH subclass hooks

Ordinary word extensions do not need these hooks. They describe the internal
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
| `_out(text)`, `_err(text)` | Write output or diagnostics in order; normal output honors redirection. |
| `_prepare_terminal()`, `_setup_readline()` | Initialize the base terminal and line editor before shell customization. |
| `_completion_options(text)` | Supply Forth completions for fallback or merging. |
| `_read_line_input()` | Read one prompt line before shell routing begins. |
| `_shell(command, **options)` | Run a child shell and update command status. |
| `_capture()` | Use the core stack capture operation when shell capture does not apply. |

`_Jobs` receives `_out` and `lend_display` callbacks. It returns an exit code,
a negative signal number, or 128 plus a stop signal. Foreground commands set
`$?`; background launch sets it to zero and stores the job number in `$!`.
`WAIT` and `FG` also push their result. `Shell._child_changed` refreshes jobs
only while `_reading` is true; foreground waits own child collection during
command execution.
