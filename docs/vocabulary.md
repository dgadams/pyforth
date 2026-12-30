# PyForth and PFSH 2.1.0 vocabulary

With the bundled configuration, **PyForth has 259 names**. **PFSH has 283**, including every PyForth name. Personal configuration can add or replace words.

Run `python3 pfsh.py` for PFSH. Use `words-in shell` there to list its additions. Use `[defined] cd .` in either interpreter to check the current session.

The [PDF reference](pyforth-reference.pdf) gives stack effects and examples. The page numbers below refer to that manual.

## PFSH only (24)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `$!` | `-- id` | Most recently assigned job number, initially zero | 69 |
| `bg` | `id --` | Resume a job in the background (POSIX) | 70 |
| `capture` | `argv -- text status` | Capture stdout, keeping final newlines | 68 |
| `cd` | `path --` | Change directory and update PWD and OLDPWD | 67 |
| `dirs` | `-- list` | Current directory, then saved paths newest first | 67 |
| `env` | `-- dict` | Copy the current environment | 68 |
| `fg` | `id -- status` | Resume a job in the foreground and wait (POSIX) | 70 |
| `glob` | `pattern -- list` | Return sorted matching paths, expanding ~ | 67 |
| `history` | `-- list` | Input history, oldest first, or [] if unavailable | 68 |
| `history-clear` | `--` | Clear readline history for this session | 68 |
| `jobs` | `--` | Print tracked jobs and their current states | 69 |
| `kill` | `id --` | Request termination of a job group with TERM (POSIX) | 70 |
| `pid` | `-- n` | Process ID of this interpreter | 69 |
| `pipe` | `stages -- status` | Run argument lists as a native pipeline | 68 |
| `pipe&` | `stages -- id` | Start a background pipeline (POSIX) | 69 |
| `pipe>` | `stages -- text status` | Capture the final stage as UTF-8 text | 68 |
| `popd` | `--` | Return to the most recently saved directory | 67 |
| `pushd` | `path --` | Change directory and save the previous directory | 67 |
| `pwd` | `--` | Print the current directory and a newline | 67 |
| `run` | `argv -- status` | Run a program with literal string arguments | 68 |
| `signal` | `id name --` | Send a named signal to a job group (POSIX) | 70 |
| `spawn` | `argv -- id` | Start a background process (POSIX) | 69 |
| `wait` | `id -- status` | Wait for a job to stop or finish (POSIX) | 69 |
| `which` | `name -- path` | Find an executable on PATH or return "" | 67 |

