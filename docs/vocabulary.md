# PyForth and PFSH 2.5.0 vocabulary

With the bundled configuration, **PyForth has 269 names**. **PFSH has 293**, including every PyForth name. Personal configuration can add or replace words.

Run `python3 pfsh.py` for PFSH. Use `words-in shell` there to list its additions. Use `[defined] cd .` in either interpreter to check the current session.

The [PDF reference](pyforth-reference.pdf) gives stack effects and examples. The page numbers below refer to that manual.

## PFSH only (24)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `$!` | `-- id` | Most recently assigned job number, initially zero | 84 |
| `bg` | `id --` | Resume a job in the background (POSIX) | 85 |
| `capture` | `argv -- text status` | Capture stdout, keeping final newlines | 83 |
| `cd` | `path --` | Change directory and update PWD and OLDPWD | 82 |
| `dirs` | `-- list` | Current directory, then saved paths newest first | 82 |
| `env` | `-- dict` | Copy the current environment | 83 |
| `fg` | `id -- status` | Resume a job in the foreground and wait (POSIX) | 85 |
| `glob` | `pattern -- list` | Return sorted matching paths, expanding ~ | 82 |
| `history` | `-- list` | Input history, oldest first, or [] if unavailable | 83 |
| `history-clear` | `--` | Clear readline history for this session | 83 |
| `jobs` | `--` | Print tracked jobs and their current states | 84 |
| `kill` | `id --` | Request termination of a job group with TERM (POSIX) | 85 |
| `pid` | `-- n` | Process ID of this interpreter | 84 |
| `pipe` | `stages -- status` | Run argument lists as a native pipeline | 83 |
| `pipe&` | `stages -- id` | Start a background pipeline (POSIX) | 84 |
| `pipe>` | `stages -- text status` | Capture the final stage as UTF-8 text | 83 |
| `popd` | `--` | Return to the most recently saved directory | 82 |
| `pushd` | `path --` | Change directory and save the previous directory | 82 |
| `pwd` | `--` | Print the current directory and a newline | 82 |
| `run` | `argv -- status` | Run a program with literal string arguments | 83 |
| `signal` | `id name --` | Send a named signal to a job group (POSIX) | 85 |
| `spawn` | `argv -- id` | Start a background process (POSIX) | 84 |
| `wait` | `id -- status` | Wait for a job to stop or finish (POSIX) | 84 |
| `which` | `name -- path` | Find an executable on PATH or return "" | 82 |

