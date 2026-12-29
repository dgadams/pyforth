# PyForth and PFSH 2.0.0 vocabulary

With the bundled configuration, **PyForth has 259 names**. **PFSH has 283**, including every PyForth name. Personal configuration can add or replace words.

Run `python3 pfsh.py` for PFSH. Use `words-in shell` there to list its additions. Use `[defined] cd .` in either interpreter to check the current session.

The [PDF reference](pyforth-reference.pdf) gives stack effects and examples. The page numbers below refer to that manual.

## PFSH only (24)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `$!` | `-- id` | Most recently assigned job number, initially zero | 68 |
| `bg` | `id --` | Resume a job in the background (POSIX) | 69 |
| `capture` | `argv -- text status` | Capture stdout, keeping final newlines | 67 |
| `cd` | `path --` | Change directory and update PWD and OLDPWD | 66 |
| `dirs` | `-- list` | Current directory, then saved paths newest first | 66 |
| `env` | `-- dict` | Copy the current environment | 67 |
| `fg` | `id -- status` | Resume a job in the foreground and wait (POSIX) | 69 |
| `glob` | `pattern -- list` | Return sorted matching paths, expanding ~ | 66 |
| `history` | `-- list` | Input history, oldest first, or [] if unavailable | 67 |
| `history-clear` | `--` | Clear readline history for this session | 67 |
| `jobs` | `--` | Print tracked jobs and their current states | 68 |
| `kill` | `id --` | Request termination of a job group with TERM (POSIX) | 69 |
| `pid` | `-- n` | Process ID of this interpreter | 68 |
| `pipe` | `stages -- status` | Run argument lists as a native pipeline | 67 |
| `pipe&` | `stages -- id` | Start a background pipeline (POSIX) | 68 |
| `pipe>` | `stages -- text status` | Capture the final stage as UTF-8 text | 67 |
| `popd` | `--` | Return to the most recently saved directory | 66 |
| `pushd` | `path --` | Change directory and save the previous directory | 66 |
| `pwd` | `--` | Print the current directory and a newline | 66 |
| `run` | `argv -- status` | Run a program with literal string arguments | 67 |
| `signal` | `id name --` | Send a named signal to a job group (POSIX) | 69 |
| `spawn` | `argv -- id` | Start a background process (POSIX) | 68 |
| `wait` | `id -- status` | Wait for a job to stop or finish (POSIX) | 68 |
| `which` | `name -- path` | Find an executable on PATH or return "" | 66 |

