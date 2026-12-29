\ Copyright (c) 2026 dgadams
\ SPDX-License-Identifier: MIT

\ stdlib.fs — Utility library for pyforth.py

\ --- Stack and constants ---
: -rot  ( a b c -- c a b ) rot rot ;

1 5 sqrt + 2 / constant phi  \ Golden ratio

\ --- Data Structures ---
: array ( n "name" -- )
  \ Define a zero-filled list: 5 array vec  vec 42 2 set drop  vec 2 get .
  [] swap 0 do 0 append loop constant ;

: enum ( start -- next )
  \ Define sequential constants: 0 enum RED enum GREEN enum BLUE drop
  dup constant 1+ ;

\ --- Collection Helpers ---

: first ( seq -- x )
  0 get ;

: last ( seq -- x )
  -1 get ;

: take ( seq n -- seq2 )
  {: seq n :} seq 0 n 0 max slice ;

: skip ( seq n -- seq2 )
  {: seq n :} seq n 0 max seq len slice ;

: zip ( a b -- pairs )
  \ Pair elements up to the length of the shorter sequence.
  {: a b | result :}
  [] to result
  a len b len min 0 do
    result [] a i get append b i get append tuple append drop
  loop
  result ;

: enumerate ( seq -- pairs )
  \ Produce (index, value) tuples.
  {: seq | result :}
  [] to result
  seq for
    [] i append swap append tuple result swap append drop
  endfor
  result ;

: flatten ( seq -- list )
  \ Flatten one level of iterables.
  {: seq | result :}
  [] to result
  seq for result swap extend drop endfor
  result ;

: unique ( seq -- list )
  \ Preserve the first occurrence of each value, including unhashable values.
  {: seq | result :}
  [] to result
  seq for
    dup result swap in? if drop else result swap append drop then
  endfor
  result ;

\ --- Higher-Order List Utilities ---

: any? ( seq xt -- flag )
  {: seq pred :}
  seq for pred execute if true exit then endfor
  false ;

: all? ( seq xt -- flag )
  {: seq pred :}
  seq for pred execute invert if false exit then endfor
  true ;

: find ( seq xt -- value found? )
  {: seq pred :}
  seq for dup pred execute if true exit then drop endfor
  none false ;

: sum   ( seq -- total )    0 swap ['] + each ;
: prod  ( seq -- product )  1 swap ['] * each ;

: println ( x -- )
  \ Print item and a newline, with no trailing space
  0 .r cr ;

\ --- Text ---
: lines ( str -- list )
  \ Split on Unicode line boundaries, including LF, CRLF and CR.
  1 "str.splitlines" py-call ;

\ --- Files, time and scripting ---

: read-lines ( path -- list )
  read-file lines ;

: time ( -- s )
  \ Current local time in 24-hour HH:MM:SS format.
  time&date {: sec minute hour day month year :}
  [] hour append minute append sec append "{:02d}:{:02d}:{:02d}" format ;

: date ( -- s )
  \ Current local date in ISO YYYY-MM-DD format.
  time&date {: sec minute hour day month year :}
  [] year append month append day append "{:04d}-{:02d}-{:02d}" format ;

: append-line ( x path -- )
  \ Add one line to a file: "done" "job.log" append-line
  {: x path :} x str nl + path append-file ;

: getenv-or ( name default -- value )
  \ Use default when the variable is unset or empty
  {: name default :}
  name getenv  dup "" == if drop default then ;

: args ( -- list )
  \ Script arguments, without the program name
  [] argc 1 do i arg append loop ;

: die ( message -- )
  \ Print to standard error and exit with status 1
  etype ecr 1 (bye) ;
