# PyForth and PFSH 1.6.0 vocabulary

With the bundled configuration, **PyForth has 259 names**. **PFSH has 282**, including every PyForth name. Personal configuration can add or replace words.

Run `python3 pfsh.py` for PFSH. Use `words-in shell` there to list its additions. Use `[defined] cd .` in either interpreter to check the current session.

The [PDF reference](pyforth-reference.pdf) gives stack effects and examples. The page numbers below refer to that manual.

## PFSH only (23)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `$!` | `-- id` | Most recently assigned job number, initially zero | 67 |
| `bg` | `id --` | Resume a job in the background (POSIX) | 68 |
| `capture` | `argv -- text status` | Capture stdout, keeping final newlines | 66 |
| `cd` | `path --` | Change directory and update PWD and OLDPWD | 65 |
| `dirs` | `-- list` | Current directory, then saved paths newest first | 65 |
| `env` | `-- dict` | Copy the current environment | 66 |
| `fg` | `id -- status` | Resume a job in the foreground and wait (POSIX) | 68 |
| `glob` | `pattern -- list` | Return sorted matching paths, expanding ~ | 65 |
| `history` | `-- list` | Input history, oldest first, or [] if unavailable | 66 |
| `jobs` | `--` | Print tracked jobs and their current states | 67 |
| `kill` | `id --` | Request termination of a job group with TERM (POSIX) | 68 |
| `pid` | `-- n` | Process ID of this interpreter | 67 |
| `pipe` | `stages -- status` | Run argument lists as a native pipeline | 66 |
| `pipe&` | `stages -- id` | Start a background pipeline (POSIX) | 67 |
| `pipe>` | `stages -- text status` | Capture the final stage as UTF-8 text | 66 |
| `popd` | `--` | Return to the most recently saved directory | 65 |
| `pushd` | `path --` | Change directory and save the previous directory | 65 |
| `pwd` | `--` | Print the current directory and a newline | 65 |
| `run` | `argv -- status` | Run a program with literal string arguments | 66 |
| `signal` | `id name --` | Send a named signal to a job group (POSIX) | 68 |
| `spawn` | `argv -- id` | Start a background process (POSIX) | 67 |
| `wait` | `id -- status` | Wait for a job to stop or finish (POSIX) | 67 |
| `which` | `name -- path` | Find an executable on PATH or return "" | 65 |

