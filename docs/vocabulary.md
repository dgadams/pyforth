# PyForth and PFSH 2.3.1 vocabulary

With the bundled configuration, **PyForth has 264 names**. **PFSH has 288**, including every PyForth name. Personal configuration can add or replace words.

Run `python3 pfsh.py` for PFSH. Use `words-in shell` there to list its additions. Use `[defined] cd .` in either interpreter to check the current session.

The [PDF reference](pyforth-reference.pdf) gives stack effects and examples. The page numbers below refer to that manual.

## PFSH only (24)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `$!` | `-- id` | Most recently assigned job number, initially zero | 76 |
| `bg` | `id --` | Resume a job in the background (POSIX) | 77 |
| `capture` | `argv -- text status` | Capture stdout, keeping final newlines | 75 |
| `cd` | `path --` | Change directory and update PWD and OLDPWD | 74 |
| `dirs` | `-- list` | Current directory, then saved paths newest first | 74 |
| `env` | `-- dict` | Copy the current environment | 75 |
| `fg` | `id -- status` | Resume a job in the foreground and wait (POSIX) | 77 |
| `glob` | `pattern -- list` | Return sorted matching paths, expanding ~ | 74 |
| `history` | `-- list` | Input history, oldest first, or [] if unavailable | 75 |
| `history-clear` | `--` | Clear readline history for this session | 75 |
| `jobs` | `--` | Print tracked jobs and their current states | 76 |
| `kill` | `id --` | Request termination of a job group with TERM (POSIX) | 77 |
| `pid` | `-- n` | Process ID of this interpreter | 76 |
| `pipe` | `stages -- status` | Run argument lists as a native pipeline | 75 |
| `pipe&` | `stages -- id` | Start a background pipeline (POSIX) | 76 |
| `pipe>` | `stages -- text status` | Capture the final stage as UTF-8 text | 75 |
| `popd` | `--` | Return to the most recently saved directory | 74 |
| `pushd` | `path --` | Change directory and save the previous directory | 74 |
| `pwd` | `--` | Print the current directory and a newline | 74 |
| `run` | `argv -- status` | Run a program with literal string arguments | 75 |
| `signal` | `id name --` | Send a named signal to a job group (POSIX) | 77 |
| `spawn` | `argv -- id` | Start a background process (POSIX) | 76 |
| `wait` | `id -- status` | Wait for a job to stop or finish (POSIX) | 76 |
| `which` | `name -- path` | Find an executable on PATH or return "" | 74 |

