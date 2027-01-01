# PyForth and PFSH 2.7.6 vocabulary

With the bundled configuration, **PyForth has 270 names**. **PFSH has 294**, including every PyForth name. Personal configuration can add or replace words.

Run `python3 pfsh.py` for PFSH. Use `words-in shell` there to list its additions. Use `[defined] cd .` in either interpreter to check the current session.

The [PDF reference](pyforth-reference.pdf) gives stack effects and examples. The page numbers below refer to that manual.

## PFSH only (24)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `$!` | `-- id` | Most recently assigned job number, initially zero | 97 |
| `bg` | `id --` | Resume a job in the background (POSIX) | 98 |
| `capture` | `argv -- text status` | Capture stdout, keeping final newlines | 96 |
| `cd` | `path --` | Change directory and update PWD and OLDPWD | 95 |
| `dirs` | `-- list` | Current directory, then saved paths newest first | 95 |
| `env` | `-- dict` | Copy the current environment | 96 |
| `fg` | `id -- status` | Resume a job in the foreground and wait (POSIX) | 98 |
| `glob` | `pattern -- list` | Return sorted matching paths, expanding ~ | 95 |
| `history` | `-- list` | Input history, oldest first, or [] if unavailable | 96 |
| `history-clear` | `--` | Clear readline history for this session | 96 |
| `jobs` | `--` | Print tracked jobs and their current states | 97 |
| `kill` | `id --` | Request termination of a job group with TERM (POSIX) | 98 |
| `pid` | `-- n` | Process ID of this interpreter | 97 |
| `pipe` | `stages -- status` | Run argument lists as a native pipeline | 96 |
| `pipe&` | `stages -- id` | Start a background pipeline (POSIX) | 97 |
| `pipe>` | `stages -- text status` | Capture the final stage as UTF-8 text | 96 |
| `popd` | `--` | Return to the most recently saved directory | 95 |
| `pushd` | `path --` | Change directory and save the previous directory | 95 |
| `pwd` | `--` | Print the current directory and a newline | 95 |
| `run` | `argv -- status` | Run a program with literal string arguments | 96 |
| `signal` | `id name --` | Send a named signal to a job group (POSIX) | 98 |
| `spawn` | `argv -- id` | Start a background process (POSIX) | 97 |
| `wait` | `id -- status` | Wait for a job to stop or finish (POSIX) | 97 |
| `which` | `name -- path` | Find an executable on PATH or return "" | 95 |