## Both programs / built into pyforth.py (223)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `!` | `val addr --` | Store into a variable | 36 |
| `!=` | `a b -- f` | Not equal | 28 |
| `$?` | `-- n` | Exit status of the last shell command | 61 |
| `'` | `-- xt` | Push execution token of &lt;word&gt; | 42 |
| `(` | `--` | Comment up to ) | 63 |
| `()` | `-- tuple` | Push an empty tuple | 47 |
| `(bye)` | `n --` | Exit with status n | 43 |
| `*` | `a b -- a*b` | Multiply or repeat | 25 |
| `**` | `a b -- a**b` | Power | 26 |
| `*/` | `a b c -- a*b//c` | Scale | 26 |
| `*/mod` | `a b c -- rem quot` | Scale with remainder | 26 |
| `+` | `a b -- a+b` | Add or concatenate | 25 |
| `+!` | `n addr --` | Increment a variable by n | 36 |
| `+loop` | `step --` | Step the index and repeat | 38 |
| `-` | `a b -- a-b` | Subtract | 25 |
| `.` | `x --` | Pop and print item followed by a space | 53 |
| `."` | `--` | Print the text up to " | 53 |
| `.(` | `--` | Print text up to ): .( hi) | 53 |
| `.r` | `x width --` | Print right-aligned in the current base | 53 |
| `.s` | `--` | Non-destructively display stack contents | 23 |
| `/` | `a b -- a/b` | Divide, float result | 25 |
| `//` | `a b -- q` | Floor division | 25 |
| `/mod` | `a b -- rem quot` | Floor division with remainder | 25 |
| `2swap` | `a b c d -- c d a b` | Exchange the top two pairs | 21 |
| `:` | `--` | Start a named definition: : name ... ; | 35 |
| `:noname` | `-- xt` | Start an anonymous definition | 35 |
| `:}` | `--` | End a list of locals | 37 |
| `;` | `--` | End a definition | 35 |
| `;py` | `--` | End and run a py: block (has stack, push, pop, vars) | 64 |
| `<` | `a b -- f` | Less than | 28 |
| `<=` | `a b -- f` | Less or equal | 28 |
| `==` | `a b -- f` | Equal | 28 |
| `>` | `a b -- f` | Greater than | 28 |
| `>=` | `a b -- f` | Greater or equal | 28 |
| `>r` | `a --` | Move top item onto return stack | 23 |
| `>string` | `xt -- str` | Run xt and capture standard output as text | 42 |
| `?` | `addr --` | Fetch and print a variable | 36 |
| `?dup` | `x -- x x \| 0` | Duplicate only if true | 23 |
| `@` | `addr -- val` | Fetch a variable | 36 |
| `[']` | `-- xt` | Compile execution token of &lt;word&gt; inside : ... ; | 42 |
| `[]` | `-- list` | Push a new empty Python list | 47 |
| `[defined]` | `"name" -- flag` | Test whether a word is defined at compile time or interpretation | 63 |
| `[undefined]` | `"name" -- flag` | Inverse of [DEFINED] | 63 |
| `\` | `--` | Comment to end of line | 63 |
| `abort` | `--` | Throw -1 | 42 |
| `abort"` | `flag --` | If true, throw -2 with a message: abort" msg" | 43 |
| `abs` | `n -- \|n\|` | Absolute value | 26 |
| `accept` | `-- s` | Read a line of input | 54 |
| `again` | `--` | Repeat forever | 40 |
| `and` | `a b -- f` | Logical and | 29 |
| `append` | `list x -- list` | Add x to the end of the list | 47 |
| `append-file` | `text path --` | Append text to a UTF-8 file | 56 |
| `arg` | `n -- s` | Argument n, or an empty string; 0 is the program | 60 |
| `argc` | `-- n` | Argument count, including the program name | 60 |
| `assert` | `flag --` | Throw -256 if the flag is false | 43 |
| `base` | `-- addr` | Address of the numeric base (2 through 36) | 31 |
| `base-to` | `s base -- n` | Parse an integer in the given base | 31 |
| `begin` | `--` | Start an until, again or while/repeat loop | 40 |
| `binary` | `--` | Set numeric base to 2 | 31 |
| `bl` | `-- 32` | Code of a space | 53 |
| `bye` | `--` | Restore terminal and exit pyforth | 62 |
| `case` | `x --` | case ... of ... endof ... endcase | 40 |
| `catch` | `xt -- 0 \| code` | Run xt and trap errors | 42 |
| `ceil` | `x -- n` | Round up | 32 |
| `char` | `-- n` | Code of the next character | 63 |
| `clear` | `... --` | Empty the data stack | 23 |
| `close-file` | `file -- ior` | Close a file | 57 |
| `constant` | `x --` | Define constant: &lt;val&gt; constant &lt;name&gt; | 35 |
| `contains?` | `s part -- flag` | Test for a substring, case sensitive | 46 |
| `continue` | `--` | Skip to the next iteration; in +LOOP push the step first | 39 |
| `copy` | `collection -- copy` | Make a shallow copy of a list or dictionary | 48 |
| `cos` | `rad -- r` | Cosine | 33 |
| `count` | `list x -- n` | Count matching items | 48 |
| `cr` | `--` | Print a newline | 53 |
| `create-file` | `path fam -- file ior` | Create or truncate a UTF-8 text file | 56 |
| `cwd` | `-- path` | Current working directory | 58 |
| `decimal` | `--` | Set numeric base to 10 | 31 |
| `defer` | `--` | Declare a forward word; it throws until IS: defer &lt;name&gt; | 36 |
| `delete` | `collection key -- collection` | Delete a key or list index in place | 49 |
| `depth` | `-- n` | Push current stack item count | 23 |
| `dict` | `pairs -- dict` | Convert key/value pairs to a dictionary | 48 |
| `dir-exists?` | `path -- flag` | True if path is a directory | 58 |
| `do` | `limit start --` | Loop toward limit, excluding it; equal bounds skip | 38 |
| `drop` | `a --` | Discard top stack item | 21 |
| `dup` | `a -- a a` | Duplicate top stack item | 21 |
| `e` | `-- x` | Euler's number | 33 |
| `each` | `list xt --` | Run xt for side effects on each item in list | 50 |
| `ecr` | `--` | Newline on standard error | 54 |
| `else` | `--` | Alternative branch of IF | 38 |
| `emit` | `n --` | Print character for Unicode code point n | 53 |
| `endcase` | `--` | End of CASE | 41 |
| `endfor` | `--` | End a FOR loop | 39 |
| `endof` | `--` | End an OF branch | 41 |
| `ends-with?` | `s suffix -- flag` | Check string suffix | 46 |
| `epoch` | `-- ms` | Current Unix time in integer milliseconds | 59 |
| `etype` | `x --` | Print to standard error | 54 |
| `evaluate` | `s --` | Run a string as Forth | 64 |
| `execute` | `xt --` | Invoke execution token on top of stack | 42 |
| `exit` | `--` | Return from the current word | 41 |
| `extend` | `list iterable -- list` | Extend list in place | 47 |
| `file-exists?` | `path -- flag` | True if path is a regular file | 58 |
| `file-size` | `path -- n` | File size in bytes | 58 |
| `filter` | `list xt -- list2` | Keep items where xt leaves truthy value | 51 |
| `float` | `x -- r` | Convert to float | 32 |
| `floor` | `x -- n` | Round down | 32 |
| `for` | `iterable --` | Push each item and run FOR ... ENDFOR | 39 |
| `format` | `args tmpl -- s` | Format tmpl using Python str.format | 46 |
| `get` | `seq key -- val` | Fetch key/index from dict, list, or str | 44 |
| `get-default` | `dict key default -- value` | Look up a key with a fallback | 49 |
| `getenv` | `name -- s` | Environment variable, or an empty string | 60 |
| `help` | `--` | Show stack effect &amp; docs: help &lt;word&gt; | 63 |
| `hex` | `--` | Set numeric base to 16 | 31 |
| `i` | `-- n` | Current loop index (zero based for FOR) | 39 |
| `if` | `f --` | if ... else ... then | 38 |
| `in?` | `seq item -- flag` | Push True if item is in seq | 30 |
| `include` | `path --` | Load and execute a Forth file | 58 |
| `index` | `list x -- index` | Find the first matching item | 48 |
| `insert` | `list index x -- list` | Insert x at index in place | 47 |
| `int` | `x -- n` | Convert to integer | 32 |
| `invert` | `a -- f` | Logical not | 29 |
| `is` | `xt --` | Bind execution token to deferred word: &lt;xt&gt; is &lt;name&gt; | 36 |
| `items` | `dict -- list` | Dictionary key/value pairs as tuples | 49 |
| `j` | `-- n` | Outer loop index | 39 |
| `join` | `list sep -- s` | Join list items into string with sep | 45 |
| `key` | `-- n` | Wait for one keypress | 55 |
| `keys` | `dict -- list` | Dictionary keys in insertion order | 49 |
| `leave` | `--` | Exit the current loop | 39 |
| `len` | `seq -- n` | Length | 44 |
| `list` | `iterable -- list` | Convert an iterable to a list | 48 |
| `ln` | `x -- r` | Natural log | 33 |
| `loop` | `--` | Add 1 to the index and repeat | 38 |
| `lower` | `s -- s2` | Convert string to lowercase | 45 |
| `lshift` | `n u -- n2` | Shift n left by u bits | 33 |
| `map` | `list xt -- list2` | Apply xt to each item in list | 50 |
| `marker` | `--` | Create rollback checkpoint: marker &lt;name&gt; | 36 |
| `max` | `a b -- max` | Larger of two items | 27 |
| `min` | `a b -- min` | Smaller of two items | 27 |
| `mod` | `a b -- r` | Remainder | 25 |
| `mono-ms` | `-- ms` | Monotonic milliseconds for elapsed timing | 59 |
| `ms` | `n --` | Wait n milliseconds | 59 |
| `negate` | `n -- -n` | Change sign | 26 |
| `next-arg` | `-- s` | Remove and return argument 1, or an empty string | 60 |
| `nl` | `-- s` | Push a newline string | 44 |
| `octal` | `--` | Set numeric base to 8 | 31 |
| `of` | `x --` | Run branch if x equals the selector | 40 |
| `open-file` | `path fam -- file ior` | Open an existing UTF-8 text file | 56 |
| `or` | `a b -- f` | Logical or | 29 |
| `over` | `a b -- a b a` | Copy second item to top | 21 |
| `page` | `--` | Clear terminal screen and reset cursor to top | 55 |
| `path-join` | `dir name -- path` | Join filesystem path components | 57 |
| `pi` | `-- x` | Pi | 33 |
| `pick` | `... u -- ... x` | Copy item u, zero is the top | 22 |
| `pop` | `list index -- x` | Remove and return the item at index | 48 |
| `prompt` | `-- text` | Read the prompt template. Set with TO PROMPT | 55 |
| `py-call` | `a1..an n fn -- [res]` | Call Python function with n args | 64 |
| `py-eval` | `expr -- val` | Evaluate Python expression string | 65 |
| `py:` | `--` | Start a Python block; end it with ;py on its own line | 64 |
| `r/o` | `-- fam` | Read-only file access mode | 57 |
| `r/w` | `-- fam` | Read/write file access mode | 57 |
| `r>` | `-- a` | Move top item from return stack to data stack | 23 |
| `r@` | `-- a` | Copy top of return stack to data stack | 24 |
| `range` | `end start -- list` | Push list(range(start, end)) | 50 |
| `range-step` | `start stop step -- list` | Push a range with the given step | 50 |
| `read-file` | `path -- text` | Read a whole file | 56 |
| `read-line` | `file -- s flag ior` | Read a line without its terminator; flag is false at EOF | 57 |
| `recurse` | `--` | Call the word being defined | 37 |
| `reduce` | `list initial xt -- result` | Fold left using xt | 51 |
| `remove` | `list x -- list` | Remove the first matching item in place | 47 |
| `repeat` | `--` | End of BEGIN ... WHILE | 40 |
| `replace` | `s old new -- s2` | Replace occurrences of old with new | 45 |
| `require` | `path --` | Include a file only once | 58 |
| `reverse` | `seq -- seq2` | Reversed copy of a list or string | 50 |
| `roll` | `... u -- ...` | Move item u to top, zero is the top | 22 |
| `rot` | `a b c -- b c a` | Rotate top three items | 21 |
| `round` | `x -- n` | Round, ties to even | 32 |
| `rshift` | `n u -- n2` | Shift n right by u bits | 34 |
| `s"` | `-- s` | Push a string, same as "text" | 44 |
| `see` | `--` | Decompile word definition: see &lt;word&gt; | 63 |
| `set` | `seq val key -- seq` | Set key/index on dict or list | 49 |
| `setenv` | `value name --` | Set an environment variable | 60 |
| `sh>` | `command -- text` | Run a shell command and capture its output | 61 |
| `sin` | `rad -- r` | Sine | 32 |
| `slice` | `seq i j -- sub` | Slice seq[i:j] | 44 |
| `sort` | `list -- list2` | Sorted copy | 50 |
| `sort-by` | `seq xt -- list` | Stable sorted copy using xt ( item -- key ) | 50 |
| `space` | `--` | Print one space | 54 |
| `spaces` | `n --` | Print n spaces | 54 |
| `split` | `s sep -- list` | Split string s by separator sep | 44 |
| `sqrt` | `x -- r` | Square root | 32 |
| `starts-with?` | `s prefix -- flag` | Check string prefix | 45 |
| `status-off` | `--` | Disable bottom stack status bar | 62 |
| `status-on` | `--` | Enable inverted bottom stack status bar | 62 |
| `str` | `x -- s` | Convert to string | 44 |
| `strip` | `s -- s2` | Strip leading and trailing whitespace | 45 |
| `swap` | `a b -- b a` | Swap top two items | 21 |
| `synonym` | `--` | Alias an existing word: synonym &lt;new&gt; &lt;old&gt; | 37 |
| `system` | `cmd -- code` | Run shell command and push exit code | 61 |
| `tan` | `rad -- r` | Tangent | 33 |
| `then` | `--` | End of IF | 38 |
| `throw` | `n --` | Raise error n unless n is 0 | 42 |
| `time&date` | `-- sec min hour day month year` | Current local time and date | 59 |
| `to` | `x --` | Update value: &lt;new&gt; to &lt;name&gt; | 35 |
| `to-base` | `n base -- s` | Format an integer in the given base | 31 |
| `tuple` | `iterable -- tuple` | Convert an iterable to a tuple | 48 |
| `type` | `s --` | Print string without trailing space | 54 |
| `typeof` | `x --` | Print Python type name of top item | 55 |
| `unsetenv` | `name --` | Remove an environment variable | 61 |
| `until` | `f --` | Repeat until true | 40 |
| `update` | `dict other -- dict` | Update a dictionary in place | 49 |
| `upper` | `s -- s2` | Convert string to uppercase | 45 |
| `value` | `x --` | Define mutable value: &lt;val&gt; value &lt;name&gt; | 35 |
| `values` | `dict -- list` | Dictionary values in insertion order | 49 |
| `variable` | `--` | Declare variable initialized to 0: variable &lt;name&gt; | 35 |
| `w/o` | `-- fam` | Write-only file access mode | 57 |
| `while` | `f --` | Continue the loop while true | 40 |
| `words` | `--` | List all dictionary words in columns | 64 |
| `words-in` | `--` | List words in a category: words-in &lt;category&gt; | 64 |
| `words-like` | `--` | Print words matching substring: words-like &lt;pat&gt; | 64 |
| `write-file` | `text path --` | Replace a file | 56 |
| `write-line` | `s file -- ior` | Write a line and newline | 57 |
| `xor` | `a b -- x` | Bitwise exclusive or | 29 |
| `{:` | `... --` | Name local values in a definition | 37 |
| `{}` | `-- dict` | Push a new empty Python dict | 47 |