## Both programs / built into pyforth.py (229)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `!` | `val addr --` | Store into a variable | 33 |
| `!=` | `a b -- f` | Not equal | 25 |
| `$?` | `-- n` | Exit status of the last shell command | 58 |
| `'` | `-- xt` | Push execution token of &lt;word&gt; | 39 |
| `(` | `--` | Comment up to ) | 60 |
| `()` | `-- tuple` | Push an empty tuple | 44 |
| `(bye)` | `n --` | Exit with status n | 40 |
| `*` | `a b -- a*b` | Multiply or repeat | 22 |
| `**` | `a b -- a**b` | Power | 23 |
| `*/` | `a b c -- a*b//c` | Scale | 23 |
| `*/mod` | `a b c -- rem quot` | Scale with remainder | 23 |
| `+` | `a b -- a+b` | Add or concatenate | 22 |
| `+!` | `n addr --` | Increment a variable by n | 33 |
| `+loop` | `step --` | Step the index and repeat | 35 |
| `-` | `a b -- a-b` | Subtract | 22 |
| `.` | `x --` | Pop and print item followed by a space | 50 |
| `."` | `--` | Print the text up to " | 50 |
| `.(` | `--` | Print text up to ): .( hi) | 50 |
| `.r` | `x width --` | Print right-aligned in the current base | 50 |
| `.s` | `--` | Non-destructively display stack contents | 19 |
| `/` | `a b -- a/b` | Divide, float result | 22 |
| `//` | `a b -- q` | Floor division | 22 |
| `/mod` | `a b -- rem quot` | Floor division with remainder | 22 |
| `2swap` | `a b c d -- c d a b` | Exchange the top two pairs | 17 |
| `:` | `--` | Start a named definition: : name ... ; | 32 |
| `:noname` | `-- xt` | Start an anonymous definition | 32 |
| `:}` | `--` | End a list of locals | 34 |
| `;` | `--` | End a definition | 32 |
| `;py` | `--` | End and run a py: block (has stack, push, pop, vars) | 61 |
| `<` | `a b -- f` | Less than | 25 |
| `<=` | `a b -- f` | Less or equal | 25 |
| `==` | `a b -- f` | Equal | 25 |
| `>` | `a b -- f` | Greater than | 25 |
| `>=` | `a b -- f` | Greater or equal | 25 |
| `>r` | `a --` | Move top item onto return stack | 19 |
| `>string` | `xt -- str` | Run xt and capture standard output as text | 39 |
| `?` | `addr --` | Fetch and print a variable | 33 |
| `?dup` | `x -- x x \| 0` | Duplicate only if true | 19 |
| `@` | `addr -- val` | Fetch a variable | 33 |
| `[` | `--` | Pause compilation to interpret source | 21 |
| `[']` | `-- xt` | Compile execution token of &lt;word&gt; inside : ... ; | 39 |
| `[]` | `-- list` | Push a new empty Python list | 44 |
| `[defined]` | `"name" -- flag` | Test whether a word is defined at compile time or interpretation | 60 |
| `[undefined]` | `"name" -- flag` | Inverse of [DEFINED] | 60 |
| `\` | `--` | Comment to end of line | 60 |
| `]` | `--` | Resume the current definition after [ | 21 |
| `abort` | `--` | Throw -1 | 39 |
| `abort"` | `flag --` | If true, throw -2 with a message: abort" msg" | 40 |
| `abs` | `n -- \|n\|` | Absolute value | 23 |
| `accept` | `-- s` | Read a line of input | 51 |
| `again` | `--` | Repeat forever | 37 |
| `and` | `a b -- f` | Logical and | 26 |
| `append` | `list x -- list` | Add x to the end of the list | 44 |
| `append-file` | `text path --` | Append text to a UTF-8 file | 53 |
| `arg` | `n -- s` | Argument n, or an empty string; 0 is the program | 57 |
| `argc` | `-- n` | Argument count, including the program name | 57 |
| `assert` | `flag --` | Throw -256 if the flag is false | 40 |
| `base` | `-- addr` | Address of the numeric base (2 through 36) | 28 |
| `base-to` | `s base -- n` | Parse an integer in the given base | 28 |
| `begin` | `--` | Start an until, again or while/repeat loop | 37 |
| `binary` | `--` | Set numeric base to 2 | 28 |
| `bl` | `-- 32` | Code of a space | 50 |
| `bye` | `--` | Restore terminal and exit pyforth | 59 |
| `case` | `x --` | case ... of ... endof ... endcase | 37 |
| `catch` | `xt -- 0 \| code` | Run xt and trap errors | 39 |
| `ceil` | `x -- n` | Round up | 29 |
| `char` | `-- n` | Code of the next character | 60 |
| `clear` | `... --` | Empty the data stack | 19 |
| `close-file` | `file -- ior` | Close a file | 54 |
| `constant` | `x --` | Define constant: &lt;val&gt; constant &lt;name&gt; | 32 |
| `contains?` | `s part -- flag` | Test for a substring, case sensitive | 43 |
| `continue` | `--` | Skip to the next iteration; in +LOOP push the step first | 36 |
| `copy` | `collection -- copy` | Make a shallow copy of a list or dictionary | 45 |
| `cos` | `rad -- r` | Cosine | 30 |
| `count` | `list x -- n` | Count matching items | 45 |
| `cr` | `--` | Print a newline | 50 |
| `create-file` | `path fam -- file ior` | Create or truncate a UTF-8 text file | 53 |
| `cwd` | `-- path` | Current working directory | 55 |
| `decimal` | `--` | Set numeric base to 10 | 28 |
| `defer` | `--` | Declare a forward word; it throws until IS: defer &lt;name&gt; | 33 |
| `delete` | `collection key -- collection` | Delete a key or list index in place | 46 |
| `depth` | `-- n` | Push current stack item count | 19 |
| `dict` | `pairs -- dict` | Convert key/value pairs to a dictionary | 45 |
| `dir-exists?` | `path -- flag` | True if path is a directory | 55 |
| `do` | `limit start --` | Loop toward limit, excluding it; equal bounds skip | 35 |
| `drop` | `a --` | Discard top stack item | 17 |
| `dup` | `a -- a a` | Duplicate top stack item | 17 |
| `e` | `-- x` | Euler's number | 30 |
| `each` | `list xt --` | Run xt for side effects on each item in list | 47 |
| `ecr` | `--` | Newline on standard error | 51 |
| `else` | `--` | Alternative branch of IF | 35 |
| `emit` | `n --` | Print character for Unicode code point n | 50 |
| `endcase` | `--` | End of CASE | 38 |
| `endfor` | `--` | End a FOR loop | 36 |
| `endof` | `--` | End an OF branch | 38 |
| `ends-with?` | `s suffix -- flag` | Check string suffix | 43 |
| `epoch` | `-- ms` | Current Unix time in integer milliseconds | 56 |
| `etype` | `x --` | Print to standard error | 51 |
| `evaluate` | `s --` | Run a string as Forth | 61 |
| `execute` | `xt --` | Invoke execution token on top of stack | 39 |
| `exit` | `--` | Return from the current word | 38 |
| `extend` | `list iterable -- list` | Extend list in place | 44 |
| `file-exists?` | `path -- flag` | True if path is a regular file | 55 |
| `file-size` | `path -- n` | File size in bytes | 55 |
| `filter` | `list xt -- list2` | Keep items where xt leaves truthy value | 48 |
| `float` | `x -- r` | Convert to float | 29 |
| `floor` | `x -- n` | Round down | 29 |
| `for` | `iterable --` | Push each item and run FOR ... ENDFOR | 36 |
| `format` | `args tmpl -- s` | Format tmpl using Python str.format | 43 |
| `get` | `seq key -- val` | Fetch key/index from dict, list, or str | 41 |
| `get-default` | `dict key default -- value` | Look up a key with a fallback | 46 |
| `getenv` | `name -- s` | Environment variable, or an empty string | 57 |
| `help` | `--` | Show stack effect &amp; docs: help &lt;word&gt; | 60 |
| `hex` | `--` | Set numeric base to 16 | 28 |
| `i` | `-- n` | Current loop index (zero based for FOR) | 36 |
| `if` | `f --` | if ... else ... then | 35 |
| `immediate` | `--` | Run the last named definition at compile time | 21 |
| `in?` | `seq item -- flag` | Push True if item is in seq | 27 |
| `include` | `path --` | Load and execute a Forth file | 55 |
| `index` | `list x -- index` | Find the first matching item | 45 |
| `insert` | `list index x -- list` | Insert x at index in place | 44 |
| `int` | `x -- n` | Convert to integer | 29 |
| `invert` | `a -- f` | Logical not | 26 |
| `is` | `xt --` | Bind execution token to deferred word: &lt;xt&gt; is &lt;name&gt; | 33 |
| `items` | `dict -- list` | Dictionary key/value pairs as tuples | 46 |
| `j` | `-- n` | Outer loop index | 36 |
| `join` | `list sep -- s` | Join list items into string with sep | 42 |
| `key` | `-- n` | Wait for one keypress | 52 |
| `keys` | `dict -- list` | Dictionary keys in insertion order | 46 |
| `leave` | `--` | Exit the current loop | 36 |
| `len` | `seq -- n` | Length | 41 |
| `list` | `iterable -- list` | Convert an iterable to a list | 45 |
| `literal` | `x --` | Compile a value for later use (run time -- x) | 21 |
| `ln` | `x -- r` | Natural log | 30 |
| `loop` | `--` | Add 1 to the index and repeat | 35 |
| `lower` | `s -- s2` | Convert string to lowercase | 42 |
| `lshift` | `n u -- n2` | Shift n left by u bits | 30 |
| `map` | `list xt -- list2` | Apply xt to each item in list | 47 |
| `marker` | `--` | Create rollback checkpoint: marker &lt;name&gt; | 33 |
| `max` | `a b -- max` | Larger of two items | 24 |
| `min` | `a b -- min` | Smaller of two items | 24 |
| `mod` | `a b -- r` | Remainder | 22 |
| `mono-ms` | `-- ms` | Monotonic milliseconds for elapsed timing | 56 |
| `ms` | `n --` | Wait n milliseconds | 56 |
| `negate` | `n -- -n` | Change sign | 23 |
| `next-arg` | `-- s` | Remove and return argument 1, or an empty string | 57 |
| `nl` | `-- s` | Push a newline string | 41 |
| `octal` | `--` | Set numeric base to 8 | 28 |
| `of` | `x --` | Run branch if x equals the selector | 37 |
| `open-file` | `path fam -- file ior` | Open an existing UTF-8 text file | 53 |
| `or` | `a b -- f` | Logical or | 26 |
| `over` | `a b -- a b a` | Copy second item to top | 17 |
| `page` | `--` | Clear terminal screen and reset cursor to top | 52 |
| `path-join` | `dir name -- path` | Join filesystem path components | 54 |
| `pi` | `-- x` | Pi | 30 |
| `pick` | `... u -- ... x` | Copy item u, zero is the top | 18 |
| `pop` | `list index -- x` | Remove and return the item at index | 45 |
| `prompt` | `-- text` | Read the prompt template. Set with TO PROMPT | 52 |
| `py-call` | `a1..an n fn -- [res]` | Call Python function with n args | 61 |
| `py-eval` | `expr -- val` | Evaluate Python expression string | 62 |
| `py:` | `--` | Start a Python block; end it with ;py on its own line | 61 |
| `r/o` | `-- fam` | Read-only file access mode | 54 |
| `r/w` | `-- fam` | Read/write file access mode | 54 |
| `r>` | `-- a` | Move top item from return stack to data stack | 19 |
| `r@` | `-- a` | Copy top of return stack to data stack | 20 |
| `range` | `end start -- list` | Push list(range(start, end)) | 47 |
| `range-step` | `start stop step -- list` | Push a range with the given step | 47 |
| `read-file` | `path -- text` | Read a whole file | 53 |
| `read-line` | `file -- s flag ior` | Read a line without its terminator; flag is false at EOF | 54 |
| `recurse` | `--` | Call the word being defined | 34 |
| `reduce` | `list initial xt -- result` | Fold left using xt | 48 |
| `remove` | `list x -- list` | Remove the first matching item in place | 44 |
| `repeat` | `--` | End of BEGIN ... WHILE | 37 |
| `replace` | `s old new -- s2` | Replace occurrences of old with new | 42 |
| `require` | `path --` | Include a file only once | 55 |
| `reverse` | `seq -- seq2` | Reversed copy of a list or string | 47 |
| `roll` | `... u -- ...` | Move item u to top, zero is the top | 18 |
| `rot` | `a b c -- b c a` | Rotate top three items | 17 |
| `round` | `x -- n` | Round, ties to even | 29 |
| `rshift` | `n u -- n2` | Shift n right by u bits | 31 |
| `s"` | `-- s` | Push a string, same as "text" | 41 |
| `see` | `--` | Decompile word definition: see &lt;word&gt; | 60 |
| `set` | `seq val key -- seq` | Set key/index on dict or list | 46 |
| `setenv` | `value name --` | Set an environment variable | 57 |
| `sh>` | `command -- text` | Run a shell command and capture its output | 58 |
| `sin` | `rad -- r` | Sine | 29 |
| `slice` | `seq i j -- sub` | Slice seq[i:j] | 41 |
| `sort` | `list -- list2` | Sorted copy | 47 |
| `sort-by` | `seq xt -- list` | Stable sorted copy using xt ( item -- key ) | 47 |
| `space` | `--` | Print one space | 51 |
| `spaces` | `n --` | Print n spaces | 51 |
| `split` | `s sep -- list` | Split string s by separator sep | 41 |
| `sqrt` | `x -- r` | Square root | 29 |
| `starts-with?` | `s prefix -- flag` | Check string prefix | 42 |
| `state` | `-- flag` | True while compiling, false when interpreting | 21 |
| `status-off` | `--` | Disable bottom stack status bar | 59 |
| `status-on` | `--` | Enable inverted bottom stack status bar | 59 |
| `str` | `x -- s` | Convert to string | 41 |
| `strip` | `s -- s2` | Strip leading and trailing whitespace | 42 |
| `style` | `name --` | Apply a terminal style. Use "reset" to finish | 52 |
| `swap` | `a b -- b a` | Swap top two items | 17 |
| `synonym` | `--` | Alias an existing word: synonym &lt;new&gt; &lt;old&gt; | 34 |
| `system` | `cmd -- code` | Run shell command and push exit code | 58 |
| `tan` | `rad -- r` | Tangent | 30 |
| `then` | `--` | End of IF | 35 |
| `throw` | `n --` | Raise error n unless n is 0 | 39 |
| `time&date` | `-- sec min hour day month year` | Current local time and date | 56 |
| `to` | `x --` | Update value: &lt;new&gt; to &lt;name&gt; | 32 |
| `to-base` | `n base -- s` | Format an integer in the given base | 28 |
| `tuple` | `iterable -- tuple` | Convert an iterable to a tuple | 45 |
| `type` | `s --` | Print string without trailing space | 51 |
| `typeof` | `x --` | Print Python type name of top item | 52 |
| `unsetenv` | `name --` | Remove an environment variable | 58 |
| `until` | `f --` | Repeat until true | 37 |
| `update` | `dict other -- dict` | Update a dictionary in place | 46 |
| `upper` | `s -- s2` | Convert string to uppercase | 42 |
| `value` | `x --` | Define mutable value: &lt;val&gt; value &lt;name&gt; | 32 |
| `values` | `dict -- list` | Dictionary values in insertion order | 46 |
| `variable` | `--` | Declare variable initialized to 0: variable &lt;name&gt; | 32 |
| `w/o` | `-- fam` | Write-only file access mode | 54 |
| `while` | `f --` | Continue the loop while true | 37 |
| `words` | `--` | List all dictionary words in columns | 61 |
| `words-in` | `--` | List words in a category: words-in &lt;category&gt; | 61 |
| `words-like` | `--` | Print words matching substring: words-like &lt;pat&gt; | 61 |
| `write-file` | `text path --` | Replace a file | 53 |
| `write-line` | `s file -- ior` | Write a line and newline | 54 |
| `xor` | `a b -- x` | Bitwise exclusive or | 26 |
| `{:` | `... --` | Name local values in a definition | 34 |
| `{}` | `-- dict` | Push a new empty Python dict | 44 |

