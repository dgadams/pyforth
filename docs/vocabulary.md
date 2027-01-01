# PyForth and PFSH 2.7.3 vocabulary

With the bundled configuration, **PyForth has 270 names**. **PFSH has 294**, including every PyForth name. Personal configuration can add or replace words.

Run `python3 pfsh.py` for PFSH. Use `words-in shell` there to list its additions. Use `[defined] cd .` in either interpreter to check the current session.

The [PDF reference](pyforth-reference.pdf) gives stack effects and examples. The page numbers below refer to that manual.

## PFSH only (24)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `$!` | `-- id` | Most recently assigned job number, initially zero | 85 |
| `bg` | `id --` | Resume a job in the background (POSIX) | 86 |
| `capture` | `argv -- text status` | Capture stdout, keeping final newlines | 84 |
| `cd` | `path --` | Change directory and update PWD and OLDPWD | 83 |
| `dirs` | `-- list` | Current directory, then saved paths newest first | 83 |
| `env` | `-- dict` | Copy the current environment | 84 |
| `fg` | `id -- status` | Resume a job in the foreground and wait (POSIX) | 86 |
| `glob` | `pattern -- list` | Return sorted matching paths, expanding ~ | 83 |
| `history` | `-- list` | Input history, oldest first, or [] if unavailable | 84 |
| `history-clear` | `--` | Clear readline history for this session | 84 |
| `jobs` | `--` | Print tracked jobs and their current states | 85 |
| `kill` | `id --` | Request termination of a job group with TERM (POSIX) | 86 |
| `pid` | `-- n` | Process ID of this interpreter | 85 |
| `pipe` | `stages -- status` | Run argument lists as a native pipeline | 84 |
| `pipe&` | `stages -- id` | Start a background pipeline (POSIX) | 85 |
| `pipe>` | `stages -- text status` | Capture the final stage as UTF-8 text | 84 |
| `popd` | `--` | Return to the most recently saved directory | 83 |
| `pushd` | `path --` | Change directory and save the previous directory | 83 |
| `pwd` | `--` | Print the current directory and a newline | 83 |
| `run` | `argv -- status` | Run a program with literal string arguments | 84 |
| `signal` | `id name --` | Send a named signal to a job group (POSIX) | 86 |
| `spawn` | `argv -- id` | Start a background process (POSIX) | 85 |
| `wait` | `id -- status` | Wait for a job to stop or finish (POSIX) | 85 |
| `which` | `name -- path` | Find an executable on PATH or return "" | 83 |

