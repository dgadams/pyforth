# PyForth and PFSH 1.2.0 vocabulary

With the bundled configuration, **PyForth has 259 names**. **PFSH has 282**, including every PyForth name. Personal configuration can add or replace words.

Run `python3 pfsh.py` for PFSH. Use `words-in shell` there to list its additions. Use `[defined] cd .` in either interpreter to check the current session.

The [PDF reference](pyforth-reference.pdf) gives stack effects and examples. The page numbers below refer to that manual.

## PFSH only (23)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `$!` | `-- id` | Most recently assigned job number, initially zero | 66 |
| `bg` | `id --` | Resume a job in the background (POSIX) | 67 |
| `capture` | `argv -- text status` | Capture stdout, keeping final newlines | 65 |
| `cd` | `path --` | Change directory and update PWD and OLDPWD | 64 |
| `dirs` | `-- list` | Current directory, then saved paths newest first | 64 |
| `env` | `-- dict` | Copy the current environment | 65 |
| `fg` | `id -- status` | Resume a job in the foreground and wait (POSIX) | 67 |
| `glob` | `pattern -- list` | Return sorted matching paths, expanding ~ | 64 |
| `history` | `-- list` | Input history, oldest first, or [] if unavailable | 65 |
| `jobs` | `--` | Print tracked jobs and their current states | 66 |
| `kill` | `id --` | Request termination of a job group with TERM (POSIX) | 67 |
| `pid` | `-- n` | Process ID of this interpreter | 66 |
| `pipe` | `stages -- status` | Run argument lists as a native pipeline | 65 |
| `pipe&` | `stages -- id` | Start a background pipeline (POSIX) | 66 |
| `pipe>` | `stages -- text status` | Capture the final stage as UTF-8 text | 65 |
| `popd` | `--` | Return to the most recently saved directory | 64 |
| `pushd` | `path --` | Change directory and save the previous directory | 64 |
| `pwd` | `--` | Print the current directory and a newline | 64 |
| `run` | `argv -- status` | Run a program with literal string arguments | 65 |
| `signal` | `id name --` | Send a named signal to a job group (POSIX) | 67 |
| `spawn` | `argv -- id` | Start a background process (POSIX) | 66 |
| `wait` | `id -- status` | Wait for a job to stop or finish (POSIX) | 66 |
| `which` | `name -- path` | Find an executable on PATH or return "" | 64 |

