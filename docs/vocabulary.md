# PyForth and PFSH 2.2.0 vocabulary

With the bundled configuration, **PyForth has 259 names**. **PFSH has 283**, including every PyForth name. Personal configuration can add or replace words.

Run `python3 pfsh.py` for PFSH. Use `words-in shell` there to list its additions. Use `[defined] cd .` in either interpreter to check the current session.

The [PDF reference](pyforth-reference.pdf) gives stack effects and examples. The page numbers below refer to that manual.

## PFSH only (24)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `$!` | `-- id` | Most recently assigned job number, initially zero | 70 |
| `bg` | `id --` | Resume a job in the background (POSIX) | 71 |
| `capture` | `argv -- text status` | Capture stdout, keeping final newlines | 69 |
| `cd` | `path --` | Change directory and update PWD and OLDPWD | 68 |
| `dirs` | `-- list` | Current directory, then saved paths newest first | 68 |
| `env` | `-- dict` | Copy the current environment | 69 |
| `fg` | `id -- status` | Resume a job in the foreground and wait (POSIX) | 71 |
| `glob` | `pattern -- list` | Return sorted matching paths, expanding ~ | 68 |
| `history` | `-- list` | Input history, oldest first, or [] if unavailable | 69 |
| `history-clear` | `--` | Clear readline history for this session | 69 |
| `jobs` | `--` | Print tracked jobs and their current states | 70 |
| `kill` | `id --` | Request termination of a job group with TERM (POSIX) | 71 |
| `pid` | `-- n` | Process ID of this interpreter | 70 |
| `pipe` | `stages -- status` | Run argument lists as a native pipeline | 69 |
| `pipe&` | `stages -- id` | Start a background pipeline (POSIX) | 70 |
| `pipe>` | `stages -- text status` | Capture the final stage as UTF-8 text | 69 |
| `popd` | `--` | Return to the most recently saved directory | 68 |
| `pushd` | `path --` | Change directory and save the previous directory | 68 |
| `pwd` | `--` | Print the current directory and a newline | 68 |
| `run` | `argv -- status` | Run a program with literal string arguments | 69 |
| `signal` | `id name --` | Send a named signal to a job group (POSIX) | 71 |
| `spawn` | `argv -- id` | Start a background process (POSIX) | 70 |
| `wait` | `id -- status` | Wait for a job to stop or finish (POSIX) | 70 |
| `which` | `name -- path` | Find an executable on PATH or return "" | 68 |