## Both programs / built into pyforth.py (234)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `!` | `val addr --` | Store into a variable | 55 |
| `!=` | `a b -- f` | Not equal | 49 |
| `$?` | `-- n` | Exit status of the last shell command | 79 |
| `'` | `-- xt` | Push execution token of &lt;word&gt; | 60 |
| `(` | `--` | Comment up to ) | 81 |
| `()` | `-- tuple` | Push an empty tuple | 65 |
| `(bye)` | `n --` | Exit with status n | 61 |
| `*` | `a b -- a*b` | Multiply or repeat | 47 |
| `**` | `a b -- a**b` | Power | 48 |
| `*/` | `a b c -- a*b//c` | Scale | 48 |
| `*/mod` | `a b c -- rem quot` | Scale with remainder | 48 |
| `+` | `a b -- a+b` | Add or concatenate | 47 |
| `+!` | `n addr --` | Increment a variable by n | 55 |
| `+loop` | `step --` | Step the index and repeat | 57 |
| `-` | `a b -- a-b` | Subtract | 47 |
| `.` | `x --` | Pop and print item followed by a space | 70 |
| `."` | `--` | Print the text up to " | 70 |
| `.(` | `--` | Print text up to ): .( hi) | 70 |
| `.r` | `x width --` | Print right-aligned in the current base | 70 |
| `.s` | `--` | Non-destructively display stack contents | 45 |
| `/` | `a b -- a/b` | Divide, float result | 47 |
| `//` | `a b -- q` | Floor division | 47 |
| `/mod` | `a b -- rem quot` | Floor division with remainder | 47 |
| `2swap` | `a b c d -- c d a b` | Exchange the top two pairs | 43 |
| `:` | `--` | Start a named definition: : name ... ; | 54 |
| `:noname` | `-- xt` | Start an anonymous definition | 54 |
| `:}` | `--` | End a list of locals | 56 |
| `;` | `--` | End a definition | 54 |
| `;py` | `--` | Run bare Python or compile a named Python word | 82 |
| `<` | `a b -- f` | Less than | 49 |
| `<=` | `a b -- f` | Less or equal | 49 |
| `==` | `a b -- f` | Equal | 49 |
| `>` | `a b -- f` | Greater than | 49 |
| `>=` | `a b -- f` | Greater or equal | 49 |
| `>r` | `a --` | Move top item onto return stack | 45 |
| `>string` | `xt -- str` | Run xt and capture standard output as text | 60 |
| `?` | `addr --` | Fetch and print a variable | 55 |
| `?dup` | `x -- x x \| 0` | Duplicate only if true | 44 |
| `@` | `addr -- val` | Fetch a variable | 55 |
| `[` | `--` | Pause compilation to interpret source | 46 |
| `[']` | `-- xt` | Compile execution token of &lt;word&gt; inside : ... ; | 60 |
| `[]` | `-- list` | Push a new empty Python list | 65 |
| `[defined]` | `"name" -- flag` | Test whether a word is defined at compile time or interpretation | 81 |
| `[undefined]` | `"name" -- flag` | Inverse of [DEFINED] | 81 |
| `\` | `--` | Comment to end of line | 81 |
| `]` | `--` | Resume the current definition after [ | 46 |
| `abort` | `--` | Throw -1 | 61 |
| `abort"` | `flag --` | If true, throw -2 with a message: abort" msg" | 61 |
| `abs` | `n -- \|n\|` | Absolute value | 48 |
| `accept` | `-- s` | Read a line of input | 71 |
| `again` | `--` | Repeat forever | 59 |
| `and` | `a b -- f` | Logical and | 50 |
| `append` | `list x -- list` | Add x to the end of the list | 65 |
| `append-file` | `text path --` | Append text to a UTF-8 file | 73 |
| `arg` | `n -- s` | Argument n, or an empty string; 0 is the program | 78 |
| `argc` | `-- n` | Argument count, including the program name | 78 |
| `assert` | `flag --` | Throw -256 if the flag is false | 61 |
| `base` | `-- addr` | Address of the numeric base (2 through 36) | 51 |
| `base-to` | `s base -- n` | Parse an integer in the given base | 51 |
| `begin` | `--` | Start an until, again or while/repeat loop | 58 |
| `binary` | `--` | Set numeric base to 2 | 51 |
| `bl` | `-- 32` | Code of a space | 70 |
| `bye` | `--` | Restore terminal and exit pyforth | 80 |
| `case` | `x --` | case ... of ... endof ... endcase | 59 |
| `catch` | `xt -- 0 \| code` | Run xt and trap errors | 60 |
| `ceil` | `x -- n` | Round up | 52 |
| `changed` | `--` | List new and redefined words in definition order | 55 |
| `char` | `-- n` | Code of the next character | 81 |
| `checkpoint` | `--` | Set the baseline for CHANGED without writing | 55 |
| `clear` | `... --` | Empty the data stack | 45 |
| `close-file` | `file -- ior` | Close a file | 74 |
| `constant` | `x --` | Define a constant. Save with a direct literal | 54 |
| `contains?` | `s part -- flag` | Test for a substring, case sensitive | 64 |
| `continue` | `--` | Skip to the next iteration; in +LOOP push the step first | 58 |
| `copy` | `collection -- copy` | Make a shallow copy of a list or dictionary | 66 |
| `cos` | `rad -- r` | Cosine | 52 |
| `count` | `list x -- n` | Count matching items | 66 |
| `cr` | `--` | Print a newline | 70 |
| `create-file` | `path fam -- file ior` | Create or truncate a UTF-8 text file | 73 |
| `cwd` | `-- path` | Current working directory | 75 |
| `decimal` | `--` | Set numeric base to 10 | 51 |
| `defer` | `--` | Declare a forward word; it throws until IS: defer &lt;name&gt; | 56 |
| `delete` | `collection key -- collection` | Delete a key or list index in place | 67 |
| `depth` | `-- n` | Push current stack item count | 45 |
| `dict` | `pairs -- dict` | Convert key/value pairs to a dictionary | 66 |
| `dir-exists?` | `path -- flag` | True if path is a directory | 75 |
| `do` | `limit start --` | Loop toward limit, excluding it; equal bounds skip | 57 |
| `drop` | `a --` | Discard top stack item | 43 |
| `dup` | `a -- a a` | Duplicate top stack item | 43 |
| `e` | `-- x` | Euler's number | 53 |
| `each` | `list xt --` | Run xt for side effects on each item in list | 68 |
| `ecr` | `--` | Newline on standard error | 71 |
| `else` | `--` | Alternative branch of IF | 57 |
| `emit` | `n --` | Print character for Unicode code point n | 70 |
| `endcase` | `--` | End of CASE | 59 |
| `endfor` | `--` | End a FOR loop | 58 |
| `endof` | `--` | End an OF branch | 59 |
| `ends-with?` | `s suffix -- flag` | Check string suffix | 64 |
| `epoch` | `-- ms` | Current Unix time in integer milliseconds | 77 |
| `etype` | `x --` | Print to standard error | 71 |
| `evaluate` | `s --` | Run a string as Forth | 82 |
| `execute` | `xt --` | Invoke execution token on top of stack | 60 |
| `exit` | `--` | Return from the current word | 59 |
| `extend` | `list iterable -- list` | Extend list in place | 65 |
| `file-exists?` | `path -- flag` | True if path is a regular file | 75 |
| `file-size` | `path -- n` | File size in bytes | 75 |
| `filter` | `list xt -- list2` | Keep items where xt leaves truthy value | 68 |
| `float` | `x -- r` | Convert to float | 52 |
| `floor` | `x -- n` | Round down | 52 |
| `for` | `iterable --` | Push each item and run FOR ... ENDFOR | 58 |
| `format` | `args tmpl -- s` | Format tmpl using Python str.format | 64 |
| `get` | `seq key -- val` | Fetch key/index from dict, list, or str | 62 |
| `get-default` | `dict key default -- value` | Look up a key with a fallback | 67 |
| `getenv` | `name -- s` | Environment variable, or an empty string | 78 |
| `help` | `--` | Show stack effect &amp; docs: help &lt;word&gt; | 81 |
| `hex` | `--` | Set numeric base to 16 | 51 |
| `i` | `-- n` | Current loop index (zero based for FOR) | 58 |
| `if` | `f --` | if ... else ... then | 57 |
| `immediate` | `--` | Run the last named definition at compile time | 46 |
| `in?` | `seq item -- flag` | Push True if item is in seq | 50 |
| `include` | `path --` | Load and execute a Forth file | 76 |
| `index` | `list x -- index` | Find the first matching item | 66 |
| `insert` | `list index x -- list` | Insert x at index in place | 65 |
| `int` | `x -- n` | Convert to integer | 52 |
| `invert` | `a -- f` | Logical not | 50 |
| `is` | `xt --` | Bind execution token to deferred word: &lt;xt&gt; is &lt;name&gt; | 56 |
| `items` | `dict -- list` | Dictionary key/value pairs as tuples | 67 |
| `j` | `-- n` | Outer loop index | 58 |
| `join` | `list sep -- s` | Join list items into string with sep | 63 |
| `key` | `-- n` | Wait for one keypress | 72 |
| `keys` | `dict -- list` | Dictionary keys in insertion order | 66 |
| `leave` | `--` | Exit the current loop | 58 |
| `len` | `seq -- n` | Length | 62 |
| `list` | `iterable -- list` | Convert an iterable to a list | 66 |
| `literal` | `x --` | Compile a value for later use (run time -- x) | 46 |
| `ln` | `x -- r` | Natural log | 53 |
| `loop` | `--` | Add 1 to the index and repeat | 57 |
| `lower` | `s -- s2` | Convert string to lowercase | 63 |
| `lshift` | `n u -- n2` | Shift n left by u bits | 53 |
| `map` | `list xt -- list2` | Apply xt to each item in list | 68 |
| `marker` | `--` | Create rollback checkpoint: marker &lt;name&gt; | 55 |
| `max` | `a b -- max` | Larger of two items | 48 |
| `min` | `a b -- min` | Smaller of two items | 48 |
| `mod` | `a b -- r` | Remainder | 47 |
| `mono-ms` | `-- ms` | Monotonic milliseconds for elapsed timing | 77 |
| `ms` | `n --` | Wait n milliseconds | 77 |
| `negate` | `n -- -n` | Change sign | 48 |
| `next-arg` | `-- s` | Remove and return argument 1, or an empty string | 78 |
| `nl` | `-- s` | Push a newline string | 62 |
| `octal` | `--` | Set numeric base to 8 | 51 |
| `of` | `x --` | Run branch if x equals the selector | 59 |
| `open-file` | `path fam -- file ior` | Open an existing UTF-8 text file | 73 |
| `or` | `a b -- f` | Logical or | 50 |
| `over` | `a b -- a b a` | Copy second item to top | 43 |
| `page` | `--` | Clear terminal screen and reset cursor to top | 72 |
| `path-join` | `dir name -- path` | Join filesystem path components | 75 |
| `pi` | `-- x` | Pi | 53 |
| `pick` | `... u -- ... x` | Copy item u, zero is the top | 44 |
| `pop` | `list index -- x` | Remove and return the item at index | 66 |
| `prompt` | `-- text` | Read the prompt template. Set with TO PROMPT | 72 |
| `py-call` | `a1..an n fn -- [res]` | Call Python function with n args | 82 |
| `py-eval` | `expr -- val` | Evaluate Python expression string | 82 |
| `py:` | `--` | Start Python. Add a name to define a callable word | 82 |
| `r/o` | `-- fam` | Read-only file access mode | 74 |
| `r/w` | `-- fam` | Read/write file access mode | 74 |
| `r>` | `-- a` | Move top item from return stack to data stack | 45 |
| `r@` | `-- a` | Copy top of return stack to data stack | 45 |
| `range` | `end start -- list` | Push list(range(start, end)) | 67 |
| `range-step` | `start stop step -- list` | Push a range with the given step | 67 |
| `read-file` | `path -- text` | Read a whole file | 73 |
| `read-line` | `file -- s flag ior` | Read a line without its terminator; flag is false at EOF | 74 |
| `recurse` | `--` | Call the word being defined | 56 |
| `reduce` | `list initial xt -- result` | Fold left using xt | 68 |
| `remove` | `list x -- list` | Remove the first matching item in place | 65 |
| `repeat` | `--` | End of BEGIN ... WHILE | 59 |
| `replace` | `s old new -- s2` | Replace occurrences of old with new | 64 |
| `require` | `path --` | Include a file only once | 76 |
| `reverse` | `seq -- seq2` | Reversed copy of a list or string | 67 |
| `roll` | `... u -- ...` | Move item u to top, zero is the top | 44 |
| `rot` | `a b c -- b c a` | Rotate top three items | 43 |
| `round` | `x -- n` | Round, ties to even | 52 |
| `rshift` | `n u -- n2` | Shift n right by u bits | 53 |
| `s"` | `-- s` | Push a string, same as "text" | 62 |
| `save-file` | `-- path` | Session path, initially empty. Set with TO | 55 |
| `save-word` | `--` | Save a colon word, named Python word or literal constant | 56 |
| `save-words` | `--` | Save pending definitions to SAVE-FILE in order | 56 |
| `see` | `--` | Decompile word definition: see &lt;word&gt; | 81 |
| `set` | `seq val key -- seq` | Set key/index on dict or list | 66 |
| `setenv` | `value name --` | Set an environment variable | 78 |
| `sh>` | `command -- text` | Run a shell command and capture its output | 79 |
| `sin` | `rad -- r` | Sine | 52 |
| `slice` | `seq i j -- sub` | Slice seq[i:j] | 62 |
| `sort` | `list -- list2` | Sorted copy | 67 |
| `sort-by` | `seq xt -- list` | Stable sorted copy using xt ( item -- key ) | 68 |
| `space` | `--` | Print one space | 71 |
| `spaces` | `n --` | Print n spaces | 71 |
| `split` | `s sep -- list` | Split string s by separator sep | 62 |
| `sqrt` | `x -- r` | Square root | 52 |
| `starts-with?` | `s prefix -- flag` | Check string prefix | 64 |
| `state` | `-- flag` | True while compiling, false when interpreting | 46 |
| `status-off` | `--` | Disable bottom stack status bar | 80 |
| `status-on` | `--` | Enable inverted bottom stack status bar | 80 |
| `str` | `x -- s` | Convert to string | 62 |
| `strip` | `s -- s2` | Strip leading and trailing whitespace | 63 |
| `style` | `name --` | Apply a terminal style. Use "reset" to finish | 72 |
| `swap` | `a b -- b a` | Swap top two items | 43 |
| `synonym` | `--` | Alias an existing word: synonym &lt;new&gt; &lt;old&gt; | 56 |
| `system` | `cmd -- code` | Run shell command and push exit code | 79 |
| `tan` | `rad -- r` | Tangent | 53 |
| `then` | `--` | End of IF | 57 |
| `throw` | `n --` | Raise error n unless n is 0 | 61 |
| `time&date` | `-- sec min hour day month year` | Current local time and date | 77 |
| `to` | `x --` | Update value: &lt;new&gt; to &lt;name&gt; | 54 |
| `to-base` | `n base -- s` | Format an integer in the given base | 51 |
| `tuple` | `iterable -- tuple` | Convert an iterable to a tuple | 66 |
| `type` | `s --` | Print string without trailing space | 71 |
| `typeof` | `x --` | Print Python type name of top item | 72 |
| `unsetenv` | `name --` | Remove an environment variable | 79 |
| `until` | `f --` | Repeat until true | 58 |
| `update` | `dict other -- dict` | Update a dictionary in place | 67 |
| `upper` | `s -- s2` | Convert string to uppercase | 63 |
| `value` | `x --` | Define mutable value: &lt;val&gt; value &lt;name&gt; | 54 |
| `values` | `dict -- list` | Dictionary values in insertion order | 67 |
| `variable` | `--` | Declare variable initialized to 0: variable &lt;name&gt; | 54 |
| `w/o` | `-- fam` | Write-only file access mode | 75 |
| `while` | `f --` | Continue the loop while true | 59 |
| `words` | `--` | List all dictionary words in columns | 82 |
| `words-in` | `--` | List words in a category: words-in &lt;category&gt; | 82 |
| `words-like` | `--` | Print words matching substring: words-like &lt;pat&gt; | 82 |
| `write-file` | `text path --` | Replace a file | 73 |
| `write-line` | `s file -- ior` | Write a line and newline | 74 |
| `xor` | `a b -- x` | Bitwise exclusive or | 50 |
| `{:` | `... --` | Name local values in a definition | 56 |
| `{}` | `-- dict` | Push a new empty Python dict | 65 |

