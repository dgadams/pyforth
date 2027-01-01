# PyForth and PFSH 2.7.5 vocabulary

With the bundled configuration, **PyForth has 270 names**. **PFSH has 294**, including every PyForth name. Personal configuration can add or replace words.

Run `python3 pfsh.py` for PFSH. Use `words-in shell` there to list its additions. Use `[defined] cd .` in either interpreter to check the current session.

The [PDF reference](pyforth-reference.pdf) gives stack effects and examples. The page numbers below refer to that manual.

## PFSH only (24)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `$!` | `-- id` | Most recently assigned job number, initially zero | 95 |
| `bg` | `id --` | Resume a job in the background (POSIX) | 96 |
| `capture` | `argv -- text status` | Capture stdout, keeping final newlines | 94 |
| `cd` | `path --` | Change directory and update PWD and OLDPWD | 93 |
| `dirs` | `-- list` | Current directory, then saved paths newest first | 93 |
| `env` | `-- dict` | Copy the current environment | 94 |
| `fg` | `id -- status` | Resume a job in the foreground and wait (POSIX) | 96 |
| `glob` | `pattern -- list` | Return sorted matching paths, expanding ~ | 93 |
| `history` | `-- list` | Input history, oldest first, or [] if unavailable | 94 |
| `history-clear` | `--` | Clear readline history for this session | 94 |
| `jobs` | `--` | Print tracked jobs and their current states | 95 |
| `kill` | `id --` | Request termination of a job group with TERM (POSIX) | 96 |
| `pid` | `-- n` | Process ID of this interpreter | 95 |
| `pipe` | `stages -- status` | Run argument lists as a native pipeline | 94 |
| `pipe&` | `stages -- id` | Start a background pipeline (POSIX) | 95 |
| `pipe>` | `stages -- text status` | Capture the final stage as UTF-8 text | 94 |
| `popd` | `--` | Return to the most recently saved directory | 93 |
| `pushd` | `path --` | Change directory and save the previous directory | 93 |
| `pwd` | `--` | Print the current directory and a newline | 93 |
| `run` | `argv -- status` | Run a program with literal string arguments | 94 |
| `signal` | `id name --` | Send a named signal to a job group (POSIX) | 96 |
| `spawn` | `argv -- id` | Start a background process (POSIX) | 95 |
| `wait` | `id -- status` | Wait for a job to stop or finish (POSIX) | 95 |
| `which` | `name -- path` | Find an executable on PATH or return "" | 93 |