## Both programs / built into pyforth.py (234)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `!` | `val addr --` | Store into a variable | 54 |
| `!=` | `a b -- f` | Not equal | 48 |
| `$?` | `-- n` | Exit status of the last shell command | 78 |
| `'` | `-- xt` | Push execution token of &lt;word&gt; | 59 |
| `(` | `--` | Comment up to ) | 80 |
| `()` | `-- tuple` | Push an empty tuple | 64 |
| `(bye)` | `n --` | Exit with status n | 60 |
| `*` | `a b -- a*b` | Multiply or repeat | 46 |
| `**` | `a b -- a**b` | Power | 47 |
| `*/` | `a b c -- a*b//c` | Scale | 47 |
| `*/mod` | `a b c -- rem quot` | Scale with remainder | 47 |
| `+` | `a b -- a+b` | Add or concatenate | 46 |
| `+!` | `n addr --` | Increment a variable by n | 54 |
| `+loop` | `step --` | Step the index and repeat | 56 |
| `-` | `a b -- a-b` | Subtract | 46 |
| `.` | `x --` | Pop and print item followed by a space | 69 |
| `."` | `--` | Print the text up to " | 69 |
| `.(` | `--` | Print text up to ): .( hi) | 69 |
| `.r` | `x width --` | Print right-aligned in the current base | 69 |
| `.s` | `--` | Non-destructively display stack contents | 44 |
| `/` | `a b -- a/b` | Divide, float result | 46 |
| `//` | `a b -- q` | Floor division | 46 |
| `/mod` | `a b -- rem quot` | Floor division with remainder | 46 |
| `2swap` | `a b c d -- c d a b` | Exchange the top two pairs | 42 |
| `:` | `--` | Start a named definition: : name ... ; | 53 |
| `:noname` | `-- xt` | Start an anonymous definition | 53 |
| `:}` | `--` | End a list of locals | 55 |
| `;` | `--` | End a definition | 53 |
| `;py` | `--` | End and run a py: block (has stack, push, pop, vars) | 81 |
| `<` | `a b -- f` | Less than | 48 |
| `<=` | `a b -- f` | Less or equal | 48 |
| `==` | `a b -- f` | Equal | 48 |
| `>` | `a b -- f` | Greater than | 48 |
| `>=` | `a b -- f` | Greater or equal | 48 |
| `>r` | `a --` | Move top item onto return stack | 44 |
| `>string` | `xt -- str` | Run xt and capture standard output as text | 59 |
| `?` | `addr --` | Fetch and print a variable | 54 |
| `?dup` | `x -- x x \| 0` | Duplicate only if true | 43 |
| `@` | `addr -- val` | Fetch a variable | 54 |
| `[` | `--` | Pause compilation to interpret source | 45 |
| `[']` | `-- xt` | Compile execution token of &lt;word&gt; inside : ... ; | 59 |
| `[]` | `-- list` | Push a new empty Python list | 64 |
| `[defined]` | `"name" -- flag` | Test whether a word is defined at compile time or interpretation | 80 |
| `[undefined]` | `"name" -- flag` | Inverse of [DEFINED] | 80 |
| `\` | `--` | Comment to end of line | 80 |
| `]` | `--` | Resume the current definition after [ | 45 |
| `abort` | `--` | Throw -1 | 60 |
| `abort"` | `flag --` | If true, throw -2 with a message: abort" msg" | 60 |
| `abs` | `n -- \|n\|` | Absolute value | 47 |
| `accept` | `-- s` | Read a line of input | 70 |
| `again` | `--` | Repeat forever | 58 |
| `and` | `a b -- f` | Logical and | 49 |
| `append` | `list x -- list` | Add x to the end of the list | 64 |
| `append-file` | `text path --` | Append text to a UTF-8 file | 72 |
| `arg` | `n -- s` | Argument n, or an empty string; 0 is the program | 77 |
| `argc` | `-- n` | Argument count, including the program name | 77 |
| `assert` | `flag --` | Throw -256 if the flag is false | 60 |
| `base` | `-- addr` | Address of the numeric base (2 through 36) | 50 |
| `base-to` | `s base -- n` | Parse an integer in the given base | 50 |
| `begin` | `--` | Start an until, again or while/repeat loop | 57 |
| `binary` | `--` | Set numeric base to 2 | 50 |
| `bl` | `-- 32` | Code of a space | 69 |
| `bye` | `--` | Restore terminal and exit pyforth | 79 |
| `case` | `x --` | case ... of ... endof ... endcase | 58 |
| `catch` | `xt -- 0 \| code` | Run xt and trap errors | 59 |
| `ceil` | `x -- n` | Round up | 51 |
| `changed` | `--` | List new and redefined words in definition order | 54 |
| `char` | `-- n` | Code of the next character | 80 |
| `checkpoint` | `--` | Set the baseline for CHANGED without writing | 54 |
| `clear` | `... --` | Empty the data stack | 44 |
| `close-file` | `file -- ior` | Close a file | 73 |
| `constant` | `x --` | Define constant: &lt;val&gt; constant &lt;name&gt; | 53 |
| `contains?` | `s part -- flag` | Test for a substring, case sensitive | 63 |
| `continue` | `--` | Skip to the next iteration; in +LOOP push the step first | 57 |
| `copy` | `collection -- copy` | Make a shallow copy of a list or dictionary | 65 |
| `cos` | `rad -- r` | Cosine | 51 |
| `count` | `list x -- n` | Count matching items | 65 |
| `cr` | `--` | Print a newline | 69 |
| `create-file` | `path fam -- file ior` | Create or truncate a UTF-8 text file | 72 |
| `cwd` | `-- path` | Current working directory | 74 |
| `decimal` | `--` | Set numeric base to 10 | 50 |
| `defer` | `--` | Declare a forward word; it throws until IS: defer &lt;name&gt; | 55 |
| `delete` | `collection key -- collection` | Delete a key or list index in place | 66 |
| `depth` | `-- n` | Push current stack item count | 44 |
| `dict` | `pairs -- dict` | Convert key/value pairs to a dictionary | 65 |
| `dir-exists?` | `path -- flag` | True if path is a directory | 74 |
| `do` | `limit start --` | Loop toward limit, excluding it; equal bounds skip | 56 |
| `drop` | `a --` | Discard top stack item | 42 |
| `dup` | `a -- a a` | Duplicate top stack item | 42 |
| `e` | `-- x` | Euler's number | 52 |
| `each` | `list xt --` | Run xt for side effects on each item in list | 67 |
| `ecr` | `--` | Newline on standard error | 70 |
| `else` | `--` | Alternative branch of IF | 56 |
| `emit` | `n --` | Print character for Unicode code point n | 69 |
| `endcase` | `--` | End of CASE | 58 |
| `endfor` | `--` | End a FOR loop | 57 |
| `endof` | `--` | End an OF branch | 58 |
| `ends-with?` | `s suffix -- flag` | Check string suffix | 63 |
| `epoch` | `-- ms` | Current Unix time in integer milliseconds | 76 |
| `etype` | `x --` | Print to standard error | 70 |
| `evaluate` | `s --` | Run a string as Forth | 81 |
| `execute` | `xt --` | Invoke execution token on top of stack | 59 |
| `exit` | `--` | Return from the current word | 58 |
| `extend` | `list iterable -- list` | Extend list in place | 64 |
| `file-exists?` | `path -- flag` | True if path is a regular file | 74 |
| `file-size` | `path -- n` | File size in bytes | 74 |
| `filter` | `list xt -- list2` | Keep items where xt leaves truthy value | 67 |
| `float` | `x -- r` | Convert to float | 51 |
| `floor` | `x -- n` | Round down | 51 |
| `for` | `iterable --` | Push each item and run FOR ... ENDFOR | 57 |
| `format` | `args tmpl -- s` | Format tmpl using Python str.format | 63 |
| `get` | `seq key -- val` | Fetch key/index from dict, list, or str | 61 |
| `get-default` | `dict key default -- value` | Look up a key with a fallback | 66 |
| `getenv` | `name -- s` | Environment variable, or an empty string | 77 |
| `help` | `--` | Show stack effect &amp; docs: help &lt;word&gt; | 80 |
| `hex` | `--` | Set numeric base to 16 | 50 |
| `i` | `-- n` | Current loop index (zero based for FOR) | 57 |
| `if` | `f --` | if ... else ... then | 56 |
| `immediate` | `--` | Run the last named definition at compile time | 45 |
| `in?` | `seq item -- flag` | Push True if item is in seq | 49 |
| `include` | `path --` | Load and execute a Forth file | 75 |
| `index` | `list x -- index` | Find the first matching item | 65 |
| `insert` | `list index x -- list` | Insert x at index in place | 64 |
| `int` | `x -- n` | Convert to integer | 51 |
| `invert` | `a -- f` | Logical not | 49 |
| `is` | `xt --` | Bind execution token to deferred word: &lt;xt&gt; is &lt;name&gt; | 55 |
| `items` | `dict -- list` | Dictionary key/value pairs as tuples | 66 |
| `j` | `-- n` | Outer loop index | 57 |
| `join` | `list sep -- s` | Join list items into string with sep | 62 |
| `key` | `-- n` | Wait for one keypress | 71 |
| `keys` | `dict -- list` | Dictionary keys in insertion order | 65 |
| `leave` | `--` | Exit the current loop | 57 |
| `len` | `seq -- n` | Length | 61 |
| `list` | `iterable -- list` | Convert an iterable to a list | 65 |
| `literal` | `x --` | Compile a value for later use (run time -- x) | 45 |
| `ln` | `x -- r` | Natural log | 52 |
| `loop` | `--` | Add 1 to the index and repeat | 56 |
| `lower` | `s -- s2` | Convert string to lowercase | 62 |
| `lshift` | `n u -- n2` | Shift n left by u bits | 52 |
| `map` | `list xt -- list2` | Apply xt to each item in list | 67 |
| `marker` | `--` | Create rollback checkpoint: marker &lt;name&gt; | 54 |
| `max` | `a b -- max` | Larger of two items | 47 |
| `min` | `a b -- min` | Smaller of two items | 47 |
| `mod` | `a b -- r` | Remainder | 46 |
| `mono-ms` | `-- ms` | Monotonic milliseconds for elapsed timing | 76 |
| `ms` | `n --` | Wait n milliseconds | 76 |
| `negate` | `n -- -n` | Change sign | 47 |
| `next-arg` | `-- s` | Remove and return argument 1, or an empty string | 77 |
| `nl` | `-- s` | Push a newline string | 61 |
| `octal` | `--` | Set numeric base to 8 | 50 |
| `of` | `x --` | Run branch if x equals the selector | 58 |
| `open-file` | `path fam -- file ior` | Open an existing UTF-8 text file | 72 |
| `or` | `a b -- f` | Logical or | 49 |
| `over` | `a b -- a b a` | Copy second item to top | 42 |
| `page` | `--` | Clear terminal screen and reset cursor to top | 71 |
| `path-join` | `dir name -- path` | Join filesystem path components | 74 |
| `pi` | `-- x` | Pi | 52 |
| `pick` | `... u -- ... x` | Copy item u, zero is the top | 43 |
| `pop` | `list index -- x` | Remove and return the item at index | 65 |
| `prompt` | `-- text` | Read the prompt template. Set with TO PROMPT | 71 |
| `py-call` | `a1..an n fn -- [res]` | Call Python function with n args | 81 |
| `py-eval` | `expr -- val` | Evaluate Python expression string | 81 |
| `py:` | `--` | Start a Python block; end it with ;py on its own line | 81 |
| `r/o` | `-- fam` | Read-only file access mode | 73 |
| `r/w` | `-- fam` | Read/write file access mode | 73 |
| `r>` | `-- a` | Move top item from return stack to data stack | 44 |
| `r@` | `-- a` | Copy top of return stack to data stack | 44 |
| `range` | `end start -- list` | Push list(range(start, end)) | 66 |
| `range-step` | `start stop step -- list` | Push a range with the given step | 66 |
| `read-file` | `path -- text` | Read a whole file | 72 |
| `read-line` | `file -- s flag ior` | Read a line without its terminator; flag is false at EOF | 73 |
| `recurse` | `--` | Call the word being defined | 55 |
| `reduce` | `list initial xt -- result` | Fold left using xt | 67 |
| `remove` | `list x -- list` | Remove the first matching item in place | 64 |
| `repeat` | `--` | End of BEGIN ... WHILE | 58 |
| `replace` | `s old new -- s2` | Replace occurrences of old with new | 63 |
| `require` | `path --` | Include a file only once | 75 |
| `reverse` | `seq -- seq2` | Reversed copy of a list or string | 66 |
| `roll` | `... u -- ...` | Move item u to top, zero is the top | 43 |
| `rot` | `a b c -- b c a` | Rotate top three items | 42 |
| `round` | `x -- n` | Round, ties to even | 51 |
| `rshift` | `n u -- n2` | Shift n right by u bits | 52 |
| `s"` | `-- s` | Push a string, same as "text" | 61 |
| `save-file` | `-- path` | Session path, initially empty. Set with TO | 54 |
| `save-word` | `--` | Save one named colon definition: save-word name | 55 |
| `save-words` | `--` | Save pending definitions to SAVE-FILE in order | 55 |
| `see` | `--` | Decompile word definition: see &lt;word&gt; | 80 |
| `set` | `seq val key -- seq` | Set key/index on dict or list | 65 |
| `setenv` | `value name --` | Set an environment variable | 77 |
| `sh>` | `command -- text` | Run a shell command and capture its output | 78 |
| `sin` | `rad -- r` | Sine | 51 |
| `slice` | `seq i j -- sub` | Slice seq[i:j] | 61 |
| `sort` | `list -- list2` | Sorted copy | 66 |
| `sort-by` | `seq xt -- list` | Stable sorted copy using xt ( item -- key ) | 67 |
| `space` | `--` | Print one space | 70 |
| `spaces` | `n --` | Print n spaces | 70 |
| `split` | `s sep -- list` | Split string s by separator sep | 61 |
| `sqrt` | `x -- r` | Square root | 51 |
| `starts-with?` | `s prefix -- flag` | Check string prefix | 63 |
| `state` | `-- flag` | True while compiling, false when interpreting | 45 |
| `status-off` | `--` | Disable bottom stack status bar | 79 |
| `status-on` | `--` | Enable inverted bottom stack status bar | 79 |
| `str` | `x -- s` | Convert to string | 61 |
| `strip` | `s -- s2` | Strip leading and trailing whitespace | 62 |
| `style` | `name --` | Apply a terminal style. Use "reset" to finish | 71 |
| `swap` | `a b -- b a` | Swap top two items | 42 |
| `synonym` | `--` | Alias an existing word: synonym &lt;new&gt; &lt;old&gt; | 55 |
| `system` | `cmd -- code` | Run shell command and push exit code | 78 |
| `tan` | `rad -- r` | Tangent | 52 |
| `then` | `--` | End of IF | 56 |
| `throw` | `n --` | Raise error n unless n is 0 | 60 |
| `time&date` | `-- sec min hour day month year` | Current local time and date | 76 |
| `to` | `x --` | Update value: &lt;new&gt; to &lt;name&gt; | 53 |
| `to-base` | `n base -- s` | Format an integer in the given base | 50 |
| `tuple` | `iterable -- tuple` | Convert an iterable to a tuple | 65 |
| `type` | `s --` | Print string without trailing space | 70 |
| `typeof` | `x --` | Print Python type name of top item | 71 |
| `unsetenv` | `name --` | Remove an environment variable | 78 |
| `until` | `f --` | Repeat until true | 57 |
| `update` | `dict other -- dict` | Update a dictionary in place | 66 |
| `upper` | `s -- s2` | Convert string to uppercase | 62 |
| `value` | `x --` | Define mutable value: &lt;val&gt; value &lt;name&gt; | 53 |
| `values` | `dict -- list` | Dictionary values in insertion order | 66 |
| `variable` | `--` | Declare variable initialized to 0: variable &lt;name&gt; | 53 |
| `w/o` | `-- fam` | Write-only file access mode | 74 |
| `while` | `f --` | Continue the loop while true | 58 |
| `words` | `--` | List all dictionary words in columns | 81 |
| `words-in` | `--` | List words in a category: words-in &lt;category&gt; | 81 |
| `words-like` | `--` | Print words matching substring: words-like &lt;pat&gt; | 81 |
| `write-file` | `text path --` | Replace a file | 72 |
| `write-line` | `s file -- ior` | Write a line and newline | 73 |
| `xor` | `a b -- x` | Bitwise exclusive or | 49 |
| `{:` | `... --` | Name local values in a definition | 55 |
| `{}` | `-- dict` | Push a new empty Python dict | 64 |