## Both programs / built into pyforth.py (223)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `!` | `val addr --` | Store into a variable | 27 |
| `!=` | `a b -- f` | Not equal | 19 |
| `$?` | `-- n` | Exit status of the last shell command | 52 |
| `'` | `-- xt` | Push execution token of &lt;word&gt; | 33 |
| `(` | `--` | Comment up to ) | 54 |
| `()` | `-- tuple` | Push an empty tuple | 38 |
| `(bye)` | `n --` | Exit with status n | 34 |
| `*` | `a b -- a*b` | Multiply or repeat | 16 |
| `**` | `a b -- a**b` | Power | 17 |
| `*/` | `a b c -- a*b//c` | Scale | 17 |
| `*/mod` | `a b c -- rem quot` | Scale with remainder | 17 |
| `+` | `a b -- a+b` | Add or concatenate | 16 |
| `+!` | `n addr --` | Increment a variable by n | 27 |
| `+loop` | `step --` | Step the index and repeat | 29 |
| `-` | `a b -- a-b` | Subtract | 16 |
| `.` | `x --` | Pop and print item followed by a space | 44 |
| `."` | `--` | Print the text up to " | 44 |
| `.(` | `--` | Print text up to ): .( hi) | 44 |
| `.r` | `x width --` | Print right-aligned in the current base | 44 |
| `.s` | `--` | Non-destructively display stack contents | 14 |
| `/` | `a b -- a/b` | Divide, float result | 16 |
| `//` | `a b -- q` | Floor division | 16 |
| `/mod` | `a b -- rem quot` | Floor division with remainder | 16 |
| `2swap` | `a b c d -- c d a b` | Exchange the top two pairs | 12 |
| `:` | `--` | Start a named definition: : name ... ; | 26 |
| `:noname` | `-- xt` | Start an anonymous definition | 26 |
| `:}` | `--` | End a list of locals | 28 |
| `;` | `--` | End a definition | 26 |
| `;py` | `--` | End and run a py: block (has stack, push, pop, vars) | 55 |
| `<` | `a b -- f` | Less than | 19 |
| `<=` | `a b -- f` | Less or equal | 19 |
| `==` | `a b -- f` | Equal | 19 |
| `>` | `a b -- f` | Greater than | 19 |
| `>=` | `a b -- f` | Greater or equal | 19 |
| `>r` | `a --` | Move top item onto return stack | 14 |
| `>string` | `xt -- str` | Run xt and capture standard output as text | 33 |
| `?` | `addr --` | Fetch and print a variable | 27 |
| `?dup` | `x -- x x \| 0` | Duplicate only if true | 14 |
| `@` | `addr -- val` | Fetch a variable | 27 |
| `[']` | `-- xt` | Compile execution token of &lt;word&gt; inside : ... ; | 33 |
| `[]` | `-- list` | Push a new empty Python list | 38 |
| `[defined]` | `"name" -- flag` | Test whether a word is defined at compile time or interpretation | 54 |
| `[undefined]` | `"name" -- flag` | Inverse of [DEFINED] | 54 |
| `\` | `--` | Comment to end of line | 54 |
| `abort` | `--` | Throw -1 | 33 |
| `abort"` | `flag --` | If true, throw -2 with a message: abort" msg" | 34 |
| `abs` | `n -- \|n\|` | Absolute value | 17 |
| `accept` | `-- s` | Read a line of input | 45 |
| `again` | `--` | Repeat forever | 31 |
| `and` | `a b -- f` | Logical and | 20 |
| `append` | `list x -- list` | Add x to the end of the list | 38 |
| `append-file` | `text path --` | Append text to a UTF-8 file | 47 |
| `arg` | `n -- s` | Argument n, or an empty string; 0 is the program | 51 |
| `argc` | `-- n` | Argument count, including the program name | 51 |
| `assert` | `flag --` | Throw -256 if the flag is false | 34 |
| `base` | `-- addr` | Address of the numeric base (2 through 36) | 22 |
| `base-to` | `s base -- n` | Parse an integer in the given base | 22 |
| `begin` | `--` | Start an until, again or while/repeat loop | 31 |
| `binary` | `--` | Set numeric base to 2 | 22 |
| `bl` | `-- 32` | Code of a space | 44 |
| `bye` | `--` | Restore terminal and exit pyforth | 53 |
| `case` | `x --` | case ... of ... endof ... endcase | 31 |
| `catch` | `xt -- 0 \| code` | Run xt and trap errors | 33 |
| `ceil` | `x -- n` | Round up | 23 |
| `char` | `-- n` | Code of the next character | 54 |
| `clear` | `... --` | Empty the data stack | 14 |
| `close-file` | `file -- ior` | Close a file | 48 |
| `constant` | `x --` | Define constant: &lt;val&gt; constant &lt;name&gt; | 26 |
| `contains?` | `s part -- flag` | Test for a substring, case sensitive | 37 |
| `continue` | `--` | Skip to the next iteration; in +LOOP push the step first | 30 |
| `copy` | `collection -- copy` | Make a shallow copy of a list or dictionary | 39 |
| `cos` | `rad -- r` | Cosine | 24 |
| `count` | `list x -- n` | Count matching items | 39 |
| `cr` | `--` | Print a newline | 44 |
| `create-file` | `path fam -- file ior` | Create or truncate a UTF-8 text file | 47 |
| `cwd` | `-- path` | Current working directory | 49 |
| `decimal` | `--` | Set numeric base to 10 | 22 |
| `defer` | `--` | Declare a forward word; it throws until IS: defer &lt;name&gt; | 27 |
| `delete` | `collection key -- collection` | Delete a key or list index in place | 40 |
| `depth` | `-- n` | Push current stack item count | 14 |
| `dict` | `pairs -- dict` | Convert key/value pairs to a dictionary | 39 |
| `dir-exists?` | `path -- flag` | True if path is a directory | 49 |
| `do` | `limit start --` | Loop toward limit, excluding it; equal bounds skip | 29 |
| `drop` | `a --` | Discard top stack item | 12 |
| `dup` | `a -- a a` | Duplicate top stack item | 12 |
| `e` | `-- x` | Euler's number | 24 |
| `each` | `list xt --` | Run xt for side effects on each item in list | 41 |
| `ecr` | `--` | Newline on standard error | 45 |
| `else` | `--` | Alternative branch of IF | 29 |
| `emit` | `n --` | Print character for Unicode code point n | 44 |
| `endcase` | `--` | End of CASE | 32 |
| `endfor` | `--` | End a FOR loop | 30 |
| `endof` | `--` | End an OF branch | 32 |
| `ends-with?` | `s suffix -- flag` | Check string suffix | 37 |
| `epoch` | `-- ms` | Current Unix time in integer milliseconds | 50 |
| `etype` | `x --` | Print to standard error | 45 |
| `evaluate` | `s --` | Run a string as Forth | 55 |
| `execute` | `xt --` | Invoke execution token on top of stack | 33 |
| `exit` | `--` | Return from the current word | 32 |
| `extend` | `list iterable -- list` | Extend list in place | 38 |
| `file-exists?` | `path -- flag` | True if path is a regular file | 49 |
| `file-size` | `path -- n` | File size in bytes | 49 |
| `filter` | `list xt -- list2` | Keep items where xt leaves truthy value | 42 |
| `float` | `x -- r` | Convert to float | 23 |
| `floor` | `x -- n` | Round down | 23 |
| `for` | `iterable --` | Push each item and run FOR ... ENDFOR | 30 |
| `format` | `args tmpl -- s` | Format tmpl using Python str.format | 37 |
| `get` | `seq key -- val` | Fetch key/index from dict, list, or str | 35 |
| `get-default` | `dict key default -- value` | Look up a key with a fallback | 40 |
| `getenv` | `name -- s` | Environment variable, or an empty string | 51 |
| `help` | `--` | Show stack effect &amp; docs: help &lt;word&gt; | 54 |
| `hex` | `--` | Set numeric base to 16 | 22 |
| `i` | `-- n` | Current loop index (zero based for FOR) | 30 |
| `if` | `f --` | if ... else ... then | 29 |
| `in?` | `seq item -- flag` | Push True if item is in seq | 21 |
| `include` | `path --` | Load and execute a Forth file | 49 |
| `index` | `list x -- index` | Find the first matching item | 39 |
| `insert` | `list index x -- list` | Insert x at index in place | 38 |
| `int` | `x -- n` | Convert to integer | 23 |
| `invert` | `a -- f` | Logical not | 20 |
| `is` | `xt --` | Bind execution token to deferred word: &lt;xt&gt; is &lt;name&gt; | 27 |
| `items` | `dict -- list` | Dictionary key/value pairs as tuples | 40 |
| `j` | `-- n` | Outer loop index | 30 |
| `join` | `list sep -- s` | Join list items into string with sep | 36 |
| `key` | `-- n` | Wait for one keypress | 46 |
| `keys` | `dict -- list` | Dictionary keys in insertion order | 40 |
| `leave` | `--` | Exit the current loop | 30 |
| `len` | `seq -- n` | Length | 35 |
| `list` | `iterable -- list` | Convert an iterable to a list | 39 |
| `ln` | `x -- r` | Natural log | 24 |
| `loop` | `--` | Add 1 to the index and repeat | 29 |
| `lower` | `s -- s2` | Convert string to lowercase | 36 |
| `lshift` | `n u -- n2` | Shift n left by u bits | 24 |
| `map` | `list xt -- list2` | Apply xt to each item in list | 41 |
| `marker` | `--` | Create rollback checkpoint: marker &lt;name&gt; | 27 |
| `max` | `a b -- max` | Larger of two items | 18 |
| `min` | `a b -- min` | Smaller of two items | 18 |
| `mod` | `a b -- r` | Remainder | 16 |
| `mono-ms` | `-- ms` | Monotonic milliseconds for elapsed timing | 50 |
| `ms` | `n --` | Wait n milliseconds | 50 |
| `negate` | `n -- -n` | Change sign | 17 |
| `next-arg` | `-- s` | Remove and return argument 1, or an empty string | 51 |
| `nl` | `-- s` | Push a newline string | 35 |
| `octal` | `--` | Set numeric base to 8 | 22 |
| `of` | `x --` | Run branch if x equals the selector | 31 |
| `open-file` | `path fam -- file ior` | Open an existing UTF-8 text file | 47 |
| `or` | `a b -- f` | Logical or | 20 |
| `over` | `a b -- a b a` | Copy second item to top | 12 |
| `page` | `--` | Clear terminal screen and reset cursor to top | 46 |
| `path-join` | `dir name -- path` | Join filesystem path components | 48 |
| `pi` | `-- x` | Pi | 24 |
| `pick` | `... u -- ... x` | Copy item u, zero is the top | 13 |
| `pop` | `list index -- x` | Remove and return the item at index | 39 |
| `prompt` | `-- text` | Read the prompt template. Set with TO PROMPT | 46 |
| `py-call` | `a1..an n fn -- [res]` | Call Python function with n args | 55 |
| `py-eval` | `expr -- val` | Evaluate Python expression string | 56 |
| `py:` | `--` | Start a Python block; end it with ;py on its own line | 55 |
| `r/o` | `-- fam` | Read-only file access mode | 48 |
| `r/w` | `-- fam` | Read/write file access mode | 48 |
| `r>` | `-- a` | Move top item from return stack to data stack | 14 |
| `r@` | `-- a` | Copy top of return stack to data stack | 15 |
| `range` | `end start -- list` | Push list(range(start, end)) | 41 |
| `range-step` | `start stop step -- list` | Push a range with the given step | 41 |
| `read-file` | `path -- text` | Read a whole file | 47 |
| `read-line` | `file -- s flag ior` | Read a line without its terminator; flag is false at EOF | 48 |
| `recurse` | `--` | Call the word being defined | 28 |
| `reduce` | `list initial xt -- result` | Fold left using xt | 42 |
| `remove` | `list x -- list` | Remove the first matching item in place | 38 |
| `repeat` | `--` | End of BEGIN ... WHILE | 31 |
| `replace` | `s old new -- s2` | Replace occurrences of old with new | 36 |
| `require` | `path --` | Include a file only once | 49 |
| `reverse` | `seq -- seq2` | Reversed copy of a list or string | 41 |
| `roll` | `... u -- ...` | Move item u to top, zero is the top | 13 |
| `rot` | `a b c -- b c a` | Rotate top three items | 12 |
| `round` | `x -- n` | Round, ties to even | 23 |
| `rshift` | `n u -- n2` | Shift n right by u bits | 25 |
| `s"` | `-- s` | Push a string, same as "text" | 35 |
| `see` | `--` | Decompile word definition: see &lt;word&gt; | 54 |
| `set` | `seq val key -- seq` | Set key/index on dict or list | 40 |
| `setenv` | `value name --` | Set an environment variable | 51 |
| `sh>` | `command -- text` | Run a shell command and capture its output | 52 |
| `sin` | `rad -- r` | Sine | 23 |
| `slice` | `seq i j -- sub` | Slice seq[i:j] | 35 |
| `sort` | `list -- list2` | Sorted copy | 41 |
| `sort-by` | `seq xt -- list` | Stable sorted copy using xt ( item -- key ) | 41 |
| `space` | `--` | Print one space | 45 |
| `spaces` | `n --` | Print n spaces | 45 |
| `split` | `s sep -- list` | Split string s by separator sep | 35 |
| `sqrt` | `x -- r` | Square root | 23 |
| `starts-with?` | `s prefix -- flag` | Check string prefix | 36 |
| `status-off` | `--` | Disable bottom stack status bar | 53 |
| `status-on` | `--` | Enable inverted bottom stack status bar | 53 |
| `str` | `x -- s` | Convert to string | 35 |
| `strip` | `s -- s2` | Strip leading and trailing whitespace | 36 |
| `swap` | `a b -- b a` | Swap top two items | 12 |
| `synonym` | `--` | Alias an existing word: synonym &lt;new&gt; &lt;old&gt; | 28 |
| `system` | `cmd -- code` | Run shell command and push exit code | 52 |
| `tan` | `rad -- r` | Tangent | 24 |
| `then` | `--` | End of IF | 29 |
| `throw` | `n --` | Raise error n unless n is 0 | 33 |
| `time&date` | `-- sec min hour day month year` | Current local time and date | 50 |
| `to` | `x --` | Update value: &lt;new&gt; to &lt;name&gt; | 26 |
| `to-base` | `n base -- s` | Format an integer in the given base | 22 |
| `tuple` | `iterable -- tuple` | Convert an iterable to a tuple | 39 |
| `type` | `s --` | Print string without trailing space | 45 |
| `typeof` | `x --` | Print Python type name of top item | 46 |
| `unsetenv` | `name --` | Remove an environment variable | 52 |
| `until` | `f --` | Repeat until true | 31 |
| `update` | `dict other -- dict` | Update a dictionary in place | 40 |
| `upper` | `s -- s2` | Convert string to uppercase | 36 |
| `value` | `x --` | Define mutable value: &lt;val&gt; value &lt;name&gt; | 26 |
| `values` | `dict -- list` | Dictionary values in insertion order | 40 |
| `variable` | `--` | Declare variable initialized to 0: variable &lt;name&gt; | 26 |
| `w/o` | `-- fam` | Write-only file access mode | 48 |
| `while` | `f --` | Continue the loop while true | 31 |
| `words` | `--` | List all dictionary words in columns | 55 |
| `words-in` | `--` | List words in a category: words-in &lt;category&gt; | 55 |
| `words-like` | `--` | Print words matching substring: words-like &lt;pat&gt; | 55 |
| `write-file` | `text path --` | Replace a file | 47 |
| `write-line` | `s file -- ior` | Write a line and newline | 48 |
| `xor` | `a b -- x` | Bitwise exclusive or | 20 |
| `{:` | `... --` | Name local values in a definition | 28 |
| `{}` | `-- dict` | Push a new empty Python dict | 38 |