## Both programs / built into pyforth.py (234)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `!` | `val addr --` | Store into a variable | 65 |
| `!=` | `a b -- f` | Not equal | 59 |
| `$?` | `-- n` | Exit status of the last shell command | 89 |
| `'` | `-- xt` | Push execution token of &lt;word&gt; | 70 |
| `(` | `--` | Comment up to ) | 91 |
| `()` | `-- tuple` | Push an empty tuple | 75 |
| `(bye)` | `n --` | Exit with status n | 71 |
| `*` | `a b -- a*b` | Multiply or repeat | 57 |
| `**` | `a b -- a**b` | Power | 58 |
| `*/` | `a b c -- a*b//c` | Scale | 58 |
| `*/mod` | `a b c -- rem quot` | Scale with remainder | 58 |
| `+` | `a b -- a+b` | Add or concatenate | 57 |
| `+!` | `n addr --` | Increment a variable by n | 65 |
| `+loop` | `step --` | Step the index and repeat | 67 |
| `-` | `a b -- a-b` | Subtract | 57 |
| `.` | `x --` | Pop and print item followed by a space | 80 |
| `."` | `--` | Print the text up to " | 80 |
| `.(` | `--` | Print text up to ): .( hi) | 80 |
| `.r` | `x width --` | Print right-aligned in the current base | 80 |
| `.s` | `--` | Non-destructively display stack contents | 55 |
| `/` | `a b -- a/b` | Divide, float result | 57 |
| `//` | `a b -- q` | Floor division | 57 |
| `/mod` | `a b -- rem quot` | Floor division with remainder | 57 |
| `2swap` | `a b c d -- c d a b` | Exchange the top two pairs | 53 |
| `:` | `--` | Start a named definition: : name ... ; | 64 |
| `:noname` | `-- xt` | Start an anonymous definition | 64 |
| `:}` | `--` | End a list of locals | 66 |
| `;` | `--` | End a definition | 64 |
| `;py` | `--` | Run bare Python or compile a named Python word | 92 |
| `<` | `a b -- f` | Less than | 59 |
| `<=` | `a b -- f` | Less or equal | 59 |
| `==` | `a b -- f` | Equal | 59 |
| `>` | `a b -- f` | Greater than | 59 |
| `>=` | `a b -- f` | Greater or equal | 59 |
| `>r` | `a --` | Move top item onto return stack | 55 |
| `>string` | `xt -- str` | Run xt and capture standard output as text | 70 |
| `?` | `addr --` | Fetch and print a variable | 65 |
| `?dup` | `x -- x x \| 0` | Duplicate only if true | 54 |
| `@` | `addr -- val` | Fetch a variable | 65 |
| `[` | `--` | Pause compilation to interpret source | 56 |
| `[']` | `-- xt` | Compile execution token of &lt;word&gt; inside : ... ; | 70 |
| `[]` | `-- list` | Push a new empty Python list | 75 |
| `[defined]` | `"name" -- flag` | Test whether a word is defined at compile time or interpretation | 91 |
| `[undefined]` | `"name" -- flag` | Inverse of [DEFINED] | 91 |
| `\` | `--` | Comment to end of line | 91 |
| `]` | `--` | Resume the current definition after [ | 56 |
| `abort` | `--` | Throw -1 | 71 |
| `abort"` | `flag --` | If true, throw -2 with a message: abort" msg" | 71 |
| `abs` | `n -- \|n\|` | Absolute value | 58 |
| `accept` | `-- s` | Read a line of input | 81 |
| `again` | `--` | Repeat forever | 69 |
| `and` | `a b -- f` | Logical and | 60 |
| `append` | `list x -- list` | Add x to the end of the list | 75 |
| `append-file` | `text path --` | Append text to a UTF-8 file | 83 |
| `arg` | `n -- s` | Argument n, or an empty string; 0 is the program | 88 |
| `argc` | `-- n` | Argument count, including the program name | 88 |
| `assert` | `flag --` | Throw -256 if the flag is false | 71 |
| `base` | `-- addr` | Address of the numeric base (2 through 36) | 61 |
| `base-to` | `s base -- n` | Parse an integer in the given base | 61 |
| `begin` | `--` | Start an until, again or while/repeat loop | 68 |
| `binary` | `--` | Set numeric base to 2 | 61 |
| `bl` | `-- 32` | Code of a space | 80 |
| `bye` | `--` | Restore terminal and exit pyforth | 90 |
| `case` | `x --` | case ... of ... endof ... endcase | 69 |
| `catch` | `xt -- 0 \| code` | Run xt and trap errors | 70 |
| `ceil` | `x -- n` | Round up | 62 |
| `changed` | `--` | List new and redefined words in definition order | 65 |
| `char` | `-- n` | Code of the next character | 91 |
| `checkpoint` | `--` | Set the baseline for CHANGED without writing | 65 |
| `clear` | `... --` | Empty the data stack | 55 |
| `close-file` | `file -- ior` | Close a file | 84 |
| `constant` | `x --` | Define a constant. Save with a direct literal | 64 |
| `contains?` | `s part -- flag` | Test for a substring, case sensitive | 74 |
| `continue` | `--` | Skip to the next iteration; in +LOOP push the step first | 68 |
| `copy` | `collection -- copy` | Make a shallow copy of a list or dictionary | 76 |
| `cos` | `rad -- r` | Cosine | 62 |
| `count` | `list x -- n` | Count matching items | 76 |
| `cr` | `--` | Print a newline | 80 |
| `create-file` | `path fam -- file ior` | Create or truncate a UTF-8 text file | 83 |
| `cwd` | `-- path` | Current working directory | 85 |
| `decimal` | `--` | Set numeric base to 10 | 61 |
| `defer` | `--` | Declare a forward word; it throws until IS: defer &lt;name&gt; | 66 |
| `delete` | `collection key -- collection` | Delete a key or list index in place | 77 |
| `depth` | `-- n` | Push current stack item count | 55 |
| `dict` | `pairs -- dict` | Convert key/value pairs to a dictionary | 76 |
| `dir-exists?` | `path -- flag` | True if path is a directory | 85 |
| `do` | `limit start --` | Loop toward limit, excluding it; equal bounds skip | 67 |
| `drop` | `a --` | Discard top stack item | 53 |
| `dup` | `a -- a a` | Duplicate top stack item | 53 |
| `e` | `-- x` | Euler's number | 63 |
| `each` | `list xt --` | Run xt for side effects on each item in list | 78 |
| `ecr` | `--` | Newline on standard error | 81 |
| `else` | `--` | Alternative branch of IF | 67 |
| `emit` | `n --` | Print character for Unicode code point n | 80 |
| `endcase` | `--` | End of CASE | 69 |
| `endfor` | `--` | End a FOR loop | 68 |
| `endof` | `--` | End an OF branch | 69 |
| `ends-with?` | `s suffix -- flag` | Check string suffix | 74 |
| `epoch` | `-- ms` | Current Unix time in integer milliseconds | 87 |
| `etype` | `x --` | Print to standard error | 81 |
| `evaluate` | `s --` | Run a string as Forth | 92 |
| `execute` | `xt --` | Invoke execution token on top of stack | 70 |
| `exit` | `--` | Return from the current word | 69 |
| `extend` | `list iterable -- list` | Extend list in place | 75 |
| `file-exists?` | `path -- flag` | True if path is a regular file | 85 |
| `file-size` | `path -- n` | File size in bytes | 85 |
| `filter` | `list xt -- list2` | Keep items where xt leaves truthy value | 78 |
| `float` | `x -- r` | Convert to float | 62 |
| `floor` | `x -- n` | Round down | 62 |
| `for` | `iterable --` | Push each item and run FOR ... ENDFOR | 68 |
| `format` | `args tmpl -- s` | Format tmpl using Python str.format | 74 |
| `get` | `seq key -- val` | Fetch key/index from dict, list, or str | 72 |
| `get-default` | `dict key default -- value` | Look up a key with a fallback | 77 |
| `getenv` | `name -- s` | Environment variable, or an empty string | 88 |
| `help` | `--` | Show stack effect &amp; docs: help &lt;word&gt; | 91 |
| `hex` | `--` | Set numeric base to 16 | 61 |
| `i` | `-- n` | Current loop index (zero based for FOR) | 68 |
| `if` | `f --` | if ... else ... then | 67 |
| `immediate` | `--` | Run the last named definition at compile time | 56 |
| `in?` | `seq item -- flag` | Push True if item is in seq | 60 |
| `include` | `path --` | Load and execute a Forth file | 86 |
| `index` | `list x -- index` | Find the first matching item | 76 |
| `insert` | `list index x -- list` | Insert x at index in place | 75 |
| `int` | `x -- n` | Convert to integer | 62 |
| `invert` | `a -- f` | Logical not | 60 |
| `is` | `xt --` | Bind execution token to deferred word: &lt;xt&gt; is &lt;name&gt; | 66 |
| `items` | `dict -- list` | Dictionary key/value pairs as tuples | 77 |
| `j` | `-- n` | Outer loop index | 68 |
| `join` | `list sep -- s` | Join list items into string with sep | 73 |
| `key` | `-- n` | Wait for one keypress | 82 |
| `keys` | `dict -- list` | Dictionary keys in insertion order | 76 |
| `leave` | `--` | Exit the current loop | 68 |
| `len` | `seq -- n` | Length | 72 |
| `list` | `iterable -- list` | Convert an iterable to a list | 76 |
| `literal` | `x --` | Compile a value for later use (run time -- x) | 56 |
| `ln` | `x -- r` | Natural log | 63 |
| `loop` | `--` | Add 1 to the index and repeat | 67 |
| `lower` | `s -- s2` | Convert string to lowercase | 73 |
| `lshift` | `n u -- n2` | Shift n left by u bits | 63 |
| `map` | `list xt -- list2` | Apply xt to each item in list | 78 |
| `marker` | `--` | Create rollback checkpoint: marker &lt;name&gt; | 65 |
| `max` | `a b -- max` | Larger of two items | 58 |
| `min` | `a b -- min` | Smaller of two items | 58 |
| `mod` | `a b -- r` | Remainder | 57 |
| `mono-ms` | `-- ms` | Monotonic milliseconds for elapsed timing | 87 |
| `ms` | `n --` | Wait n milliseconds | 87 |
| `negate` | `n -- -n` | Change sign | 58 |
| `next-arg` | `-- s` | Remove and return argument 1, or an empty string | 88 |
| `nl` | `-- s` | Push a newline string | 72 |
| `octal` | `--` | Set numeric base to 8 | 61 |
| `of` | `x --` | Run branch if x equals the selector | 69 |
| `open-file` | `path fam -- file ior` | Open an existing UTF-8 text file | 83 |
| `or` | `a b -- f` | Logical or | 60 |
| `over` | `a b -- a b a` | Copy second item to top | 53 |
| `page` | `--` | Clear terminal screen and reset cursor to top | 82 |
| `path-join` | `dir name -- path` | Join filesystem path components | 85 |
| `pi` | `-- x` | Pi | 63 |
| `pick` | `... u -- ... x` | Copy item u, zero is the top | 54 |
| `pop` | `list index -- x` | Remove and return the item at index | 76 |
| `prompt` | `-- text` | Read the prompt template. Set with TO PROMPT | 82 |
| `py-call` | `a1..an n fn -- [res]` | Call Python function with n args | 92 |
| `py-eval` | `expr -- val` | Evaluate Python expression string | 92 |
| `py:` | `--` | Start Python. Add a name to define a callable word | 92 |
| `r/o` | `-- fam` | Read-only file access mode | 84 |
| `r/w` | `-- fam` | Read/write file access mode | 84 |
| `r>` | `-- a` | Move top item from return stack to data stack | 55 |
| `r@` | `-- a` | Copy top of return stack to data stack | 55 |
| `range` | `end start -- list` | Push list(range(start, end)) | 77 |
| `range-step` | `start stop step -- list` | Push a range with the given step | 77 |
| `read-file` | `path -- text` | Read a whole file | 83 |
| `read-line` | `file -- s flag ior` | Read a line without its terminator; flag is false at EOF | 84 |
| `recurse` | `--` | Call the word being defined | 66 |
| `reduce` | `list initial xt -- result` | Fold left using xt | 78 |
| `remove` | `list x -- list` | Remove the first matching item in place | 75 |
| `repeat` | `--` | End of BEGIN ... WHILE | 69 |
| `replace` | `s old new -- s2` | Replace occurrences of old with new | 74 |
| `require` | `path --` | Include a file only once | 86 |
| `reverse` | `seq -- seq2` | Reversed copy of a list or string | 77 |
| `roll` | `... u -- ...` | Move item u to top, zero is the top | 54 |
| `rot` | `a b c -- b c a` | Rotate top three items | 53 |
| `round` | `x -- n` | Round, ties to even | 62 |
| `rshift` | `n u -- n2` | Shift n right by u bits | 63 |
| `s"` | `-- s` | Push a string, same as "text" | 72 |
| `save-file` | `-- path` | Session path, initially empty. Set with TO | 65 |
| `save-word` | `--` | Save a colon word, named Python word or literal constant | 66 |
| `save-words` | `--` | Save pending definitions to SAVE-FILE in order | 66 |
| `see` | `--` | Decompile word definition: see &lt;word&gt; | 91 |
| `set` | `seq val key -- seq` | Set key/index on dict or list | 76 |
| `setenv` | `value name --` | Set an environment variable | 88 |
| `sh>` | `command -- text` | Run a shell command and capture its output | 89 |
| `sin` | `rad -- r` | Sine | 62 |
| `slice` | `seq i j -- sub` | Slice seq[i:j] | 72 |
| `sort` | `list -- list2` | Sorted copy | 77 |
| `sort-by` | `seq xt -- list` | Stable sorted copy using xt ( item -- key ) | 78 |
| `space` | `--` | Print one space | 81 |
| `spaces` | `n --` | Print n spaces | 81 |
| `split` | `s sep -- list` | Split string s by separator sep | 72 |
| `sqrt` | `x -- r` | Square root | 62 |
| `starts-with?` | `s prefix -- flag` | Check string prefix | 74 |
| `state` | `-- flag` | True while compiling, false when interpreting | 56 |
| `status-off` | `--` | Disable bottom stack status bar | 90 |
| `status-on` | `--` | Enable inverted bottom stack status bar | 90 |
| `str` | `x -- s` | Convert to string | 72 |
| `strip` | `s -- s2` | Strip leading and trailing whitespace | 73 |
| `style` | `name --` | Apply a terminal style. Use "reset" to finish | 82 |
| `swap` | `a b -- b a` | Swap top two items | 53 |
| `synonym` | `--` | Alias an existing word: synonym &lt;new&gt; &lt;old&gt; | 66 |
| `system` | `cmd -- code` | Run shell command and push exit code | 89 |
| `tan` | `rad -- r` | Tangent | 63 |
| `then` | `--` | End of IF | 67 |
| `throw` | `n --` | Raise error n unless n is 0 | 71 |
| `time&date` | `-- sec min hour day month year` | Current local time and date | 87 |
| `to` | `x --` | Update value: &lt;new&gt; to &lt;name&gt; | 64 |
| `to-base` | `n base -- s` | Format an integer in the given base | 61 |
| `tuple` | `iterable -- tuple` | Convert an iterable to a tuple | 76 |
| `type` | `s --` | Print string without trailing space | 81 |
| `typeof` | `x --` | Print Python type name of top item | 82 |
| `unsetenv` | `name --` | Remove an environment variable | 89 |
| `until` | `f --` | Repeat until true | 68 |
| `update` | `dict other -- dict` | Update a dictionary in place | 77 |
| `upper` | `s -- s2` | Convert string to uppercase | 73 |
| `value` | `x --` | Define mutable value: &lt;val&gt; value &lt;name&gt; | 64 |
| `values` | `dict -- list` | Dictionary values in insertion order | 77 |
| `variable` | `--` | Declare variable initialized to 0: variable &lt;name&gt; | 64 |
| `w/o` | `-- fam` | Write-only file access mode | 85 |
| `while` | `f --` | Continue the loop while true | 69 |
| `words` | `--` | List all dictionary words in columns | 92 |
| `words-in` | `--` | List words in a category: words-in &lt;category&gt; | 92 |
| `words-like` | `--` | Print words matching substring: words-like &lt;pat&gt; | 92 |
| `write-file` | `text path --` | Replace a file | 83 |
| `write-line` | `s file -- ior` | Write a line and newline | 84 |
| `xor` | `a b -- x` | Bitwise exclusive or | 60 |
| `{:` | `... --` | Name local values in a definition | 66 |
| `{}` | `-- dict` | Push a new empty Python dict | 75 |