## Both programs / stdlib.fs (30)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `-rot` | `a b c -- c a b` | Move the top item below the next two | 43 |
| `0!=` | `n -- flag` | True if n is not zero | 50 |
| `0==` | `n -- flag` | True if n equals zero | 49 |
| `1+` | `n -- n+1` | Add one | 48 |
| `1-` | `n -- n-1` | Subtract one | 48 |
| `2drop` | `a b --` | Discard top pair of items | 44 |
| `2dup` | `a b -- a b a b` | Duplicate top pair of items | 44 |
| `2over` | `a b c d -- a b c d a b` | Copy the second pair to the top | 44 |
| `append-line` | `x path --` | Append a value and a newline to a text file | 73 |
| `args` | `-- list` | Return script arguments as a list, excluding the program name | 78 |
| `between?` | `n lo hi -- flag` | True if lo &lt;= n &lt;= hi | 50 |
| `date` | `-- s` | Return the local date as YYYY-MM-DD | 77 |
| `die` | `message --` | Print a message to standard error and exit with status 1 | 80 |
| `first` | `seq -- x` | Get the first element of a sequence | 69 |
| `getenv-or` | `name default -- value` | Use the default when an environment variable is unset or empty | 78 |
| `last` | `seq -- x` | Get the last element of a sequence | 69 |
| `lines` | `str -- list` | Split a string at line boundaries | 63 |
| `nip` | `a b -- b` | Drop second item | 44 |
| `partition` | `seq xt -- yes no` | Split by predicate ( item -- flag ), matches first. Preserve order in both lists. | 68 |
| `phi` | `-- x` | Golden ratio constant | 53 |
| `println` | `x --` | Print a value followed by a newline | 71 |
| `read-lines` | `path -- list` | Read a text file into a list of lines | 73 |
| `sh` | `cmd$ --` | Run a shell command and discard its exit code | 79 |
| `sh?` | `cmd$ -- ok?` | Run a shell command and return true for exit code zero | 79 |
| `skip` | `seq n -- seq2` | Skip the first n elements | 69 |
| `sum` | `list -- total` | Add the numbers in a list | 69 |
| `take` | `seq n -- seq2` | Take the first n elements | 69 |
| `time` | `-- s` | Return the local time as HH:MM:SS | 77 |
| `tuck` | `a b -- b a b` | Copy top item below second item | 44 |
| `version` | `-- str` | Pushes the pyforth version string to stack | 80 |

## Both programs / pyforth.fs (6)

| Word | Stack effect | Meaning | Page |
|---|---|---|---:|
| `0<>` | `n -- flag` | Alias for 0!= | 50 |
| `0=` | `n -- flag` | Alias for 0== | 50 |
| `break` | `--` | Alias for leave | 58 |
| `cls` | `... --` | Clear the screen and empty the data stack | 72 |
| `endif` | `--` | Alias for then | 57 |
| `q` | `--` | Alias for bye | 80 |

## Optional in either program (32)

Run `"extras.fs" require` from the distribution directory. These words are absent from both default sessions.

`acos` `all?` `any?` `array` `asin` `atan` `atan2` `average` `clamp` `cube` `deg>rad` `empty?` `enum` `enumerate` `even?` `exp` `find` `flatten` `gcd` `hypot` `isqrt` `lcm` `log10` `merged` `odd?` `prod` `rad>deg` `rest` `sq` `unique` `within` `zip`
