\ Copyright (c) 2026 dgadams
\ SPDX-License-Identifier: MIT

\ Run from the project directory with ./pyforth.py --script examples/examples.fs
\ Assertions stop execution when a condition is false.

: square dup * ;
5 square 25 == assert

\ Set the base for both integer input and output.
decimal 255 hex . decimal cr

\ Convert between numbers and text in a given base.
255 16 to-base type cr
s" FF" 16 base-to 255 == assert

\ Keep a running total in a variable.
variable total
12 total ! 34 total +!
total @ 46 == assert

\ Lists take the place of cell memory.
[] 12 append 34 append
dup 0 get swap 1 get + 46 == assert

\ List a group of related words.
words-in number

\ Visit each item with its zero-based index.
variable sum-items
0 sum-items !
5 0 range for sum-items +! endfor
sum-items @ 10 == assert

\ Edit and inspect a list.
[] 1 append 3 append 1 2 insert
dup 1 get 2 == assert
dup 2 remove len 2 == assert

\ Look up and merge dictionary entries.
{} 42 "answer" set
dup "answer" in? assert
dup "missing" 0 get-default 0 == assert
{} 7 "other" set update
dup "other" get 7 == assert
"answer" delete "other" get 7 == assert

\ Skip one item and stop at another.
0 5 0 range for
  dup 2 == if drop continue then
  dup 4 == if drop leave then
  +
endfor
4 == assert

\ LEAVE also exits BEGIN loops.
0 begin 1 + dup 3 == if leave then again
3 == assert