## Both programs / built into pyforth.py (223)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `!` | `val addr --` | Store into a variable | 34 |
| `!=` | `a b -- f` | Not equal | 26 |
| `$?` | `-- n` | Exit status of the last shell command | 59 |
| `'` | `-- xt` | Push execution token of &lt;word&gt; | 40 |
| `(` | `--` | Comment up to ) | 61 |
| `()` | `-- tuple` | Push an empty tuple | 45 |
| `(bye)` | `n --` | Exit with status n | 41 |
| `*` | `a b -- a*b` | Multiply or repeat | 23 |
| `**` | `a b -- a**b` | Power | 24 |
| `*/` | `a b c -- a*b//c` | Scale | 24 |
| `*/mod` | `a b c -- rem quot` | Scale with remainder | 24 |
| `+` | `a b -- a+b` | Add or concatenate | 23 |
| `+!` | `n addr --` | Increment a variable by n | 34 |
| `+loop` | `step --` | Step the index and repeat | 36 |
| `-` | `a b -- a-b` | Subtract | 23 |
| `.` | `x --` | Pop and print item followed by a space | 51 |
| `."` | `--` | Print the text up to " | 51 |
| `.(` | `--` | Print text up to ): .( hi) | 51 |
| `.r` | `x width --` | Print right-aligned in the current base | 51 |
| `.s` | `--` | Non-destructively display stack contents | 21 |
| `/` | `a b -- a/b` | Divide, float result | 23 |
| `//` | `a b -- q` | Floor division | 23 |
| `/mod` | `a b -- rem quot` | Floor division with remainder | 23 |
| `2swap` | `a b c d -- c d a b` | Exchange the top two pairs | 19 |
| `:` | `--` | Start a named definition: : name ... ; | 33 |
| `:noname` | `-- xt` | Start an anonymous definition | 33 |
| `:}` | `--` | End a list of locals | 35 |
| `;` | `--` | End a definition | 33 |
| `;py` | `--` | End and run a py: block (has stack, push, pop, vars) | 62 |
| `<` | `a b -- f` | Less than | 26 |
| `<=` | `a b -- f` | Less or equal | 26 |
| `==` | `a b -- f` | Equal | 26 |
| `>` | `a b -- f` | Greater than | 26 |
| `>=` | `a b -- f` | Greater or equal | 26 |
| `>r` | `a --` | Move top item onto return stack | 21 |
| `>string` | `xt -- str` | Run xt and capture standard output as text | 40 |
| `?` | `addr --` | Fetch and print a variable | 34 |
| `?dup` | `x -- x x \| 0` | Duplicate only if true | 21 |
| `@` | `addr -- val` | Fetch a variable | 34 |
| `[']` | `-- xt` | Compile execution token of &lt;word&gt; inside : ... ; | 40 |
| `[]` | `-- list` | Push a new empty Python list | 45 |
| `[defined]` | `"name" -- flag` | Test whether a word is defined at compile time or interpretation | 61 |
| `[undefined]` | `"name" -- flag` | Inverse of [DEFINED] | 61 |
| `\` | `--` | Comment to end of line | 61 |
| `abort` | `--` | Throw -1 | 40 |
| `abort"` | `flag --` | If true, throw -2 with a message: abort" msg" | 41 |
| `abs` | `n -- \|n\|` | Absolute value | 24 |
| `accept` | `-- s` | Read a line of input | 52 |
| `again` | `--` | Repeat forever | 38 |
| `and` | `a b -- f` | Logical and | 27 |
| `append` | `list x -- list` | Add x to the end of the list | 45 |
| `append-file` | `text path --` | Append text to a UTF-8 file | 54 |
| `arg` | `n -- s` | Argument n, or an empty string; 0 is the program | 58 |
| `argc` | `-- n` | Argument count, including the program name | 58 |
| `assert` | `flag --` | Throw -256 if the flag is false | 41 |
| `base` | `-- addr` | Address of the numeric base (2 through 36) | 29 |
| `base-to` | `s base -- n` | Parse an integer in the given base | 29 |
| `begin` | `--` | Start an until, again or while/repeat loop | 38 |
| `binary` | `--` | Set numeric base to 2 | 29 |
| `bl` | `-- 32` | Code of a space | 51 |
| `bye` | `--` | Restore terminal and exit pyforth | 60 |
| `case` | `x --` | case ... of ... endof ... endcase | 38 |
| `catch` | `xt -- 0 \| code` | Run xt and trap errors | 40 |
| `ceil` | `x -- n` | Round up | 30 |
| `char` | `-- n` | Code of the next character | 61 |
| `clear` | `... --` | Empty the data stack | 21 |
| `close-file` | `file -- ior` | Close a file | 55 |
| `constant` | `x --` | Define constant: &lt;val&gt; constant &lt;name&gt; | 33 |
| `contains?` | `s part -- flag` | Test for a substring, case sensitive | 44 |
| `continue` | `--` | Skip to the next iteration; in +LOOP push the step first | 37 |
| `copy` | `collection -- copy` | Make a shallow copy of a list or dictionary | 46 |
| `cos` | `rad -- r` | Cosine | 31 |
| `count` | `list x -- n` | Count matching items | 46 |
| `cr` | `--` | Print a newline | 51 |
| `create-file` | `path fam -- file ior` | Create or truncate a UTF-8 text file | 54 |
| `cwd` | `-- path` | Current working directory | 56 |
| `decimal` | `--` | Set numeric base to 10 | 29 |
| `defer` | `--` | Declare a forward word; it throws until IS: defer &lt;name&gt; | 34 |
| `delete` | `collection key -- collection` | Delete a key or list index in place | 47 |
| `depth` | `-- n` | Push current stack item count | 21 |
| `dict` | `pairs -- dict` | Convert key/value pairs to a dictionary | 46 |
| `dir-exists?` | `path -- flag` | True if path is a directory | 56 |
| `do` | `limit start --` | Loop toward limit, excluding it; equal bounds skip | 36 |
| `drop` | `a --` | Discard top stack item | 19 |
| `dup` | `a -- a a` | Duplicate top stack item | 19 |
| `e` | `-- x` | Euler's number | 31 |
| `each` | `list xt --` | Run xt for side effects on each item in list | 48 |
| `ecr` | `--` | Newline on standard error | 52 |
| `else` | `--` | Alternative branch of IF | 36 |
| `emit` | `n --` | Print character for Unicode code point n | 51 |
| `endcase` | `--` | End of CASE | 39 |
| `endfor` | `--` | End a FOR loop | 37 |
| `endof` | `--` | End an OF branch | 39 |
| `ends-with?` | `s suffix -- flag` | Check string suffix | 44 |
| `epoch` | `-- ms` | Current Unix time in integer milliseconds | 57 |
| `etype` | `x --` | Print to standard error | 52 |
| `evaluate` | `s --` | Run a string as Forth | 62 |
| `execute` | `xt --` | Invoke execution token on top of stack | 40 |
| `exit` | `--` | Return from the current word | 39 |
| `extend` | `list iterable -- list` | Extend list in place | 45 |
| `file-exists?` | `path -- flag` | True if path is a regular file | 56 |
| `file-size` | `path -- n` | File size in bytes | 56 |
| `filter` | `list xt -- list2` | Keep items where xt leaves truthy value | 49 |
| `float` | `x -- r` | Convert to float | 30 |
| `floor` | `x -- n` | Round down | 30 |
| `for` | `iterable --` | Push each item and run FOR ... ENDFOR | 37 |
| `format` | `args tmpl -- s` | Format tmpl using Python str.format | 44 |
| `get` | `seq key -- val` | Fetch key/index from dict, list, or str | 42 |
| `get-default` | `dict key default -- value` | Look up a key with a fallback | 47 |
| `getenv` | `name -- s` | Environment variable, or an empty string | 58 |
| `help` | `--` | Show stack effect &amp; docs: help &lt;word&gt; | 61 |
| `hex` | `--` | Set numeric base to 16 | 29 |
| `i` | `-- n` | Current loop index (zero based for FOR) | 37 |
| `if` | `f --` | if ... else ... then | 36 |
| `in?` | `seq item -- flag` | Push True if item is in seq | 28 |
| `include` | `path --` | Load and execute a Forth file | 56 |
| `index` | `list x -- index` | Find the first matching item | 46 |
| `insert` | `list index x -- list` | Insert x at index in place | 45 |
| `int` | `x -- n` | Convert to integer | 30 |
| `invert` | `a -- f` | Logical not | 27 |
| `is` | `xt --` | Bind execution token to deferred word: &lt;xt&gt; is &lt;name&gt; | 34 |
| `items` | `dict -- list` | Dictionary key/value pairs as tuples | 47 |
| `j` | `-- n` | Outer loop index | 37 |
| `join` | `list sep -- s` | Join list items into string with sep | 43 |
| `key` | `-- n` | Wait for one keypress | 53 |
| `keys` | `dict -- list` | Dictionary keys in insertion order | 47 |
| `leave` | `--` | Exit the current loop | 37 |
| `len` | `seq -- n` | Length | 42 |
| `list` | `iterable -- list` | Convert an iterable to a list | 46 |
| `ln` | `x -- r` | Natural log | 31 |
| `loop` | `--` | Add 1 to the index and repeat | 36 |
| `lower` | `s -- s2` | Convert string to lowercase | 43 |
| `lshift` | `n u -- n2` | Shift n left by u bits | 31 |
| `map` | `list xt -- list2` | Apply xt to each item in list | 48 |
| `marker` | `--` | Create rollback checkpoint: marker &lt;name&gt; | 34 |
| `max` | `a b -- max` | Larger of two items | 25 |
| `min` | `a b -- min` | Smaller of two items | 25 |
| `mod` | `a b -- r` | Remainder | 23 |
| `mono-ms` | `-- ms` | Monotonic milliseconds for elapsed timing | 57 |
| `ms` | `n --` | Wait n milliseconds | 57 |
| `negate` | `n -- -n` | Change sign | 24 |
| `next-arg` | `-- s` | Remove and return argument 1, or an empty string | 58 |
| `nl` | `-- s` | Push a newline string | 42 |
| `octal` | `--` | Set numeric base to 8 | 29 |
| `of` | `x --` | Run branch if x equals the selector | 38 |
| `open-file` | `path fam -- file ior` | Open an existing UTF-8 text file | 54 |
| `or` | `a b -- f` | Logical or | 27 |
| `over` | `a b -- a b a` | Copy second item to top | 19 |
| `page` | `--` | Clear terminal screen and reset cursor to top | 53 |
| `path-join` | `dir name -- path` | Join filesystem path components | 55 |
| `pi` | `-- x` | Pi | 31 |
| `pick` | `... u -- ... x` | Copy item u, zero is the top | 20 |
| `pop` | `list index -- x` | Remove and return the item at index | 46 |
| `prompt` | `-- text` | Read the prompt template. Set with TO PROMPT | 53 |
| `py-call` | `a1..an n fn -- [res]` | Call Python function with n args | 62 |
| `py-eval` | `expr -- val` | Evaluate Python expression string | 63 |
| `py:` | `--` | Start a Python block; end it with ;py on its own line | 62 |
| `r/o` | `-- fam` | Read-only file access mode | 55 |
| `r/w` | `-- fam` | Read/write file access mode | 55 |
| `r>` | `-- a` | Move top item from return stack to data stack | 21 |
| `r@` | `-- a` | Copy top of return stack to data stack | 22 |
| `range` | `end start -- list` | Push list(range(start, end)) | 48 |
| `range-step` | `start stop step -- list` | Push a range with the given step | 48 |
| `read-file` | `path -- text` | Read a whole file | 54 |
| `read-line` | `file -- s flag ior` | Read a line without its terminator; flag is false at EOF | 55 |
| `recurse` | `--` | Call the word being defined | 35 |
| `reduce` | `list initial xt -- result` | Fold left using xt | 49 |
| `remove` | `list x -- list` | Remove the first matching item in place | 45 |
| `repeat` | `--` | End of BEGIN ... WHILE | 38 |
| `replace` | `s old new -- s2` | Replace occurrences of old with new | 43 |
| `require` | `path --` | Include a file only once | 56 |
| `reverse` | `seq -- seq2` | Reversed copy of a list or string | 48 |
| `roll` | `... u -- ...` | Move item u to top, zero is the top | 20 |
| `rot` | `a b c -- b c a` | Rotate top three items | 19 |
| `round` | `x -- n` | Round, ties to even | 30 |
| `rshift` | `n u -- n2` | Shift n right by u bits | 32 |
| `s"` | `-- s` | Push a string, same as "text" | 42 |
| `see` | `--` | Decompile word definition: see &lt;word&gt; | 61 |
| `set` | `seq val key -- seq` | Set key/index on dict or list | 47 |
| `setenv` | `value name --` | Set an environment variable | 58 |
| `sh>` | `command -- text` | Run a shell command and capture its output | 59 |
| `sin` | `rad -- r` | Sine | 30 |
| `slice` | `seq i j -- sub` | Slice seq[i:j] | 42 |
| `sort` | `list -- list2` | Sorted copy | 48 |
| `sort-by` | `seq xt -- list` | Stable sorted copy using xt ( item -- key ) | 48 |
| `space` | `--` | Print one space | 52 |
| `spaces` | `n --` | Print n spaces | 52 |
| `split` | `s sep -- list` | Split string s by separator sep | 42 |
| `sqrt` | `x -- r` | Square root | 30 |
| `starts-with?` | `s prefix -- flag` | Check string prefix | 43 |
| `status-off` | `--` | Disable bottom stack status bar | 60 |
| `status-on` | `--` | Enable inverted bottom stack status bar | 60 |
| `str` | `x -- s` | Convert to string | 42 |
| `strip` | `s -- s2` | Strip leading and trailing whitespace | 43 |
| `swap` | `a b -- b a` | Swap top two items | 19 |
| `synonym` | `--` | Alias an existing word: synonym &lt;new&gt; &lt;old&gt; | 35 |
| `system` | `cmd -- code` | Run shell command and push exit code | 59 |
| `tan` | `rad -- r` | Tangent | 31 |
| `then` | `--` | End of IF | 36 |
| `throw` | `n --` | Raise error n unless n is 0 | 40 |
| `time&date` | `-- sec min hour day month year` | Current local time and date | 57 |
| `to` | `x --` | Update value: &lt;new&gt; to &lt;name&gt; | 33 |
| `to-base` | `n base -- s` | Format an integer in the given base | 29 |
| `tuple` | `iterable -- tuple` | Convert an iterable to a tuple | 46 |
| `type` | `s --` | Print string without trailing space | 52 |
| `typeof` | `x --` | Print Python type name of top item | 53 |
| `unsetenv` | `name --` | Remove an environment variable | 59 |
| `until` | `f --` | Repeat until true | 38 |
| `update` | `dict other -- dict` | Update a dictionary in place | 47 |
| `upper` | `s -- s2` | Convert string to uppercase | 43 |
| `value` | `x --` | Define mutable value: &lt;val&gt; value &lt;name&gt; | 33 |
| `values` | `dict -- list` | Dictionary values in insertion order | 47 |
| `variable` | `--` | Declare variable initialized to 0: variable &lt;name&gt; | 33 |
| `w/o` | `-- fam` | Write-only file access mode | 55 |
| `while` | `f --` | Continue the loop while true | 38 |
| `words` | `--` | List all dictionary words in columns | 62 |
| `words-in` | `--` | List words in a category: words-in &lt;category&gt; | 62 |
| `words-like` | `--` | Print words matching substring: words-like &lt;pat&gt; | 62 |
| `write-file` | `text path --` | Replace a file | 54 |
| `write-line` | `s file -- ior` | Write a line and newline | 55 |
| `xor` | `a b -- x` | Bitwise exclusive or | 27 |
| `{:` | `... --` | Name local values in a definition | 35 |
| `{}` | `-- dict` | Push a new empty Python dict | 45 |

