# Upgrading PyForth

## Vocabulary changes

Keep `pyforth.conf` and `stdlib.fs` beside the interpreter for normal startup.
The library now defines `1+`, `1-`, `0==`, `0!=`, `nip`, `tuck`, `2dup` and
`2drop` in Forth. It still provides `phi`, `time` and `date`. Standalone
scripts can load `"stdlib.fs" require` explicitly. Use `append` and `bye`
without the configuration file.

The standard library now includes `sh` and `sh?`. Both run a shell command.
Use `sh` to discard the exit code or `sh?` to get a flag that is true on
success. The Unix shortcuts `ls` and `pwd` have been removed. Use
`"ls -lh" sh` and `"pwd" sh` on Unix.

The standard library also provides `append-line` to append text with a
newline and `getenv-or` to supply a default for an empty or missing
environment variable.

### Optional vocabulary

Eighteen previously available names now require `extras.fs`. Load it once
after the standard library. In a script, relative paths resolve from the
file containing the `require`.

~~~forth
"extras.fs" require
3 4 hypot . cr
"abc" 4 1 range zip . cr
~~~

| Words moved | Purpose |
| --- | --- |
| `asin`, `acos`, `atan`, `atan2` | Inverse trigonometry in radians. Use `y x atan2`. |
| `hypot`, `isqrt`, `exp`, `log10` | Two-dimensional length, integer square root, exponential and base-ten logarithm |
| `array`, `enum` | Define zero-filled lists and sequential constants |
| `zip`, `enumerate` | Pair elements or attach zero-based indices |
| `flatten`, `unique` | Flatten one level or keep first occurrences |
| `any?`, `all?`, `find` | Apply a predicate. `find` returns a value and flag, or `none false`. |
| `prod` | Multiply a sequence, starting at one |

See the [tested examples](content/extras-examples.txt) for each moved word.
Each line gives the word and its example separated by `|`. Replace `~NL~`
with a newline.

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
The library adds `-rot`. The configuration includes `q`
and `quit` as aliases for `bye`.

`push` is an alias for `append`. It adds an item to the end of a list
and leaves the list on the stack. `pop` removes an item at an index and
returns that item. Use `dup` to keep the modified list.

~~~forth
[] 10 push 20 push dup -1 pop .s   \ leaves [10] and 20
~~~

The following spellings come from `pyforth.conf`. Use the replacement
when distributing a script with only `pyforth.py`.

| Configured alias | Standalone replacement |
| --- | --- |
| `endif` | `then` |
| `break` | `leave` |
| `??` | `.s` |
| `0=` | `0 ==` |
| `0<>` | `0 !=` |
| `keys` | `list` |
| `push` | `append` |
| `q`, `quit` | `bye` |

Use `read-lines` for a list of lines or `read-file` (formerly `slurp-file`)
for the entire text. The library includes `phi`, `time` and `date`.

Use `slice` with an exclusive end index. For example, replace
`"abcdef" 2 3 substr` with `"abcdef" 2 5 slice`. For the last character
use `"abc" -1 get`.

Replace `?do`, `[char]` and `has-key?` with `do`, `char` and `in?`.

To restore optional helpers, run `"extras.fs" require` from the project
directory or put it after the library load in the bundled configuration.
It also provides `sq`, `cube`, `even?`, `odd?`, `deg>rad`, `rad>deg`,
`empty?` and `rest`.

Definitions now check control structures at `;`. Redefining a variable,
value or deferred word creates fresh storage. Previously compiled calls
still refer to the original definition. Use `to`, `!` or `is` to update
existing storage. The name `base` is reserved.
