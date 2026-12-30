# PyForth and PFSH 2.3.0 vocabulary

With the bundled configuration, **PyForth has 264 names**. **PFSH has 288**, including every PyForth name. Personal configuration can add or replace words.

Run `python3 pfsh.py` for PFSH. Use `words-in shell` there to list its additions. Use `[defined] cd .` in either interpreter to check the current session.

The [PDF reference](pyforth-reference.pdf) gives stack effects and examples. The page numbers below refer to that manual.

## PFSH only (24)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `$!` | `-- id` | Most recently assigned job number, initially zero | 74 |
| `bg` | `id --` | Resume a job in the background (POSIX) | 75 |
| `capture` | `argv -- text status` | Capture stdout, keeping final newlines | 73 |
| `cd` | `path --` | Change directory and update PWD and OLDPWD | 72 |
| `dirs` | `-- list` | Current directory, then saved paths newest first | 72 |
| `env` | `-- dict` | Copy the current environment | 73 |
| `fg` | `id -- status` | Resume a job in the foreground and wait (POSIX) | 75 |
| `glob` | `pattern -- list` | Return sorted matching paths, expanding ~ | 72 |
| `history` | `-- list` | Input history, oldest first, or [] if unavailable | 73 |
| `history-clear` | `--` | Clear readline history for this session | 73 |
| `jobs` | `--` | Print tracked jobs and their current states | 74 |
| `kill` | `id --` | Request termination of a job group with TERM (POSIX) | 75 |
| `pid` | `-- n` | Process ID of this interpreter | 74 |
| `pipe` | `stages -- status` | Run argument lists as a native pipeline | 73 |
| `pipe&` | `stages -- id` | Start a background pipeline (POSIX) | 74 |
| `pipe>` | `stages -- text status` | Capture the final stage as UTF-8 text | 73 |
| `popd` | `--` | Return to the most recently saved directory | 72 |
| `pushd` | `path --` | Change directory and save the previous directory | 72 |
| `pwd` | `--` | Print the current directory and a newline | 72 |
| `run` | `argv -- status` | Run a program with literal string arguments | 73 |
| `signal` | `id name --` | Send a named signal to a job group (POSIX) | 75 |
| `spawn` | `argv -- id` | Start a background process (POSIX) | 74 |
| `wait` | `id -- status` | Wait for a job to stop or finish (POSIX) | 74 |
| `which` | `name -- path` | Find an executable on PATH or return "" | 72 |