## Both programs / built into pyforth.py (223)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `!` | `val addr --` | Store into a variable | 35 |
| `!=` | `a b -- f` | Not equal | 27 |
| `$?` | `-- n` | Exit status of the last shell command | 60 |
| `'` | `-- xt` | Push execution token of &lt;word&gt; | 41 |
| `(` | `--` | Comment up to ) | 62 |
| `()` | `-- tuple` | Push an empty tuple | 46 |
| `(bye)` | `n --` | Exit with status n | 42 |
| `*` | `a b -- a*b` | Multiply or repeat | 24 |
| `**` | `a b -- a**b` | Power | 25 |
| `*/` | `a b c -- a*b//c` | Scale | 25 |
| `*/mod` | `a b c -- rem quot` | Scale with remainder | 25 |
| `+` | `a b -- a+b` | Add or concatenate | 24 |
| `+!` | `n addr --` | Increment a variable by n | 35 |
| `+loop` | `step --` | Step the index and repeat | 37 |
| `-` | `a b -- a-b` | Subtract | 24 |
| `.` | `x --` | Pop and print item followed by a space | 52 |
| `."` | `--` | Print the text up to " | 52 |
| `.(` | `--` | Print text up to ): .( hi) | 52 |
| `.r` | `x width --` | Print right-aligned in the current base | 52 |
| `.s` | `--` | Non-destructively display stack contents | 22 |
| `/` | `a b -- a/b` | Divide, float result | 24 |
| `//` | `a b -- q` | Floor division | 24 |
| `/mod` | `a b -- rem quot` | Floor division with remainder | 24 |
| `2swap` | `a b c d -- c d a b` | Exchange the top two pairs | 20 |
| `:` | `--` | Start a named definition: : name ... ; | 34 |
| `:noname` | `-- xt` | Start an anonymous definition | 34 |
| `:}` | `--` | End a list of locals | 36 |
| `;` | `--` | End a definition | 34 |
| `;py` | `--` | End and run a py: block (has stack, push, pop, vars) | 63 |
| `<` | `a b -- f` | Less than | 27 |
| `<=` | `a b -- f` | Less or equal | 27 |
| `==` | `a b -- f` | Equal | 27 |
| `>` | `a b -- f` | Greater than | 27 |
| `>=` | `a b -- f` | Greater or equal | 27 |
| `>r` | `a --` | Move top item onto return stack | 22 |
| `>string` | `xt -- str` | Run xt and capture standard output as text | 41 |
| `?` | `addr --` | Fetch and print a variable | 35 |
| `?dup` | `x -- x x \| 0` | Duplicate only if true | 22 |
| `@` | `addr -- val` | Fetch a variable | 35 |
| `[']` | `-- xt` | Compile execution token of &lt;word&gt; inside : ... ; | 41 |
| `[]` | `-- list` | Push a new empty Python list | 46 |
| `[defined]` | `"name" -- flag` | Test whether a word is defined at compile time or interpretation | 62 |
| `[undefined]` | `"name" -- flag` | Inverse of [DEFINED] | 62 |
| `\` | `--` | Comment to end of line | 62 |
| `abort` | `--` | Throw -1 | 41 |
| `abort"` | `flag --` | If true, throw -2 with a message: abort" msg" | 42 |
| `abs` | `n -- \|n\|` | Absolute value | 25 |
| `accept` | `-- s` | Read a line of input | 53 |
| `again` | `--` | Repeat forever | 39 |
| `and` | `a b -- f` | Logical and | 28 |
| `append` | `list x -- list` | Add x to the end of the list | 46 |
| `append-file` | `text path --` | Append text to a UTF-8 file | 55 |
| `arg` | `n -- s` | Argument n, or an empty string; 0 is the program | 59 |
| `argc` | `-- n` | Argument count, including the program name | 59 |
| `assert` | `flag --` | Throw -256 if the flag is false | 42 |
| `base` | `-- addr` | Address of the numeric base (2 through 36) | 30 |
| `base-to` | `s base -- n` | Parse an integer in the given base | 30 |
| `begin` | `--` | Start an until, again or while/repeat loop | 39 |
| `binary` | `--` | Set numeric base to 2 | 30 |
| `bl` | `-- 32` | Code of a space | 52 |
| `bye` | `--` | Restore terminal and exit pyforth | 61 |
| `case` | `x --` | case ... of ... endof ... endcase | 39 |
| `catch` | `xt -- 0 \| code` | Run xt and trap errors | 41 |
| `ceil` | `x -- n` | Round up | 31 |
| `char` | `-- n` | Code of the next character | 62 |
| `clear` | `... --` | Empty the data stack | 22 |
| `close-file` | `file -- ior` | Close a file | 56 |
| `constant` | `x --` | Define constant: &lt;val&gt; constant &lt;name&gt; | 34 |
| `contains?` | `s part -- flag` | Test for a substring, case sensitive | 45 |
| `continue` | `--` | Skip to the next iteration; in +LOOP push the step first | 38 |
| `copy` | `collection -- copy` | Make a shallow copy of a list or dictionary | 47 |
| `cos` | `rad -- r` | Cosine | 32 |
| `count` | `list x -- n` | Count matching items | 47 |
| `cr` | `--` | Print a newline | 52 |
| `create-file` | `path fam -- file ior` | Create or truncate a UTF-8 text file | 55 |
| `cwd` | `-- path` | Current working directory | 57 |
| `decimal` | `--` | Set numeric base to 10 | 30 |
| `defer` | `--` | Declare a forward word; it throws until IS: defer &lt;name&gt; | 35 |
| `delete` | `collection key -- collection` | Delete a key or list index in place | 48 |
| `depth` | `-- n` | Push current stack item count | 22 |
| `dict` | `pairs -- dict` | Convert key/value pairs to a dictionary | 47 |
| `dir-exists?` | `path -- flag` | True if path is a directory | 57 |
| `do` | `limit start --` | Loop toward limit, excluding it; equal bounds skip | 37 |
| `drop` | `a --` | Discard top stack item | 20 |
| `dup` | `a -- a a` | Duplicate top stack item | 20 |
| `e` | `-- x` | Euler's number | 32 |
| `each` | `list xt --` | Run xt for side effects on each item in list | 49 |
| `ecr` | `--` | Newline on standard error | 53 |
| `else` | `--` | Alternative branch of IF | 37 |
| `emit` | `n --` | Print character for Unicode code point n | 52 |
| `endcase` | `--` | End of CASE | 40 |
| `endfor` | `--` | End a FOR loop | 38 |
| `endof` | `--` | End an OF branch | 40 |
| `ends-with?` | `s suffix -- flag` | Check string suffix | 45 |
| `epoch` | `-- ms` | Current Unix time in integer milliseconds | 58 |
| `etype` | `x --` | Print to standard error | 53 |
| `evaluate` | `s --` | Run a string as Forth | 63 |
| `execute` | `xt --` | Invoke execution token on top of stack | 41 |
| `exit` | `--` | Return from the current word | 40 |
| `extend` | `list iterable -- list` | Extend list in place | 46 |
| `file-exists?` | `path -- flag` | True if path is a regular file | 57 |
| `file-size` | `path -- n` | File size in bytes | 57 |
| `filter` | `list xt -- list2` | Keep items where xt leaves truthy value | 50 |
| `float` | `x -- r` | Convert to float | 31 |
| `floor` | `x -- n` | Round down | 31 |
| `for` | `iterable --` | Push each item and run FOR ... ENDFOR | 38 |
| `format` | `args tmpl -- s` | Format tmpl using Python str.format | 45 |
| `get` | `seq key -- val` | Fetch key/index from dict, list, or str | 43 |
| `get-default` | `dict key default -- value` | Look up a key with a fallback | 48 |
| `getenv` | `name -- s` | Environment variable, or an empty string | 59 |
| `help` | `--` | Show stack effect &amp; docs: help &lt;word&gt; | 62 |
| `hex` | `--` | Set numeric base to 16 | 30 |
| `i` | `-- n` | Current loop index (zero based for FOR) | 38 |
| `if` | `f --` | if ... else ... then | 37 |
| `in?` | `seq item -- flag` | Push True if item is in seq | 29 |
| `include` | `path --` | Load and execute a Forth file | 57 |
| `index` | `list x -- index` | Find the first matching item | 47 |
| `insert` | `list index x -- list` | Insert x at index in place | 46 |
| `int` | `x -- n` | Convert to integer | 31 |
| `invert` | `a -- f` | Logical not | 28 |
| `is` | `xt --` | Bind execution token to deferred word: &lt;xt&gt; is &lt;name&gt; | 35 |
| `items` | `dict -- list` | Dictionary key/value pairs as tuples | 48 |
| `j` | `-- n` | Outer loop index | 38 |
| `join` | `list sep -- s` | Join list items into string with sep | 44 |
| `key` | `-- n` | Wait for one keypress | 54 |
| `keys` | `dict -- list` | Dictionary keys in insertion order | 48 |
| `leave` | `--` | Exit the current loop | 38 |
| `len` | `seq -- n` | Length | 43 |
| `list` | `iterable -- list` | Convert an iterable to a list | 47 |
| `ln` | `x -- r` | Natural log | 32 |
| `loop` | `--` | Add 1 to the index and repeat | 37 |
| `lower` | `s -- s2` | Convert string to lowercase | 44 |
| `lshift` | `n u -- n2` | Shift n left by u bits | 32 |
| `map` | `list xt -- list2` | Apply xt to each item in list | 49 |
| `marker` | `--` | Create rollback checkpoint: marker &lt;name&gt; | 35 |
| `max` | `a b -- max` | Larger of two items | 26 |
| `min` | `a b -- min` | Smaller of two items | 26 |
| `mod` | `a b -- r` | Remainder | 24 |
| `mono-ms` | `-- ms` | Monotonic milliseconds for elapsed timing | 58 |
| `ms` | `n --` | Wait n milliseconds | 58 |
| `negate` | `n -- -n` | Change sign | 25 |
| `next-arg` | `-- s` | Remove and return argument 1, or an empty string | 59 |
| `nl` | `-- s` | Push a newline string | 43 |
| `octal` | `--` | Set numeric base to 8 | 30 |
| `of` | `x --` | Run branch if x equals the selector | 39 |
| `open-file` | `path fam -- file ior` | Open an existing UTF-8 text file | 55 |
| `or` | `a b -- f` | Logical or | 28 |
| `over` | `a b -- a b a` | Copy second item to top | 20 |
| `page` | `--` | Clear terminal screen and reset cursor to top | 54 |
| `path-join` | `dir name -- path` | Join filesystem path components | 56 |
| `pi` | `-- x` | Pi | 32 |
| `pick` | `... u -- ... x` | Copy item u, zero is the top | 21 |
| `pop` | `list index -- x` | Remove and return the item at index | 47 |
| `prompt` | `-- text` | Read the prompt template. Set with TO PROMPT | 54 |
| `py-call` | `a1..an n fn -- [res]` | Call Python function with n args | 63 |
| `py-eval` | `expr -- val` | Evaluate Python expression string | 64 |
| `py:` | `--` | Start a Python block; end it with ;py on its own line | 63 |
| `r/o` | `-- fam` | Read-only file access mode | 56 |
| `r/w` | `-- fam` | Read/write file access mode | 56 |
| `r>` | `-- a` | Move top item from return stack to data stack | 22 |
| `r@` | `-- a` | Copy top of return stack to data stack | 23 |
| `range` | `end start -- list` | Push list(range(start, end)) | 49 |
| `range-step` | `start stop step -- list` | Push a range with the given step | 49 |
| `read-file` | `path -- text` | Read a whole file | 55 |
| `read-line` | `file -- s flag ior` | Read a line without its terminator; flag is false at EOF | 56 |
| `recurse` | `--` | Call the word being defined | 36 |
| `reduce` | `list initial xt -- result` | Fold left using xt | 50 |
| `remove` | `list x -- list` | Remove the first matching item in place | 46 |
| `repeat` | `--` | End of BEGIN ... WHILE | 39 |
| `replace` | `s old new -- s2` | Replace occurrences of old with new | 44 |
| `require` | `path --` | Include a file only once | 57 |
| `reverse` | `seq -- seq2` | Reversed copy of a list or string | 49 |
| `roll` | `... u -- ...` | Move item u to top, zero is the top | 21 |
| `rot` | `a b c -- b c a` | Rotate top three items | 20 |
| `round` | `x -- n` | Round, ties to even | 31 |
| `rshift` | `n u -- n2` | Shift n right by u bits | 33 |
| `s"` | `-- s` | Push a string, same as "text" | 43 |
| `see` | `--` | Decompile word definition: see &lt;word&gt; | 62 |
| `set` | `seq val key -- seq` | Set key/index on dict or list | 48 |
| `setenv` | `value name --` | Set an environment variable | 59 |
| `sh>` | `command -- text` | Run a shell command and capture its output | 60 |
| `sin` | `rad -- r` | Sine | 31 |
| `slice` | `seq i j -- sub` | Slice seq[i:j] | 43 |
| `sort` | `list -- list2` | Sorted copy | 49 |
| `sort-by` | `seq xt -- list` | Stable sorted copy using xt ( item -- key ) | 49 |
| `space` | `--` | Print one space | 53 |
| `spaces` | `n --` | Print n spaces | 53 |
| `split` | `s sep -- list` | Split string s by separator sep | 43 |
| `sqrt` | `x -- r` | Square root | 31 |
| `starts-with?` | `s prefix -- flag` | Check string prefix | 44 |
| `status-off` | `--` | Disable bottom stack status bar | 61 |
| `status-on` | `--` | Enable inverted bottom stack status bar | 61 |
| `str` | `x -- s` | Convert to string | 43 |
| `strip` | `s -- s2` | Strip leading and trailing whitespace | 44 |
| `swap` | `a b -- b a` | Swap top two items | 20 |
| `synonym` | `--` | Alias an existing word: synonym &lt;new&gt; &lt;old&gt; | 36 |
| `system` | `cmd -- code` | Run shell command and push exit code | 60 |
| `tan` | `rad -- r` | Tangent | 32 |
| `then` | `--` | End of IF | 37 |
| `throw` | `n --` | Raise error n unless n is 0 | 41 |
| `time&date` | `-- sec min hour day month year` | Current local time and date | 58 |
| `to` | `x --` | Update value: &lt;new&gt; to &lt;name&gt; | 34 |
| `to-base` | `n base -- s` | Format an integer in the given base | 30 |
| `tuple` | `iterable -- tuple` | Convert an iterable to a tuple | 47 |
| `type` | `s --` | Print string without trailing space | 53 |
| `typeof` | `x --` | Print Python type name of top item | 54 |
| `unsetenv` | `name --` | Remove an environment variable | 60 |
| `until` | `f --` | Repeat until true | 39 |
| `update` | `dict other -- dict` | Update a dictionary in place | 48 |
| `upper` | `s -- s2` | Convert string to uppercase | 44 |
| `value` | `x --` | Define mutable value: &lt;val&gt; value &lt;name&gt; | 34 |
| `values` | `dict -- list` | Dictionary values in insertion order | 48 |
| `variable` | `--` | Declare variable initialized to 0: variable &lt;name&gt; | 34 |
| `w/o` | `-- fam` | Write-only file access mode | 56 |
| `while` | `f --` | Continue the loop while true | 39 |
| `words` | `--` | List all dictionary words in columns | 63 |
| `words-in` | `--` | List words in a category: words-in &lt;category&gt; | 63 |
| `words-like` | `--` | Print words matching substring: words-like &lt;pat&gt; | 63 |
| `write-file` | `text path --` | Replace a file | 55 |
| `write-line` | `s file -- ior` | Write a line and newline | 56 |
| `xor` | `a b -- x` | Bitwise exclusive or | 28 |
| `{:` | `... --` | Name local values in a definition | 36 |
| `{}` | `-- dict` | Push a new empty Python dict | 46 |