## Both programs / built into pyforth.py (223)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `!` | `val addr --` | Store into a variable | 37 |
| `!=` | `a b -- f` | Not equal | 29 |
| `$?` | `-- n` | Exit status of the last shell command | 62 |
| `'` | `-- xt` | Push execution token of &lt;word&gt; | 43 |
| `(` | `--` | Comment up to ) | 64 |
| `()` | `-- tuple` | Push an empty tuple | 48 |
| `(bye)` | `n --` | Exit with status n | 44 |
| `*` | `a b -- a*b` | Multiply or repeat | 26 |
| `**` | `a b -- a**b` | Power | 27 |
| `*/` | `a b c -- a*b//c` | Scale | 27 |
| `*/mod` | `a b c -- rem quot` | Scale with remainder | 27 |
| `+` | `a b -- a+b` | Add or concatenate | 26 |
| `+!` | `n addr --` | Increment a variable by n | 37 |
| `+loop` | `step --` | Step the index and repeat | 39 |
| `-` | `a b -- a-b` | Subtract | 26 |
| `.` | `x --` | Pop and print item followed by a space | 54 |
| `."` | `--` | Print the text up to " | 54 |
| `.(` | `--` | Print text up to ): .( hi) | 54 |
| `.r` | `x width --` | Print right-aligned in the current base | 54 |
| `.s` | `--` | Non-destructively display stack contents | 24 |
| `/` | `a b -- a/b` | Divide, float result | 26 |
| `//` | `a b -- q` | Floor division | 26 |
| `/mod` | `a b -- rem quot` | Floor division with remainder | 26 |
| `2swap` | `a b c d -- c d a b` | Exchange the top two pairs | 22 |
| `:` | `--` | Start a named definition: : name ... ; | 36 |
| `:noname` | `-- xt` | Start an anonymous definition | 36 |
| `:}` | `--` | End a list of locals | 38 |
| `;` | `--` | End a definition | 36 |
| `;py` | `--` | End and run a py: block (has stack, push, pop, vars) | 65 |
| `<` | `a b -- f` | Less than | 29 |
| `<=` | `a b -- f` | Less or equal | 29 |
| `==` | `a b -- f` | Equal | 29 |
| `>` | `a b -- f` | Greater than | 29 |
| `>=` | `a b -- f` | Greater or equal | 29 |
| `>r` | `a --` | Move top item onto return stack | 24 |
| `>string` | `xt -- str` | Run xt and capture standard output as text | 43 |
| `?` | `addr --` | Fetch and print a variable | 37 |
| `?dup` | `x -- x x \| 0` | Duplicate only if true | 24 |
| `@` | `addr -- val` | Fetch a variable | 37 |
| `[']` | `-- xt` | Compile execution token of &lt;word&gt; inside : ... ; | 43 |
| `[]` | `-- list` | Push a new empty Python list | 48 |
| `[defined]` | `"name" -- flag` | Test whether a word is defined at compile time or interpretation | 64 |
| `[undefined]` | `"name" -- flag` | Inverse of [DEFINED] | 64 |
| `\` | `--` | Comment to end of line | 64 |
| `abort` | `--` | Throw -1 | 43 |
| `abort"` | `flag --` | If true, throw -2 with a message: abort" msg" | 44 |
| `abs` | `n -- \|n\|` | Absolute value | 27 |
| `accept` | `-- s` | Read a line of input | 55 |
| `again` | `--` | Repeat forever | 41 |
| `and` | `a b -- f` | Logical and | 30 |
| `append` | `list x -- list` | Add x to the end of the list | 48 |
| `append-file` | `text path --` | Append text to a UTF-8 file | 57 |
| `arg` | `n -- s` | Argument n, or an empty string; 0 is the program | 61 |
| `argc` | `-- n` | Argument count, including the program name | 61 |
| `assert` | `flag --` | Throw -256 if the flag is false | 44 |
| `base` | `-- addr` | Address of the numeric base (2 through 36) | 32 |
| `base-to` | `s base -- n` | Parse an integer in the given base | 32 |
| `begin` | `--` | Start an until, again or while/repeat loop | 41 |
| `binary` | `--` | Set numeric base to 2 | 32 |
| `bl` | `-- 32` | Code of a space | 54 |
| `bye` | `--` | Restore terminal and exit pyforth | 63 |
| `case` | `x --` | case ... of ... endof ... endcase | 41 |
| `catch` | `xt -- 0 \| code` | Run xt and trap errors | 43 |
| `ceil` | `x -- n` | Round up | 33 |
| `char` | `-- n` | Code of the next character | 64 |
| `clear` | `... --` | Empty the data stack | 24 |
| `close-file` | `file -- ior` | Close a file | 58 |
| `constant` | `x --` | Define constant: &lt;val&gt; constant &lt;name&gt; | 36 |
| `contains?` | `s part -- flag` | Test for a substring, case sensitive | 47 |
| `continue` | `--` | Skip to the next iteration; in +LOOP push the step first | 40 |
| `copy` | `collection -- copy` | Make a shallow copy of a list or dictionary | 49 |
| `cos` | `rad -- r` | Cosine | 34 |
| `count` | `list x -- n` | Count matching items | 49 |
| `cr` | `--` | Print a newline | 54 |
| `create-file` | `path fam -- file ior` | Create or truncate a UTF-8 text file | 57 |
| `cwd` | `-- path` | Current working directory | 59 |
| `decimal` | `--` | Set numeric base to 10 | 32 |
| `defer` | `--` | Declare a forward word; it throws until IS: defer &lt;name&gt; | 37 |
| `delete` | `collection key -- collection` | Delete a key or list index in place | 50 |
| `depth` | `-- n` | Push current stack item count | 24 |
| `dict` | `pairs -- dict` | Convert key/value pairs to a dictionary | 49 |
| `dir-exists?` | `path -- flag` | True if path is a directory | 59 |
| `do` | `limit start --` | Loop toward limit, excluding it; equal bounds skip | 39 |
| `drop` | `a --` | Discard top stack item | 22 |
| `dup` | `a -- a a` | Duplicate top stack item | 22 |
| `e` | `-- x` | Euler's number | 34 |
| `each` | `list xt --` | Run xt for side effects on each item in list | 51 |
| `ecr` | `--` | Newline on standard error | 55 |
| `else` | `--` | Alternative branch of IF | 39 |
| `emit` | `n --` | Print character for Unicode code point n | 54 |
| `endcase` | `--` | End of CASE | 42 |
| `endfor` | `--` | End a FOR loop | 40 |
| `endof` | `--` | End an OF branch | 42 |
| `ends-with?` | `s suffix -- flag` | Check string suffix | 47 |
| `epoch` | `-- ms` | Current Unix time in integer milliseconds | 60 |
| `etype` | `x --` | Print to standard error | 55 |
| `evaluate` | `s --` | Run a string as Forth | 65 |
| `execute` | `xt --` | Invoke execution token on top of stack | 43 |
| `exit` | `--` | Return from the current word | 42 |
| `extend` | `list iterable -- list` | Extend list in place | 48 |
| `file-exists?` | `path -- flag` | True if path is a regular file | 59 |
| `file-size` | `path -- n` | File size in bytes | 59 |
| `filter` | `list xt -- list2` | Keep items where xt leaves truthy value | 52 |
| `float` | `x -- r` | Convert to float | 33 |
| `floor` | `x -- n` | Round down | 33 |
| `for` | `iterable --` | Push each item and run FOR ... ENDFOR | 40 |
| `format` | `args tmpl -- s` | Format tmpl using Python str.format | 47 |
| `get` | `seq key -- val` | Fetch key/index from dict, list, or str | 45 |
| `get-default` | `dict key default -- value` | Look up a key with a fallback | 50 |
| `getenv` | `name -- s` | Environment variable, or an empty string | 61 |
| `help` | `--` | Show stack effect &amp; docs: help &lt;word&gt; | 64 |
| `hex` | `--` | Set numeric base to 16 | 32 |
| `i` | `-- n` | Current loop index (zero based for FOR) | 40 |
| `if` | `f --` | if ... else ... then | 39 |
| `in?` | `seq item -- flag` | Push True if item is in seq | 31 |
| `include` | `path --` | Load and execute a Forth file | 59 |
| `index` | `list x -- index` | Find the first matching item | 49 |
| `insert` | `list index x -- list` | Insert x at index in place | 48 |
| `int` | `x -- n` | Convert to integer | 33 |
| `invert` | `a -- f` | Logical not | 30 |
| `is` | `xt --` | Bind execution token to deferred word: &lt;xt&gt; is &lt;name&gt; | 37 |
| `items` | `dict -- list` | Dictionary key/value pairs as tuples | 50 |
| `j` | `-- n` | Outer loop index | 40 |
| `join` | `list sep -- s` | Join list items into string with sep | 46 |
| `key` | `-- n` | Wait for one keypress | 56 |
| `keys` | `dict -- list` | Dictionary keys in insertion order | 50 |
| `leave` | `--` | Exit the current loop | 40 |
| `len` | `seq -- n` | Length | 45 |
| `list` | `iterable -- list` | Convert an iterable to a list | 49 |
| `ln` | `x -- r` | Natural log | 34 |
| `loop` | `--` | Add 1 to the index and repeat | 39 |
| `lower` | `s -- s2` | Convert string to lowercase | 46 |
| `lshift` | `n u -- n2` | Shift n left by u bits | 34 |
| `map` | `list xt -- list2` | Apply xt to each item in list | 51 |
| `marker` | `--` | Create rollback checkpoint: marker &lt;name&gt; | 37 |
| `max` | `a b -- max` | Larger of two items | 28 |
| `min` | `a b -- min` | Smaller of two items | 28 |
| `mod` | `a b -- r` | Remainder | 26 |
| `mono-ms` | `-- ms` | Monotonic milliseconds for elapsed timing | 60 |
| `ms` | `n --` | Wait n milliseconds | 60 |
| `negate` | `n -- -n` | Change sign | 27 |
| `next-arg` | `-- s` | Remove and return argument 1, or an empty string | 61 |
| `nl` | `-- s` | Push a newline string | 45 |
| `octal` | `--` | Set numeric base to 8 | 32 |
| `of` | `x --` | Run branch if x equals the selector | 41 |
| `open-file` | `path fam -- file ior` | Open an existing UTF-8 text file | 57 |
| `or` | `a b -- f` | Logical or | 30 |
| `over` | `a b -- a b a` | Copy second item to top | 22 |
| `page` | `--` | Clear terminal screen and reset cursor to top | 56 |
| `path-join` | `dir name -- path` | Join filesystem path components | 58 |
| `pi` | `-- x` | Pi | 34 |
| `pick` | `... u -- ... x` | Copy item u, zero is the top | 23 |
| `pop` | `list index -- x` | Remove and return the item at index | 49 |
| `prompt` | `-- text` | Read the prompt template. Set with TO PROMPT | 56 |
| `py-call` | `a1..an n fn -- [res]` | Call Python function with n args | 65 |
| `py-eval` | `expr -- val` | Evaluate Python expression string | 66 |
| `py:` | `--` | Start a Python block; end it with ;py on its own line | 65 |
| `r/o` | `-- fam` | Read-only file access mode | 58 |
| `r/w` | `-- fam` | Read/write file access mode | 58 |
| `r>` | `-- a` | Move top item from return stack to data stack | 24 |
| `r@` | `-- a` | Copy top of return stack to data stack | 25 |
| `range` | `end start -- list` | Push list(range(start, end)) | 51 |
| `range-step` | `start stop step -- list` | Push a range with the given step | 51 |
| `read-file` | `path -- text` | Read a whole file | 57 |
| `read-line` | `file -- s flag ior` | Read a line without its terminator; flag is false at EOF | 58 |
| `recurse` | `--` | Call the word being defined | 38 |
| `reduce` | `list initial xt -- result` | Fold left using xt | 52 |
| `remove` | `list x -- list` | Remove the first matching item in place | 48 |
| `repeat` | `--` | End of BEGIN ... WHILE | 41 |
| `replace` | `s old new -- s2` | Replace occurrences of old with new | 46 |
| `require` | `path --` | Include a file only once | 59 |
| `reverse` | `seq -- seq2` | Reversed copy of a list or string | 51 |
| `roll` | `... u -- ...` | Move item u to top, zero is the top | 23 |
| `rot` | `a b c -- b c a` | Rotate top three items | 22 |
| `round` | `x -- n` | Round, ties to even | 33 |
| `rshift` | `n u -- n2` | Shift n right by u bits | 35 |
| `s"` | `-- s` | Push a string, same as "text" | 45 |
| `see` | `--` | Decompile word definition: see &lt;word&gt; | 64 |
| `set` | `seq val key -- seq` | Set key/index on dict or list | 50 |
| `setenv` | `value name --` | Set an environment variable | 61 |
| `sh>` | `command -- text` | Run a shell command and capture its output | 62 |
| `sin` | `rad -- r` | Sine | 33 |
| `slice` | `seq i j -- sub` | Slice seq[i:j] | 45 |
| `sort` | `list -- list2` | Sorted copy | 51 |
| `sort-by` | `seq xt -- list` | Stable sorted copy using xt ( item -- key ) | 51 |
| `space` | `--` | Print one space | 55 |
| `spaces` | `n --` | Print n spaces | 55 |
| `split` | `s sep -- list` | Split string s by separator sep | 45 |
| `sqrt` | `x -- r` | Square root | 33 |
| `starts-with?` | `s prefix -- flag` | Check string prefix | 46 |
| `status-off` | `--` | Disable bottom stack status bar | 63 |
| `status-on` | `--` | Enable inverted bottom stack status bar | 63 |
| `str` | `x -- s` | Convert to string | 45 |
| `strip` | `s -- s2` | Strip leading and trailing whitespace | 46 |
| `swap` | `a b -- b a` | Swap top two items | 22 |
| `synonym` | `--` | Alias an existing word: synonym &lt;new&gt; &lt;old&gt; | 38 |
| `system` | `cmd -- code` | Run shell command and push exit code | 62 |
| `tan` | `rad -- r` | Tangent | 34 |
| `then` | `--` | End of IF | 39 |
| `throw` | `n --` | Raise error n unless n is 0 | 43 |
| `time&date` | `-- sec min hour day month year` | Current local time and date | 60 |
| `to` | `x --` | Update value: &lt;new&gt; to &lt;name&gt; | 36 |
| `to-base` | `n base -- s` | Format an integer in the given base | 32 |
| `tuple` | `iterable -- tuple` | Convert an iterable to a tuple | 49 |
| `type` | `s --` | Print string without trailing space | 55 |
| `typeof` | `x --` | Print Python type name of top item | 56 |
| `unsetenv` | `name --` | Remove an environment variable | 62 |
| `until` | `f --` | Repeat until true | 41 |
| `update` | `dict other -- dict` | Update a dictionary in place | 50 |
| `upper` | `s -- s2` | Convert string to uppercase | 46 |
| `value` | `x --` | Define mutable value: &lt;val&gt; value &lt;name&gt; | 36 |
| `values` | `dict -- list` | Dictionary values in insertion order | 50 |
| `variable` | `--` | Declare variable initialized to 0: variable &lt;name&gt; | 36 |
| `w/o` | `-- fam` | Write-only file access mode | 58 |
| `while` | `f --` | Continue the loop while true | 41 |
| `words` | `--` | List all dictionary words in columns | 65 |
| `words-in` | `--` | List words in a category: words-in &lt;category&gt; | 65 |
| `words-like` | `--` | Print words matching substring: words-like &lt;pat&gt; | 65 |
| `write-file` | `text path --` | Replace a file | 57 |
| `write-line` | `s file -- ior` | Write a line and newline | 58 |
| `xor` | `a b -- x` | Bitwise exclusive or | 30 |
| `{:` | `... --` | Name local values in a definition | 38 |
| `{}` | `-- dict` | Push a new empty Python dict | 48 |