## Both programs / stdlib.fs (29)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `-rot` | `a b c -- c a b` | Move the top item below the next two | 17 |
| `0!=` | `n -- flag` | True if n is not zero | 26 |
| `0==` | `n -- flag` | True if n equals zero | 25 |
| `1+` | `n -- n+1` | Add one | 23 |
| `1-` | `n -- n-1` | Subtract one | 23 |
| `2drop` | `a b --` | Discard top pair of items | 18 |
| `2dup` | `a b -- a b a b` | Duplicate top pair of items | 18 |
| `2over` | `a b c d -- a b c d a b` | Copy the second pair to the top | 18 |
| `append-line` | `x path --` | Append a value and a newline to a text file | 53 |
| `args` | `-- list` | Return script arguments as a list, excluding the program name | 57 |
| `between?` | `n lo hi -- flag` | True if lo &lt;= n &lt;= hi | 27 |
| `date` | `-- s` | Return the local date as YYYY-MM-DD | 56 |
| `die` | `message --` | Print a message to standard error and exit with status 1 | 58 |
| `first` | `seq -- x` | Get the first element of a sequence | 48 |
| `getenv-or` | `name default -- value` | Use the default when an environment variable is unset or empty | 57 |
| `last` | `seq -- x` | Get the last element of a sequence | 48 |
| `lines` | `str -- list` | Split a string at line boundaries | 42 |
| `nip` | `a b -- b` | Drop second item | 18 |
| `partition` | `seq xt -- yes no` | Split by predicate ( item -- flag ), matches first. Preserve order in both lists. | 48 |
| `phi` | `-- x` | Golden ratio constant | 30 |
| `println` | `x --` | Print a value followed by a newline | 51 |
| `read-lines` | `path -- list` | Read a text file into a list of lines | 53 |
| `sh` | `cmd$ --` | Run a shell command and discard its exit code | 58 |
| `sh?` | `cmd$ -- ok?` | Run a shell command and return true for exit code zero | 58 |
| `skip` | `seq n -- seq2` | Skip the first n elements | 49 |
| `sum` | `list -- total` | Add the numbers in a list | 48 |
| `take` | `seq n -- seq2` | Take the first n elements | 48 |
| `time` | `-- s` | Return the local time as HH:MM:SS | 56 |
| `tuck` | `a b -- b a b` | Copy top item below second item | 18 |

## Both programs / pyforth.fs (6)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `0<>` | `n -- flag` | Alias for 0!= | 26 |
| `0=` | `n -- flag` | Alias for 0== | 26 |
| `break` | `--` | Alias for leave | 36 |
| `cls` | `... --` | Clear the screen and empty the data stack | 52 |
| `endif` | `--` | Alias for then | 35 |
| `q` | `--` | Alias for bye | 59 |

## Optional in either program (32)

Run `"extras.fs" require` from the distribution directory. These words are absent from both default sessions.

`acos` `all?` `any?` `array` `asin` `atan` `atan2` `average` `clamp` `cube` `deg>rad` `empty?` `enum` `enumerate` `even?` `exp` `find` `flatten` `gcd` `hypot` `isqrt` `lcm` `log10` `merged` `odd?` `prod` `rad>deg` `rest` `sq` `unique` `within` `zip`