## Both programs / stdlib.fs (29)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `-rot` | `a b c -- c a b` | Move the top item below the next two | 42 |
| `0!=` | `n -- flag` | True if n is not zero | 49 |
| `0==` | `n -- flag` | True if n equals zero | 48 |
| `1+` | `n -- n+1` | Add one | 47 |
| `1-` | `n -- n-1` | Subtract one | 47 |
| `2drop` | `a b --` | Discard top pair of items | 43 |
| `2dup` | `a b -- a b a b` | Duplicate top pair of items | 43 |
| `2over` | `a b c d -- a b c d a b` | Copy the second pair to the top | 43 |
| `append-line` | `x path --` | Append a value and a newline to a text file | 72 |
| `args` | `-- list` | Return script arguments as a list, excluding the program name | 77 |
| `between?` | `n lo hi -- flag` | True if lo &lt;= n &lt;= hi | 49 |
| `date` | `-- s` | Return the local date as YYYY-MM-DD | 76 |
| `die` | `message --` | Print a message to standard error and exit with status 1 | 79 |
| `first` | `seq -- x` | Get the first element of a sequence | 68 |
| `getenv-or` | `name default -- value` | Use the default when an environment variable is unset or empty | 77 |
| `last` | `seq -- x` | Get the last element of a sequence | 68 |
| `lines` | `str -- list` | Split a string at line boundaries | 62 |
| `nip` | `a b -- b` | Drop second item | 43 |
| `partition` | `seq xt -- yes no` | Split by predicate ( item -- flag ), matches first. Preserve order in both lists. | 67 |
| `phi` | `-- x` | Golden ratio constant | 52 |
| `println` | `x --` | Print a value followed by a newline | 70 |
| `read-lines` | `path -- list` | Read a text file into a list of lines | 72 |
| `sh` | `cmd$ --` | Run a shell command and discard its exit code | 78 |
| `sh?` | `cmd$ -- ok?` | Run a shell command and return true for exit code zero | 78 |
| `skip` | `seq n -- seq2` | Skip the first n elements | 68 |
| `sum` | `list -- total` | Add the numbers in a list | 68 |
| `take` | `seq n -- seq2` | Take the first n elements | 68 |
| `time` | `-- s` | Return the local time as HH:MM:SS | 76 |
| `tuck` | `a b -- b a b` | Copy top item below second item | 43 |

## Both programs / pyforth.fs (6)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `0<>` | `n -- flag` | Alias for 0!= | 49 |
| `0=` | `n -- flag` | Alias for 0== | 49 |
| `break` | `--` | Alias for leave | 57 |
| `cls` | `... --` | Clear the screen and empty the data stack | 71 |
| `endif` | `--` | Alias for then | 56 |
| `q` | `--` | Alias for bye | 79 |

## Optional in either program (32)

Run `"extras.fs" require` from the distribution directory. These words are absent from both default sessions.

`acos` `all?` `any?` `array` `asin` `atan` `atan2` `average` `clamp` `cube` `deg>rad` `empty?` `enum` `enumerate` `even?` `exp` `find` `flatten` `gcd` `hypot` `isqrt` `lcm` `log10` `merged` `odd?` `prod` `rad>deg` `rest` `sq` `unique` `within` `zip`
