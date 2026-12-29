# Upgrading PyForth

## Moving to 0.16

`first` and `last` remain in `stdlib.fs`. The standalone interpreter now
includes `2swap`. Load `"extras.fs" require` after the library to use
`clamp`, `within`, `gcd`, `lcm`, `average` or `merged`.

| Previous spelling | Use in 0.16 |
| --- | --- |
| `2*`, `2/` | `2 *`, `2 //` |
| `0<`, `0>` | `0 <`, `0 >` |
| `' 0>` as a predicate | `:noname 0 > ;` |
| `shift-args` | `next-arg drop` |
| `unlines` | `nl join` |
| `unloop exit` | `exit` (loops clean up automatically) |
| `keys` | `list` (`keys` remains a configured synonym) |
| `tuple?` | For Python type checks, use `py:` with `push(isinstance(pop(), tuple))` |

A variable now pushes an address with its own identity. Redefining the
name gives the new variable separate storage. A compiled word or synonym
still sees the original storage. Embedded Python can use `vars["name"]`
for the current value. MARKER restores bindings and cell contents, but
changes made inside lists and other mutable objects persist.

Use `r/o open-file` to read. `create-file` accepts only `w/o` and `r/w`
and truncates the file. It rejects `r/o` before opening the path.

## Moving from 0.14

Use `==` and `!=` for comparisons and `0==` and `0!=` to test against zero.
The library adds `-rot`. The standalone script includes `q`
and `quit` as aliases for `bye`.

`push` is an alias for `append`. It adds an item to the end of a list
and leaves the list on the stack. `pop` removes an item at an index and
returns that item. Use `dup` to keep the modified list.

~~~forth
[] 10 push 20 push dup -1 pop .s   \ leaves [10] and 20
~~~

The following spellings come from `pyforth.conf`. Use the core spelling
when distributing a script with only `pyforth.py`.

| Configured alias | Core spelling |
| --- | --- |
| `endif` | `then` |
| `break` | `leave` |
| `??` | `.s` |
| `0=` | `0==` |
| `0<>` | `0!=` |
| `keys` | `list` |

Use `read-lines` for a list of lines or `read-file` (formerly `slurp-file`)
for the entire text. The library includes `phi`, `time` and `date`.

Use `slice` with an exclusive end index. For example, replace
`"abcdef" 2 3 substr` with `"abcdef" 2 5 slice`. For the last character
use `"abc" -1 get`.

Replace `?do`, `[char]` and `has-key?` with `do`, `char` and `in?`.

To restore optional helpers, run `"extras.fs" require` from the project
directory or put it after the library load in the bundled configuration.
It also provides `sq`, `cube`, `even?`, `odd?`, `deg>rad`, `rad>deg`,
`empty?`, `rest`, `sh`, `sh?`, and the Unix shell shortcuts `ls` and `pwd`.

Definitions now check control structures at `;`. Redefining a variable,
value or deferred word creates fresh storage. Previously compiled calls
still refer to the original definition. Use `to`, `!` or `is` to update
existing storage. The name `base` is reserved.
