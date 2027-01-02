# PyForth and PFSH 2.7.7 vocabulary

With the bundled configuration, **PyForth has 270 names**. **PFSH has 294**, including every PyForth name. Personal configuration can add or replace words.

Run `python3 pfsh.py` for PFSH. Use `words-in shell` there to list its additions. Use `[defined] cd .` in either interpreter to check the current session.

The [PDF reference](pyforth-reference.pdf) gives stack effects and examples. The page numbers below refer to that manual.

## PFSH only (24)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `$!` | `-- id` | Most recently assigned job number, initially zero | 98 |
| `bg` | `id --` | Resume a job in the background (POSIX) | 99 |
| `capture` | `argv -- text status` | Capture stdout, keeping final newlines | 97 |
| `cd` | `path --` | Change directory and update PWD and OLDPWD | 96 |
| `dirs` | `-- list` | Current directory, then saved paths newest first | 96 |
| `env` | `-- dict` | Copy the current environment | 97 |
| `fg` | `id -- status` | Resume a job in the foreground and wait (POSIX) | 99 |
| `glob` | `pattern -- list` | Return sorted matching paths, expanding ~ | 96 |
| `history` | `-- list` | Input history, oldest first, or [] if unavailable | 97 |
| `history-clear` | `--` | Clear readline history for this session | 97 |
| `jobs` | `--` | Print tracked jobs and their current states | 98 |
| `kill` | `id --` | Request termination of a job group with TERM (POSIX) | 99 |
| `pid` | `-- n` | Process ID of this interpreter | 98 |
| `pipe` | `stages -- status` | Run argument lists as a native pipeline | 97 |
| `pipe&` | `stages -- id` | Start a background pipeline (POSIX) | 98 |
| `pipe>` | `stages -- text status` | Capture the final stage as UTF-8 text | 97 |
| `popd` | `--` | Return to the most recently saved directory | 96 |
| `pushd` | `path --` | Change directory and save the previous directory | 96 |
| `pwd` | `--` | Print the current directory and a newline | 96 |
| `run` | `argv -- status` | Run a program with literal string arguments | 97 |
| `signal` | `id name --` | Send a named signal to a job group (POSIX) | 99 |
| `spawn` | `argv -- id` | Start a background process (POSIX) | 98 |
| `wait` | `id -- status` | Wait for a job to stop or finish (POSIX) | 98 |
| `which` | `name -- path` | Find an executable on PATH or return "" | 96 |