## Both programs / built into pyforth.py (234)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `!` | `val addr --` | Store into a variable | 67 |
| `!=` | `a b -- f` | Not equal | 61 |
| `$?` | `-- n` | Exit status of the last shell command | 91 |
| `'` | `-- xt` | Push execution token of &lt;word&gt; | 72 |
| `(` | `--` | Comment up to ) | 93 |
| `()` | `-- tuple` | Push an empty tuple | 77 |
| `(bye)` | `n --` | Exit with status n | 73 |
| `*` | `a b -- a*b` | Multiply or repeat | 59 |
| `**` | `a b -- a**b` | Power | 60 |
| `*/` | `a b c -- a*b//c` | Scale | 60 |
| `*/mod` | `a b c -- rem quot` | Scale with remainder | 60 |
| `+` | `a b -- a+b` | Add or concatenate | 59 |
| `+!` | `n addr --` | Increment a variable by n | 67 |
| `+loop` | `step --` | Step the index and repeat | 69 |
| `-` | `a b -- a-b` | Subtract | 59 |
| `.` | `x --` | Pop and print item followed by a space | 82 |
| `."` | `--` | Print the text up to " | 82 |
| `.(` | `--` | Print text up to ): .( hi) | 82 |
| `.r` | `x width --` | Print right-aligned in the current base | 82 |
| `.s` | `--` | Non-destructively display stack contents | 57 |
| `/` | `a b -- a/b` | Divide, float result | 59 |
| `//` | `a b -- q` | Floor division | 59 |
| `/mod` | `a b -- rem quot` | Floor division with remainder | 59 |
| `2swap` | `a b c d -- c d a b` | Exchange the top two pairs | 55 |
| `:` | `--` | Start a named definition: : name ... ; | 66 |
| `:noname` | `-- xt` | Start an anonymous definition | 66 |
| `:}` | `--` | End a list of locals | 68 |
| `;` | `--` | End a definition | 66 |
| `;py` | `--` | Run bare Python or compile a named Python word | 94 |
| `<` | `a b -- f` | Less than | 61 |
| `<=` | `a b -- f` | Less or equal | 61 |
| `==` | `a b -- f` | Equal | 61 |
| `>` | `a b -- f` | Greater than | 61 |
| `>=` | `a b -- f` | Greater or equal | 61 |
| `>r` | `a --` | Move top item onto return stack | 57 |
| `>string` | `xt -- str` | Run xt and capture standard output as text | 72 |
| `?` | `addr --` | Fetch and print a variable | 67 |
| `?dup` | `x -- x x \| 0` | Duplicate only if true | 56 |
| `@` | `addr -- val` | Fetch a variable | 67 |
| `[` | `--` | Pause compilation to interpret source | 58 |
| `[']` | `-- xt` | Compile execution token of &lt;word&gt; inside : ... ; | 72 |
| `[]` | `-- list` | Push a new empty Python list | 77 |
| `[defined]` | `"name" -- flag` | Test whether a word is defined at compile time or interpretation | 93 |
| `[undefined]` | `"name" -- flag` | Inverse of [DEFINED] | 93 |
| `\` | `--` | Comment to end of line | 93 |
| `]` | `--` | Resume the current definition after [ | 58 |
| `abort` | `--` | Throw -1 | 73 |
| `abort"` | `flag --` | If true, throw -2 with a message: abort" msg" | 73 |
| `abs` | `n -- \|n\|` | Absolute value | 60 |
| `accept` | `-- s` | Read a line of input | 83 |
| `again` | `--` | Repeat forever | 71 |
| `and` | `a b -- f` | Logical and | 62 |
| `append` | `list x -- list` | Add x to the end of the list | 77 |
| `append-file` | `text path --` | Append text to a UTF-8 file | 85 |
| `arg` | `n -- s` | Argument n, or an empty string; 0 is the program | 90 |
| `argc` | `-- n` | Argument count, including the program name | 90 |
| `assert` | `flag --` | Throw -256 if the flag is false | 73 |
| `base` | `-- addr` | Address of the numeric base (2 through 36) | 63 |
| `base-to` | `s base -- n` | Parse an integer in the given base | 63 |
| `begin` | `--` | Start an until, again or while/repeat loop | 70 |
| `binary` | `--` | Set numeric base to 2 | 63 |
| `bl` | `-- 32` | Code of a space | 82 |
| `bye` | `--` | Restore terminal and exit pyforth | 92 |
| `case` | `x --` | case ... of ... endof ... endcase | 71 |
| `catch` | `xt -- 0 \| code` | Run xt and trap errors | 72 |
| `ceil` | `x -- n` | Round up | 64 |
| `changed` | `--` | List new and redefined words in definition order | 67 |
| `char` | `-- n` | Code of the next character | 93 |
| `checkpoint` | `--` | Set the baseline for CHANGED without writing | 67 |
| `clear` | `... --` | Empty the data stack | 57 |
| `close-file` | `file -- ior` | Close a file | 86 |
| `constant` | `x --` | Define a constant. Save with a direct literal | 66 |
| `contains?` | `s part -- flag` | Test for a substring, case sensitive | 76 |
| `continue` | `--` | Skip to the next iteration; in +LOOP push the step first | 70 |
| `copy` | `collection -- copy` | Make a shallow copy of a list or dictionary | 78 |
| `cos` | `rad -- r` | Cosine | 64 |
| `count` | `list x -- n` | Count matching items | 78 |
| `cr` | `--` | Print a newline | 82 |
| `create-file` | `path fam -- file ior` | Create or truncate a UTF-8 text file | 85 |
| `cwd` | `-- path` | Current working directory | 87 |
| `decimal` | `--` | Set numeric base to 10 | 63 |
| `defer` | `--` | Declare a forward word; it throws until IS: defer &lt;name&gt; | 68 |
| `delete` | `collection key -- collection` | Delete a key or list index in place | 79 |
| `depth` | `-- n` | Push current stack item count | 57 |
| `dict` | `pairs -- dict` | Convert key/value pairs to a dictionary | 78 |
| `dir-exists?` | `path -- flag` | True if path is a directory | 87 |
| `do` | `limit start --` | Loop toward limit, excluding it; equal bounds skip | 69 |
| `drop` | `a --` | Discard top stack item | 55 |
| `dup` | `a -- a a` | Duplicate top stack item | 55 |
| `e` | `-- x` | Euler's number | 65 |
| `each` | `list xt --` | Run xt for side effects on each item in list | 80 |
| `ecr` | `--` | Newline on standard error | 83 |
| `else` | `--` | Alternative branch of IF | 69 |
| `emit` | `n --` | Print character for Unicode code point n | 82 |
| `endcase` | `--` | End of CASE | 71 |
| `endfor` | `--` | End a FOR loop | 70 |
| `endof` | `--` | End an OF branch | 71 |
| `ends-with?` | `s suffix -- flag` | Check string suffix | 76 |
| `epoch` | `-- ms` | Current Unix time in integer milliseconds | 89 |
| `etype` | `x --` | Print to standard error | 83 |
| `evaluate` | `s --` | Run a string as Forth | 94 |
| `execute` | `xt --` | Invoke execution token on top of stack | 72 |
| `exit` | `--` | Return from the current word | 71 |
| `extend` | `list iterable -- list` | Extend list in place | 77 |
| `file-exists?` | `path -- flag` | True if path is a regular file | 87 |
| `file-size` | `path -- n` | File size in bytes | 87 |
| `filter` | `list xt -- list2` | Keep items where xt leaves truthy value | 80 |
| `float` | `x -- r` | Convert to float | 64 |
| `floor` | `x -- n` | Round down | 64 |
| `for` | `iterable --` | Push each item and run FOR ... ENDFOR | 70 |
| `format` | `args tmpl -- s` | Format tmpl using Python str.format | 76 |
| `get` | `seq key -- val` | Fetch key/index from dict, list, or str | 74 |
| `get-default` | `dict key default -- value` | Look up a key with a fallback | 79 |
| `getenv` | `name -- s` | Environment variable, or an empty string | 90 |
| `help` | `--` | Show stack effect &amp; docs: help &lt;word&gt; | 93 |
| `hex` | `--` | Set numeric base to 16 | 63 |
| `i` | `-- n` | Current loop index (zero based for FOR) | 70 |
| `if` | `f --` | if ... else ... then | 69 |
| `immediate` | `--` | Run the last named definition at compile time | 58 |
| `in?` | `seq item -- flag` | Push True if item is in seq | 62 |
| `include` | `path --` | Load and execute a Forth file | 88 |
| `index` | `list x -- index` | Find the first matching item | 78 |
| `insert` | `list index x -- list` | Insert x at index in place | 77 |
| `int` | `x -- n` | Convert to integer | 64 |
| `invert` | `a -- f` | Logical not | 62 |
| `is` | `xt --` | Bind execution token to deferred word: &lt;xt&gt; is &lt;name&gt; | 68 |
| `items` | `dict -- list` | Dictionary key/value pairs as tuples | 79 |
| `j` | `-- n` | Outer loop index | 70 |
| `join` | `list sep -- s` | Join list items into string with sep | 75 |
| `key` | `-- n` | Wait for one keypress | 84 |
| `keys` | `dict -- list` | Dictionary keys in insertion order | 78 |
| `leave` | `--` | Exit the current loop | 70 |
| `len` | `seq -- n` | Length | 74 |
| `list` | `iterable -- list` | Convert an iterable to a list | 78 |
| `literal` | `x --` | Compile a value for later use (run time -- x) | 58 |
| `ln` | `x -- r` | Natural log | 65 |
| `loop` | `--` | Add 1 to the index and repeat | 69 |
| `lower` | `s -- s2` | Convert string to lowercase | 75 |
| `lshift` | `n u -- n2` | Shift n left by u bits | 65 |
| `map` | `list xt -- list2` | Apply xt to each item in list | 80 |
| `marker` | `--` | Create rollback checkpoint: marker &lt;name&gt; | 67 |
| `max` | `a b -- max` | Larger of two items | 60 |
| `min` | `a b -- min` | Smaller of two items | 60 |
| `mod` | `a b -- r` | Remainder | 59 |
| `mono-ms` | `-- ms` | Monotonic milliseconds for elapsed timing | 89 |
| `ms` | `n --` | Wait n milliseconds | 89 |
| `negate` | `n -- -n` | Change sign | 60 |
| `next-arg` | `-- s` | Remove and return argument 1, or an empty string | 90 |
| `nl` | `-- s` | Push a newline string | 74 |
| `octal` | `--` | Set numeric base to 8 | 63 |
| `of` | `x --` | Run branch if x equals the selector | 71 |
| `open-file` | `path fam -- file ior` | Open an existing UTF-8 text file | 85 |
| `or` | `a b -- f` | Logical or | 62 |
| `over` | `a b -- a b a` | Copy second item to top | 55 |
| `page` | `--` | Clear terminal screen and reset cursor to top | 84 |
| `path-join` | `dir name -- path` | Join filesystem path components | 87 |
| `pi` | `-- x` | Pi | 65 |
| `pick` | `... u -- ... x` | Copy item u, zero is the top | 56 |
| `pop` | `list index -- x` | Remove and return the item at index | 78 |
| `prompt` | `-- text` | Read the prompt template. Set with TO PROMPT | 84 |
| `py-call` | `a1..an n fn -- [res]` | Call Python function with n args | 94 |
| `py-eval` | `expr -- val` | Evaluate Python expression string | 94 |
| `py:` | `--` | Start Python. Add a name to define a callable word | 94 |
| `r/o` | `-- fam` | Read-only file access mode | 86 |
| `r/w` | `-- fam` | Read/write file access mode | 86 |
| `r>` | `-- a` | Move top item from return stack to data stack | 57 |
| `r@` | `-- a` | Copy top of return stack to data stack | 57 |
| `range` | `end start -- list` | Push list(range(start, end)) | 79 |
| `range-step` | `start stop step -- list` | Push a range with the given step | 79 |
| `read-file` | `path -- text` | Read a whole file | 85 |
| `read-line` | `file -- s flag ior` | Read a line without its terminator; flag is false at EOF | 86 |
| `recurse` | `--` | Call the word being defined | 68 |
| `reduce` | `list initial xt -- result` | Fold left using xt | 80 |
| `remove` | `list x -- list` | Remove the first matching item in place | 77 |
| `repeat` | `--` | End of BEGIN ... WHILE | 71 |
| `replace` | `s old new -- s2` | Replace occurrences of old with new | 76 |
| `require` | `path --` | Include a file only once | 88 |
| `reverse` | `seq -- seq2` | Reversed copy of a list or string | 79 |
| `roll` | `... u -- ...` | Move item u to top, zero is the top | 56 |
| `rot` | `a b c -- b c a` | Rotate top three items | 55 |
| `round` | `x -- n` | Round, ties to even | 64 |
| `rshift` | `n u -- n2` | Shift n right by u bits | 65 |
| `s"` | `-- s` | Push a string, same as "text" | 74 |
| `save-file` | `-- path` | Session path, initially empty. Set with TO | 67 |
| `save-word` | `--` | Save a colon word, named Python word or literal constant | 68 |
| `save-words` | `--` | Save pending definitions to SAVE-FILE in order | 68 |
| `see` | `--` | Decompile word definition: see &lt;word&gt; | 93 |
| `set` | `seq val key -- seq` | Set key/index on dict or list | 78 |
| `setenv` | `value name --` | Set an environment variable | 90 |
| `sh>` | `command -- text` | Run a shell command and capture its output | 91 |
| `sin` | `rad -- r` | Sine | 64 |
| `slice` | `seq i j -- sub` | Slice seq[i:j] | 74 |
| `sort` | `list -- list2` | Sorted copy | 79 |
| `sort-by` | `seq xt -- list` | Stable sorted copy using xt ( item -- key ) | 80 |
| `space` | `--` | Print one space | 83 |
| `spaces` | `n --` | Print n spaces | 83 |
| `split` | `s sep -- list` | Split string s by separator sep | 74 |
| `sqrt` | `x -- r` | Square root | 64 |
| `starts-with?` | `s prefix -- flag` | Check string prefix | 76 |
| `state` | `-- flag` | True while compiling, false when interpreting | 58 |
| `status-off` | `--` | Disable bottom stack status bar | 92 |
| `status-on` | `--` | Enable inverted bottom stack status bar | 92 |
| `str` | `x -- s` | Convert to string | 74 |
| `strip` | `s -- s2` | Strip leading and trailing whitespace | 75 |
| `style` | `name --` | Apply a terminal style. Use "reset" to finish | 84 |
| `swap` | `a b -- b a` | Swap top two items | 55 |
| `synonym` | `--` | Alias an existing word: synonym &lt;new&gt; &lt;old&gt; | 68 |
| `system` | `cmd -- code` | Run shell command and push exit code | 91 |
| `tan` | `rad -- r` | Tangent | 65 |
| `then` | `--` | End of IF | 69 |
| `throw` | `n --` | Raise error n unless n is 0 | 73 |
| `time&date` | `-- sec min hour day month year` | Current local time and date | 89 |
| `to` | `x --` | Update value: &lt;new&gt; to &lt;name&gt; | 66 |
| `to-base` | `n base -- s` | Format an integer in the given base | 63 |
| `tuple` | `iterable -- tuple` | Convert an iterable to a tuple | 78 |
| `type` | `s --` | Print string without trailing space | 83 |
| `typeof` | `x --` | Print Python type name of top item | 84 |
| `unsetenv` | `name --` | Remove an environment variable | 91 |
| `until` | `f --` | Repeat until true | 70 |
| `update` | `dict other -- dict` | Update a dictionary in place | 79 |
| `upper` | `s -- s2` | Convert string to uppercase | 75 |
| `value` | `x --` | Define mutable value: &lt;val&gt; value &lt;name&gt; | 66 |
| `values` | `dict -- list` | Dictionary values in insertion order | 79 |
| `variable` | `--` | Declare variable initialized to 0: variable &lt;name&gt; | 66 |
| `w/o` | `-- fam` | Write-only file access mode | 87 |
| `while` | `f --` | Continue the loop while true | 71 |
| `words` | `--` | List all dictionary words in columns | 94 |
| `words-in` | `--` | List words in a category: words-in &lt;category&gt; | 94 |
| `words-like` | `--` | Print words matching substring: words-like &lt;pat&gt; | 94 |
| `write-file` | `text path --` | Replace a file | 85 |
| `write-line` | `s file -- ior` | Write a line and newline | 86 |
| `xor` | `a b -- x` | Bitwise exclusive or | 62 |
| `{:` | `... --` | Name local values in a definition | 68 |
| `{}` | `-- dict` | Push a new empty Python dict | 77 |