## Both programs / stdlib.fs (30)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `-rot` | `a b c -- c a b` | Move the top item below the next two | 53 |
| `0!=` | `n -- flag` | True if n is not zero | 60 |
| `0==` | `n -- flag` | True if n equals zero | 59 |
| `1+` | `n -- n+1` | Add one | 58 |
| `1-` | `n -- n-1` | Subtract one | 58 |
| `2drop` | `a b --` | Discard top pair of items | 54 |
| `2dup` | `a b -- a b a b` | Duplicate top pair of items | 54 |
| `2over` | `a b c d -- a b c d a b` | Copy the second pair to the top | 54 |
| `append-line` | `x path --` | Append a value and a newline to a text file | 83 |
| `args` | `-- list` | Return script arguments as a list, excluding the program name | 88 |
| `between?` | `n lo hi -- flag` | True if lo &lt;= n &lt;= hi | 60 |
| `date` | `-- s` | Return the local date as YYYY-MM-DD | 87 |
| `die` | `message --` | Print a message to standard error and exit with status 1 | 90 |
| `first` | `seq -- x` | Get the first element of a sequence | 79 |
| `getenv-or` | `name default -- value` | Use the default when an environment variable is unset or empty | 88 |
| `last` | `seq -- x` | Get the last element of a sequence | 79 |
| `lines` | `str -- list` | Split a string at line boundaries | 73 |
| `nip` | `a b -- b` | Drop second item | 54 |
| `partition` | `seq xt -- yes no` | Split by predicate ( item -- flag ), matches first. Preserve order in both lists. | 78 |
| `phi` | `-- x` | Golden ratio constant | 63 |
| `println` | `x --` | Print a value followed by a newline | 81 |
| `read-lines` | `path -- list` | Read a text file into a list of lines | 83 |
| `sh` | `cmd$ --` | Run a shell command and discard its exit code | 89 |
| `sh?` | `cmd$ -- ok?` | Run a shell command and return true for exit code zero | 89 |
| `skip` | `seq n -- seq2` | Skip the first n elements | 79 |
| `sum` | `list -- total` | Add the numbers in a list | 79 |
| `take` | `seq n -- seq2` | Take the first n elements | 79 |
| `time` | `-- s` | Return the local time as HH:MM:SS | 87 |
| `tuck` | `a b -- b a b` | Copy top item below second item | 54 |
| `version` | `-- str` | Pushes the pyforth version string to stack | 90 |

## Both programs / pyforth.fs (6)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `0<>` | `n -- flag` | Alias for 0!= | 60 |
| `0=` | `n -- flag` | Alias for 0== | 60 |
| `break` | `--` | Alias for leave | 68 |
| `cls` | `... --` | Clear the screen and empty the data stack | 82 |
| `endif` | `--` | Alias for then | 67 |
| `q` | `--` | Alias for bye | 90 |

## Optional in either program (32)

Run `"extras.fs" require` from the distribution directory. These words are absent from both default sessions.

`acos` `all?` `any?` `array` `asin` `atan` `atan2` `average` `clamp` `cube` `deg>rad` `empty?` `enum` `enumerate` `even?` `exp` `find` `flatten` `gcd` `hypot` `isqrt` `lcm` `log10` `merged` `odd?` `prod` `rad>deg` `rest` `sq` `unique` `within` `zip`
