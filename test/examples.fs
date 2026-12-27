\ Run from the project directory with ./pyforth.py --script test/examples.fs
\ Assertions stop execution when a condition is false.

: square dup * ;
5 square 25 = assert

\ Set the base for both integer input and output.
decimal 255 hex . decimal cr

\ Build a string one digit at a time using pictured output.
: digits <# #s #> ;
255 16 to-base type cr
hex FF digits type decimal cr

\ Read digits until a character is not valid in the current base.
0 s" 123xyz" >number .s cr 2drop

\ Parse a string and check the success flag.
s" 42" s>number? assert 42 = assert

\ Store and retrieve two cells.
create pair 0 , 0 ,
12 34 pair 2!
pair 2@ + 46 = assert
pair 2 dump

\ List a group of related words.
words-in number