## Both programs / built into pyforth.py (229)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `!` | `val addr --` | Store into a variable | 31 |
| `!=` | `a b -- f` | Not equal | 23 |
| `$?` | `-- n` | Exit status of the last shell command | 56 |
| `'` | `-- xt` | Push execution token of &lt;word&gt; | 37 |
| `(` | `--` | Comment up to ) | 58 |
| `()` | `-- tuple` | Push an empty tuple | 42 |
| `(bye)` | `n --` | Exit with status n | 38 |
| `*` | `a b -- a*b` | Multiply or repeat | 20 |
| `**` | `a b -- a**b` | Power | 21 |
| `*/` | `a b c -- a*b//c` | Scale | 21 |
| `*/mod` | `a b c -- rem quot` | Scale with remainder | 21 |
| `+` | `a b -- a+b` | Add or concatenate | 20 |
| `+!` | `n addr --` | Increment a variable by n | 31 |
| `+loop` | `step --` | Step the index and repeat | 33 |
| `-` | `a b -- a-b` | Subtract | 20 |
| `.` | `x --` | Pop and print item followed by a space | 48 |
| `."` | `--` | Print the text up to " | 48 |
| `.(` | `--` | Print text up to ): .( hi) | 48 |
| `.r` | `x width --` | Print right-aligned in the current base | 48 |
| `.s` | `--` | Non-destructively display stack contents | 17 |
| `/` | `a b -- a/b` | Divide, float result | 20 |
| `//` | `a b -- q` | Floor division | 20 |
| `/mod` | `a b -- rem quot` | Floor division with remainder | 20 |
| `2swap` | `a b c d -- c d a b` | Exchange the top two pairs | 15 |
| `:` | `--` | Start a named definition: : name ... ; | 30 |
| `:noname` | `-- xt` | Start an anonymous definition | 30 |
| `:}` | `--` | End a list of locals | 32 |
| `;` | `--` | End a definition | 30 |
| `;py` | `--` | End and run a py: block (has stack, push, pop, vars) | 59 |
| `<` | `a b -- f` | Less than | 23 |
| `<=` | `a b -- f` | Less or equal | 23 |
| `==` | `a b -- f` | Equal | 23 |
| `>` | `a b -- f` | Greater than | 23 |
| `>=` | `a b -- f` | Greater or equal | 23 |
| `>r` | `a --` | Move top item onto return stack | 17 |
| `>string` | `xt -- str` | Run xt and capture standard output as text | 37 |
| `?` | `addr --` | Fetch and print a variable | 31 |
| `?dup` | `x -- x x \| 0` | Duplicate only if true | 17 |
| `@` | `addr -- val` | Fetch a variable | 31 |
| `[` | `--` | Pause compilation to interpret source | 19 |
| `[']` | `-- xt` | Compile execution token of &lt;word&gt; inside : ... ; | 37 |
| `[]` | `-- list` | Push a new empty Python list | 42 |
| `[defined]` | `"name" -- flag` | Test whether a word is defined at compile time or interpretation | 58 |
| `[undefined]` | `"name" -- flag` | Inverse of [DEFINED] | 58 |
| `\` | `--` | Comment to end of line | 58 |
| `]` | `--` | Resume the current definition after [ | 19 |
| `abort` | `--` | Throw -1 | 37 |
| `abort"` | `flag --` | If true, throw -2 with a message: abort" msg" | 38 |
| `abs` | `n -- \|n\|` | Absolute value | 21 |
| `accept` | `-- s` | Read a line of input | 49 |
| `again` | `--` | Repeat forever | 35 |
| `and` | `a b -- f` | Logical and | 24 |
| `append` | `list x -- list` | Add x to the end of the list | 42 |
| `append-file` | `text path --` | Append text to a UTF-8 file | 51 |
| `arg` | `n -- s` | Argument n, or an empty string; 0 is the program | 55 |
| `argc` | `-- n` | Argument count, including the program name | 55 |
| `assert` | `flag --` | Throw -256 if the flag is false | 38 |
| `base` | `-- addr` | Address of the numeric base (2 through 36) | 26 |
| `base-to` | `s base -- n` | Parse an integer in the given base | 26 |
| `begin` | `--` | Start an until, again or while/repeat loop | 35 |
| `binary` | `--` | Set numeric base to 2 | 26 |
| `bl` | `-- 32` | Code of a space | 48 |
| `bye` | `--` | Restore terminal and exit pyforth | 57 |
| `case` | `x --` | case ... of ... endof ... endcase | 35 |
| `catch` | `xt -- 0 \| code` | Run xt and trap errors | 37 |
| `ceil` | `x -- n` | Round up | 27 |
| `char` | `-- n` | Code of the next character | 58 |
| `clear` | `... --` | Empty the data stack | 17 |
| `close-file` | `file -- ior` | Close a file | 52 |
| `constant` | `x --` | Define constant: &lt;val&gt; constant &lt;name&gt; | 30 |
| `contains?` | `s part -- flag` | Test for a substring, case sensitive | 41 |
| `continue` | `--` | Skip to the next iteration; in +LOOP push the step first | 34 |
| `copy` | `collection -- copy` | Make a shallow copy of a list or dictionary | 43 |
| `cos` | `rad -- r` | Cosine | 28 |
| `count` | `list x -- n` | Count matching items | 43 |
| `cr` | `--` | Print a newline | 48 |
| `create-file` | `path fam -- file ior` | Create or truncate a UTF-8 text file | 51 |
| `cwd` | `-- path` | Current working directory | 53 |
| `decimal` | `--` | Set numeric base to 10 | 26 |
| `defer` | `--` | Declare a forward word; it throws until IS: defer &lt;name&gt; | 31 |
| `delete` | `collection key -- collection` | Delete a key or list index in place | 44 |
| `depth` | `-- n` | Push current stack item count | 17 |
| `dict` | `pairs -- dict` | Convert key/value pairs to a dictionary | 43 |
| `dir-exists?` | `path -- flag` | True if path is a directory | 53 |
| `do` | `limit start --` | Loop toward limit, excluding it; equal bounds skip | 33 |
| `drop` | `a --` | Discard top stack item | 15 |
| `dup` | `a -- a a` | Duplicate top stack item | 15 |
| `e` | `-- x` | Euler's number | 28 |
| `each` | `list xt --` | Run xt for side effects on each item in list | 45 |
| `ecr` | `--` | Newline on standard error | 49 |
| `else` | `--` | Alternative branch of IF | 33 |
| `emit` | `n --` | Print character for Unicode code point n | 48 |
| `endcase` | `--` | End of CASE | 36 |
| `endfor` | `--` | End a FOR loop | 34 |
| `endof` | `--` | End an OF branch | 36 |
| `ends-with?` | `s suffix -- flag` | Check string suffix | 41 |
| `epoch` | `-- ms` | Current Unix time in integer milliseconds | 54 |
| `etype` | `x --` | Print to standard error | 49 |
| `evaluate` | `s --` | Run a string as Forth | 59 |
| `execute` | `xt --` | Invoke execution token on top of stack | 37 |
| `exit` | `--` | Return from the current word | 36 |
| `extend` | `list iterable -- list` | Extend list in place | 42 |
| `file-exists?` | `path -- flag` | True if path is a regular file | 53 |
| `file-size` | `path -- n` | File size in bytes | 53 |
| `filter` | `list xt -- list2` | Keep items where xt leaves truthy value | 46 |
| `float` | `x -- r` | Convert to float | 27 |
| `floor` | `x -- n` | Round down | 27 |
| `for` | `iterable --` | Push each item and run FOR ... ENDFOR | 34 |
| `format` | `args tmpl -- s` | Format tmpl using Python str.format | 41 |
| `get` | `seq key -- val` | Fetch key/index from dict, list, or str | 39 |
| `get-default` | `dict key default -- value` | Look up a key with a fallback | 44 |
| `getenv` | `name -- s` | Environment variable, or an empty string | 55 |
| `help` | `--` | Show stack effect &amp; docs: help &lt;word&gt; | 58 |
| `hex` | `--` | Set numeric base to 16 | 26 |
| `i` | `-- n` | Current loop index (zero based for FOR) | 34 |
| `if` | `f --` | if ... else ... then | 33 |
| `immediate` | `--` | Run the last named definition at compile time | 19 |
| `in?` | `seq item -- flag` | Push True if item is in seq | 25 |
| `include` | `path --` | Load and execute a Forth file | 53 |
| `index` | `list x -- index` | Find the first matching item | 43 |
| `insert` | `list index x -- list` | Insert x at index in place | 42 |
| `int` | `x -- n` | Convert to integer | 27 |
| `invert` | `a -- f` | Logical not | 24 |
| `is` | `xt --` | Bind execution token to deferred word: &lt;xt&gt; is &lt;name&gt; | 31 |
| `items` | `dict -- list` | Dictionary key/value pairs as tuples | 44 |
| `j` | `-- n` | Outer loop index | 34 |
| `join` | `list sep -- s` | Join list items into string with sep | 40 |
| `key` | `-- n` | Wait for one keypress | 50 |
| `keys` | `dict -- list` | Dictionary keys in insertion order | 44 |
| `leave` | `--` | Exit the current loop | 34 |
| `len` | `seq -- n` | Length | 39 |
| `list` | `iterable -- list` | Convert an iterable to a list | 43 |
| `literal` | `x --` | Compile a value for later use (run time -- x) | 19 |
| `ln` | `x -- r` | Natural log | 28 |
| `loop` | `--` | Add 1 to the index and repeat | 33 |
| `lower` | `s -- s2` | Convert string to lowercase | 40 |
| `lshift` | `n u -- n2` | Shift n left by u bits | 28 |
| `map` | `list xt -- list2` | Apply xt to each item in list | 45 |
| `marker` | `--` | Create rollback checkpoint: marker &lt;name&gt; | 31 |
| `max` | `a b -- max` | Larger of two items | 22 |
| `min` | `a b -- min` | Smaller of two items | 22 |
| `mod` | `a b -- r` | Remainder | 20 |
| `mono-ms` | `-- ms` | Monotonic milliseconds for elapsed timing | 54 |
| `ms` | `n --` | Wait n milliseconds | 54 |
| `negate` | `n -- -n` | Change sign | 21 |
| `next-arg` | `-- s` | Remove and return argument 1, or an empty string | 55 |
| `nl` | `-- s` | Push a newline string | 39 |
| `octal` | `--` | Set numeric base to 8 | 26 |
| `of` | `x --` | Run branch if x equals the selector | 35 |
| `open-file` | `path fam -- file ior` | Open an existing UTF-8 text file | 51 |
| `or` | `a b -- f` | Logical or | 24 |
| `over` | `a b -- a b a` | Copy second item to top | 15 |
| `page` | `--` | Clear terminal screen and reset cursor to top | 50 |
| `path-join` | `dir name -- path` | Join filesystem path components | 52 |
| `pi` | `-- x` | Pi | 28 |
| `pick` | `... u -- ... x` | Copy item u, zero is the top | 16 |
| `pop` | `list index -- x` | Remove and return the item at index | 43 |
| `prompt` | `-- text` | Read the prompt template. Set with TO PROMPT | 50 |
| `py-call` | `a1..an n fn -- [res]` | Call Python function with n args | 59 |
| `py-eval` | `expr -- val` | Evaluate Python expression string | 60 |
| `py:` | `--` | Start a Python block; end it with ;py on its own line | 59 |
| `r/o` | `-- fam` | Read-only file access mode | 52 |
| `r/w` | `-- fam` | Read/write file access mode | 52 |
| `r>` | `-- a` | Move top item from return stack to data stack | 17 |
| `r@` | `-- a` | Copy top of return stack to data stack | 18 |
| `range` | `end start -- list` | Push list(range(start, end)) | 45 |
| `range-step` | `start stop step -- list` | Push a range with the given step | 45 |
| `read-file` | `path -- text` | Read a whole file | 51 |
| `read-line` | `file -- s flag ior` | Read a line without its terminator; flag is false at EOF | 52 |
| `recurse` | `--` | Call the word being defined | 32 |
| `reduce` | `list initial xt -- result` | Fold left using xt | 46 |
| `remove` | `list x -- list` | Remove the first matching item in place | 42 |
| `repeat` | `--` | End of BEGIN ... WHILE | 35 |
| `replace` | `s old new -- s2` | Replace occurrences of old with new | 40 |
| `require` | `path --` | Include a file only once | 53 |
| `reverse` | `seq -- seq2` | Reversed copy of a list or string | 45 |
| `roll` | `... u -- ...` | Move item u to top, zero is the top | 16 |
| `rot` | `a b c -- b c a` | Rotate top three items | 15 |
| `round` | `x -- n` | Round, ties to even | 27 |
| `rshift` | `n u -- n2` | Shift n right by u bits | 29 |
| `s"` | `-- s` | Push a string, same as "text" | 39 |
| `see` | `--` | Decompile word definition: see &lt;word&gt; | 58 |
| `set` | `seq val key -- seq` | Set key/index on dict or list | 44 |
| `setenv` | `value name --` | Set an environment variable | 55 |
| `sh>` | `command -- text` | Run a shell command and capture its output | 56 |
| `sin` | `rad -- r` | Sine | 27 |
| `slice` | `seq i j -- sub` | Slice seq[i:j] | 39 |
| `sort` | `list -- list2` | Sorted copy | 45 |
| `sort-by` | `seq xt -- list` | Stable sorted copy using xt ( item -- key ) | 45 |
| `space` | `--` | Print one space | 49 |
| `spaces` | `n --` | Print n spaces | 49 |
| `split` | `s sep -- list` | Split string s by separator sep | 39 |
| `sqrt` | `x -- r` | Square root | 27 |
| `starts-with?` | `s prefix -- flag` | Check string prefix | 40 |
| `state` | `-- flag` | True while compiling, false when interpreting | 19 |
| `status-off` | `--` | Disable bottom stack status bar | 57 |
| `status-on` | `--` | Enable inverted bottom stack status bar | 57 |
| `str` | `x -- s` | Convert to string | 39 |
| `strip` | `s -- s2` | Strip leading and trailing whitespace | 40 |
| `style` | `name --` | Apply a terminal style. Use "reset" to finish | 50 |
| `swap` | `a b -- b a` | Swap top two items | 15 |
| `synonym` | `--` | Alias an existing word: synonym &lt;new&gt; &lt;old&gt; | 32 |
| `system` | `cmd -- code` | Run shell command and push exit code | 56 |
| `tan` | `rad -- r` | Tangent | 28 |
| `then` | `--` | End of IF | 33 |
| `throw` | `n --` | Raise error n unless n is 0 | 37 |
| `time&date` | `-- sec min hour day month year` | Current local time and date | 54 |
| `to` | `x --` | Update value: &lt;new&gt; to &lt;name&gt; | 30 |
| `to-base` | `n base -- s` | Format an integer in the given base | 26 |
| `tuple` | `iterable -- tuple` | Convert an iterable to a tuple | 43 |
| `type` | `s --` | Print string without trailing space | 49 |
| `typeof` | `x --` | Print Python type name of top item | 50 |
| `unsetenv` | `name --` | Remove an environment variable | 56 |
| `until` | `f --` | Repeat until true | 35 |
| `update` | `dict other -- dict` | Update a dictionary in place | 44 |
| `upper` | `s -- s2` | Convert string to uppercase | 40 |
| `value` | `x --` | Define mutable value: &lt;val&gt; value &lt;name&gt; | 30 |
| `values` | `dict -- list` | Dictionary values in insertion order | 44 |
| `variable` | `--` | Declare variable initialized to 0: variable &lt;name&gt; | 30 |
| `w/o` | `-- fam` | Write-only file access mode | 52 |
| `while` | `f --` | Continue the loop while true | 35 |
| `words` | `--` | List all dictionary words in columns | 59 |
| `words-in` | `--` | List words in a category: words-in &lt;category&gt; | 59 |
| `words-like` | `--` | Print words matching substring: words-like &lt;pat&gt; | 59 |
| `write-file` | `text path --` | Replace a file | 51 |
| `write-line` | `s file -- ior` | Write a line and newline | 52 |
| `xor` | `a b -- x` | Bitwise exclusive or | 24 |
| `{:` | `... --` | Name local values in a definition | 32 |
| `{}` | `-- dict` | Push a new empty Python dict | 42 |