## Both programs / stdlib.fs (29)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `-rot` | `a b c -- c a b` | Move the top item below the next two | 19 |
| `0!=` | `n -- flag` | True if n is not zero | 27 |
| `0==` | `n -- flag` | True if n equals zero | 26 |
| `1+` | `n -- n+1` | Add one | 24 |
| `1-` | `n -- n-1` | Subtract one | 24 |
| `2drop` | `a b --` | Discard top pair of items | 20 |
| `2dup` | `a b -- a b a b` | Duplicate top pair of items | 20 |
| `2over` | `a b c d -- a b c d a b` | Copy the second pair to the top | 20 |
| `append-line` | `x path --` | Append a value and a newline to a text file | 54 |
| `args` | `-- list` | Return script arguments as a list, excluding the program name | 58 |
| `between?` | `n lo hi -- flag` | True if lo &lt;= n &lt;= hi | 28 |
| `date` | `-- s` | Return the local date as YYYY-MM-DD | 57 |
| `die` | `message --` | Print a message to standard error and exit with status 1 | 59 |
| `first` | `seq -- x` | Get the first element of a sequence | 49 |
| `getenv-or` | `name default -- value` | Use the default when an environment variable is unset or empty | 58 |
| `last` | `seq -- x` | Get the last element of a sequence | 49 |
| `lines` | `str -- list` | Split a string at line boundaries | 43 |
| `nip` | `a b -- b` | Drop second item | 20 |
| `partition` | `seq xt -- yes no` | Split by predicate ( item -- flag ), matches first. Preserve order in both lists. | 49 |
| `phi` | `-- x` | Golden ratio constant | 31 |
| `println` | `x --` | Print a value followed by a newline | 52 |
| `read-lines` | `path -- list` | Read a text file into a list of lines | 54 |
| `sh` | `cmd$ --` | Run a shell command and discard its exit code | 59 |
| `sh?` | `cmd$ -- ok?` | Run a shell command and return true for exit code zero | 59 |
| `skip` | `seq n -- seq2` | Skip the first n elements | 50 |
| `sum` | `list -- total` | Add the numbers in a list | 49 |
| `take` | `seq n -- seq2` | Take the first n elements | 49 |
| `time` | `-- s` | Return the local time as HH:MM:SS | 57 |
| `tuck` | `a b -- b a b` | Copy top item below second item | 20 |

## Both programs / pyforth.conf aliases (7)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `0<>` | `n -- flag` | Alias for 0!= | 27 |
| `0=` | `n -- flag` | Alias for 0== | 27 |
| `break` | `--` | Alias for leave | 37 |
| `cls` | `--` | Alias for page | 53 |
| `endif` | `--` | Alias for then | 36 |
| `q` | `--` | Alias for bye | 60 |
| `quit` | `--` | Alias for bye | 60 |

## Optional in either program (32)

Run `"extras.fs" require` from the distribution directory. These words are absent from both default sessions.

`acos` `all?` `any?` `array` `asin` `atan` `atan2` `average` `clamp` `cube` `deg>rad` `empty?` `enum` `enumerate` `even?` `exp` `find` `flatten` `gcd` `hypot` `isqrt` `lcm` `log10` `merged` `odd?` `prod` `rad>deg` `rest` `sq` `unique` `within` `zip`