## Both programs / stdlib.fs (30)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `-rot` | `a b c -- c a b` | Move the top item below the next two | 55 |
| `0!=` | `n -- flag` | True if n is not zero | 62 |
| `0==` | `n -- flag` | True if n equals zero | 61 |
| `1+` | `n -- n+1` | Add one | 60 |
| `1-` | `n -- n-1` | Subtract one | 60 |
| `2drop` | `a b --` | Discard top pair of items | 56 |
| `2dup` | `a b -- a b a b` | Duplicate top pair of items | 56 |
| `2over` | `a b c d -- a b c d a b` | Copy the second pair to the top | 56 |
| `append-line` | `x path --` | Append a value and a newline to a text file | 85 |
| `args` | `-- list` | Return script arguments as a list, excluding the program name | 90 |
| `between?` | `n lo hi -- flag` | True if lo &lt;= n &lt;= hi | 62 |
| `date` | `-- s` | Return the local date as YYYY-MM-DD | 89 |
| `die` | `message --` | Print a message to standard error and exit with status 1 | 92 |
| `first` | `seq -- x` | Get the first element of a sequence | 81 |
| `getenv-or` | `name default -- value` | Use the default when an environment variable is unset or empty | 90 |
| `last` | `seq -- x` | Get the last element of a sequence | 81 |
| `lines` | `str -- list` | Split a string at line boundaries | 75 |
| `nip` | `a b -- b` | Drop second item | 56 |
| `partition` | `seq xt -- yes no` | Split by predicate ( item -- flag ), matches first. Preserve order in both lists. | 80 |
| `phi` | `-- x` | Golden ratio constant | 65 |
| `println` | `x --` | Print a value followed by a newline | 83 |
| `read-lines` | `path -- list` | Read a text file into a list of lines | 85 |
| `sh` | `cmd$ --` | Run a shell command and discard its exit code | 91 |
| `sh?` | `cmd$ -- ok?` | Run a shell command and return true for exit code zero | 91 |
| `skip` | `seq n -- seq2` | Skip the first n elements | 81 |
| `sum` | `list -- total` | Add the numbers in a list | 81 |
| `take` | `seq n -- seq2` | Take the first n elements | 81 |
| `time` | `-- s` | Return the local time as HH:MM:SS | 89 |
| `tuck` | `a b -- b a b` | Copy top item below second item | 56 |
| `version` | `-- str` | Pushes the pyforth version string to stack | 92 |

## Both programs / pyforth.fs (6)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `0<>` | `n -- flag` | Alias for 0!= | 62 |
| `0=` | `n -- flag` | Alias for 0== | 62 |
| `break` | `--` | Alias for leave | 70 |
| `cls` | `... --` | Clear the screen and empty the data stack | 84 |
| `endif` | `--` | Alias for then | 69 |
| `q` | `--` | Alias for bye | 92 |

## Optional in either program (32)

Run `"extras.fs" require` from the distribution directory. These words are absent from both default sessions.

`acos` `all?` `any?` `array` `asin` `atan` `atan2` `average` `clamp` `cube` `deg>rad` `empty?` `enum` `enumerate` `even?` `exp` `find` `flatten` `gcd` `hypot` `isqrt` `lcm` `log10` `merged` `odd?` `prod` `rad>deg` `rest` `sq` `unique` `within` `zip`