## Both programs / built into pyforth.py (234)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `!` | `val addr --` | Store into a variable | 68 |
| `!=` | `a b -- f` | Not equal | 62 |
| `$?` | `-- n` | Exit status of the last shell command | 92 |
| `'` | `-- xt` | Push execution token of &lt;word&gt; | 73 |
| `(` | `--` | Comment up to ) | 94 |
| `()` | `-- tuple` | Push an empty tuple | 78 |
| `(bye)` | `n --` | Exit with status n | 74 |
| `*` | `a b -- a*b` | Multiply or repeat | 60 |
| `**` | `a b -- a**b` | Power | 61 |
| `*/` | `a b c -- a*b//c` | Scale | 61 |
| `*/mod` | `a b c -- rem quot` | Scale with remainder | 61 |
| `+` | `a b -- a+b` | Add or concatenate | 60 |
| `+!` | `n addr --` | Increment a variable by n | 68 |
| `+loop` | `step --` | Step the index and repeat | 70 |
| `-` | `a b -- a-b` | Subtract | 60 |
| `.` | `x --` | Pop and print item followed by a space | 83 |
| `."` | `--` | Print the text up to " | 83 |
| `.(` | `--` | Print text up to ): .( hi) | 83 |
| `.r` | `x width --` | Print right-aligned in the current base | 83 |
| `.s` | `--` | Non-destructively display stack contents | 58 |
| `/` | `a b -- a/b` | Divide, float result | 60 |
| `//` | `a b -- q` | Floor division | 60 |
| `/mod` | `a b -- rem quot` | Floor division with remainder | 60 |
| `2swap` | `a b c d -- c d a b` | Exchange the top two pairs | 56 |
| `:` | `--` | Start a named definition: : name ... ; | 67 |
| `:noname` | `-- xt` | Start an anonymous definition | 67 |
| `:}` | `--` | End a list of locals | 69 |
| `;` | `--` | End a definition | 67 |
| `;py` | `--` | Run bare Python or compile a named Python word | 95 |
| `<` | `a b -- f` | Less than | 62 |
| `<=` | `a b -- f` | Less or equal | 62 |
| `==` | `a b -- f` | Equal | 62 |
| `>` | `a b -- f` | Greater than | 62 |
| `>=` | `a b -- f` | Greater or equal | 62 |
| `>r` | `a --` | Move top item onto return stack | 58 |
| `>string` | `xt -- str` | Run xt and capture standard output as text | 73 |
| `?` | `addr --` | Fetch and print a variable | 68 |
| `?dup` | `x -- x x \| 0` | Duplicate only if true | 57 |
| `@` | `addr -- val` | Fetch a variable | 68 |
| `[` | `--` | Pause compilation to interpret source | 59 |
| `[']` | `-- xt` | Compile execution token of &lt;word&gt; inside : ... ; | 73 |
| `[]` | `-- list` | Push a new empty Python list | 78 |
| `[defined]` | `"name" -- flag` | Test whether a word is defined at compile time or interpretation | 94 |
| `[undefined]` | `"name" -- flag` | Inverse of [DEFINED] | 94 |
| `\` | `--` | Comment to end of line | 94 |
| `]` | `--` | Resume the current definition after [ | 59 |
| `abort` | `--` | Throw -1 | 74 |
| `abort"` | `flag --` | If true, throw -2 with a message: abort" msg" | 74 |
| `abs` | `n -- \|n\|` | Absolute value | 61 |
| `accept` | `-- s` | Read a line of input | 84 |
| `again` | `--` | Repeat forever | 72 |
| `and` | `a b -- f` | Logical and | 63 |
| `append` | `list x -- list` | Add x to the end of the list | 78 |
| `append-file` | `text path --` | Append text to a UTF-8 file | 86 |
| `arg` | `n -- s` | Argument n, or an empty string; 0 is the program | 91 |
| `argc` | `-- n` | Argument count, including the program name | 91 |
| `assert` | `flag --` | Throw -256 if the flag is false | 74 |
| `base` | `-- addr` | Address of the numeric base (2 through 36) | 64 |
| `base-to` | `s base -- n` | Parse an integer in the given base | 64 |
| `begin` | `--` | Start an until, again or while/repeat loop | 71 |
| `binary` | `--` | Set numeric base to 2 | 64 |
| `bl` | `-- 32` | Code of a space | 83 |
| `bye` | `--` | Restore terminal and exit pyforth | 93 |
| `case` | `x --` | case ... of ... endof ... endcase | 72 |
| `catch` | `xt -- 0 \| code` | Run xt and trap errors | 73 |
| `ceil` | `x -- n` | Round up | 65 |
| `changed` | `--` | List new and redefined words in definition order | 68 |
| `char` | `-- n` | Code of the next character | 94 |
| `checkpoint` | `--` | Set the baseline for CHANGED without writing | 68 |
| `clear` | `... --` | Empty the data stack | 58 |
| `close-file` | `file -- ior` | Close a file | 87 |
| `constant` | `x --` | Define a constant. Save with a direct literal | 67 |
| `contains?` | `s part -- flag` | Test for a substring, case sensitive | 77 |
| `continue` | `--` | Skip to the next iteration; in +LOOP push the step first | 71 |
| `copy` | `collection -- copy` | Make a shallow copy of a list or dictionary | 79 |
| `cos` | `rad -- r` | Cosine | 65 |
| `count` | `list x -- n` | Count matching items | 79 |
| `cr` | `--` | Print a newline | 83 |
| `create-file` | `path fam -- file ior` | Create or truncate a UTF-8 text file | 86 |
| `cwd` | `-- path` | Current working directory | 88 |
| `decimal` | `--` | Set numeric base to 10 | 64 |
| `defer` | `--` | Declare a forward word; it throws until IS: defer &lt;name&gt; | 69 |
| `delete` | `collection key -- collection` | Delete a key or list index in place | 80 |
| `depth` | `-- n` | Push current stack item count | 58 |
| `dict` | `pairs -- dict` | Convert key/value pairs to a dictionary | 79 |
| `dir-exists?` | `path -- flag` | True if path is a directory | 88 |
| `do` | `limit start --` | Loop toward limit, excluding it; equal bounds skip | 70 |
| `drop` | `a --` | Discard top stack item | 56 |
| `dup` | `a -- a a` | Duplicate top stack item | 56 |
| `e` | `-- x` | Euler's number | 66 |
| `each` | `list xt --` | Run xt for side effects on each item in list | 81 |
| `ecr` | `--` | Newline on standard error | 84 |
| `else` | `--` | Alternative branch of IF | 70 |
| `emit` | `n --` | Print character for Unicode code point n | 83 |
| `endcase` | `--` | End of CASE | 72 |
| `endfor` | `--` | End a FOR loop | 71 |
| `endof` | `--` | End an OF branch | 72 |
| `ends-with?` | `s suffix -- flag` | Check string suffix | 77 |
| `epoch` | `-- ms` | Current Unix time in integer milliseconds | 90 |
| `etype` | `x --` | Print to standard error | 84 |
| `evaluate` | `s --` | Run a string as Forth | 95 |
| `execute` | `xt --` | Invoke execution token on top of stack | 73 |
| `exit` | `--` | Return from the current word | 72 |
| `extend` | `list iterable -- list` | Extend list in place | 78 |
| `file-exists?` | `path -- flag` | True if path is a regular file | 88 |
| `file-size` | `path -- n` | File size in bytes | 88 |
| `filter` | `list xt -- list2` | Keep items where xt leaves truthy value | 81 |
| `float` | `x -- r` | Convert to float | 65 |
| `floor` | `x -- n` | Round down | 65 |
| `for` | `iterable --` | Push each item and run FOR ... ENDFOR | 71 |
| `format` | `args tmpl -- s` | Format tmpl using Python str.format | 77 |
| `get` | `seq key -- val` | Fetch key/index from dict, list, or str | 75 |
| `get-default` | `dict key default -- value` | Look up a key with a fallback | 80 |
| `getenv` | `name -- s` | Environment variable, or an empty string | 91 |
| `help` | `--` | Show stack effect &amp; docs: help &lt;word&gt; | 94 |
| `hex` | `--` | Set numeric base to 16 | 64 |
| `i` | `-- n` | Current loop index (zero based for FOR) | 71 |
| `if` | `f --` | if ... else ... then | 70 |
| `immediate` | `--` | Run the last named definition at compile time | 59 |
| `in?` | `seq item -- flag` | Push True if item is in seq | 63 |
| `include` | `path --` | Load and execute a Forth file | 89 |
| `index` | `list x -- index` | Find the first matching item | 79 |
| `insert` | `list index x -- list` | Insert x at index in place | 78 |
| `int` | `x -- n` | Convert to integer | 65 |
| `invert` | `a -- f` | Logical not | 63 |
| `is` | `xt --` | Bind execution token to deferred word: &lt;xt&gt; is &lt;name&gt; | 69 |
| `items` | `dict -- list` | Dictionary key/value pairs as tuples | 80 |
| `j` | `-- n` | Outer loop index | 71 |
| `join` | `list sep -- s` | Join list items into string with sep | 76 |
| `key` | `-- n` | Wait for one keypress | 85 |
| `keys` | `dict -- list` | Dictionary keys in insertion order | 79 |
| `leave` | `--` | Exit the current loop | 71 |
| `len` | `seq -- n` | Length | 75 |
| `list` | `iterable -- list` | Convert an iterable to a list | 79 |
| `literal` | `x --` | Compile a value for later use (run time -- x) | 59 |
| `ln` | `x -- r` | Natural log | 66 |
| `loop` | `--` | Add 1 to the index and repeat | 70 |
| `lower` | `s -- s2` | Convert string to lowercase | 76 |
| `lshift` | `n u -- n2` | Shift n left by u bits | 66 |
| `map` | `list xt -- list2` | Apply xt to each item in list | 81 |
| `marker` | `--` | Create rollback checkpoint: marker &lt;name&gt; | 68 |
| `max` | `a b -- max` | Larger of two items | 61 |
| `min` | `a b -- min` | Smaller of two items | 61 |
| `mod` | `a b -- r` | Remainder | 60 |
| `mono-ms` | `-- ms` | Monotonic milliseconds for elapsed timing | 90 |
| `ms` | `n --` | Wait n milliseconds | 90 |
| `negate` | `n -- -n` | Change sign | 61 |
| `next-arg` | `-- s` | Remove and return argument 1, or an empty string | 91 |
| `nl` | `-- s` | Push a newline string | 75 |
| `octal` | `--` | Set numeric base to 8 | 64 |
| `of` | `x --` | Run branch if x equals the selector | 72 |
| `open-file` | `path fam -- file ior` | Open an existing UTF-8 text file | 86 |
| `or` | `a b -- f` | Logical or | 63 |
| `over` | `a b -- a b a` | Copy second item to top | 56 |
| `page` | `--` | Clear terminal screen and reset cursor to top | 85 |
| `path-join` | `dir name -- path` | Join filesystem path components | 88 |
| `pi` | `-- x` | Pi | 66 |
| `pick` | `... u -- ... x` | Copy item u, zero is the top | 57 |
| `pop` | `list index -- x` | Remove and return the item at index | 79 |
| `prompt` | `-- text` | Read the prompt template. Set with TO PROMPT | 85 |
| `py-call` | `a1..an n fn -- [res]` | Call Python function with n args | 95 |
| `py-eval` | `expr -- val` | Evaluate Python expression string | 95 |
| `py:` | `--` | Start Python. Add a name to define a callable word | 95 |
| `r/o` | `-- fam` | Read-only file access mode | 87 |
| `r/w` | `-- fam` | Read/write file access mode | 87 |
| `r>` | `-- a` | Move top item from return stack to data stack | 58 |
| `r@` | `-- a` | Copy top of return stack to data stack | 58 |
| `range` | `end start -- list` | Push list(range(start, end)) | 80 |
| `range-step` | `start stop step -- list` | Push a range with the given step | 80 |
| `read-file` | `path -- text` | Read a whole file | 86 |
| `read-line` | `file -- s flag ior` | Read a line without its terminator; flag is false at EOF | 87 |
| `recurse` | `--` | Call the word being defined | 69 |
| `reduce` | `list initial xt -- result` | Fold left using xt | 81 |
| `remove` | `list x -- list` | Remove the first matching item in place | 78 |
| `repeat` | `--` | End of BEGIN ... WHILE | 72 |
| `replace` | `s old new -- s2` | Replace occurrences of old with new | 77 |
| `require` | `path --` | Include a file only once | 89 |
| `reverse` | `seq -- seq2` | Reversed copy of a list or string | 80 |
| `roll` | `... u -- ...` | Move item u to top, zero is the top | 57 |
| `rot` | `a b c -- b c a` | Rotate top three items | 56 |
| `round` | `x -- n` | Round, ties to even | 65 |
| `rshift` | `n u -- n2` | Shift n right by u bits | 66 |
| `s"` | `-- s` | Push a string, same as "text" | 75 |
| `save-file` | `-- path` | Session path, initially empty. Set with TO | 68 |
| `save-word` | `--` | Save a colon word, named Python word or literal constant | 69 |
| `save-words` | `--` | Save pending definitions to SAVE-FILE in order | 69 |
| `see` | `--` | Decompile word definition: see &lt;word&gt; | 94 |
| `set` | `seq val key -- seq` | Set key/index on dict or list | 79 |
| `setenv` | `value name --` | Set an environment variable | 91 |
| `sh>` | `command -- text` | Run a shell command and capture its output | 92 |
| `sin` | `rad -- r` | Sine | 65 |
| `slice` | `seq i j -- sub` | Slice seq[i:j] | 75 |
| `sort` | `list -- list2` | Sorted copy | 80 |
| `sort-by` | `seq xt -- list` | Stable sorted copy using xt ( item -- key ) | 81 |
| `space` | `--` | Print one space | 84 |
| `spaces` | `n --` | Print n spaces | 84 |
| `split` | `s sep -- list` | Split string s by separator sep | 75 |
| `sqrt` | `x -- r` | Square root | 65 |
| `starts-with?` | `s prefix -- flag` | Check string prefix | 77 |
| `state` | `-- flag` | True while compiling, false when interpreting | 59 |
| `status-off` | `--` | Disable bottom stack status bar | 93 |
| `status-on` | `--` | Enable inverted bottom stack status bar | 93 |
| `str` | `x -- s` | Convert to string | 75 |
| `strip` | `s -- s2` | Strip leading and trailing whitespace | 76 |
| `style` | `name --` | Apply a terminal style. Use "reset" to finish | 85 |
| `swap` | `a b -- b a` | Swap top two items | 56 |
| `synonym` | `--` | Alias an existing word: synonym &lt;new&gt; &lt;old&gt; | 69 |
| `system` | `cmd -- code` | Run shell command and push exit code | 92 |
| `tan` | `rad -- r` | Tangent | 66 |
| `then` | `--` | End of IF | 70 |
| `throw` | `n --` | Raise error n unless n is 0 | 74 |
| `time&date` | `-- sec min hour day month year` | Current local time and date | 90 |
| `to` | `x --` | Update value: &lt;new&gt; to &lt;name&gt; | 67 |
| `to-base` | `n base -- s` | Format an integer in the given base | 64 |
| `tuple` | `iterable -- tuple` | Convert an iterable to a tuple | 79 |
| `type` | `s --` | Print string without trailing space | 84 |
| `typeof` | `x --` | Print Python type name of top item | 85 |
| `unsetenv` | `name --` | Remove an environment variable | 92 |
| `until` | `f --` | Repeat until true | 71 |
| `update` | `dict other -- dict` | Update a dictionary in place | 80 |
| `upper` | `s -- s2` | Convert string to uppercase | 76 |
| `value` | `x --` | Define mutable value: &lt;val&gt; value &lt;name&gt; | 67 |
| `values` | `dict -- list` | Dictionary values in insertion order | 80 |
| `variable` | `--` | Declare variable initialized to 0: variable &lt;name&gt; | 67 |
| `w/o` | `-- fam` | Write-only file access mode | 88 |
| `while` | `f --` | Continue the loop while true | 72 |
| `words` | `--` | List all dictionary words in columns | 95 |
| `words-in` | `--` | List words in a category: words-in &lt;category&gt; | 95 |
| `words-like` | `--` | Print words matching substring: words-like &lt;pat&gt; | 95 |
| `write-file` | `text path --` | Replace a file | 86 |
| `write-line` | `s file -- ior` | Write a line and newline | 87 |
| `xor` | `a b -- x` | Bitwise exclusive or | 63 |
| `{:` | `... --` | Name local values in a definition | 69 |
| `{}` | `-- dict` | Push a new empty Python dict | 78 |

