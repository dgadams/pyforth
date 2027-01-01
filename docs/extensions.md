# Extending PyForth

## Extending PyForth

### Named Python words

Feed each line of a trusted block through `vm.feed_line` or use `load_file`.

A named header can include a documentation-only stack diagram, such as
`py: hypotenuse ( a b -- length )`. `help`, `see` and managed saves preserve
it; PyForth does not check the declared effect. The shorter `py: hypotenuse`
form remains valid.

```forth
py: hypotenuse ( a b -- length )
    import math
    b, a = pop(), pop()
    push(math.hypot(a, b))
;py
3 4 hypotenuse . cr
```

Bare `py:` runs at `;py` in the shared namespace. A named block compiles
once and runs only on a call. Each call copies the current namespace,
including `vm`, `stack`, `vars`, `push` and `pop`. Nested functions see the
same bindings. Assignments and imports stay local. Mutations, I/O and stack
effects survive errors. Python has full process privileges.

SAVE-WORD checks source without running it. Import packages explicitly,
including math and os. A session helper, a shadowed builtin or a conditional
import can prevent a save. Keep dictionary calls in a Forth wrapper so their
bindings can be checked. The conservative check can reject portable code and
cannot guarantee safety or availability on another machine. Use the existing
embedding API for compiler callbacks. Named blocks cannot be IMMEDIATE.

Use a Forth instance for embedded code. Subclass Forth when an extension
needs its own startup sequence or interactive behavior.

### Registering words

```python
from pyforth import Forth

vm = Forth()
word = vm.define('double', lambda: vm.push(2 * vm.pop()))
word.doc = '( n -- 2n ) Multiply by two'
word.origin = 'example'
vm.feed_line(': quadruple double double ;')
word = vm.lookup('quadruple')
word.doc = '( n -- 4n ) Multiply by four'
word.origin = 'example'
vm.word_groups['example'] = ('double', 'quadruple')

vm.feed_line('help quadruple words-in example')
vm.push(3)
vm.execute_word('quadruple')
assert vm.pop() == 12
```

A Python action takes no arguments. Use `load_file(path)` for a Forth library.
Attach documentation after loading the library and before loading personal
overrides. A synonym shares the original Word. A replacement has its own
metadata. Category tuples list names in display order for this interpreter.

Use `define_immediate(name, action)` for a compiler callback. During compilation,
`next_token()` consumes an operand, `compile_literal(value)` emits a value and
`compile_call(name)` binds a call to the current definition. A parsing word
requiring operands cannot be emitted with `compile_call`.

### Execution and terminal access

- Enter `with vm.private_stacks():` from idle interpreter mode. Run tokens on
  temporary data, return, loop and local stacks. On exit the interpreter
  cancels unfinished input and restores the original stacks and pending name.
  Dictionary, cell and external side effects persist. The caller checks results
  before leaving the block. This provides no security isolation.
- Use `with vm.lend_display():` around a foreground program. The terminal
  releases the status row and restores scrolling using the current size even
  on exceptions. Pass False for background work or unavailable terminal input.
- Set `program`, `cli_notes` and `protected_libraries` on a subclass. Extend the
  inherited tuple with absolute library paths. Use `main(MyForth)` for standard
  argument handling. For a separate command mode, `cli_session(MyForth, argv)`
  creates an interpreter with startup enabled and handles errors. The caller
  supplies input and decides whether to run a REPL. The defaults report
  errors with an Error prefix and exit quietly on broken pipes. PFSH command
  mode uses its own prefix and reports broken pipes as command errors.

### Terminal host requirements

`Terminal` is a mixin. A host supplies the following methods and state
before entering the REPL. Subclasses of `Forth` inherit them.

| Host member | How Terminal uses it |
|---|---|
| `prompt_template()` | Return the unexpanded prompt string. Forth reads the current PROMPT value and falls back to its default for a non-string or a replacement of another kind. Override this method to change the template. |
| `stack`, `status` | Read the stack length and last command status for prompt fields. |
| `pop()`, `_stack_text()` | Consume a style name or format the stack for the status bar. |
| `_paused`, `compiling`, `pending_tokens`, `py_lines` | Choose the input mode and continuation prompt. Use None for inactive Python input. |
| `_all_word_names()` | Supply candidates for Forth completion. |
| `feed_line(line)` | Execute or accumulate one input line. |
| `_cancel_input()`, `_reset()` | Cancel unfinished input on an interrupt at the prompt or reset after an execution error or interrupt. |

Initialize `status_enabled` to True, `_bar_row` to None, and `_midline` and
`_reading` to False. Terminal updates these fields during display and input.
The completer creates its own `_matches` cache on the first request.
Dictionary lookup stays in the host. Terminal expands placeholders and uses
the continuation prompt when a template omits the mode field.

### Private PyForth dependencies used by PFSH

These are subclass hooks and internal dependencies. Ordinary word extensions
can use the public methods above. The list includes calls through `super()`.

`Shell` passes two callbacks to `_Jobs`. Job listings use `_out(text)` so
redirection still applies. Foreground waits use `lend_display(foreground)`
to restore the display even when a wait fails.

`_Jobs` returns an exit code, a negative signal number or 128 plus the stop
signal. `Shell` sets `$?` for foreground pipelines and native commands.
The Forth words `wait` and `fg` also push that status. A background launch
sets `$?` to zero and makes the job number available through `$!`.

| Member | Contract |
|---|---|
| `_define(name, action, kind='builtin')` | Install a native built-in with built-in classification. |
| `_finish_startup()` | Record definitions, required paths and syntax aliases and reset the save checkpoint after startup. |
| `_take(count)` | Check depth before popping multiple arguments, deepest first. |
| `_word_defined(name)` | Check vocabulary including syntax and constants before routing commands. |
| `_all_word_names()` | Supply sorted dictionary and syntax names for suggestions. |
| `_mode()` | Identify the input state. Only INTERP permits top-level shell routing. |
| `_out(text)`, `_err(text)` | Write and flush normal output or diagnostics, preserving output order. |
| `_prepare_terminal()` | Delegate terminal initialization after setting interrupt handling. |
| `_setup_readline()` | Establish base editing and history before shell customization. |
| `_completion_options(text)` | Return Forth candidates for fallback or merging with shell candidates. |
| `_read_line_input()` | Read a line using the current prompt before interactive routing. |
| `_shell(command, **options)` | Delegate child-shell execution and update status. |
| `_capture()` | Fall back to the core stack operation for captured command output. |
| `_reading` | `Shell._child_changed` refreshes jobs only while waiting for input. It clears this flag during refresh to prevent reentry and restores it in `finally`. During execution the foreground wait owns child collection. |

The public `repl` and `feed_line` overrides also delegate to the base class.