## Both programs / stdlib.fs (29)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `-rot` | `a b c -- c a b` | Move the top item below the next two | 21 |
| `0!=` | `n -- flag` | True if n is not zero | 29 |
| `0==` | `n -- flag` | True if n equals zero | 28 |
| `1+` | `n -- n+1` | Add one | 26 |
| `1-` | `n -- n-1` | Subtract one | 26 |
| `2drop` | `a b --` | Discard top pair of items | 22 |
| `2dup` | `a b -- a b a b` | Duplicate top pair of items | 22 |
| `2over` | `a b c d -- a b c d a b` | Copy the second pair to the top | 22 |
| `append-line` | `x path --` | Append a value and a newline to a text file | 56 |
| `args` | `-- list` | Return script arguments as a list, excluding the program name | 60 |
| `between?` | `n lo hi -- flag` | True if lo &lt;= n &lt;= hi | 30 |
| `date` | `-- s` | Return the local date as YYYY-MM-DD | 59 |
| `die` | `message --` | Print a message to standard error and exit with status 1 | 61 |
| `first` | `seq -- x` | Get the first element of a sequence | 51 |
| `getenv-or` | `name default -- value` | Use the default when an environment variable is unset or empty | 60 |
| `last` | `seq -- x` | Get the last element of a sequence | 51 |
| `lines` | `str -- list` | Split a string at line boundaries | 45 |
| `nip` | `a b -- b` | Drop second item | 22 |
| `partition` | `seq xt -- yes no` | Split by predicate ( item -- flag ), matches first. Preserve order in both lists. | 51 |
| `phi` | `-- x` | Golden ratio constant | 33 |
| `println` | `x --` | Print a value followed by a newline | 54 |
| `read-lines` | `path -- list` | Read a text file into a list of lines | 56 |
| `sh` | `cmd$ --` | Run a shell command and discard its exit code | 61 |
| `sh?` | `cmd$ -- ok?` | Run a shell command and return true for exit code zero | 61 |
| `skip` | `seq n -- seq2` | Skip the first n elements | 52 |
| `sum` | `list -- total` | Add the numbers in a list | 51 |
| `take` | `seq n -- seq2` | Take the first n elements | 51 |
| `time` | `-- s` | Return the local time as HH:MM:SS | 59 |
| `tuck` | `a b -- b a b` | Copy top item below second item | 22 |

## Both programs / pyforth.conf aliases (7)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `0<>` | `n -- flag` | Alias for 0!= | 29 |
| `0=` | `n -- flag` | Alias for 0== | 29 |
| `break` | `--` | Alias for leave | 39 |
| `cls` | `--` | Alias for page | 55 |
| `endif` | `--` | Alias for then | 38 |
| `q` | `--` | Alias for bye | 62 |
| `quit` | `--` | Alias for bye | 62 |

## Optional in either program (32)

Run `"extras.fs" require` from the distribution directory. These words are absent from both default sessions.

`acos` `all?` `any?` `array` `asin` `atan` `atan2` `average` `clamp` `cube` `deg>rad` `empty?` `enum` `enumerate` `even?` `exp` `find` `flatten` `gcd` `hypot` `isqrt` `lcm` `log10` `merged` `odd?` `prod` `rad>deg` `rest` `sq` `unique` `within` `zip`
