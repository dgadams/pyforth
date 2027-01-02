# PyForth 3.0.1: Guide and Reference

PyForth and PFSH, the optional Forth shell.

270 shared names and 24 PFSH additions.

License: Copyright (c) 2026 D.G. Adams / MIT License

<a id="contents"></a>
## Contents

1. [Introduction](#chapter-introduction)
- [Learning PyForth](#chapter-learning-20-pyforth)
  - [Your first PyForth session](#lesson-your-20-first-20-pyforth-20-session)
  - [Windows startup and exit](#lesson-windows-20-startup-20-and-20-exit)
  - [The data stack](#lesson-the-20-data-20-stack)
  - [Printing values, text, spaces and newlines](#lesson-printing-20-values-2c--20-text-2c--20-spaces-20-and-20-newlines)
  - [Words and control flow](#lesson-words-20-and-20-control-20-flow)
  - [Flags and numeric types](#lesson-flags-20-and-20-numeric-20-types)
  - [Strings and collections](#lesson-strings-20-and-20-collections)
  - [A pocket temperature converter](#lesson-a-20-pocket-20-temperature-20-converter)
- [Writing programs](#chapter-writing-20-programs)
  - [From the prompt to a script](#lesson-from-20-the-20-prompt-20-to-20-a-20-script)
  - [Multiple files and arguments](#lesson-multiple-20-files-20-and-20-arguments)
  - [INCLUDE and REQUIRE](#lesson-include-20-and-20-require)
  - [Following a load from file to file](#lesson-following-20-a-20-load-20-from-20-file-20-to-20-file)
  - [Paths in startup files and definitions](#lesson-paths-20-in-20-startup-20-files-20-and-20-definitions)
  - [Saving interactive definitions](#lesson-saving-20-interactive-20-definitions)
  - [Saving a mixed library](#lesson-saving-20-a-20-mixed-20-library)
  - [When a save needs another word](#lesson-when-20-a-20-save-20-needs-20-another-20-word)
  - [Practical examples](#lesson-practical-20-examples)
  - [Prompt fields and color](#lesson-prompt-20-fields-20-and-20-color)
  - [A notebook in three lines](#lesson-a-20-notebook-20-in-20-three-20-lines)
- [Extending the compiler](#chapter-extending-20-the-20-compiler)
  - [What runs during compilation?](#lesson-what-20-runs-20-during-20-compilation-3f)
  - [Compiler extensions in Python](#lesson-compiler-20-extensions-20-in-20-python)
  - [What did the compiler remember?](#lesson-what-20-did-20-the-20-compiler-20-remember-3f)
- [PFSH](#chapter-pfsh)
  - [PyForth or PFSH?](#lesson-pyforth-20-or-20-pfsh-3f)
  - [PFSH startup order](#lesson-pfsh-20-startup-20-order)
  - [Your first PFSH command](#lesson-your-20-first-20-pfsh-20-command)
  - [Interactive shell features](#lesson-interactive-20-shell-20-features)
  - [Choosing how to run a command](#lesson-choosing-20-how-20-to-20-run-20-a-20-command)
  - [PFSH command routing](#lesson-pfsh-20-command-20-routing)
  - [Native command lines](#lesson-native-20-command-20-lines)
  - [Shell expansion and aliases](#lesson-shell-20-expansion-20-and-20-aliases)
  - [Forth inside PFSH commands](#lesson-forth-20-inside-20-pfsh-20-commands)
  - [Direct execution and native pipelines](#lesson-direct-20-execution-20-and-20-native-20-pipelines)
  - [Background jobs and signals](#lesson-background-20-jobs-20-and-20-signals)
  - [A small directory report](#lesson-a-20-small-20-directory-20-report)
- [Extensions](#chapter-extensions)
  - [Extensions](#extension-extensions)
  - [Examples directory](#extension-examples-20-directory)
  - [Python blocks in Forth source](#extension-python-20-blocks-20-in-20-forth-20-source)
  - [Names available in a Python block](#extension-names-20-available-20-in-20-a-20-python-20-block)
  - [Embedding PyForth](#extension-embedding-20-pyforth)
  - [Registering words and metadata](#extension-registering-20-words-20-and-20-metadata)
  - [Compiler callbacks](#extension-compiler-20-callbacks)
  - [Stack and display lifetime](#extension-stack-20-and-20-display-20-lifetime)
  - [Inspecting private interpreter state](#extension-inspecting-20-private-20-interpreter-20-state)
  - [Internal execution map](#extension-internal-20-execution-20-map)
  - [Terminal and command-line embedding](#extension-terminal-20-and-20-command-2d-line-20-embedding)
  - [PFSH subclass hooks](#extension-pfsh-20-subclass-20-hooks)
- [Word reference](#chapter-word-20-reference)
  - [Stack and values](#topic-stack-20-and-20-values)
  - [Compiler extensions](#topic-compiler-20-extensions)
  - [Numbers and arithmetic](#topic-numbers-20-and-20-arithmetic)
  - [Comparisons and logic](#topic-comparisons-20-and-20-logic)
  - [Math and number formats](#topic-math-20-and-20-number-20-formats)
  - [Definitions and storage](#topic-definitions-20-and-20-storage)
  - [Control flow](#topic-control-20-flow)
  - [Execution and errors](#topic-execution-20-and-20-errors)
  - [Strings and text](#topic-strings-20-and-20-text)
  - [Lists and dictionaries](#topic-lists-20-and-20-dictionaries)
  - [Input and output](#topic-input-20-and-20-output)
  - [Files and paths](#topic-files-20-and-20-paths)
  - [Loading source with INCLUDE and REQUIRE](#topic-loading-20-source-20-with-20-include-20-and-20-require)
  - [Date, time and timing](#topic-date-2c--20-time-20-and-20-timing)
  - [Arguments, environment and commands](#topic-arguments-2c--20-environment-20-and-20-commands)
  - [Source syntax and discovery](#topic-source-20-syntax-20-and-20-discovery)
  - [PFSH only / Files and directories](#topic-pfsh-20-only-20--2f--20-files-20-and-20-directories)
  - [PFSH only / Session and commands](#topic-pfsh-20-only-20--2f--20-session-20-and-20-commands)
  - [PFSH only / Managing jobs](#topic-pfsh-20-only-20--2f--20-managing-20-jobs)
  - [PFSH only / Foreground and signals](#topic-pfsh-20-only-20--2f--20-foreground-20-and-20-signals)
- [Alphabetical word index](#chapter-alphabetical-20-word-20-index)
- [License](#chapter-license)

<a id="chapter-introduction"></a>
## Author Preface

PyForth began as a small question: what would it be like to build a Forth-like language in Python? It is a deliberately playful and I'd say stupid project, with roots in a language I wrote for a computer I built as part of my master's thesis in 1983.
Python made the experiment a natural fit. Lists can hold objects on a stack, dictionaries can store words, and regular expressions make a useful starting point for tokenizing source. I was particularly interested in using one data stack for different kinds of Python values.
The project also gave me a way to explore AI vibe coding. I could have the AI build on snippets I had already written, experiment with code, and ask AI to create the documentation. It was fun directing the AI to write and then adjust code when I found issues; having help with the less enjoyable documentation work was welcome.
I wanted a Forth-like language to play with on my Mac mini and Linux machines. I have used Gforth and SwiftForth and appreciate both. PyForth takes some inspiration from Gforth, but it is an experiment, not a replacement or a standards-compliant Forth. It uses a universal data stack. You can now extend the compiler with words written in Forth or Python.
I hope you enjoy exploring it.

<a id="chapter-learning-20-pyforth"></a>
## Learning PyForth

<a id="lesson-your-20-first-20-pyforth-20-session"></a>
### Your first PyForth session

Install PyForth to use the pyforth command from any directory, or open a terminal in the portable folder and run its launcher. For your first session you need only the first line below. When you see =>, enter 2 3 + . cr and press Return. You should see 5 on its own line. Type bye to return to the terminal.

#### Start the interpreter

The second line passes a short expression with -e and exits because of --no-repl. The third waits for source on standard input. You can type the expression there too, then press Ctrl+D on an empty line on macOS or Linux.

```forth
python3 pyforth.py
python3 pyforth.py -e '2 3 + . cr' --no-repl
python3 pyforth.py - --no-repl
```

#### Run files and pass arguments

The difference matters when you start collecting examples in files. Suppose setup.fs defines the words you use every day. The first command below loads those definitions before evaluating the expression. In the second, tool.fs takes charge of the session and receives notes.txt as an argument.

```forth
python3 pyforth.py setup.fs -e "2 3 + . cr" --no-repl
python3 pyforth.py --script tool.fs notes.txt
```

#### PyForth startup order

Even a new session already knows quite a few words. Before it reads your expression or displays a prompt, PyForth builds its dictionary in this order.

1. Install the built-in Forth words.
2. Load the bundled pyforth.fs and stdlib.fs package resources.
3. Load ~/.config/pyforth/pyforth.fs if present.

The bundled configuration loads pyforth.fs and stdlib.fs as package resources. Put your own definitions in ~/.config/pyforth/pyforth.fs so you can replace the distribution without losing your work. You can leave that file out while learning the language. If you are using Windows, the next page covers its launcher and keyboard conventions. Otherwise, continue with The data stack.


<a id="lesson-windows-20-startup-20-and-20-exit"></a>
### Windows startup and exit

On Windows, start in PowerShell or Command Prompt. The important distinction is which program is reading your line. A path and a Python command belong at the Windows prompt. Once you see =>, PyForth expects words and numbers.

#### Open the interpreter

Replace the sample path with the directory where you unpacked PyForth. Run the first two lines, then leave PyForth before trying the version check. If Python was installed without the py launcher, substitute python for py.

```forth
cd "C:\path\to\pyforth"
py pyforth.py
py pyforth.py --version
```

#### Exit the prompt

Try typing 2 3 + . cr at the PyForth prompt. If it prints 5, the interpreter is ready. You can use the same command below to finish a session on every platform.

```forth
bye
```

#### Startup files

At an empty Windows console prompt, Ctrl+Z followed by Enter normally signals end of input. Ctrl+C cancels a line you are still editing. Once you are back in Windows, use the following command to see the launch options.

```forth
py pyforth.py --help
```

The bundled configuration is installed as package data. Windows looks for personal definitions in %USERPROFILE%\.config\pyforth\pyforth.fs. Keep that file quiet if you plan to redirect script output. For the POSIX job control examples later in this book, use a Linux environment such as WSL. If a script prints unexpected lines before its own output, check your personal startup file for examples you meant to run only once. Leave the definitions there and move the calls into a separate file.


<a id="lesson-the-20-data-20-stack"></a>
### The data stack

Think of the stack as a record of a calculation in progress. Type 2 and press Return. The prompt comes back without printing an answer. Type 3 on the next line, then + on a third. PyForth has kept both numbers for you. The addition leaves a single value on top.

#### Values go on a stack

Enter . cr to print that value and move to a fresh line. You can also put the whole calculation on one line. In the second example, .s lets you look at the result without taking it off the stack. A backslash begins a comment that runs to the end of the line.

```forth
2 3 + . cr     \ Prints 5, then a newline
4 5 + .s       \ Displays the stack without removing its values
```

#### Move and combine values

The rightmost item in the display is on top. Read ( a b -- sum ) as a promise that addition takes two items and leaves one. Anything deeper stays where it was. The next example starts by clearing the 9. DUP copies 5, giving multiplication the two inputs it needs.

```forth
clear 5 dup * . cr    \ 25
3 4 swap - . cr    \ 1
1 2 over .s        \ Stack becomes 1 2 1
```

#### Numbers and comparisons

Follow the subtraction carefully. SWAP changes 3 4 into 4 3, so subtraction gives 1. OVER reaches down one place and copies the 1 above the 2. DROP would discard the copy. ROT would move the third item to the top. Now compare three ways of dividing seven things between two people.

```forth
clear
7 2 / . cr       \ 3.5
7 2 // . cr      \ 3
7 2 mod . cr     \ 1
3 4 < . cr       \ True
```

Ordinary division allows halves. Floor division counts whole shares and MOD gives the remainder. The last line leaves a different kind of answer, a flag that a program can use to make a decision.


<a id="lesson-printing-20-values-2c--20-text-2c--20-spaces-20-and-20-newlines"></a>
### Printing values, text, spaces and newlines

Why do CWD . and CWD TYPE look the same? The dot adds a space after the path, but it’s hard to see at the end of a line. Before PyForth or PFSH displays the next prompt, it adds a newline if the line is still open. If CR already ended the line, the prompt adds nothing.

#### Where did the space come from?

Try these lines one at a time. On the first, the dot prints Hello followed by a space. On the second, TYPE prints only the characters inside each string. The spaces between Forth words never reach the output. Try putting SPACE after the first TYPE to separate the words again.

```forth
"Hello" . "World" type cr
"Hello" type "World" type cr
```

Output:

<pre>
Hello World
HelloWorld
</pre>

#### Decide where the next answer goes

Enter each line as a single command. The first prints both answers side by side. On the second, the extra CR after the first dot moves 8 to the next line. Each dot still leaves a space after its number.

```forth
2 3 + . 2 4 * . cr
2 3 + . cr 2 4 * . cr
```

Output:

<pre>
5 8&#32;
5&#32;
8&#32;
</pre>

#### Print one number two ways

Read 255 in decimal and duplicate it before switching to hexadecimal. The dot uses the current base for integers. TYPE converts the other copy to ordinary text. The last word restores decimal mode.

```forth
decimal 255 dup hex . type cr decimal
```

Output:

<pre>
FF 255
</pre>

CWD leaves a path on the stack. Use CWD TYPE CR to print it on its own line. In PFSH, PWD does that in one word.


<a id="lesson-words-20-and-20-control-20-flow"></a>
### Words and control flow

When you find yourself entering the same sequence repeatedly, give it a name. The next time you need the square of a number, you can think about the calculation instead of remembering which item to copy.

#### Define a word

A colon tells PyForth to take the following name and collect a definition up to the semicolon. The parenthesized text is a comment for the reader. For DISTANCE, the names inside the braces do real work. They bind the two inputs to local names so the formula reads like the two sides of a right triangle.

```forth
: square ( n -- n2 ) dup * ;
7 square . cr       \ 49
: distance ( x y -- r ) {: x y :} x x * y y * + sqrt ;
3 4 distance . cr   \ 5.0
```

#### Choose a branch

Now give a word two possible answers. The comparison consumes the number and leaves a flag. IF takes that flag, so the branch needs only to supply the string. Both paths leave one string for TYPE. Try replacing -2 with 0 and predict which one you will see. THEN closes the choice. You can omit ELSE when only the true branch has work to do.

```forth
: sign-name ( n -- s ) 0 < if "negative" else "other" then ;
-2 sign-name type cr
```

#### Repeat work

The same discipline helps with loops. In the first line the initial zero is a running total. DO takes the limit 5 and the start 0. Each pass adds I to the total, ending with 0 + 1 + 2 + 3 + 4. In the second line DUP keeps the count available after UNTIL has consumed the test.

```forth
0 5 0 do i + loop . cr       \ 10
0 begin 1+ dup 3 == until . cr  \ 3
```

DO skips equal bounds and +LOOP takes a nonzero step. BEGIN ... UNTIL runs its body at least once. When even the first pass depends on a test, put WHILE before the body and close it with REPEAT.


<a id="lesson-flags-20-and-20-numeric-20-types"></a>
### Flags and numeric types

An IF statement can use a comparison directly. The distinction between a number and a flag becomes important when a program goes on to do arithmetic with the result, especially if you are bringing code over from another Forth.

#### Read a comparison result

The dot prints True or False and consumes the flag. In the bundled library 0= means the same thing as 0==. The spelling 0<> asks the opposite question. Read the first two lines aloud as "Is zero zero?" and "Is five different from zero?" Both answers are true.

```forth
0 0= . cr
5 0<> . cr
5 0== . cr
```

#### Port a traditional Forth flag

The first definition prints a description and leaves no flag behind. To see why the next example prints 2, remember that Python gives True the numeric value 1. Traditional Forth code sometimes expects every bit to be set for a true result. ZERO-MASK makes that conversion explicit by negating the Boolean.

```forth
: describe 0= if ." zero" else ." nonzero" then ;
0 describe cr
true 1 + . cr
: zero-mask 0= negate ;
0 zero-mask . cr
7 zero-mask . cr
```

#### Inspect a value without losing it

Notice that the two calls to ZERO-MASK print -1 and 0. When a calculation surprises you, check both the value and its type. In each line below DUP makes a second reference. The dot consumes one item and TYPEOF consumes the other.

```forth
2 1+ dup . typeof cr
2.5 1- dup . typeof cr
```

The integer calculation prints 3 and int. Starting with 2.5 gives 1.5 and float. You can insert the same pair of inspections into a longer calculation. Use .s instead if the next word still needs the original value.


<a id="lesson-strings-20-and-20-collections"></a>
### Strings and collections

A file name, a line of text and a list of readings can all travel on the same stack as a number. The kind of value matters. With two strings, + joins the pieces in the order you supplied them.

#### Work with text

Double quotes and S" both introduce text. TYPE writes the characters without adding a space, and CR starts a new line. The second example asks a question about a file name. It works even if there is no such file on disk. Inside a string, \n gives a newline, \t a tab and \\ a single backslash.

```forth
"Hello, " "world" + type cr
"hello.fs" ".fs" ends-with? . cr
```

#### Build a list

To collect several values, begin with an empty list. Each APPEND changes that list and leaves it ready for the next item. DUP copies the reference, so GET can consume one reference while LEN still has the other. The two answers happen to be the same. Change the first item to 9 to see which answer changes.

```forth
[] 2 append 3 append dup 0 get . cr   \ 2
len . cr                              \ 2
```

#### Transform and combine

Sometimes the next operation depends on the caller. A tick takes the name that follows and gives you an execution token, a value representing that word. REDUCE starts at zero and applies addition to successive items. MAP applies TWICE independently to each item.

```forth
[] 2 append 3 append 0 ' + reduce . cr   \ 5
: twice 2 * ; [] 2 append 3 append ' twice map .s
7 "value={:02d}" format type cr         \ value=07
```

Use FILTER when you want to keep just the items that pass a test. When the work is done, FORMAT turns the result into display text. The 02d field asks for an integer at least two digits wide, padded on the left with zeros. If a value arrived as text, use INT or FLOAT to convert it before calculating. STR takes you back to text.


<a id="lesson-a-20-pocket-20-temperature-20-converter"></a>
### A pocket temperature converter

Suppose you’re reading a recipe written for an oven with a Celsius dial. What setting matches 350 degrees Fahrenheit? Start with a temperature you can check in your head, then give the calculation a name.

#### Check the freezing point first

Water freezes at 32 degrees Fahrenheit. Subtract 32 before multiplying by five and dividing by nine. The result has a decimal point because / returns a floating-point number.

```forth
32 32 - 5 * 9 / . cr
```

Output:

<pre>
0.0
</pre>

#### Pick an oven setting

Put the same calculation in a definition. The first 32 in the earlier line was the input, so leave that part out of the definition. ROUND gives you the nearest whole degree.

```forth
: f>c ( f -- c ) 32 - 5 * 9 / ;
350 f>c round . cr
```

Output:

<pre>
177
</pre>

#### Go back the other way

Reverse the steps. This time a friend has given you a recipe for 180 degrees Celsius. Try the line below, then replace 180 with 0 to check the freezing point again.

```forth
: c>f ( c -- f ) 9 * 5 / 32 + ;
180 c>f . cr
```

Output:

<pre>
356.0
</pre>

Why do the two oven settings differ? The second recipe started at 180, while the first gave you about 176.7. Keep the unrounded number on the stack until you are ready to display it.


<a id="chapter-writing-20-programs"></a>
## Writing programs

<a id="lesson-from-20-the-20-prompt-20-to-20-a-20-script"></a>
### From the prompt to a script

Suppose you want to read a file named on the command line. Before writing a script, try its parts at the prompt. You can look up an operation, inspect the definition of a library word or ask for a list of names containing a particular fragment.

#### Run and inspect

Run the python3 line in your terminal. It prints 5 and exits. Start an interactive session for the remaining lines. HELP describes DUP, SEE shows how SUM is defined, and WORDS-LIKE searches for candidates to use in the script.

```forth
python3 pyforth.py -e '2 3 + . cr' --no-repl
help dup
see sum
words-like file
```

#### Arguments and files

Save the second line below in tool.fs and run the first line from the terminal. The name at argument 1 is the path you supplied. DUP keeps a copy for READ-LINES while FILE-EXISTS? checks the other. If the file is absent, DROP removes the unused path.

```forth
python3 pyforth.py --script tool.fs notes.txt
1 arg dup file-exists? if read-lines .s else drop then
```

#### Environment and clocks

Try the script with a short notes.txt, then try a missing name. Once you know which branch runs, you can add context to the report. GETENV gives an empty string for a missing variable. DATE and TIME describe the local clock.

```forth
"HOME" getenv type cr
date type space time type cr
mono-ms 100 ms mono-ms swap - . cr
```

For elapsed time, take two readings of MONO-MS. The second is on top, so SWAP puts the later reading first for subtraction. A 100 millisecond pause may take slightly longer. EPOCH is useful when you need a Unix timestamp in milliseconds instead.


<a id="lesson-multiple-20-files-20-and-20-arguments"></a>
### Multiple files and arguments

A script often starts as two files. One collects definitions you can reuse, and the other describes the work to do today. Which file should read the arguments? That depends on how you start the interpreter.

#### Load files in order

The first pair of commands treats both paths as source files. Pick the line for your platform. PyForth executes defs.fs first, so main.fs can call its words. The stack also carries over. A test value left behind by the first file can become an unexpected input to the second.

```forth
python3 pyforth.py defs.fs main.fs --no-repl
py pyforth.py defs.fs main.fs --no-repl
```

#### Pass arguments to a script

Both launchers accept -r for --no-repl, -s for --script and -v for --version. Use --script when a single file owns the command line. Everything after its path belongs to that script. Choose either terminal command below and put the last line in tool.fs. In both cases, 0 ARG gives the path to tool.fs, 1 ARG gives red and 2 ARG gives one string containing a space. The bundled ARGS word gives the arguments after the path as a list.

```forth
python3 pyforth.py --script tool.fs red "two words"
py pyforth.py --script tool.fs red "two words"
1 arg type cr  \ Example code inside tool.fs
```

#### Separate files from arguments

To pass data after a sequence of files or expressions, use -- to mark the boundary. Here 0 ARG identifies the interpreter and 1 ARG gives red. Without the separator, PyForth would try to open red as another source file.

```forth
python3 pyforth.py defs.fs main.fs --no-repl -- red
py pyforth.py defs.fs main.fs --no-repl -- red
```

When input comes from a pipe, PyForth normally reads it as additional source after the command line actions. Use --script to let the script control input, or put a lone hyphen exactly where you want the interpreter to read source from the pipe.


<a id="lesson-include-20-and-20-require"></a>
### INCLUDE and REQUIRE

Where does "words.fs" live? At the prompt, start in your working directory. While reading a file, start in that file’s folder. INCLUDE and REQUIRE both follow this rule. The difference is whether they run a file again.

#### Where am I right now?

Create a scratch folder called demo and open a terminal there. Start PyForth or PFSH from that folder with the installed pyforth command or python3 pyforth.py. Now try the line below. Suppose it prints /Users/doug/demo. Use your own result in place of that path.

```forth
cwd type cr
```

#### Give two files the same name

Leave the interpreter open. In your editor, create words.fs in demo and put the following line in it. This file announces itself each time it runs, so you can tell which copy you found.

```forth
." Hello from demo" cr
```

#### Make a second copy easy to recognize

Create an app folder inside demo. Save this line in demo/app/words.fs. The two files have the same name, but the messages they print will tell you which one ran.

```forth
." Hello from app" cr
```

#### Choose a file from the prompt

Back at the same prompt, try these two lines. The first prints Hello from demo. The second prints Hello from app. Both paths start in demo because that is still your working directory.

```forth
"words.fs" include
"app/words.fs" include
```

PyForth tries one location. If demo/words.fs is missing, the first line fails even if app/words.fs exists. Writing "./words.fs" gives you the same path as "words.fs". In PFSH, changing directories with CD changes where the next prompt request starts.


<a id="lesson-following-20-a-20-load-20-from-20-file-20-to-20-file"></a>
### Following a load from file to file

Keep the two files you just made. Now let a third file ask for words.fs. You can predict the result by asking one question at each step. Which source file is PyForth reading right now?

#### Put the request inside app/main.fs

Save these two lines as demo/app/main.fs. The first prints the working directory. The second asks for the words.fs beside main.fs. Notice that the request says just words.fs. Adding app/ here would send PyForth looking for demo/app/app/words.fs.

```forth
cwd type cr
"words.fs" include
```

#### Run main.fs from the demo prompt

The first line opens demo/app/main.fs. You’ll see the path to demo and then Hello from app. Your working directory hasn’t changed. It’s the location of main.fs that guides the inner INCLUDE. When main.fs finishes, you’re back at the prompt. Now the second line prints Hello from demo.

```forth
"app/main.fs" include
"words.fs" include
```

#### Run once or run every time?

Restart either launcher in demo for a clean test. The first REQUIRE prints Hello from app. The next spelling resolves to the same file, so the second REQUIRE is quiet. INCLUDE runs the file again. The final REQUIRE stays quiet because a successful INCLUDE also counts as a load.

```forth
"app/words.fs" require
"./app/words.fs" require
"app/words.fs" include
"app/words.fs" require
```

Use REQUIRE for a library you want to load once per session. Use INCLUDE to try an edit immediately. Every line in the file runs again, including any commands that change files or print output. Only load source you trust.


<a id="lesson-paths-20-in-20-startup-20-files-20-and-20-definitions"></a>
### Paths in startup files and definitions

The folder that matters is the one in use when the load happens. This explains why the same line can work in a startup file and fail later when you type it at the prompt.

#### Reach the parent folder with ..

Add this line at the end of demo/app/main.fs. When you run main.fs again, you’ll see the app greeting followed by the demo greeting. The two dots take you up one folder from app. At the demo prompt, the same line would look one level above demo.

```forth
"../words.fs" include
```

#### What if I define a word and call it later?

Add the definition below to main.fs. A colon definition remembers the path string. The call to INCLUDE happens later, when you run GREET. If you call it from the demo prompt, it uses demo as its starting point.

```forth
: greet "words.fs" include ;
```

#### Check the order at the prompt

Run both lines from demo. After the directory name, expect Hello from app, Hello from demo and finally Hello from demo again. The last greeting comes from the word you called after main.fs finished.

```forth
"app/main.fs" include
greet
```

#### Choose a fixed location for a personal library

Inside ~/.config/pyforth/pyforth.fs, a top-level request for "words.fs" starts in ~/.config/pyforth/. To load the demo copy from any folder, use a path that starts at your home directory. Start fresh. If your home is /Users/doug, these lines name the same file and the greeting appears once.

```forth
"~/demo/words.fs" require
"/Users/doug/demo/words.fs" require
```

The bundled pyforth.fs loads stdlib.fs beside itself. Keep those two files together. If your personal pyforth.fs is a symlink to the bundled one, the launcher uses the bundled path first and skips the duplicate.


<a id="lesson-saving-20-interactive-20-definitions"></a>
### Saving interactive definitions

Use a fresh session and a new file for this exercise. Imagine you have tried several definitions and want to keep just the next two. CHECKPOINT records what is already in the dictionary. It leaves those words available and writes nothing.

#### Choose a library for this session

Each session starts with an empty SAVE-FILE. TO consumes the path and selects an absolute destination, expanding ~ if necessary. You can change directories later without redirecting your work. CHANGED lists square and fourth. SAVE-WORD saves square, leaving fourth for SAVE-WORDS.

```forth
"./mywords.fs" to save-file
checkpoint
: square dup * ;
: fourth square square ;
changed
save-word square
save-words
```

#### Extend the library in a fresh session

Start in the same directory. REQUIRE loads trusted source. TO SAVE-FILE selects the destination. Run CHECKPOINT before editing because it marks every current definition as clean, including the ones just loaded.

```forth
"./mywords.fs" require
"./mywords.fs" to save-file
checkpoint
3 fourth . cr
: cube dup square * ;
changed
save-words
```

#### Recover from a failed save

The calculation prints 81. CHANGED lists only cube and SAVE-WORDS appends one definition. If a save fails, keep the session open while you investigate.

Run CHANGED to see what is still pending.
Check the path, permissions and any edits made outside PyForth.
Use TO SAVE-FILE to select another library if you want to keep both versions.

Keep variables and aliases in handwritten source. SAVE-WORDS also accepts named Python words and constants defined directly from a literal.


<a id="lesson-saving-20-a-20-mixed-20-library"></a>
### Saving a mixed library

Start in a fresh directory. Use 2.7.0 or later for mixed libraries. Load only trusted files.

#### Define and save four words

Named headers may add a documentation-only stack diagram, e.g. PY: square ( n -- n ). HELP and SEE display it; no stack checking occurs.

```forth
"./math.fs" to save-file
checkpoint
py: square ( n -- n )
    n = pop()
    push(n * n)
;py
2 constant scale-factor
: sum-squares square swap square + ;
: scaled-sum sum-squares scale-factor * ;
3 4 sum-squares . cr
3 4 scaled-sum . cr
changed
save-words
changed
save-words
```

#### Open the other launcher in the same directory

Expect 200 and only next-result pending.

```forth
"./math.fs" require
"./math.fs" to save-file
checkpoint
see square
help scale-factor
6 8 scaled-sum . cr
: next-result scaled-sum 1 + ;
changed
save-words
```

#### Check the result in a third session

Expect 201.

```forth
"./math.fs" require
6 8 next-result . cr
```

Import modules inside the word. Save 42 constant answer directly. Computed constants such as 6 7 * constant answer cannot be saved.


<a id="lesson-when-20-a-20-save-20-needs-20-another-20-word"></a>
### When a save needs another word

A saved file is Forth source. Reading it in a new session must build the words in an order that makes sense. SAVE-WORD saves just the name you supply, so save its prerequisites first. SAVE-WORDS considers the pending names in definition order.

#### Follow a bound call

Imagine changing the meaning of a name while you work. Run the following lines in a fresh session. OLD remembers the version of N that existed when the compiler first saw the call. The final line prints 1 and 2, even though the dictionary now lists only the newer N.

```forth
: n 1 ;
: old n ;
: n 2 ;
old . n . cr
```

#### Recover a failed save

Writing just the latest N and the text of OLD would silently change the calculation. PyForth rejects that batch before replacing the file. Give the two versions different names and define the caller again. Here the dependency is explicit, so you can save the three declarations together.

```forth
"./versions.fs" to save-file
checkpoint
: original-n 1 ;
: old original-n ;
: n 2 ;
save-words
```

#### Keep the computation

The same principle applies to values calculated while compiling. A definition such as 42 : answer literal ; depends on the 42 already on the stack. Saving just the part that begins with the colon would lose it. Put the calculation inside the definition so the source explains where the value came from.

```forth
"./versions.fs" to save-file
: answer [ 6 7 * ] literal ;
save-word answer
```

Keep the same startup vocabulary. Use decimal or explicit prefixes such as $10. A new destination keeps your pending list, so use SAVE-WORD to copy a prerequisite you already saved elsewhere. Preserve the generated comments and the order of the records.


<a id="lesson-practical-20-examples"></a>
### Practical examples

Here are three small problems that come up as a script grows. For each one, first decide what should be left on the stack. That decision makes it easier to follow both the successful path and the case where an operation fails.

#### Handle a failed operation

CATCH runs an execution token. On success it leaves a zero above the result. On failure it restores the original entries and adds an error code or message. In TRY-DIV, ?DUP preserves a nonzero error for printing. The two restored operands then need to come off together.

```forth
: safe-div {: a b :} b 0== abort" Division by zero" a b // ;
: try-div ['] safe-div catch
  ?dup if . 2drop else . then cr ;
20 4 try-div
20 0 try-div
```

#### Pair and visit values

Run both calls. The first prints 5 and the second reports division by zero. Now try processing a list of labels and a sequence of numbers. ZIP stops at the shorter input. FOR supplies one pair at a time, and FORMAT fills its two fields from that tuple.

```forth
"extras.fs" require
"abc" 4 1 range zip
for "{} -> {}" format println endfor
```

#### Use Python for a calculation

The output starts with a -> 1 and ends with c -> 3. When Python already provides exactly the calculation you need, a short Python block can use the same stack. The last number you pushed is the first one you pop. End the block with ;py on a line of its own.

```forth
10 20
py:
b, a = pop(), pop()
push(f"Distance is {math.hypot(a, b):.2f}")
;py
println
```

The block leaves one string for PRINTLN. It has the same effect on the stack as a Forth word that takes two numbers and returns a line of text. Only run Python blocks from sources you trust.


<a id="lesson-prompt-20-fields-20-and-20-color"></a>
### Prompt fields and color

A useful prompt answers the questions you ask before pressing Return. Which machine am I using? Which directory will receive this file? Did the previous command succeed? Try a template at the prompt before copying it into a startup file.

#### Identify the session

PFSH shows the username, short host, directory, stack depth and any nonzero status by default. Use {hostname} for the system hostname, {host} for its first component and {failure} for a nonzero exit status in red. Unknown fields stay literal. This template works in both programs.

```forth
"{green}{user}@{host}{reset} {cyan}{shortcwd}{reset} [{depth}] {failure}> " to prompt
```

#### Show interpreter state

A long definition may take several lines. Add {mode} to keep your template visible and see why the prompt is waiting. COMPILE means a definition is open. BRACKET means compilation has paused. BLOCK and PYTHON collect more lines of input. INTERP is ordinary interpretation.

```forth
"{time} {version} {pid} {mode}> " to prompt
```

#### Style program output

STYLE accepts black, red, green, yellow, blue, magenta, cyan and white. Prefix a color with bright- for its bright variant. Use bold, dim, underline, reverse or reset for formatting. The same names work in braces in prompts. Redirected output, TERM=dumb and NO_COLOR suppress styles. Load colors.fs from the project directory for named styles. Use REVERSE-VIDEO for reverse text and NORMAL to reset. REVERSE still reverses a sequence. Each style word leaves the stack unchanged.

```forth
"cyan" style ." Ready" "reset" style cr
"colors.fs" require
bright-green bold ." Success" normal cr
```

The last template shows the local time, interpreter version and process ID. The fields are particularly useful when two terminals look alike. Put your preferred template in your personal configuration once you have tried it in a live session.


<a id="lesson-a-20-notebook-20-in-20-three-20-lines"></a>
### A notebook in three lines

You can keep a short reading log in a plain text file. Try each of these examples in a scratch directory. Each starts a new file by replacing the contents of reading-demo.txt, so choose another name throughout if that file matters to you.

#### Write an entry and read it back

WRITE-FILE expects the text first and the path second. The backslash followed by n ends the line. READ-FILE brings the text back and TYPE prints the newline already in it.

```forth
"Dune\n" "reading-demo.txt" write-file
"reading-demo.txt" read-file type
```

Output:

<pre>
Dune
</pre>

#### Add another book without losing the first

APPEND-FILE writes at the end. Read the file as a list this time and ask for its length. You should have two entries. What would happen if both lines used WRITE-FILE?

```forth
"Dune\n" "reading-demo.txt" write-file
"Emma\n" "reading-demo.txt" append-file
"reading-demo.txt" read-lines len . cr
```

Output:

<pre>
2
</pre>

#### Find the first title on the shelf

Imagine that you entered three books in the order you finished them. SORT puts the titles in alphabetical order in memory. The first item has index zero. The order in the file stays as you wrote it.

```forth
"Emma\nDune\nPersuasion\n" "reading-demo.txt" write-file
"reading-demo.txt" read-lines sort 0 get type cr
```

Output:

<pre>
Dune
</pre>

To check the last claim, read the file again without SORT. Which title comes first this time?


<a id="chapter-extending-20-the-20-compiler"></a>
## Extending the compiler

<a id="lesson-what-20-runs-20-during-20-compilation-3f"></a>
### What runs during compilation?

Consider a conversion you perform thousands of times. The number of seconds in an hour never changes. You can keep the arithmetic visible in your source and still arrange for the compiler to do it only once.

#### Compute once, use many times

A colon starts compilation. Ordinary words become calls in the new definition. The opening bracket pauses compilation and runs the following source on the data stack. The closing bracket resumes compilation. LITERAL takes the top value now and emits code to push it later. This example stores 3600 and prints 7200.

```forth
: seconds-per-hour [ 60 60 * ] literal ;
: hours>seconds seconds-per-hour * ;
2 hours>seconds . cr
```

#### Run a Forth word during compilation

Put IMMEDIATE after a named definition. When the compiler sees that word, it runs the body immediately. Here SIX leaves 6 on the shared stack, so LITERAL has a value to consume. Calling DOZEN prints 12. In interpretation, SIX still runs normally.

```forth
: six 6 ; immediate
: dozen six literal 2 * ;
dozen . cr
```

#### Write a word that emits a literal

STATE pushes a Boolean flag. It is true inside a compiling callback and false between brackets. To emit a value from an immediate word, capture the execution token of LITERAL and run it with EXECUTE. Writing LITERAL directly would run it while defining EMIT-PAIR. Use SEE to check what was compiled.

```forth
: emit-pair 2 ['] literal execute ; immediate
: pair-size emit-pair ;
see pair-size
pair-size . cr
```

To trace a definition, ask which word is running at this instant. When you define DOZEN, SIX runs and leaves 6. When you call DOZEN later, it pushes the stored 6 and multiplies by 2. This distinction also governs the Python callbacks on the next page.


<a id="lesson-compiler-20-extensions-20-in-20-python"></a>
### Compiler extensions in Python

How does a Python function become a Forth word? Start at the prompt. Each block can reach the live interpreter through vm.

#### Register a primitive

Use vm.define to associate a name with a function that takes no Python arguments. CUBE gets its input from the Forth stack. When vm.execute_word calls it with 3 on top, the function replaces 3 with 27.

```forth
py:
vm.define("cube", lambda: push(pop() ** 3))
push(3)
vm.execute_word("cube")
;py
. cr
```

#### Read source and emit bound calls

Now give the compiler a word that reads the next name on the same line. TWICE consumes DUP itself and emits two bound calls. Redefining DUP afterward leaves those calls intact. Starting with one 7, the first call makes two copies and the second makes three.

```forth
py:
def twice():
    name = vm.next_token()
    vm.compile_call(name)
    vm.compile_call(name)
vm.define_immediate("twice", twice)
;py
: triple-copy twice dup ;
7 triple-copy .s
```

#### Embed a value and diagnose errors

When PyForth compiles IDENTIFY, this callback stores its name as a literal. Later, TYPE prints the name.

```forth
py:
vm.define_immediate("my-name", lambda: vm.compile_literal(vm.current_word))
;py
: identify my-name type ; identify cr
```

Use vm.lookup to get a word’s execution token. During compilation vm.compiling is true and vm.current_word is False for an anonymous word. compile_literal keeps an object by reference. Use only trusted extensions.


<a id="lesson-what-20-did-20-the-20-compiler-20-remember-3f"></a>
### What did the compiler remember?

You can learn a lot about a definition by changing one of its inputs after it has been compiled. Try these examples separately. Before each final line, predict whether the result will follow the change.

#### Look up a value each time

Imagine a ticket office that changes its price during the day. The word PAIR calls PRICE when you ask for two tickets. Changing the value between calls changes the second total.

```forth
8 value price
: pair price 2 * ;
pair . 10 to price pair . cr
```

Output:

<pre>
16 20
</pre>

#### Keep the opening price

Now move the price lookup and multiplication inside brackets. LITERAL takes the result from the stack during compilation. A later change to the price leaves that opening quote alone.

```forth
8 value price
: quote-pair [ price 2 * ] literal ;
quote-pair . 10 to price quote-pair . cr
```

Output:

<pre>
16 16
</pre>

#### Give an old name a new definition

What if PRICE is a colon definition? The compiler binds the call inside TWO-TICKETS to the word that exists at that moment. Defining a new PRICE gives you a new word. The earlier call keeps its original meaning.

```forth
: price 8 ;
: two-tickets price 2 * ;
: price 10 ;
two-tickets . price 2 * . cr
```

Output:

<pre>
16 20
</pre>

The first and third examples print the same numbers for different reasons. In the third, try calling TWO-TICKETS again. It will still give you 16.


<a id="chapter-pfsh"></a>
## PFSH

<a id="lesson-pyforth-20-or-20-pfsh-3f"></a>
### PyForth or PFSH?

Suppose a Forth calculation needs the output of another program. PyForth can already do that. PFSH becomes useful when you also want to move through directories, connect several programs or bring a stopped job back to your terminal.

#### Choose your entry point

Choose one of these commands at your system prompt. The first opens PyForth with 270 names in the bundled configuration. The second opens PFSH with the same vocabulary and 24 additional names. You can use the definitions from the earlier chapters in either session.

```forth
python3 pyforth.py
python3 pfsh.py
```

#### Available in both

Of the shared names, 234 come from the interpreter, 30 from the library and 6 from configuration. You can ask for a directory with CWD, capture a command with SH> and inspect its exit status with $? in either program.

```forth
cwd type cr
"echo hello" sh> type cr
$? . cr
```

#### Only in PFSH

Switch to PFSH for this example. WORDS-IN SHELL lists the additions. The reference marks them PFSH only. Reading shell.fs in plain PyForth cannot install the underlying operating system operations.

```forth
words-in shell
help capture
see run
```

#### Check an unfamiliar session

How can a shared script tell where it is running? [DEFINED] checks a name without calling it. Both launchers can also load 32 optional names from extras.fs.

```forth
[defined] cwd . [defined] cd . cr
"extras.fs" require
```

Try the last comparison in each launcher. The first answer stays true because both programs can report the current directory. The second changes because CD needs the shell. You can use this test in a shared file before offering a shell-specific operation.


<a id="lesson-pfsh-20-startup-20-order"></a>
### PFSH startup order

If a definition works when typed at the prompt but fails during startup, look at the point where its dependencies become available. PFSH reads your shared configuration before it has installed the words that control the shell.

#### Shared configuration

Start PFSH with the pfsh command or python3 pfsh.py. The first part of startup is the same as in PyForth. The bundled configuration loads stdlib.fs and defines aliases. A word such as SQUARE can live in your personal pyforth.fs because both programs already understand its entire body.

1. Install the built-in Forth words.
2. Load the bundled pyforth.fs and stdlib.fs package resources.
3. Load ~/.config/pyforth/pyforth.fs if present.

#### Shell configuration

After those files have run, PFSH adds its operating system commands and the Forth words that build on them. The bundled shell.fs is loaded from the installed package resources, even if you start it from another directory.

4. Install native shell words such as cd and glob.
5. Load the bundled shell.fs package resource.
6. Load ~/.config/pyforth/shell.fs if present.

#### Personal shell settings

Consider a shortcut that takes you home. Its definition uses CD, so put it in the last file in the list. You can try the definition at the PFSH prompt before saving it there.

```forth
: home "~" cd ;
```

Start a second PFSH session and type home followed by pwd. The directory should be your home folder. Now launch plain PyForth. Your shared definitions should still be present, but the shell shortcut belongs only to PFSH. If you have two definitions of the same word, check which startup file ran last. A personal shell definition can replace the meaning you saw in plain PyForth without changing the shared file.


<a id="lesson-your-20-first-20-pfsh-20-command"></a>
### Your first PFSH command

Start with a harmless command whose result you can check immediately. Run the first line at your system prompt, then enter the remaining lines in PFSH. The dollar sign followed by a space is part of the input. Type it even if your usual terminal prompt also ends in a dollar sign.

#### Start a shell session

The program writes hello. The next line prints its exit status, normally zero. A command can succeed without leaving any text on the data stack. Use BYE when you want to return to the program that started PFSH.

```forth
python3 pfsh.py
$ echo hello
$? . cr
```

#### Run a command or change directory

On macOS and Linux the interactive prompt recognizes executable names, but a Forth word takes priority. For example, use $ date to request the external program. Here the first line asks for the current directory and changes straight back to it.

```forth
cwd cd
pwd
"*.fs" glob . cr
```

#### Find files and programs

GLOB gives you a sorted list of matches, which can be empty. CD and GLOB expand a leading tilde. WHICH searches for an executable and returns an empty string if the search fails. ENV gives you a copy of the environment. Use SETENV to change it.

```forth
"python3" which . cr
env "PATH" in? . cr
```

#### Use shell mode in scripts

Put the dollar prefix in task.fs wherever a line should run a program. Follow it with a space or tab so it stays distinct from $FF, $? and $!. Inside a definition use SYSTEM or SH>. Start the script from your terminal like this.

```forth
python3 pfsh.py --script task.fs
```


<a id="lesson-interactive-20-shell-20-features"></a>
### Interactive shell features

PyForth and PFSH need only the Python standard library. On macOS, libedit shows colored details above a plain input line. For a single-line colored prompt, install the optional package in your system shell with python3 -m pip install gnureadline using the same Python that runs PFSH. Restart PFSH to select GNU readline automatically.

#### Customize the prompt

Try the first template while working in your home directory. The path starts with ~ there, the number in brackets is your stack depth, and the number in parentheses is the last command status. Use {cwd} for the full path. The second line restores a compact prompt.

```forth
"{shortcwd} [{depth}] ({status})> " to prompt
"pfsh> " to prompt
```

#### Save and restore directories

PUSHD changes directory and saves the old path. DIRS gives a list starting with the current directory, then saved paths in return order. POPD restores the latest saved path. CD does not change saved paths. Failed changes preserve the directory stack.

```forth
"~" pushd
dirs . cr
popd pwd
```

#### Complete commands and paths

If you remember only the start of a word, press Tab to see completions. PFSH also completes directories after cd, environment names after a dollar sign and job numbers after $ wait. WORDS-LIKE helps when you remember a fragment in the middle of a name.

```forth
words-like push
```

#### Recall previous input

Up and Down search by prefix. Ctrl+R searches earlier input. On macOS, the optional GNU editor imports libedit history on first use and saves new sessions to history.gnu in the same directory. The original history file stays intact. Use PRINTLN to list entries.

```forth
history ' println each
```

History is shared and saved on exit. Consecutive duplicates are skipped. Set PFSH_HISTSIZE before startup to change the default limit of 1000 entries. HISTORY-CLEAR clears the list.


<a id="lesson-choosing-20-how-20-to-20-run-20-a-20-command"></a>
### Choosing how to run a command

Before running a program, decide what you want back. A script might need only an exit code. Another might need the exact output, including the last newline. When a filename comes from a user, you may also need to pass it through unchanged.

#### Both programs / a command string

SYSTEM leaves the exit code. The standard library adds SH to discard it and SH? to test for success. SH> keeps stdout without trailing newlines. Check $? before starting another command.

```forth
"echo hello" system . cr
"echo hello" sh> . $? . cr
```

#### PFSH / an interactive command

At pfsh> on Linux and macOS, Forth words and literals win. Use $ to select a command explicitly, including in files and piped input. Use $$ to force a child shell. Both forms leave the Forth stack intact.

```forth
$ echo hello
$? . cr
```

#### PFSH / literal arguments

A list gives you control over the exact arguments. RUN leaves a status. CAPTURE puts that status above the output and retains trailing newlines. Look up the stack effects now. The direct execution chapter puts these words together in a pipeline.

```forth
help run
help capture
help pipe>
```

#### Keep personal settings separate

For a shortcut you will use often, put shared definitions in ~/.config/pyforth/pyforth.fs. Keep the prompt and any shortcut that uses CD in ~/.config/pyforth/shell.fs. The following two lines can be tried at the PFSH prompt first.

```forth
: home "~" cd ;
"{shortcwd} > " to prompt
```

A useful rule for filenames is to build an argument list when each value must reach the program exactly as supplied. Choose a command line when you intend the shell to expand a pattern or connect programs.


<a id="lesson-pfsh-20-command-20-routing"></a>
### PFSH command routing

Run these examples from a scratch directory on macOS or Linux. The question to ask before each command is whether a change should still be visible after the command finishes. A directory change is a good way to see the difference.

#### Keep session changes

PFSH handles simple cd, pwd, export and unset commands itself. Use their lowercase spellings after the dollar sign. The child program printenv inherits COLOR and prints both words of its value. After unset, a newly launched program no longer inherits that setting.

```forth
$ export COLOR="blue sky"
$ printenv COLOR
$ unset COLOR
```

#### Pass filenames directly

Now compare two ways of handing a filename to a program. The first pattern expands before printf starts. The quotes around the second pattern protect the asterisk, so printf receives the literal characters *.txt. Unmatched patterns also stay literal.

```forth
$ touch one.txt
$ printf '%s\n' *.txt "*.txt"
```

#### Choose the scope

The single dollar prefix changes the directory of your PFSH session. The double prefix asks a child shell to change its own directory to the root. When the child finishes, the parent is still at home. The last command lets you verify that directly.

```forth
$ cd ~
$$ cd /
$ pwd
```

#### Connect programs directly

PFSH can also connect programs itself. In this pipeline printf supplies a line of text to tr, which prints BLUE. The status comes from the last program. A quoted pipe is ordinary text. On native Windows both prefixes use cmd.exe.

```forth
$ printf "blue\n" | tr a-z A-Z
```

A single dollar sign gives PFSH the chance to change its own state. Use the double prefix when an operation must stay in a child. This matters especially for exit and exec, which can end or replace the current session.


<a id="lesson-native-20-command-20-lines"></a>
### Native command lines

Imagine making a small report from a stream of names. You want the first two lines sorted, a third line added later, and a final display in uppercase. Work in a scratch directory because the first redirection replaces colors.txt if it exists.

#### Choose a program

Start the report in PFSH on Linux or macOS. The quotes make blue sky a single value. Keep the dollar prefix in a script so that the interpreter knows exactly where a command begins.

```forth
$ export COLOR="blue sky"
```

#### Expand variables and sort

Here printf receives two values. The quoted variable keeps the space inside the second one. The pipe passes the two lines to sort, and the final redirection sends the sorted output to a file. An empty terminal after this line is expected.

```forth
$ printf '%s\n' red "$COLOR" | sort > colors.txt
```

#### Redirect files

Append yellow with >> so the sorted lines survive. The next command reads the file on standard input and converts the displayed text to uppercase. Open the file afterward and you will still find lowercase text. Use 2> for diagnostics or >log 2>&1 to combine both streams.

```forth
$ printf 'yellow\n' >> colors.txt
$ cat < colors.txt | tr a-z A-Z
```

#### Run the next command conditionally

Use the last command to check how status controls the next action. The false program fails, so && skips the first echo. The || branch prints recovered. The semicolon lets the final echo print done regardless of the preceding result.

```forth
$ false && echo skipped || echo recovered; echo done
```

As a check, repeat the first redirection and read the file again. Yellow has disappeared because > starts a new file or truncates an existing one. Repeat just the append and you will get one more yellow each time. Use a scratch file until you are certain which behavior you want.


<a id="lesson-shell-20-expansion-20-and-20-aliases"></a>
### Shell expansion and aliases

A common command line starts with a value you already have and changes it just enough for the next program. Follow the value of COLOR through the first two examples. Notice which changes last after the program exits.

#### Capture output

On macOS and Linux, $(...) runs the command and removes trailing newlines from its output. The result stays in one argument. A simple program receives empty input. A more complex command can run in a separate PFSH worker. Here the pipeline converts blue to BLUE before export stores it.

```forth
$ export COLOR=$(printf blue | tr a-z A-Z)
$ echo "$COLOR"
```

#### Limit an environment change

In the next example only printenv receives the temporary value. Add $ echo "$COLOR" afterward and you should see BLUE again. The second line supplies local as a fallback for an unset or empty variable without assigning it.

```forth
$ COLOR=temporary printenv COLOR
$ echo "${UNSET_DEMO_97:-local}"
```

#### Edit a filename

Now take a path apart. The first expansion drops the longest prefix ending in a slash and leaves report.txt. The next drops the shortest suffix beginning with a dot. For a name like report.final.txt that would leave report.final.

```forth
$ export FILE=docs/report.txt
$ export BASE=${FILE##*/}
$ echo "${BASE%.*}"
```

#### Define a shortcut

An alias is useful when the first few arguments are always the same. Here greet world becomes echo hello world before the pipe is built. The alias expands once. Use alias on its own to list shortcuts and keep lasting definitions in ~/.config/pyforth/shell.fs.

```forth
$ alias greet='echo hello'
$ greet world | tr a-z A-Z
$ unalias greet
```


<a id="lesson-forth-20-inside-20-pfsh-20-commands"></a>
### Forth inside PFSH commands

A command sometimes needs a result you have already worked out in Forth. Instead of printing the number, copying it and typing it into a second line, you can ask PFSH to evaluate a short expression where the argument belongs.

#### Use the live dictionary

Define SQUARE and give SIDE a value of 12. The bracketed expression starts with private, empty stacks and must leave exactly one result. The command prints Area is 144. The surrounding stacks survive, but a word that changes a shared value will still change your session. Run only trusted expressions.

```forth
: square dup * ;
12 value side
$ echo "Area is $[side square]"
```

#### Read the last status

Inside a command, $? gives the previous status, $$ the PFSH PID and $! the latest job number. In scripts $0 names the script and $# counts arguments.

```forth
$ false
$ echo "Status $?"
```

#### Inspect the session

When a command surprises you, ask PFSH what the name means. The next line identifies SQUARE as a Forth word. Use $ which to search for a program. Remember that source reads Forth, and use a child shell for exit or exec if you need to keep your session.

```forth
$ type square
```

#### Check routing

Start with python3 pfsh.py --strict --trace to reject automatic shell fallback and show routes on stderr. Explicit $$ still works. Trace output may include secrets.

```forth
$ echo $(printf blue | tr a-z A-Z)
```

Compare the last command with the first. Parentheses collect output from programs. Brackets read the live Forth dictionary. A complex command substitution can run in a separate worker, so a definition you just created may be unavailable there.


<a id="lesson-direct-20-execution-20-and-20-native-20-pipelines"></a>
### Direct execution and native pipelines

Use an argument list when the characters in a value belong to the program you are calling. A space, a dollar sign and an asterisk each have special meanings on a command line. In a list they travel as ordinary data.

#### Run an executable

Try this in PFSH on a POSIX system. Build the list from left to right, starting with the executable. Although the last string contains a space, printf receives it as a single argument. RUN leaves the status for the dot to print.

```forth
[] "printf" append "%s\n" append "one argument" append run . cr
```

#### Capture standard output

This time capture the output. The dot consumes the status first, leaving the text ready for TYPE. You should see 0 followed by the literal $HOME *. Errors still go to the terminal and CAPTURE keeps trailing newlines.

```forth
[] "printf" append "%s" append "$HOME *" append capture . type cr
```

#### Connect programs with native pipes

PIPE ( stages -- status ) takes a list of argument lists. The programs run concurrently. Each reads the preceding output. PIPE> ( stages -- text status ) captures the final output as UTF-8 text. Both examples below use the same stages.

```forth
: greeting [] "printf" append "hello world\n" append ;
: upper-case [] "tr" append "a-z" append "A-Z" append ;
: stages [] greeting append upper-case append ;
stages pipe . cr
stages pipe> . type
```

#### Check the result

All four words update $? with the last program’s status. A nonzero exit is a result. Failure to launch raises an error and sets $? to 127 for a missing executable or 126 for other launch errors. Capture holds the result in memory.

```forth
$? . cr
```

Compare the two calls to STAGES. PIPE sends HELLO WORLD straight to the terminal. PIPE> leaves the text below the status, so the dot prints the status before TYPE writes the captured line. Choose PIPE for large output that you only want to display.


<a id="lesson-background-20-jobs-20-and-20-signals"></a>
### Background jobs and signals

A long command need not occupy your prompt. Try these short jobs in an interactive PFSH session on macOS or Linux. Keep the job number distinct from a process ID. A job number identifies the group that PFSH will stop, resume or wait for.

#### Start a job on Linux or macOS

Enter the following lines before sleep finishes. PFSH reports a job number and a process group ID. JOBS lists the work it is tracking. The first $! supplies the job number to KILL and the second supplies it to WAIT. PID gives the interpreter's own process ID.

```forth
$ sleep 10 &
jobs
$! kill $! wait . cr
```

#### Stop and resume a process group

With SPAWN you supply a list of arguments and get the job number directly. DUP keeps a copy while SIGNAL asks the group to stop. WAIT reports that stop. BG resumes the group in the background. Use FG instead when the job needs to read from the terminal.

```forth
[] "sleep" append "30" append spawn
dup "STOP" signal dup wait . cr
dup bg dup kill wait . cr
```

#### Start a native pipeline

You can manage an entire pipeline the same way. PIPE& puts all its stages in one process group and returns one job number. In the foreground Ctrl+Z stops the group and Ctrl+C interrupts it.

```forth
[] [] "printf" append "abc" append append
[] "wc" append "-c" append append pipe&
wait . cr
```

#### Collect the result

WAIT and FG update $? with the exit code, a negative terminating signal or 128 plus the stop signal. Collect completed jobs with WAIT. On normal exit PFSH sends HUP and CONT to remaining groups.

```forth
$? . cr
```

For the last pipeline, printf supplies three bytes without a newline. The 3 that wc displays is a byte count. The number WAIT leaves on your stack is the exit status. A successful count can therefore print both 3 and 0.


<a id="lesson-a-20-small-20-directory-20-report"></a>
### A small directory report

Suppose you want to see which source files are in a project before you run anything. Open PFSH in a scratch directory. The examples use a deliberately narrow filename pattern so other source files can stay where they are.

#### Count matching files

Start with no files whose names begin with pfsh-demo-. GLOB returns a list, even when the pattern matches nothing. LEN tells you how many entries it found.

```forth
"pfsh-demo-*.fs" glob len . cr
```

Output:

<pre>
0
</pre>

#### List two names in a predictable order

These lines create or replace two empty demonstration files. Use a scratch directory. We create b first, but GLOB returns sorted names. JOIN puts a comma and a space between them.

```forth
"" "pfsh-demo-b.fs" write-file
"" "pfsh-demo-a.fs" write-file
"pfsh-demo-*.fs" glob ", " join type cr
```

Output:

<pre>
pfsh-demo-a.fs, pfsh-demo-b.fs
</pre>

#### Visit another directory and come back

Keep a copy of your current path on the stack. PUSHD saves the directory and visits your home folder. POPD brings you back. The comparison checks the final path against the one you kept.

```forth
cwd "~" pushd popd cwd == . cr
```

Output:

<pre>
True
</pre>

The pattern is a string passed to a Forth word. You can put the same line inside a definition and call it from any directory. The next search will use the working directory at the time of the call.


<a id="chapter-extensions"></a>
## Extensions

<a id="extension-extensions"></a>
### Extensions


PyForth supports extensions written in Forth, Python, or both. Use the public
embedding methods for host applications and compiler callbacks. Use `py:` for
small Python operations that belong in a Forth library. The private hooks at
the end of this guide are implementation details and may change between
releases.

Only load Python blocks and extension modules you trust. They run with the
privileges of the interpreter process.

<a id="extension-examples-20-directory"></a>
### Examples directory


The source repository's [`examples/` directory](../examples/) contains
runnable programs and reusable libraries. Start with the
[examples guide](../examples/README.md), or browse the
[Python tools library](../examples/py-tools.fs) and its
[demo](../examples/py-tools-demo.fs).

<a id="extension-python-20-blocks-20-in-20-forth-20-source"></a>
### Python blocks in Forth source


A named `py:` block is compiled when PyForth
reads `;py` and runs when its Forth word is called. A block without a name runs
when PyForth reads `;py`.

```forth
py: hypotenuse ( a b -- length )
    import math
    b, a = pop(), pop()
    push(math.hypot(a, b))
;py
3 4 hypotenuse . cr
```

The call prints `5.0`. The stack diagram is documentation; PyForth does not
check it. `HELP`, `SEE` and managed saves retain the diagram. The shorter
`py: hypotenuse` header is also valid.

Each call to a named block starts with a copy of the current Python namespace.
The namespace contains `vm`, `stack`, `vars`, `push` and `pop`. Imports and
assignments to local names last for that call. Operations on shared objects,
the Forth stack, files, output and other external state persist, even if the
block raises an exception. Nested functions share the namespace for their
current call.

`SAVE-WORD` checks named block source without running it. Import modules
explicitly. The portability checker is conservative: it may reject usable
Python, and it cannot ensure a dependency is installed on another machine.
Keep calls to Forth words in Forth definitions so the save checker can track
their bindings.

<a id="extension-names-20-available-20-in-20-a-20-python-20-block"></a>
### Names available in a Python block


| Name | Meaning |
|---|---|
| `vm` | The live `Forth` instance. |
| `stack` | The data stack, identical to `vm.stack`. |
| `vars` | Mapping of Forth variable names to their storage values. Assigning an existing name updates its storage cell. |
| `push(value)` | Push a Python object without conversion. |
| `pop()` | Remove and return the top data-stack object. |

For example, this word leaves the current stack depth on the stack:

```forth
py: depth-now ( -- n )
    push(len(stack))
;py
depth-now . cr
```

The stack depth includes the inputs to the current word. Here, the word has no
inputs, so it prints the depth that existed before `DEPTH-NOW` was called.

<a id="extension-embedding-20-pyforth"></a>
### Embedding PyForth


Use `feed_line` to submit source and `execute_word` to call a word with no
Forth inputs. Use `push` and `pop` to pass values across the boundary.

```python
from pyforth import Forth

vm = Forth()
vm.feed_line(': square dup * ;')
vm.push(7)
vm.execute_word('square')
print(vm.pop())
```

The program prints `49`. The methods below form the supported embedding API.

| Method | Contract |
|---|---|
| `vm.define(name, action)` | Register a Python action with no Python parameters; return its `Word`. |
| `vm.define_immediate(name, action)` | Register a callback that runs when the compiler reads the word. |
| `vm.lookup(name)` | Return the current execution token for a name. |
| `vm.execute_word(name)` | Look up and invoke a word with no parsed operands. |
| `vm.feed_line(line)` | Submit a source line. Incomplete input may remain buffered. |
| `vm.load_file(path)` | Load Forth source and report source locations for errors. |

<a id="extension-registering-20-words-20-and-20-metadata"></a>
### Registering words and metadata


A Python word action takes no Python arguments. It reads inputs from the Forth
stack and pushes its outputs. The returned `Word` stores its documentation and
origin. Add the word name to `word_groups` to include it in `WORDS-IN`.

```python
from pyforth import Forth

vm = Forth()
double = vm.define('double', lambda: vm.push(2 * vm.pop()))
double.doc = '( n -- 2n ) Multiply by two'
double.origin = 'example'
vm.word_groups['example'] = ('double',)

vm.feed_line(': quadruple double double ;')
quadruple = vm.lookup('quadruple')
quadruple.doc = '( n -- 4n ) Multiply by four'
quadruple.origin = 'example'
vm.word_groups['example'] += ('quadruple',)

vm.push(3)
vm.execute_word('quadruple')
assert vm.pop() == 12
```

Load libraries before applying metadata to their words. Apply personal
redefinitions afterward. A synonym shares the original `Word`; a redefinition
has its own execution token and metadata.

<a id="extension-compiler-20-callbacks"></a>
### Compiler callbacks


Register a callback with `define_immediate`. During the callback,
`vm.next_token()` consumes the next source token. `vm.compile_call(name)`
looks up and binds a word in the definition being compiled. A later
redefinition does not change that bound call. `compile_call` rejects parsing
words that require operands.

```python
def twice():
    name = vm.next_token()
    vm.compile_call(name)
    vm.compile_call(name)

vm.define_immediate('twice', twice)
vm.feed_line(': triple-copy twice dup ;')
vm.feed_line('7 triple-copy')
assert vm.stack == [7, 7, 7]
```

`vm.compiling` is true during the callback. `vm.current_word` contains the
name of the definition under construction; it is false for an anonymous
definition. These fields are internal compiler state.

In this example, `TWICE` reads `DUP` as its operand and compiles two calls to
it. Starting with one `7`, `TRIPLE-COPY` leaves three copies on the stack.

<a id="extension-stack-20-and-20-display-20-lifetime"></a>
### Stack and display lifetime


`with vm.private_stacks():` runs code with fresh data, return, loop and local
stacks. Enter the context from interpreter mode. On exit, PyForth cancels
unfinished input and restores the previous stacks and pending name. Definitions,
variable writes and external effects remain. This context manages interpreter
state; it is not a security boundary.

For a foreground program that takes over the terminal, use
`with vm.lend_display():`. It releases the status row and restores the display,
even if the program raises. Pass `False` for background work or when terminal
input is unavailable.

<a id="extension-inspecting-20-private-20-interpreter-20-state"></a>
### Inspecting private interpreter state


Prefer the public API when it provides the required information. The examples
here use private attributes for debugging and compiler work; these attributes
can change between releases.

A `Word` returned by `lookup` exposes metadata such as `name`, `kind`,
`immediate` and `source_text`. `vm.words` is the current dictionary:

```python
vm.feed_line(': square dup * ;')
word = vm.lookup('square')
print(word.name, word.kind, word.source_text)
print('immediate:', word.immediate)
print('dictionary size:', len(vm.words))
print('first names:', sorted(vm.words)[:5])
```

The built-in `VERSION` constant is not part of the public embedding API. The
following block reads it through the globals of the Python block function;
`_py_namespace` is private:

```forth
py: version ( -- str )
    push(vm._py_namespace.__globals__['VERSION'])
;py
version type cr
```

An immediate callback can inspect the definition currently being compiled.
`current_def` is the list of compiled operations accumulated so far. Treat it
as read-only unless the callback deliberately implements a compiler feature.
Do not retain the list after compilation; PyForth replaces it for each new
definition.

```python
def report_compile_state():
    print('compiling:', vm.compiling)
    print('definition:', vm.current_word)
    print('operations emitted:', len(vm.current_def))

vm.define_immediate('report-compile-state', report_compile_state)
vm.feed_line(': answer report-compile-state 42 ;')
```

The callback reports the partial definition when the compiler reaches
`REPORT-COMPILE-STATE`.

<a id="extension-internal-20-execution-20-map"></a>
### Internal execution map


These private methods identify implementation boundaries for debugging.
Extensions should call the public API unless a specific requirement needs an
internal hook.

| Stage | Method | Responsibility |
|---|---|---|
| Line input | `Forth.feed_line` | Route Forth input or collect a Python block. |
| Token input | `Forth.feed_tokens` | Buffer multiline input until its delimiters arrive. |
| Dispatch | `Forth.run_tokens` | Interpret tokens or send them to the compiler. |
| Compilation | `Forth._compile` | Dispatch a token to operand, storage, control or call handling. |
| Invocation | `Forth._invoke` | Supply parsed operands and call the selected `Word`. |
| Definition call | `Forth._call` | Run a compiled body with a fresh local mapping. |
| Python block | `Forth._compile_python` | Compile a named block and attach source locations to runtime errors. |
| Managed save | `Forth._save` | Validate and publish selected source-backed definitions. |

<a id="extension-terminal-20-and-20-command-2d-line-20-embedding"></a>
### Terminal and command-line embedding


Subclass `Forth` to set `program`, `cli_notes` or `protected_libraries`.
Add absolute startup-file paths to `protected_libraries` when managed saves
must not overwrite them. Use `main(MyForth)` for the standard command line.
Use `cli_session(MyForth, argv)` when the host needs PyForth startup and error
handling but supplies input or decides whether to enter the REPL.

`Terminal` is a mixin. A host must provide these members before calling
`repl`; subclasses of `Forth` already provide them.

| Host member | Purpose |
|---|---|
| `prompt_template()` | Return the unexpanded prompt string. |
| `stack`, `status` | Supply values used by prompt fields. |
| `pop()`, `_stack_text()` | Apply a style or format the status-bar stack. |
| `_paused`, `compiling`, `pending_tokens`, `py_lines` | Report continued input; use `None` when no Python block is open. |
| `_all_word_names()` | Supply Forth completion names. |
| `feed_line(line)` | Execute or accumulate one line. |
| `_cancel_input()`, `_reset()` | Cancel incomplete input or clear state after an execution failure. |

Before the first prompt, set `status_enabled = True`, `_bar_row = None` and
`_midline = _reading = False`. `Terminal` updates these fields while drawing
and reading input. Terminal prompt formatting remains separate from dictionary
lookup.

<a id="extension-pfsh-20-subclass-20-hooks"></a>
### PFSH subclass hooks


Ordinary word extensions do not need these hooks. They describe the internal
contract between `Shell`, its `Forth` base class and the job manager. Names
starting with `_` are private and can change.

| Hook | Contract |
|---|---|
| `_define(name, action, kind='builtin')` | Install a native built-in and classify it as built-in. |
| `_finish_startup()` | Record startup definitions, required paths and syntax aliases; reset the save checkpoint. |
| `_take(count)` | Check stack depth, then pop `count` values deepest first. |
| `_word_defined(name)` | Check dictionary words, syntax and constants before routing a command. |
| `_all_word_names()` | Return sorted dictionary and syntax names for suggestions. |
| `_mode()` | Return the current input mode. Only `INTERP` permits top-level command routing. |
| `_out(text)`, `_err(text)` | Write output or diagnostics in order; normal output honors redirection. |
| `_prepare_terminal()`, `_setup_readline()` | Initialize the base terminal and line editor before shell customization. |
| `_completion_options(text)` | Supply Forth completions for fallback or merging. |
| `_read_line_input()` | Read one prompt line before shell routing begins. |
| `_shell(command, **options)` | Run a child shell and update command status. |
| `_capture()` | Use the core stack capture operation when shell capture does not apply. |

`_Jobs` receives `_out` and `lend_display` callbacks. It returns an exit code,
a negative signal number, or 128 plus a stop signal. Foreground commands set
`$?`; background launch sets it to zero and stores the job number in `$!`.
`WAIT` and `FG` also push their result. `Shell._child_changed` refreshes jobs
only while `_reading` is true; foreground waits own child collection during
command execution.

<a id="chapter-word-20-reference"></a>
## Word reference

Stack effects show the input and output stacks as `( before -- after )`. The rightmost item is the top of the stack.

<a id="topic-stack-20-and-20-values"></a>
### Stack and values

Manipulate the data stack and inspect its contents.

```forth
3 4 over .s
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-dup"></a>`dup` | `a -- a a` | Duplicate top stack item | `7 dup` |
| <a id="word-drop"></a>`drop` | `a --` | Discard top stack item | `1 2 drop` |
| <a id="word-swap"></a>`swap` | `a b -- b a` | Swap top two items | `1 2 swap` |
| <a id="word-over"></a>`over` | `a b -- a b a` | Copy second item to top | `1 2 over` |
| <a id="word-rot"></a>`rot` | `a b c -- b c a` | Rotate top three items | `1 2 3 rot` |
| <a id="word-2d-rot"></a>`-rot` | `a b c -- c a b` | Move the top item below the next two | `1 2 3 -rot` |
| <a id="word-2swap"></a>`2swap` | `a b c d -- c d a b` | Exchange the top two pairs | `1 2 3 4 2swap` |
| <a id="word-2over"></a>`2over` | `a b c d -- a b c d a b` | Copy the second pair to the top | `1 2 3 4 2over` |
| <a id="word-pick"></a>`pick` | `... u -- ... x` | Copy item u, zero is the top | `10 20 30 2 pick` |
| <a id="word-roll"></a>`roll` | `... u -- ...` | Move item u to top, zero is the top | `10 20 30 2 roll` |
| <a id="word-nip"></a>`nip` | ` a b -- b ` | Drop second item | `1 2 nip` |
| <a id="word-tuck"></a>`tuck` | ` a b -- b a b ` | Copy top item below second item | `1 2 tuck` |
| <a id="word-2dup"></a>`2dup` | ` a b -- a b a b ` | Duplicate top pair of items | `1 2 2dup` |
| <a id="word-2drop"></a>`2drop` | ` a b -- ` | Discard top pair of items | `1 2 2drop` |
| <a id="word-3f-dup"></a>`?dup` | `x -- x x \| 0` | Duplicate only if true | `0 ?dup 5 ?dup` |
| <a id="word-clear"></a>`clear` | `... --` | Empty the data stack | `1 2 3 clear` |
| <a id="word-depth"></a>`depth` | `-- n` | Push current stack item count | `1 2 depth` |
| <a id="word-2e-s"></a>`.s` | `--` | Non-destructively display stack contents | `1 2 .s` |
| <a id="word-3e-r"></a>`>r` | `a --` | Move top item onto return stack | `10 20 >r r> +` |
| <a id="word-r-3e"></a>`r>` | `-- a` | Move top item from return stack to data stack | `10 >r r>` |
| <a id="word-r-40"></a>`r@` | `-- a` | Copy top of return stack to data stack | `10 >r r@ r>` |
<a id="topic-compiler-20-extensions"></a>
### Compiler extensions

Run a word while compiling or embed a computed value in a definition.

```forth
: answer [ 6 7 * ] literal ; answer .
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-state"></a>`state` | `-- flag` | True while compiling, false when interpreting | `state .` |
| <a id="word-5b"></a>`[` | `--` | Pause compilation to interpret source | `: dozen [ 3 4 * ] literal ; dozen .` |
| <a id="word-5d"></a>`]` | `--` | Resume the current definition after [ | `: hours [ 2 12 * ] literal ; hours .` |
| <a id="word-literal"></a>`literal` | `x --` | Compile a value for later use (run time -- x) | `: answer [ 6 7 * ] literal ; answer .` |
| <a id="word-immediate"></a>`immediate` | `--` | Run the last named definition at compile time | `: six 6 ; immediate : result six literal ; result .` |
<a id="topic-numbers-20-and-20-arithmetic"></a>
### Numbers and arithmetic

Division with / produces a float. Use // for floor division.

```forth
17 5 /mod .s
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-2b"></a>`+` | `a b -- a+b` | Add or concatenate | `3 4 + .` |
| <a id="word-2d"></a>`-` | `a b -- a-b` | Subtract | `9 4 -` |
| <a id="word-2a"></a>`*` | `a b -- a*b` | Multiply or repeat | `6 7 *` |
| <a id="word-2f"></a>`/` | `a b -- a/b` | Divide, float result | `7 2 /` |
| <a id="word-2f--2f"></a>`//` | `a b -- q` | Floor division | `17 5 //` |
| <a id="word-2f-mod"></a>`/mod` | `a b -- rem quot` | Floor division with remainder | `17 5 /mod` |
| <a id="word-mod"></a>`mod` | `a b -- r` | Remainder | `17 5 mod` |
| <a id="word-2a--2f"></a>`*/` | `a b c -- a*b//c` | Scale | `10 3 4 */` |
| <a id="word-2a--2f-mod"></a>`*/mod` | `a b c -- rem quot` | Scale with remainder | `10 3 4 */mod` |
| <a id="word-2a--2a"></a>`**` | `a b -- a**b` | Power | `2 8 **` |
| <a id="word-abs"></a>`abs` | `n -- \|n\|` | Absolute value | `-7 abs` |
| <a id="word-negate"></a>`negate` | `n -- -n` | Change sign | `5 negate` |
| <a id="word-1-2b"></a>`1+` | ` n -- n+1 ` | Add one | `5 1+` |
| <a id="word-1-2d"></a>`1-` | ` n -- n-1 ` | Subtract one | `5 1-` |
| <a id="word-min"></a>`min` | `a b -- min` | Smaller of two items | `3 7 min` |
| <a id="word-max"></a>`max` | `a b -- max` | Larger of two items | `3 7 max` |
<a id="topic-comparisons-20-and-20-logic"></a>
### Comparisons and logic

Compare two values with == or !=. Use 0== or 0!= to compare one value to zero.

```forth
7 0 > .
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-3d--3d"></a>`==` | `a b -- f` | Equal | `3 3 ==` |
| <a id="word-21--3d"></a>`!=` | `a b -- f` | Not equal | `2 3 !=` |
| <a id="word-3c"></a>`<` | `a b -- f` | Less than | `2 3 <` |
| <a id="word-3c--3d"></a>`<=` | `a b -- f` | Less or equal | `3 3 <=` |
| <a id="word-3e"></a>`>` | `a b -- f` | Greater than | `4 3 >` |
| <a id="word-3e--3d"></a>`>=` | `a b -- f` | Greater or equal | `3 3 >=` |
| <a id="word-0-3d--3d"></a>`0==` | ` n -- flag ` | True if n equals zero | `0 0==` |
| <a id="word-0-21--3d"></a>`0!=` | ` n -- flag ` | True if n is not zero | `4 0!=` |
| <a id="word-0-3d"></a>`0=` | ` n -- flag ` | Alias for 0== | `0 0=` |
| <a id="word-0-3c--3e"></a>`0<>` | ` n -- flag ` | Alias for 0!= | `4 0<>` |
| <a id="word-and"></a>`and` | `a b -- f` | Logical and | `true false and` |
| <a id="word-or"></a>`or` | `a b -- f` | Logical or | `true false or` |
| <a id="word-xor"></a>`xor` | `a b -- x` | Bitwise exclusive or | `6 3 xor` |
| <a id="word-invert"></a>`invert` | `a -- f` | Logical not | `true invert` |
| <a id="word-in-3f"></a>`in?` | `seq item -- flag` | Push True if item is in seq | `"abc" "b" in?` |
| <a id="word-between-3f"></a>`between?` | `n lo hi -- flag` | True if lo <= n <= hi | `5 1 5 between?` |
<a id="topic-math-20-and-20-number-20-formats"></a>
### Math and number formats

Numeric bases range from 2 to 36. Trigonometric functions use radians.

```forth
255 16 to-base type cr
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-base"></a>`base` | `-- addr` | Address of the numeric base (2 through 36) | `base @` |
| <a id="word-binary"></a>`binary` | `--` | Set numeric base to 2 | `binary 101 . decimal` |
| <a id="word-octal"></a>`octal` | `--` | Set numeric base to 8 | `octal 10 . decimal` |
| <a id="word-decimal"></a>`decimal` | `--` | Set numeric base to 10 | `hex decimal` |
| <a id="word-hex"></a>`hex` | `--` | Set numeric base to 16 | `hex 255 decimal` |
| <a id="word-base-2d-to"></a>`base-to` | `s base -- n` | Parse an integer in the given base | `s" FF" 16 base-to` |
| <a id="word-to-2d-base"></a>`to-base` | `n base -- s` | Format an integer in the given base | `255 16 to-base` |
| <a id="word-int"></a>`int` | `x -- n` | Convert to integer | `"42" int` |
| <a id="word-float"></a>`float` | `x -- r` | Convert to float | `"2.5" float` |
| <a id="word-floor"></a>`floor` | `x -- n` | Round down | `2.7 floor` |
| <a id="word-ceil"></a>`ceil` | `x -- n` | Round up | `2.2 ceil` |
| <a id="word-round"></a>`round` | `x -- n` | Round, ties to even | `2.6 round` |
| <a id="word-sqrt"></a>`sqrt` | `x -- r` | Square root | `16 sqrt` |
| <a id="word-sin"></a>`sin` | `rad -- r` | Sine | `0 sin` |
| <a id="word-cos"></a>`cos` | `rad -- r` | Cosine | `0 cos` |
| <a id="word-tan"></a>`tan` | `rad -- r` | Tangent | `0 tan` |
| <a id="word-ln"></a>`ln` | `x -- r` | Natural log | `1 ln` |
| <a id="word-pi"></a>`pi` | `-- x` | Pi | `pi` |
| <a id="word-phi"></a>`phi` | `-- x` | Golden ratio constant | `phi` |
| <a id="word-e"></a>`e` | `-- x` | Euler's number | `e` |
| <a id="word-lshift"></a>`lshift` | `n u -- n2` | Shift n left by u bits | `1 3 lshift` |
| <a id="word-rshift"></a>`rshift` | `n u -- n2` | Shift n right by u bits | `32 2 rshift` |
<a id="topic-definitions-20-and-20-storage"></a>
### Definitions and storage

Use @ and ! for variables. Redefining a variable creates a new address. Compiled calls and aliases keep the original definition.

```forth
: square dup * ; 7 square .
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-3a"></a>`:` | `--` | Start a named definition: : name ... ; | `: twice 2 * ; 5 twice` |
| <a id="word-3b"></a>`;` | `--` | End a definition | `: twice 2 * ; 5 twice` |
| <a id="word-3a-noname"></a>`:noname` | `-- xt` | Start an anonymous definition | `:noname 6 7 * ; execute` |
| <a id="word-variable"></a>`variable` | `--` | Declare variable initialized to 0: variable <name> | `variable n 42 n ! n @` |
| <a id="word-value"></a>`value` | `x --` | Define mutable value: <val> value <name> | `10 value n n` |
| <a id="word-constant"></a>`constant` | `x --` | Define a constant. Save with a direct literal | `100 constant limit limit` |
| <a id="word-to"></a>`to` | `x --` | Update value: <new> to <name> | `10 value n 25 to n n` |
| <a id="word-2b--21"></a>`+!` | `n addr --` | Increment a variable by n | `variable n 3 n ! 2 n +! n @` |
| <a id="word-21"></a>`!` | `val addr --` | Store into a variable | `variable v 42 v ! v @` |
| <a id="word-40"></a>`@` | `addr -- val` | Fetch a variable | `variable v 42 v ! v @` |
| <a id="word-3f"></a>`?` | `addr --` | Fetch and print a variable | `variable v 42 v ! v ?` |
| <a id="word-marker"></a>`marker` | `--` | Create rollback checkpoint: marker <name> | `marker undo : temp 9 ; temp undo` |
| <a id="word-checkpoint"></a>`checkpoint` | `--` | Set the baseline for CHANGED without writing | `: square dup * ; checkpoint` |
| <a id="word-changed"></a>`changed` | `--` | List new and redefined words in definition order | `checkpoint : square dup * ; : fourth square square ; changed` |
| <a id="word-save-2d-file"></a>`save-file` | `-- path` | Session path, initially empty. Set with TO | `"./words.fs" to save-file save-file type` |
| <a id="word-save-2d-word"></a>`save-word` | `--` | Save a colon word, named Python word or literal constant | `"./words.fs" to save-file : sq dup * ; save-word sq` |
| <a id="word-save-2d-words"></a>`save-words` | `--` | Save pending definitions to SAVE-FILE in order | `"./words.fs" to save-file checkpoint : sq dup * ; save-words` |
| <a id="word-defer"></a>`defer` | `--` | Declare a forward word; it throws until IS: defer <name> | `defer op ' dup is op 4 op` |
| <a id="word-is"></a>`is` | `xt --` | Bind execution token to deferred word: <xt> is <name> | `defer op ' dup is op 4 op` |
| <a id="word-synonym"></a>`synonym` | `--` | Alias an existing word: synonym <new> <old> | `synonym plus + 2 3 plus` |
| <a id="word-7b--3a"></a>`{:` | `... --` | Name local values in a definition | `: add {: a b :} a b + ; 2 3 add` |
| <a id="word-3a--7d"></a>`:}` | `--` | End a list of locals | `: add {: a b :} a b + ; 2 3 add` |
| <a id="word-recurse"></a>`recurse` | `--` | Call the word being defined | `: fact dup 1 > if dup 1 - recurse * then ; 5 fact` |
<a id="topic-control-20-flow"></a>
### Control flow

DO excludes the limit. FOR visits each item. LEAVE exits and CONTINUE skips the rest of an iteration.

```forth
: count 3 0 do i . loop ; count
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-if"></a>`if` | `f --` | if ... else ... then | `true if 7 else 8 then` |
| <a id="word-else"></a>`else` | `--` | Alternative branch of IF | `false if 1 else 2 then` |
| <a id="word-then"></a>`then` | `--` | End of IF | `true if 7 then` |
| <a id="word-endif"></a>`endif` | `--` | Alias for then | `true if 7 endif` |
| <a id="word-do"></a>`do` | `limit start --` | Loop toward limit, excluding it; equal bounds skip | `0 4 0 do i + loop` |
| <a id="word-loop"></a>`loop` | `--` | Add 1 to the index and repeat | `3 0 do i . loop` |
| <a id="word-2b-loop"></a>`+loop` | `step --` | Step the index and repeat | `10 0 do i . 2 +loop` |
| <a id="word-for"></a>`for` | `iterable --` | Push each item and run FOR ... ENDFOR | `3 0 range for i . . endfor` |
| <a id="word-endfor"></a>`endfor` | `--` | End a FOR loop | `3 0 range for . endfor` |
| <a id="word-i"></a>`i` | `-- n` | Current loop index (zero based for FOR) | `3 0 do i . loop` |
| <a id="word-j"></a>`j` | `-- n` | Outer loop index | `2 0 do 3 0 do j . loop loop` |
| <a id="word-break"></a>`break` | `--` | Alias for leave | `5 0 do i 3 == if break then i . loop` |
| <a id="word-continue"></a>`continue` | `--` | Skip to the next iteration; in +LOOP push the step first | `5 0 do i 2 == if continue then i . loop` |
| <a id="word-leave"></a>`leave` | `--` | Exit the current loop | `5 0 do i 3 == if leave then i . loop` |
| <a id="word-begin"></a>`begin` | `--` | Start an until, again or while/repeat loop | `0 begin 1 + dup 3 == until` |
| <a id="word-until"></a>`until` | `f --` | Repeat until true | `0 begin 1 + dup 3 == until` |
| <a id="word-again"></a>`again` | `--` | Repeat forever | `: count 0 begin 1 + dup 3 == if exit then again ; count` |
| <a id="word-while"></a>`while` | `f --` | Continue the loop while true | `0 begin dup 3 < while 1 + repeat` |
| <a id="word-repeat"></a>`repeat` | `--` | End of BEGIN ... WHILE | `0 begin dup 3 < while 1 + repeat` |
| <a id="word-case"></a>`case` | `x --` | case ... of ... endof ... endcase | `: kind case 1 of "one" endof "other" endcase ; 1 kind` |
| <a id="word-of"></a>`of` | `x --` | Run branch if x equals the selector | `: kind case 1 of "one" endof "other" endcase ; 1 kind` |
| <a id="word-endof"></a>`endof` | `--` | End an OF branch | `: kind case 1 of 10 endof 20 endcase ; 1 kind` |
| <a id="word-endcase"></a>`endcase` | `--` | End of CASE | `: kind case 1 of 10 endof 20 endcase ; 1 kind` |
| <a id="word-exit"></a>`exit` | `--` | Return from the current word | `: positive dup 0 < if drop 0 exit then ; -3 positive` |
<a id="topic-execution-20-and-20-errors"></a>
### Execution and errors

Execution tokens can be obtained with the tick or bracket-tick. CATCH returns an error code.

```forth
' + 2 3 rot execute .
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-27"></a>`'` | `-- xt` | Push execution token of <word> | `' dup 7 swap execute` |
| <a id="word-5b--27--5d"></a>`[']` | `-- xt` | Compile execution token of <word> inside : ... ; | `: add3 1 2 3 ['] + execute + ; add3` |
| <a id="word-execute"></a>`execute` | `xt --` | Invoke execution token on top of stack | `2 3 ' + execute` |
| <a id="word-3e-string"></a>`>string` | `xt -- str` | Run xt and capture standard output as text | `' words >string` |
| <a id="word-catch"></a>`catch` | `xt -- 0 \| code` | Run xt and trap errors | `: fail 5 throw ; ' fail catch` |
| <a id="word-throw"></a>`throw` | `n --` | Raise error n unless n is 0 | `: fail 5 throw ; ' fail catch` |
| <a id="word-abort"></a>`abort` | `--` | Throw -1 | `' abort catch` |
| <a id="word-abort-22"></a>`abort"` | `flag --` | If true, throw -2 with a message: abort" msg" | `: check 0== abort" zero" ; 1 check` |
| <a id="word-assert"></a>`assert` | `flag --` | Throw -256 if the flag is false | `2 3 + 5 == assert` |
| <a id="word-28-bye-29"></a>`(bye)` | `n --` | Exit with status n | `0 (bye)` |
<a id="topic-strings-20-and-20-text"></a>
### Strings and text

String operations return Python strings. Prefix and suffix tests are case-sensitive.

```forth
"notes.fs" ".fs" ends-with? .
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-s-22"></a>`s"` | `-- s` | Push a string, same as "text" | `s" one\\ntwo"` |
| <a id="word-str"></a>`str` | `x -- s` | Convert to string | `42 str` |
| <a id="word-nl"></a>`nl` | `-- s` | Push a newline string | `"a" nl + "b" +` |
| <a id="word-len"></a>`len` | `seq -- n` | Length | `"abc" len` |
| <a id="word-get"></a>`get` | `seq key -- val` | Fetch key/index from dict, list, or str | `[] 10 append 20 append 1 get` |
| <a id="word-slice"></a>`slice` | `seq i j -- sub` | Slice seq[i:j] | `"abcdef" 1 4 slice` |
| <a id="word-split"></a>`split` | `s sep -- list` | Split string s by separator sep | `"a,b" "," split` |
| <a id="word-join"></a>`join` | `list sep -- s` | Join list items into string with sep | `[] "a" append "b" append "-" join` |
| <a id="word-lines"></a>`lines` | `str -- list` | Split a string at line boundaries | `s" one\\ntwo" lines` |
| <a id="word-strip"></a>`strip` | `s -- s2` | Strip leading and trailing whitespace | `"  hi  " strip` |
| <a id="word-lower"></a>`lower` | `s -- s2` | Convert string to lowercase | `"HELLO" lower` |
| <a id="word-upper"></a>`upper` | `s -- s2` | Convert string to uppercase | `"hello" upper` |
| <a id="word-replace"></a>`replace` | `s old new -- s2` | Replace occurrences of old with new | `"a-b" "-" "+" replace` |
| <a id="word-starts-2d-with-3f"></a>`starts-with?` | `s prefix -- flag` | Check string prefix | `"hello" "he" starts-with?` |
| <a id="word-contains-3f"></a>`contains?` | `s part -- flag` | Test for a substring, case sensitive | `"hello" "ell" contains?` |
| <a id="word-ends-2d-with-3f"></a>`ends-with?` | `s suffix -- flag` | Check string suffix | `"hello" "lo" ends-with?` |
| <a id="word-format"></a>`format` | `args tmpl -- s` | Format tmpl using Python str.format | `42 "value={}" format` |
<a id="topic-lists-20-and-20-dictionaries"></a>
### Lists and dictionaries

APPEND and SET return the collection. MAP, FILTER and REDUCE use execution tokens.

```forth
[] 1 append 2 append 0 ' + reduce .
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-5b--5d"></a>`[]` | `-- list` | Push a new empty Python list | `[] 1 append 2 append` |
| <a id="word-7b--7d"></a>`{}` | `-- dict` | Push a new empty Python dict | `{} 42 "answer" set` |
| <a id="word-28--29"></a>`()` | `-- tuple` | Push an empty tuple | `() len` |
| <a id="word-append"></a>`append` | `list x -- list` | Add x to the end of the list | `[] 42 append` |
| <a id="word-extend"></a>`extend` | `list iterable -- list` | Extend list in place | `[] 1 append [] 2 append extend` |
| <a id="word-insert"></a>`insert` | `list index x -- list` | Insert x at index in place | `[] 1 append 0 2 insert` |
| <a id="word-remove"></a>`remove` | `list x -- list` | Remove the first matching item in place | `[] 1 append 2 append 1 remove` |
| <a id="word-index"></a>`index` | `list x -- index` | Find the first matching item | `[] 1 append 2 append 2 index` |
| <a id="word-count"></a>`count` | `list x -- n` | Count matching items | `[] 1 append 1 append 1 count` |
| <a id="word-pop"></a>`pop` | `list index -- x` | Remove and return the item at index | `[] 10 append 20 append dup -1 pop` |
| <a id="word-copy"></a>`copy` | `collection -- copy` | Make a shallow copy of a list or dictionary | `[] 1 append copy` |
| <a id="word-list"></a>`list` | `iterable -- list` | Convert an iterable to a list | `"abc" list` |
| <a id="word-dict"></a>`dict` | `pairs -- dict` | Convert key/value pairs to a dictionary | `{} 42 "answer" set items dict` |
| <a id="word-tuple"></a>`tuple` | `iterable -- tuple` | Convert an iterable to a tuple | `[] 10 append 20 append tuple` |
| <a id="word-set"></a>`set` | `seq val key -- seq` | Set key/index on dict or list | `{} 42 "answer" set` |
| <a id="word-keys"></a>`keys` | `dict -- list` | Dictionary keys in insertion order | `{} 42 "a" set keys` |
| <a id="word-values"></a>`values` | `dict -- list` | Dictionary values in insertion order | `{} 42 "answer" set values .` |
| <a id="word-items"></a>`items` | `dict -- list` | Dictionary key/value pairs as tuples | `{} 42 "answer" set items .` |
| <a id="word-delete"></a>`delete` | `collection key -- collection` | Delete a key or list index in place | `{} 42 "answer" set "answer" delete` |
| <a id="word-update"></a>`update` | `dict other -- dict` | Update a dictionary in place | `{} {} 42 "answer" set update` |
| <a id="word-get-2d-default"></a>`get-default` | `dict key default -- value` | Look up a key with a fallback | `{} "missing" 0 get-default` |
| <a id="word-range"></a>`range` | `end start -- list` | Push list(range(start, end)) | `5 1 range` |
| <a id="word-range-2d-step"></a>`range-step` | `start stop step -- list` | Push a range with the given step | `1 20 2 range-step` |
| <a id="word-reverse"></a>`reverse` | `seq -- seq2` | Reversed copy of a list or string | `"abc" reverse` |
| <a id="word-sort"></a>`sort` | `list -- list2` | Sorted copy | `[] 3 append 1 append sort` |
| <a id="word-sort-2d-by"></a>`sort-by` | `seq xt -- list` | Stable sorted copy using xt ( item -- key ) | `[] -3 append 2 append ' abs sort-by` |
| <a id="word-each"></a>`each` | `list xt --` | Run xt for side effects on each item in list | `[] 1 append 2 append ' . each` |
| <a id="word-map"></a>`map` | `list xt -- list2` | Apply xt to each item in list | `[] 2 append 3 append :noname dup * ; map` |
| <a id="word-filter"></a>`filter` | `list xt -- list2` | Keep items where xt leaves truthy value | `: big 2 > ; [] 1 append 3 append ' big filter` |
| <a id="word-partition"></a>`partition` | `seq xt -- yes no` | Split by predicate ( item -- flag ), matches first. Preserve order in both lists. | `5 0 range :noname 2 mod 0== ; partition` |
| <a id="word-reduce"></a>`reduce` | `list initial xt -- result` | Fold left using xt | `[] 2 append 3 append 0 ' + reduce` |
| <a id="word-sum"></a>`sum` | `list -- total` | Add the numbers in a list | `[] 2 append 3 append sum` |
| <a id="word-first"></a>`first` | `seq -- x` | Get the first element of a sequence | `3 0 range first` |
| <a id="word-last"></a>`last` | `seq -- x` | Get the last element of a sequence | `3 0 range last` |
| <a id="word-take"></a>`take` | `seq n -- seq2` | Take the first n elements | `3 0 range 2 take` |
| <a id="word-skip"></a>`skip` | `seq n -- seq2` | Skip the first n elements | `3 0 range 2 skip` |
<a id="topic-input-20-and-20-output"></a>
### Input and output

Use TYPE for strings and . for values. EMIT prints a Unicode code point.

```forth
42 . cr "hello" type cr
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-2e"></a>`.` | `x --` | Pop and print item followed by a space | `42 .` |
| <a id="word-2e-r"></a>`.r` | `x width --` | Print right-aligned in the current base | `42 5 .r` |
| <a id="word-2e--22"></a>`."` | `--` | Print the text up to " | `." Hello\\n"` |
| <a id="word-2e--28"></a>`.(` | `--` | Print text up to ): .( hi) | `.( Hello)` |
| <a id="word-cr"></a>`cr` | `--` | Print a newline | `42 . cr` |
| <a id="word-emit"></a>`emit` | `n --` | Print character for Unicode code point n | `65 emit` |
| <a id="word-bl"></a>`bl` | `-- 32` | Code of a space | `bl emit` |
| <a id="word-space"></a>`space` | `--` | Print one space | `space` |
| <a id="word-spaces"></a>`spaces` | `n --` | Print n spaces | `3 spaces` |
| <a id="word-type"></a>`type` | `s --` | Print string without trailing space | `s" hello" type` |
| <a id="word-println"></a>`println` | `x --` | Print a value followed by a newline | `42 println` |
| <a id="word-etype"></a>`etype` | `x --` | Print to standard error | `"hello" etype` |
| <a id="word-ecr"></a>`ecr` | `--` | Newline on standard error | `ecr` |
| <a id="word-accept"></a>`accept` | `-- s` | Read a line of input | `accept` |
| <a id="word-key"></a>`key` | `-- n` | Wait for one keypress | `key` |
| <a id="word-prompt"></a>`prompt` | `-- text` | Read the prompt template. Set with TO PROMPT | `"{cwd} [{depth}]> " to prompt` |
| <a id="word-page"></a>`page` | `--` | Clear terminal screen and reset cursor to top | `page` |
| <a id="word-cls"></a>`cls` | `... --` | Clear the screen and empty the data stack | `cls` |
| <a id="word-typeof"></a>`typeof` | `x --` | Print Python type name of top item | `2.5 typeof` |
| <a id="word-style"></a>`style` | `name --` | Apply a terminal style. Use "reset" to finish | `"green" style ." Ready" "reset" style cr` |
<a id="topic-files-20-and-20-paths"></a>
### Files and paths

CREATE-FILE requires w/o or r/w and truncates existing files. Use r/o OPEN-FILE to read. Check the I/O result before using the handle.

```forth
"notes.txt" file-exists? .
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-read-2d-file"></a>`read-file` | `path -- text` | Read a whole file | `"stdlib.fs" read-file` |
| <a id="word-read-2d-lines"></a>`read-lines` | `path -- list` | Read a text file into a list of lines | `"stdlib.fs" read-lines` |
| <a id="word-write-2d-file"></a>`write-file` | `text path --` | Replace a file | `"hello" "pyforth-example.tmp" write-file` |
| <a id="word-append-2d-file"></a>`append-file` | `text path --` | Append text to a UTF-8 file | `"hello" "pyforth-example.tmp" append-file` |
| <a id="word-append-2d-line"></a>`append-line` | `x path --` | Append a value and a newline to a text file | `"hello" "pyforth-example.tmp" append-line` |
| <a id="word-open-2d-file"></a>`open-file` | `path fam -- file ior` | Open an existing UTF-8 text file | `"stdlib.fs" r/o open-file throw close-file throw` |
| <a id="word-create-2d-file"></a>`create-file` | `path fam -- file ior` | Create or truncate a UTF-8 text file | `"pyforth-example.tmp" w/o create-file throw close-file throw` |
| <a id="word-close-2d-file"></a>`close-file` | `file -- ior` | Close a file | `"stdlib.fs" r/o open-file throw close-file throw` |
| <a id="word-read-2d-line"></a>`read-line` | `file -- s flag ior` | Read a line without its terminator; flag is false at EOF | `"stdlib.fs" r/o open-file throw<br>dup >r read-line throw r> close-file throw` |
| <a id="word-write-2d-line"></a>`write-line` | `s file -- ior` | Write a line and newline | `"pyforth-example.tmp" w/o create-file throw<br>dup "hello" swap write-line throw close-file throw` |
| <a id="word-r-2f-o"></a>`r/o` | `-- fam` | Read-only file access mode | `"stdlib.fs" r/o open-file throw close-file throw` |
| <a id="word-r-2f-w"></a>`r/w` | `-- fam` | Read/write file access mode | `"stdlib.fs" r/w open-file throw close-file throw` |
| <a id="word-w-2f-o"></a>`w/o` | `-- fam` | Write-only file access mode | `"pyforth-example.tmp" w/o create-file throw close-file throw` |
| <a id="word-path-2d-join"></a>`path-join` | `dir name -- path` | Join filesystem path components | `"/tmp" "notes.txt" path-join` |
| <a id="word-file-2d-exists-3f"></a>`file-exists?` | `path -- flag` | True if path is a regular file | `"stdlib.fs" file-exists?` |
| <a id="word-file-2d-size"></a>`file-size` | `path -- n` | File size in bytes | `"stdlib.fs" file-size` |
| <a id="word-cwd"></a>`cwd` | `-- path` | Current working directory | `cwd .` |
| <a id="word-dir-2d-exists-3f"></a>`dir-exists?` | `path -- flag` | True if path is a directory | `"." dir-exists?` |
<a id="topic-loading-20-source-20-with-20-include-20-and-20-require"></a>
### Loading source with INCLUDE and REQUIRE

Both words take a path string from the stack and run Forth source in the current interpreter. Use CWD to see the working directory before trying a relative path.

```forth
cwd type cr
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-include"></a>`include` | `path --` | Load and execute a Forth file | `"stdlib.fs" include` |
| <a id="word-require"></a>`require` | `path --` | Include a file only once | `"stdlib.fs" require` |

#### Where does "words.fs" start?

At the prompt, start in the working directory. Inside a file, start beside the file currently being read. If demo/app/main.fs loads "words.fs", it opens demo/app/words.fs. A request for "../words.fs" opens demo/words.fs. An absolute path or a path beginning with ~/ works independently of the source folder.

#### Why was my edit ignored?

REQUIRE skips a resolved path that has already loaded successfully in this session. INCLUDE reads the file again, even after a previous REQUIRE. A failed first load can be retried after you correct the problem.

#### What if the request is inside a word?

Suppose app/main.fs defines : greet "words.fs" include ; and finishes loading. If you call GREET later at the prompt in /Users/doug/demo, it opens /Users/doug/demo/words.fs. The path is resolved when INCLUDE runs. The folder where you defined GREET has no special role.
<a id="topic-date-2c--20-time-20-and-20-timing"></a>
### Date, time and timing

TIME&DATE uses local time. EPOCH is wall-clock Unix milliseconds. MONO-MS is monotonic and suited to elapsed time. MS waits in milliseconds.

```forth
mono-ms 100 ms mono-ms swap - . cr
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-time-26-date"></a>`time&date` | `-- sec min hour day month year` | Current local time and date | `time&date` |
| <a id="word-time"></a>`time` | `-- s` | Return the local time as HH:MM:SS | `time type` |
| <a id="word-date"></a>`date` | `-- s` | Return the local date as YYYY-MM-DD | `date type` |
| <a id="word-epoch"></a>`epoch` | `-- ms` | Current Unix time in integer milliseconds | `epoch` |
| <a id="word-ms"></a>`ms` | `n --` | Wait n milliseconds | `100 ms` |
| <a id="word-mono-2d-ms"></a>`mono-ms` | `-- ms` | Monotonic milliseconds for elapsed timing | `mono-ms` |

#### Choosing a clock

Use mono-ms before and after an operation to measure elapsed milliseconds. Its origin is unspecified. Epoch follows the system wall clock, which can change during a run.
For a single local date and time snapshot, use time&date. The six values are seconds, minutes, hours, day, month and year.
<a id="topic-arguments-2c--20-environment-20-and-20-commands"></a>
### Arguments, environment and commands

Argument 0 is the program name. SYSTEM returns an exit code; SH> captures output.

```forth
argc . cr args . cr
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-arg"></a>`arg` | `n -- s` | Argument n, or an empty string; 0 is the program | `0 arg` |
| <a id="word-argc"></a>`argc` | `-- n` | Argument count, including the program name | `argc` |
| <a id="word-args"></a>`args` | `-- list` | Return script arguments as a list, excluding the program name | `args` |
| <a id="word-next-2d-arg"></a>`next-arg` | `-- s` | Remove and return argument 1, or an empty string | `next-arg` |
| <a id="word-getenv"></a>`getenv` | `name -- s` | Environment variable, or an empty string | `"PATH" getenv` |
| <a id="word-getenv-2d-or"></a>`getenv-or` | `name default -- value` | Use the default when an environment variable is unset or empty | `"PYFORTH_EXAMPLE" "default" getenv-or` |
| <a id="word-setenv"></a>`setenv` | `value name --` | Set an environment variable | `"hello" "PYFORTH_EXAMPLE" setenv` |
| <a id="word-unsetenv"></a>`unsetenv` | `name --` | Remove an environment variable | `"PYFORTH_EXAMPLE" unsetenv` |
| <a id="word-system"></a>`system` | `cmd -- code` | Run shell command and push exit code | `"echo hello" system` |
| <a id="word-sh"></a>`sh` | `cmd$ --` | Run a shell command and discard its exit code | `"echo hello" sh` |
| <a id="word-sh-3f"></a>`sh?` | `cmd$ -- ok?` | Run a shell command and return true for exit code zero | `"echo hello" sh?` |
| <a id="word-sh-3e"></a>`sh>` | `command -- text` | Run a shell command and capture its output | `"echo hello" sh>` |
| <a id="word-24--3f"></a>`$?` | `-- n` | Exit status of the last shell command | `"echo hello" system drop $?` |
| <a id="word-die"></a>`die` | `message --` | Print a message to standard error and exit with status 1 | `s" Example message" die` |
| <a id="word-bye"></a>`bye` | `--` | Restore terminal and exit pyforth | `bye` |
| <a id="word-q"></a>`q` | `--` | Alias for bye | `q` |
| <a id="word-status-2d-on"></a>`status-on` | `--` | Enable inverted bottom stack status bar | `status-on` |
| <a id="word-status-2d-off"></a>`status-off` | `--` | Disable bottom stack status bar | `status-off` |
| <a id="word-version"></a>`version` | ` -- str` | Pushes the pyforth version string to stack | `version` |
<a id="topic-source-20-syntax-20-and-20-discovery"></a>
### Source syntax and discovery

Use HELP and SEE with a following word name. Comments start with a backslash or use parentheses.

```forth
help mono-ms
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-28"></a>`(` | `--` | Comment up to ) | `1 ( a comment ) 2 +` |
| <a id="word-5c"></a>`\\` | `--` | Comment to end of line | `1 \\ comment` |
| <a id="word-char"></a>`char` | `-- n` | Code of the next character | `char A` |
| <a id="word-5b-defined-5d"></a>`[defined]` | `"name" -- flag` | Test whether a word is defined at compile time or interpretation (reads name from source) | `[defined] dup` |
| <a id="word-5b-undefined-5d"></a>`[undefined]` | `"name" -- flag` | Inverse of [DEFINED] (reads name from source) | `[undefined] no-such-word` |
| <a id="word-help"></a>`help` | `--` | Show stack effect & docs: help <word> | `help dup` |
| <a id="word-see"></a>`see` | `--` | Decompile word definition: see <word> | `: twice 2 * ; see twice` |
| <a id="word-words"></a>`words` | `--` | List all dictionary words in columns | `words` |
| <a id="word-words-2d-in"></a>`words-in` | `--` | List words in a category: words-in <category> | `words-in stack` |
| <a id="word-words-2d-like"></a>`words-like` | `--` | Print words matching substring: words-like <pat> | `words-like sqrt` |
| <a id="word-evaluate"></a>`evaluate` | `s --` | Run a string as Forth | `s" 2 3 +" evaluate` |
| <a id="word-py-3a"></a>`py:` | `--` | Start Python. Add a name to define a callable word | `py:<br>answer = 42<br>;py` |
| <a id="word-3b-py"></a>`;py` | `--` | Run bare Python or compile a named Python word | `py:<br>answer = 42<br>;py` |
| <a id="word-py-2d-call"></a>`py-call` | `a1..an n fn -- [res]` | Call Python function with n args | `3 4 2 "math.hypot" py-call` |
| <a id="word-py-2d-eval"></a>`py-eval` | `expr -- val` | Evaluate Python expression string | `"2 + 3" py-eval` |
<a id="topic-pfsh-20-only-20--2f--20-files-20-and-20-directories"></a>
### PFSH only / Files and directories

These words extend the shared file vocabulary. CWD returns a string in both interpreters. PWD prints it in PFSH. CD changes the current process directory.

```forth
"." pushd dirs . cr popd
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-cd"></a>`cd` | `path --` | Change directory and update PWD and OLDPWD | `"." cd` |
| <a id="word-pwd"></a>`pwd` | `--` | Print the current directory and a newline | `pwd` |
| <a id="word-glob"></a>`glob` | `pattern -- list` | Return sorted matching paths, expanding ~ | `"*.fs" glob` |
| <a id="word-which"></a>`which` | `name -- path` | Find an executable on PATH or return "" | `"python3" which` |
| <a id="word-pushd"></a>`pushd` | `path --` | Change directory and save the previous directory | `"." pushd dirs` |
| <a id="word-popd"></a>`popd` | `--` | Return to the most recently saved directory | `"." pushd popd` |
| <a id="word-dirs"></a>`dirs` | `-- list` | Current directory, then saved paths newest first | `dirs . cr` |
<a id="topic-pfsh-20-only-20--2f--20-session-20-and-20-commands"></a>
### PFSH only / Session and commands

Use a list of strings for one command and a list of such lists for a pipeline. These examples use POSIX executables. In both interpreters, SYSTEM and SH> take a command string.

```forth
env "PATH" in? . cr
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-env"></a>`env` | `-- dict` | Copy the current environment | `env "PATH" in?` |
| <a id="word-history"></a>`history` | `-- list` | Input history, oldest first, or [] if unavailable | `history len . cr` |
| <a id="word-history-2d-clear"></a>`history-clear` | `--` | Clear readline history for this session | `history-clear` |
| <a id="word-run"></a>`run` | `argv -- status` | Run a program with literal string arguments | `[] "true" append run` |
| <a id="word-capture"></a>`capture` | `argv -- text status` | Capture stdout, keeping final newlines | `[] "printf" append "hello" append capture` |
| <a id="word-pipe"></a>`pipe` | `stages -- status` | Run argument lists as a native pipeline | `[] [] "true" append append pipe` |
| <a id="word-pipe-3e"></a>`pipe>` | `stages -- text status` | Capture the final stage as UTF-8 text | `[] [] "printf" append "abc" append append [] "wc" append "-c" append append pipe>` |
<a id="topic-pfsh-20-only-20--2f--20-managing-20-jobs"></a>
### PFSH only / Managing jobs

On POSIX, a job number identifies one managed process group. PID identifies PFSH itself. Use the job number with FG, BG, WAIT and SIGNAL.

```forth
jobs
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-pid"></a>`pid` | `-- n` | Process ID of this interpreter | `pid . cr` |
| <a id="word-spawn"></a>`spawn` | `argv -- id` | Start a background process (POSIX) | `[] "true" append spawn wait` |
| <a id="word-pipe-26"></a>`pipe&` | `stages -- id` | Start a background pipeline (POSIX) | `[] [] "true" append append pipe& wait` |
| <a id="word-jobs"></a>`jobs` | `--` | Print tracked jobs and their current states | `[] "true" append spawn jobs wait` |
| <a id="word-24--21"></a>`$!` | `-- id` | Most recently assigned job number, initially zero | `[] "true" append spawn drop $! wait` |
| <a id="word-wait"></a>`wait` | `id -- status` | Wait for a job to stop or finish (POSIX) | `[] "true" append spawn wait` |
<a id="topic-pfsh-20-only-20--2f--20-foreground-20-and-20-signals"></a>
### PFSH only / Foreground and signals

These POSIX words take a session job number. The examples start their own jobs. A finished job leaves the table when FG or WAIT collects its status.

```forth
help signal
```

| Word | Stack effect | Description | Example |
|---|---|---|---|
| <a id="word-fg"></a>`fg` | `id -- status` | Resume a job in the foreground and wait (POSIX) | `[] "true" append spawn fg` |
| <a id="word-bg"></a>`bg` | `id --` | Resume a job in the background (POSIX) | `[] "sleep" append "10" append spawn dup "STOP" signal dup wait drop dup bg dup kill wait` |
| <a id="word-signal"></a>`signal` | `id name --` | Send a named signal to a job group (POSIX) | `[] "sleep" append "10" append spawn dup "TERM" signal wait` |
| <a id="word-kill"></a>`kill` | `id --` | Request termination of a job group with TERM (POSIX) | `[] "sleep" append "10" append spawn dup kill wait` |

<a id="chapter-alphabetical-20-word-20-index"></a>
## Alphabetical word index

[`!`](#word-21)
[`!=`](#word-21--3d)
[`$!`](#word-24--21)
[`$?`](#word-24--3f)
[`'`](#word-27)
[`(`](#word-28)
[`()`](#word-28--29)
[`(bye)`](#word-28-bye-29)
[`*`](#word-2a)
[`**`](#word-2a--2a)
[`*/`](#word-2a--2f)
[`*/mod`](#word-2a--2f-mod)
[`+`](#word-2b)
[`+!`](#word-2b--21)
[`+loop`](#word-2b-loop)
[`-`](#word-2d)
[`-rot`](#word-2d-rot)
[`.`](#word-2e)
[`."`](#word-2e--22)
[`.(`](#word-2e--28)
[`.r`](#word-2e-r)
[`.s`](#word-2e-s)
[`/`](#word-2f)
[`//`](#word-2f--2f)
[`/mod`](#word-2f-mod)
[`0!=`](#word-0-21--3d)
[`0<>`](#word-0-3c--3e)
[`0=`](#word-0-3d)
[`0==`](#word-0-3d--3d)
[`1+`](#word-1-2b)
[`1-`](#word-1-2d)
[`2drop`](#word-2drop)
[`2dup`](#word-2dup)
[`2over`](#word-2over)
[`2swap`](#word-2swap)
[`:`](#word-3a)
[`:noname`](#word-3a-noname)
[`:}`](#word-3a--7d)
[`;`](#word-3b)
[`;py`](#word-3b-py)
[`<`](#word-3c)
[`<=`](#word-3c--3d)
[`==`](#word-3d--3d)
[`>`](#word-3e)
[`>=`](#word-3e--3d)
[`>r`](#word-3e-r)
[`>string`](#word-3e-string)
[`?`](#word-3f)
[`?dup`](#word-3f-dup)
[`@`](#word-40)
[`[`](#word-5b)
[`[']`](#word-5b--27--5d)
[`[]`](#word-5b--5d)
[`[defined]`](#word-5b-defined-5d)
[`[undefined]`](#word-5b-undefined-5d)
[`\`](#word-5c)
[`]`](#word-5d)
[`abort`](#word-abort)
[`abort"`](#word-abort-22)
[`abs`](#word-abs)
[`accept`](#word-accept)
[`again`](#word-again)
[`and`](#word-and)
[`append`](#word-append)
[`append-file`](#word-append-2d-file)
[`append-line`](#word-append-2d-line)
[`arg`](#word-arg)
[`argc`](#word-argc)
[`args`](#word-args)
[`assert`](#word-assert)
[`base`](#word-base)
[`base-to`](#word-base-2d-to)
[`begin`](#word-begin)
[`between?`](#word-between-3f)
[`bg`](#word-bg)
[`binary`](#word-binary)
[`bl`](#word-bl)
[`break`](#word-break)
[`bye`](#word-bye)
[`capture`](#word-capture)
[`case`](#word-case)
[`catch`](#word-catch)
[`cd`](#word-cd)
[`ceil`](#word-ceil)
[`changed`](#word-changed)
[`char`](#word-char)
[`checkpoint`](#word-checkpoint)
[`clear`](#word-clear)
[`close-file`](#word-close-2d-file)
[`cls`](#word-cls)
[`constant`](#word-constant)
[`contains?`](#word-contains-3f)
[`continue`](#word-continue)
[`copy`](#word-copy)
[`cos`](#word-cos)
[`count`](#word-count)
[`cr`](#word-cr)
[`create-file`](#word-create-2d-file)
[`cwd`](#word-cwd)
[`date`](#word-date)
[`decimal`](#word-decimal)
[`defer`](#word-defer)
[`delete`](#word-delete)
[`depth`](#word-depth)
[`dict`](#word-dict)
[`die`](#word-die)
[`dir-exists?`](#word-dir-2d-exists-3f)
[`dirs`](#word-dirs)
[`do`](#word-do)
[`drop`](#word-drop)
[`dup`](#word-dup)
[`e`](#word-e)
[`each`](#word-each)
[`ecr`](#word-ecr)
[`else`](#word-else)
[`emit`](#word-emit)
[`endcase`](#word-endcase)
[`endfor`](#word-endfor)
[`endif`](#word-endif)
[`endof`](#word-endof)
[`ends-with?`](#word-ends-2d-with-3f)
[`env`](#word-env)
[`epoch`](#word-epoch)
[`etype`](#word-etype)
[`evaluate`](#word-evaluate)
[`execute`](#word-execute)
[`exit`](#word-exit)
[`extend`](#word-extend)
[`fg`](#word-fg)
[`file-exists?`](#word-file-2d-exists-3f)
[`file-size`](#word-file-2d-size)
[`filter`](#word-filter)
[`first`](#word-first)
[`float`](#word-float)
[`floor`](#word-floor)
[`for`](#word-for)
[`format`](#word-format)
[`get`](#word-get)
[`get-default`](#word-get-2d-default)
[`getenv`](#word-getenv)
[`getenv-or`](#word-getenv-2d-or)
[`glob`](#word-glob)
[`help`](#word-help)
[`hex`](#word-hex)
[`history`](#word-history)
[`history-clear`](#word-history-2d-clear)
[`i`](#word-i)
[`if`](#word-if)
[`immediate`](#word-immediate)
[`in?`](#word-in-3f)
[`include`](#word-include)
[`index`](#word-index)
[`insert`](#word-insert)
[`int`](#word-int)
[`invert`](#word-invert)
[`is`](#word-is)
[`items`](#word-items)
[`j`](#word-j)
[`jobs`](#word-jobs)
[`join`](#word-join)
[`key`](#word-key)
[`keys`](#word-keys)
[`kill`](#word-kill)
[`last`](#word-last)
[`leave`](#word-leave)
[`len`](#word-len)
[`lines`](#word-lines)
[`list`](#word-list)
[`literal`](#word-literal)
[`ln`](#word-ln)
[`loop`](#word-loop)
[`lower`](#word-lower)
[`lshift`](#word-lshift)
[`map`](#word-map)
[`marker`](#word-marker)
[`max`](#word-max)
[`min`](#word-min)
[`mod`](#word-mod)
[`mono-ms`](#word-mono-2d-ms)
[`ms`](#word-ms)
[`negate`](#word-negate)
[`next-arg`](#word-next-2d-arg)
[`nip`](#word-nip)
[`nl`](#word-nl)
[`octal`](#word-octal)
[`of`](#word-of)
[`open-file`](#word-open-2d-file)
[`or`](#word-or)
[`over`](#word-over)
[`page`](#word-page)
[`partition`](#word-partition)
[`path-join`](#word-path-2d-join)
[`phi`](#word-phi)
[`pi`](#word-pi)
[`pick`](#word-pick)
[`pid`](#word-pid)
[`pipe`](#word-pipe)
[`pipe&`](#word-pipe-26)
[`pipe>`](#word-pipe-3e)
[`pop`](#word-pop)
[`popd`](#word-popd)
[`println`](#word-println)
[`prompt`](#word-prompt)
[`pushd`](#word-pushd)
[`pwd`](#word-pwd)
[`py-call`](#word-py-2d-call)
[`py-eval`](#word-py-2d-eval)
[`py:`](#word-py-3a)
[`q`](#word-q)
[`r/o`](#word-r-2f-o)
[`r/w`](#word-r-2f-w)
[`r>`](#word-r-3e)
[`r@`](#word-r-40)
[`range`](#word-range)
[`range-step`](#word-range-2d-step)
[`read-file`](#word-read-2d-file)
[`read-line`](#word-read-2d-line)
[`read-lines`](#word-read-2d-lines)
[`recurse`](#word-recurse)
[`reduce`](#word-reduce)
[`remove`](#word-remove)
[`repeat`](#word-repeat)
[`replace`](#word-replace)
[`require`](#word-require)
[`reverse`](#word-reverse)
[`roll`](#word-roll)
[`rot`](#word-rot)
[`round`](#word-round)
[`rshift`](#word-rshift)
[`run`](#word-run)
[`s"`](#word-s-22)
[`save-file`](#word-save-2d-file)
[`save-word`](#word-save-2d-word)
[`save-words`](#word-save-2d-words)
[`see`](#word-see)
[`set`](#word-set)
[`setenv`](#word-setenv)
[`sh`](#word-sh)
[`sh>`](#word-sh-3e)
[`sh?`](#word-sh-3f)
[`signal`](#word-signal)
[`sin`](#word-sin)
[`skip`](#word-skip)
[`slice`](#word-slice)
[`sort`](#word-sort)
[`sort-by`](#word-sort-2d-by)
[`space`](#word-space)
[`spaces`](#word-spaces)
[`spawn`](#word-spawn)
[`split`](#word-split)
[`sqrt`](#word-sqrt)
[`starts-with?`](#word-starts-2d-with-3f)
[`state`](#word-state)
[`status-off`](#word-status-2d-off)
[`status-on`](#word-status-2d-on)
[`str`](#word-str)
[`strip`](#word-strip)
[`style`](#word-style)
[`sum`](#word-sum)
[`swap`](#word-swap)
[`synonym`](#word-synonym)
[`system`](#word-system)
[`take`](#word-take)
[`tan`](#word-tan)
[`then`](#word-then)
[`throw`](#word-throw)
[`time`](#word-time)
[`time&date`](#word-time-26-date)
[`to`](#word-to)
[`to-base`](#word-to-2d-base)
[`tuck`](#word-tuck)
[`tuple`](#word-tuple)
[`type`](#word-type)
[`typeof`](#word-typeof)
[`unsetenv`](#word-unsetenv)
[`until`](#word-until)
[`update`](#word-update)
[`upper`](#word-upper)
[`value`](#word-value)
[`values`](#word-values)
[`variable`](#word-variable)
[`version`](#word-version)
[`w/o`](#word-w-2f-o)
[`wait`](#word-wait)
[`which`](#word-which)
[`while`](#word-while)
[`words`](#word-words)
[`words-in`](#word-words-2d-in)
[`words-like`](#word-words-2d-like)
[`write-file`](#word-write-2d-file)
[`write-line`](#word-write-2d-line)
[`xor`](#word-xor)
[`{:`](#word-7b--3a)
[`{}`](#word-7b--7d)

<a id="chapter-license"></a>
## License

Copyright (c) 2026 D.G. Adams