## Both programs / stdlib.fs (30)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `-rot` | `a b c -- c a b` | Move the top item below the next two | 56 |
| `0!=` | `n -- flag` | True if n is not zero | 63 |
| `0==` | `n -- flag` | True if n equals zero | 62 |
| `1+` | `n -- n+1` | Add one | 61 |
| `1-` | `n -- n-1` | Subtract one | 61 |
| `2drop` | `a b --` | Discard top pair of items | 57 |
| `2dup` | `a b -- a b a b` | Duplicate top pair of items | 57 |
| `2over` | `a b c d -- a b c d a b` | Copy the second pair to the top | 57 |
| `append-line` | `x path --` | Append a value and a newline to a text file | 86 |
| `args` | `-- list` | Return script arguments as a list, excluding the program name | 91 |
| `between?` | `n lo hi -- flag` | True if lo &lt;= n &lt;= hi | 63 |
| `date` | `-- s` | Return the local date as YYYY-MM-DD | 90 |
| `die` | `message --` | Print a message to standard error and exit with status 1 | 93 |
| `first` | `seq -- x` | Get the first element of a sequence | 82 |
| `getenv-or` | `name default -- value` | Use the default when an environment variable is unset or empty | 91 |
| `last` | `seq -- x` | Get the last element of a sequence | 82 |
| `lines` | `str -- list` | Split a string at line boundaries | 76 |
| `nip` | `a b -- b` | Drop second item | 57 |
| `partition` | `seq xt -- yes no` | Split by predicate ( item -- flag ), matches first. Preserve order in both lists. | 81 |
| `phi` | `-- x` | Golden ratio constant | 66 |
| `println` | `x --` | Print a value followed by a newline | 84 |
| `read-lines` | `path -- list` | Read a text file into a list of lines | 86 |
| `sh` | `cmd$ --` | Run a shell command and discard its exit code | 92 |
| `sh?` | `cmd$ -- ok?` | Run a shell command and return true for exit code zero | 92 |
| `skip` | `seq n -- seq2` | Skip the first n elements | 82 |
| `sum` | `list -- total` | Add the numbers in a list | 82 |
| `take` | `seq n -- seq2` | Take the first n elements | 82 |
| `time` | `-- s` | Return the local time as HH:MM:SS | 90 |
| `tuck` | `a b -- b a b` | Copy top item below second item | 57 |
| `version` | `-- str` | Pushes the pyforth version string to stack | 93 |

## Both programs / pyforth.fs (6)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `0<>` | `n -- flag` | Alias for 0!= | 63 |
| `0=` | `n -- flag` | Alias for 0== | 63 |
| `break` | `--` | Alias for leave | 71 |
| `cls` | `... --` | Clear the screen and empty the data stack | 85 |
| `endif` | `--` | Alias for then | 70 |
| `q` | `--` | Alias for bye | 93 |

## Optional in either program (32)

Run `"extras.fs" require` from the distribution directory. These words are absent from both default sessions.

`acos` `all?` `any?` `array` `asin` `atan` `atan2` `average` `clamp` `cube` `deg>rad` `empty?` `enum` `enumerate` `even?` `exp` `find` `flatten` `gcd` `hypot` `isqrt` `lcm` `log10` `merged` `odd?` `prod` `rad>deg` `rest` `sq` `unique` `within` `zip`