## Both programs / stdlib.fs (29)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `-rot` | `a b c -- c a b` | Move the top item below the next two | 12 |
| `0!=` | `n -- flag` | True if n is not zero | 20 |
| `0==` | `n -- flag` | True if n equals zero | 19 |
| `1+` | `n -- n+1` | Add one | 17 |
| `1-` | `n -- n-1` | Subtract one | 17 |
| `2drop` | `a b --` | Discard top pair of items | 13 |
| `2dup` | `a b -- a b a b` | Duplicate top pair of items | 13 |
| `2over` | `a b c d -- a b c d a b` | Copy the second pair to the top | 13 |
| `append-line` | `x path --` | Append a value and a newline to a text file | 47 |
| `args` | `-- list` | Return script arguments as a list, excluding the program name | 51 |
| `between?` | `n lo hi -- flag` | True if lo &lt;= n &lt;= hi | 21 |
| `date` | `-- s` | Return the local date as YYYY-MM-DD | 50 |
| `die` | `message --` | Print a message to standard error and exit with status 1 | 52 |
| `first` | `seq -- x` | Get the first element of a sequence | 42 |
| `getenv-or` | `name default -- value` | Use the default when an environment variable is unset or empty | 51 |
| `last` | `seq -- x` | Get the last element of a sequence | 42 |
| `lines` | `str -- list` | Split a string at line boundaries | 36 |
| `nip` | `a b -- b` | Drop second item | 13 |
| `partition` | `seq xt -- yes no` | Split by predicate ( item -- flag ), matches first. Preserve order in both lists. | 42 |
| `phi` | `-- x` | Golden ratio constant | 24 |
| `println` | `x --` | Print a value followed by a newline | 45 |
| `read-lines` | `path -- list` | Read a text file into a list of lines | 47 |
| `sh` | `cmd$ --` | Run a shell command and discard its exit code | 52 |
| `sh?` | `cmd$ -- ok?` | Run a shell command and return true for exit code zero | 52 |
| `skip` | `seq n -- seq2` | Skip the first n elements | 43 |
| `sum` | `list -- total` | Add the numbers in a list | 42 |
| `take` | `seq n -- seq2` | Take the first n elements | 42 |
| `time` | `-- s` | Return the local time as HH:MM:SS | 50 |
| `tuck` | `a b -- b a b` | Copy top item below second item | 13 |

## Both programs / pyforth.fs aliases (7)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `0<>` | `n -- flag` | Alias for 0!= | 20 |
| `0=` | `n -- flag` | Alias for 0== | 20 |
| `break` | `--` | Alias for leave | 30 |
| `cls` | `--` | Alias for page | 46 |
| `endif` | `--` | Alias for then | 29 |
| `q` | `--` | Alias for bye | 53 |
| `quit` | `--` | Alias for bye | 53 |

## Optional in either program (32)

Run `"extras.fs" require` from the distribution directory. These words are absent from both default sessions.

`acos` `all?` `any?` `array` `asin` `atan` `atan2` `average` `clamp` `cube` `deg>rad` `empty?` `enum` `enumerate` `even?` `exp` `find` `flatten` `gcd` `hypot` `isqrt` `lcm` `log10` `merged` `odd?` `prod` `rad>deg` `rest` `sq` `unique` `within` `zip`