## Both programs / stdlib.fs (29)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `-rot` | `a b c -- c a b` | Move the top item below the next two | 15 |
| `0!=` | `n -- flag` | True if n is not zero | 24 |
| `0==` | `n -- flag` | True if n equals zero | 23 |
| `1+` | `n -- n+1` | Add one | 21 |
| `1-` | `n -- n-1` | Subtract one | 21 |
| `2drop` | `a b --` | Discard top pair of items | 16 |
| `2dup` | `a b -- a b a b` | Duplicate top pair of items | 16 |
| `2over` | `a b c d -- a b c d a b` | Copy the second pair to the top | 16 |
| `append-line` | `x path --` | Append a value and a newline to a text file | 51 |
| `args` | `-- list` | Return script arguments as a list, excluding the program name | 55 |
| `between?` | `n lo hi -- flag` | True if lo &lt;= n &lt;= hi | 25 |
| `date` | `-- s` | Return the local date as YYYY-MM-DD | 54 |
| `die` | `message --` | Print a message to standard error and exit with status 1 | 56 |
| `first` | `seq -- x` | Get the first element of a sequence | 46 |
| `getenv-or` | `name default -- value` | Use the default when an environment variable is unset or empty | 55 |
| `last` | `seq -- x` | Get the last element of a sequence | 46 |
| `lines` | `str -- list` | Split a string at line boundaries | 40 |
| `nip` | `a b -- b` | Drop second item | 16 |
| `partition` | `seq xt -- yes no` | Split by predicate ( item -- flag ), matches first. Preserve order in both lists. | 46 |
| `phi` | `-- x` | Golden ratio constant | 28 |
| `println` | `x --` | Print a value followed by a newline | 49 |
| `read-lines` | `path -- list` | Read a text file into a list of lines | 51 |
| `sh` | `cmd$ --` | Run a shell command and discard its exit code | 56 |
| `sh?` | `cmd$ -- ok?` | Run a shell command and return true for exit code zero | 56 |
| `skip` | `seq n -- seq2` | Skip the first n elements | 47 |
| `sum` | `list -- total` | Add the numbers in a list | 46 |
| `take` | `seq n -- seq2` | Take the first n elements | 46 |
| `time` | `-- s` | Return the local time as HH:MM:SS | 54 |
| `tuck` | `a b -- b a b` | Copy top item below second item | 16 |

## Both programs / pyforth.fs (6)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `0<>` | `n -- flag` | Alias for 0!= | 24 |
| `0=` | `n -- flag` | Alias for 0== | 24 |
| `break` | `--` | Alias for leave | 34 |
| `cls` | `... --` | Clear the screen and empty the data stack | 50 |
| `endif` | `--` | Alias for then | 33 |
| `q` | `--` | Alias for bye | 57 |

## Optional in either program (32)

Run `"extras.fs" require` from the distribution directory. These words are absent from both default sessions.

`acos` `all?` `any?` `array` `asin` `atan` `atan2` `average` `clamp` `cube` `deg>rad` `empty?` `enum` `enumerate` `even?` `exp` `find` `flatten` `gcd` `hypot` `isqrt` `lcm` `log10` `merged` `odd?` `prod` `rad>deg` `rest` `sq` `unique` `within` `zip`