## Both programs / stdlib.fs (29)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `-rot` | `a b c -- c a b` | Move the top item below the next two | 22 |
| `0!=` | `n -- flag` | True if n is not zero | 30 |
| `0==` | `n -- flag` | True if n equals zero | 29 |
| `1+` | `n -- n+1` | Add one | 27 |
| `1-` | `n -- n-1` | Subtract one | 27 |
| `2drop` | `a b --` | Discard top pair of items | 23 |
| `2dup` | `a b -- a b a b` | Duplicate top pair of items | 23 |
| `2over` | `a b c d -- a b c d a b` | Copy the second pair to the top | 23 |
| `append-line` | `x path --` | Append a value and a newline to a text file | 57 |
| `args` | `-- list` | Return script arguments as a list, excluding the program name | 61 |
| `between?` | `n lo hi -- flag` | True if lo &lt;= n &lt;= hi | 31 |
| `date` | `-- s` | Return the local date as YYYY-MM-DD | 60 |
| `die` | `message --` | Print a message to standard error and exit with status 1 | 62 |
| `first` | `seq -- x` | Get the first element of a sequence | 52 |
| `getenv-or` | `name default -- value` | Use the default when an environment variable is unset or empty | 61 |
| `last` | `seq -- x` | Get the last element of a sequence | 52 |
| `lines` | `str -- list` | Split a string at line boundaries | 46 |
| `nip` | `a b -- b` | Drop second item | 23 |
| `partition` | `seq xt -- yes no` | Split by predicate ( item -- flag ), matches first. Preserve order in both lists. | 52 |
| `phi` | `-- x` | Golden ratio constant | 34 |
| `println` | `x --` | Print a value followed by a newline | 55 |
| `read-lines` | `path -- list` | Read a text file into a list of lines | 57 |
| `sh` | `cmd$ --` | Run a shell command and discard its exit code | 62 |
| `sh?` | `cmd$ -- ok?` | Run a shell command and return true for exit code zero | 62 |
| `skip` | `seq n -- seq2` | Skip the first n elements | 53 |
| `sum` | `list -- total` | Add the numbers in a list | 52 |
| `take` | `seq n -- seq2` | Take the first n elements | 52 |
| `time` | `-- s` | Return the local time as HH:MM:SS | 60 |
| `tuck` | `a b -- b a b` | Copy top item below second item | 23 |

## Both programs / pyforth.conf aliases (7)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `0<>` | `n -- flag` | Alias for 0!= | 30 |
| `0=` | `n -- flag` | Alias for 0== | 30 |
| `break` | `--` | Alias for leave | 40 |
| `cls` | `--` | Alias for page | 56 |
| `endif` | `--` | Alias for then | 39 |
| `q` | `--` | Alias for bye | 63 |
| `quit` | `--` | Alias for bye | 63 |

## Optional in either program (32)

Run `"extras.fs" require` from the distribution directory. These words are absent from both default sessions.

`acos` `all?` `any?` `array` `asin` `atan` `atan2` `average` `clamp` `cube` `deg>rad` `empty?` `enum` `enumerate` `even?` `exp` `find` `flatten` `gcd` `hypot` `isqrt` `lcm` `log10` `merged` `odd?` `prod` `rad>deg` `rest` `sq` `unique` `within` `zip`
