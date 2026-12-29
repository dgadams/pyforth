"""Beginner primer content for the PyForth cheat sheet."""

# Each page contains a title and sections of prose and example code.
PRIMER = [
    (
        'The data stack',
        [
            (
                'Values go on a stack',
                'A word takes values from the top of the data stack and may leave new values. '
                'Numbers and strings are pushed as you type. The rightmost value is the top. '
                'A stack effect such as ( a b -- sum ) lists inputs on the left and outputs on the right. '
                'Parentheses can mark a comment in source.',
                ['2 3 + . cr     \\ Prints 5, then a newline',
                 '4 5 + .s       \\ Displays the stack without removing its values'],
            ),
            (
                'Move and combine values',
                'DUP copies the top value. DROP removes it. SWAP exchanges the top two. '
                'OVER copies the second value. ROT moves the third value to the top.',
                ['5 dup * . cr       \\ 25',
                 '3 4 swap - . cr    \\ 1',
                 '1 2 over .s        \\ Stack becomes 1 2 1'],
            ),
            (
                'Numbers and comparisons',
                '+, -, * and / do arithmetic. / returns a floating-point result. '
                '// performs floor division and MOD gives the remainder. Comparisons return flags. '
                'AND, OR and INVERT combine or negate flags. CLEAR empties the data stack.',
                ['7 2 / . cr       \\ 3.5',
                 '7 2 // . cr      \\ 3',
                 '7 2 mod . cr     \\ 1',
                 '3 4 < . cr       \\ True'],
            ),
        ],
    ),
    (
        'Words and control flow',
        [
            (
                'Define a word',
                'A colon starts a definition and a semicolon ends it. The name follows the colon. '
                'A stack-effect comment tells readers what the word expects. Names are case-insensitive. '
                'Locals can make longer definitions easier to read.',
                [': square ( n -- n2 ) dup * ;',
                 '7 square . cr       \\ 49',
                 ': distance ( x y -- r ) {: x y :} x y hypot ;',
                 '3 4 distance . cr   \\ 5.0'],
            ),
            (
                'Choose a branch',
                'IF consumes a flag. ELSE is optional. THEN or ENDIF ends the branch.',
                [': sign-name ( n -- s ) 0 < if "negative" else "other" then ;',
                 '-2 sign-name type cr'],
            ),
            (
                'Repeat work',
                'DO takes limit then start and excludes the limit. I gives the loop index. '
                'In PyForth, DO and ?DO both skip equal bounds. BEGIN ... UNTIL repeats until its flag '
                'is true. WHILE ... REPEAT tests before the body. +LOOP takes a nonzero step.',
                ['0 5 0 do i + loop . cr       \\ 10',
                 '0 begin 1+ dup 3 == until . cr  \\ 3'],
            ),
        ],
    ),
    (
        'Strings and collections',
        [
            (
                'Work with text',
                'Double quotes and S" push a string. TYPE prints it without a trailing space. '
                'CR prints a newline. + joins strings and LEN counts characters. '
                'String forms accept escapes such as \\n, \\t and \\\\.',
                ['"Hello, " "world" + type cr',
                 '"hello.fs" ".fs" ends-with? . cr'],
            ),
            (
                'Build a list',
                '[] creates an empty list. APPEND adds an item and returns the same list. '
                'GET reads an index starting at zero. DUP copies the reference to a list.',
                ['[] 2 append 3 append dup 0 get . cr   \\ 2',
                 'len . cr                              \\ 2'],
            ),
            (
                'Transform and combine',
                'A tick followed by a word name gets its execution token. MAP applies it to each item. '
                'FILTER keeps items whose test is true. REDUCE folds left from an initial value. '
                'STR, INT and FLOAT convert values. FORMAT uses Python format fields.',
                ["[] 2 append 3 append 0 ' + reduce . cr   \\ 5",
                 ": twice 2 * ; [] 2 append 3 append ' twice map .s",
                 '7 "value={:02d}" format type cr         \\ value=07'],
            ),
        ],
    ),
    (
        'Everyday scripts',
        [
            (
                'Run and inspect',
                'Start the prompt with python3 pyforth.py. Run an expression with -e or pass a '
                'script with --script. HELP describes a word, SEE shows a definition, and '
                'WORDS-LIKE searches names at the prompt.',
                ["python3 pyforth.py -e '2 3 + . cr' --no-repl",
                 'help dup', 'see sq', 'words-like file'],
            ),
            (
                'Arguments and files',
                'Arguments after the script filename go to the script. ARGS returns them as a list '
                'when the bundled library is loaded. READ-LINES reads a text file. '
                'Check FILE-EXISTS? before reading a file that may be absent.',
                ['python3 pyforth.py --script tool.fs notes.txt',
                 '1 arg dup file-exists? if read-lines .s else drop then'],
            ),
            (
                'Environment and clocks',
                'GETENV returns a string or an empty string if unset. TIME and DATE return local '
                'formatted strings. EPOCH is Unix milliseconds. MONO-MS is suited to elapsed '
                'timing because it uses a monotonic clock. MS waits in milliseconds.',
                ['"HOME" getenv type cr',
                 'date type space time type cr',
                 'mono-ms 100 ms mono-ms swap - . cr'],
            ),
        ],
    ),
]