## Both programs / stdlib.fs (29)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `-rot` | `a b c -- c a b` | Move the top item below the next two | 20 |
| `0!=` | `n -- flag` | True if n is not zero | 28 |
| `0==` | `n -- flag` | True if n equals zero | 27 |
| `1+` | `n -- n+1` | Add one | 25 |
| `1-` | `n -- n-1` | Subtract one | 25 |
| `2drop` | `a b --` | Discard top pair of items | 21 |
| `2dup` | `a b -- a b a b` | Duplicate top pair of items | 21 |
| `2over` | `a b c d -- a b c d a b` | Copy the second pair to the top | 21 |
| `append-line` | `x path --` | Append a value and a newline to a text file | 55 |
| `args` | `-- list` | Return script arguments as a list, excluding the program name | 59 |
| `between?` | `n lo hi -- flag` | True if lo &lt;= n &lt;= hi | 29 |
| `date` | `-- s` | Return the local date as YYYY-MM-DD | 58 |
| `die` | `message --` | Print a message to standard error and exit with status 1 | 60 |
| `first` | `seq -- x` | Get the first element of a sequence | 50 |
| `getenv-or` | `name default -- value` | Use the default when an environment variable is unset or empty | 59 |
| `last` | `seq -- x` | Get the last element of a sequence | 50 |
| `lines` | `str -- list` | Split a string at line boundaries | 44 |
| `nip` | `a b -- b` | Drop second item | 21 |
| `partition` | `seq xt -- yes no` | Split by predicate ( item -- flag ), matches first. Preserve order in both lists. | 50 |
| `phi` | `-- x` | Golden ratio constant | 32 |
| `println` | `x --` | Print a value followed by a newline | 53 |
| `read-lines` | `path -- list` | Read a text file into a list of lines | 55 |
| `sh` | `cmd$ --` | Run a shell command and discard its exit code | 60 |
| `sh?` | `cmd$ -- ok?` | Run a shell command and return true for exit code zero | 60 |
| `skip` | `seq n -- seq2` | Skip the first n elements | 51 |
| `sum` | `list -- total` | Add the numbers in a list | 50 |
| `take` | `seq n -- seq2` | Take the first n elements | 50 |
| `time` | `-- s` | Return the local time as HH:MM:SS | 58 |
| `tuck` | `a b -- b a b` | Copy top item below second item | 21 |

## Both programs / pyforth.conf aliases (7)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `0<>` | `n -- flag` | Alias for 0!= | 28 |
| `0=` | `n -- flag` | Alias for 0== | 28 |
| `break` | `--` | Alias for leave | 38 |
| `cls` | `--` | Alias for page | 54 |
| `endif` | `--` | Alias for then | 37 |
| `q` | `--` | Alias for bye | 61 |
| `quit` | `--` | Alias for bye | 61 |

## Optional in either program (32)

Run `"extras.fs" require` from the distribution directory. These words are absent from both default sessions.

`acos` `all?` `any?` `array` `asin` `atan` `atan2` `average` `clamp` `cube` `deg>rad` `empty?` `enum` `enumerate` `even?` `exp` `find` `flatten` `gcd` `hypot` `isqrt` `lcm` `log10` `merged` `odd?` `prod` `rad>deg` `rest` `sq` `unique` `within` `zip`
