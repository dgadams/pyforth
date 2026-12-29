\ stdlib.fs — Utility library for pyforth.py

\ --- Math & Stack Helpers ---
: sq    ( n -- n^2 )       dup * ;
: cube  ( n -- n^3 )       dup sq * ;
: even? ( n -- flag )      2 mod 0= ;
: odd?  ( n -- flag )      2 mod 0<> ;
: clamp ( x lo hi -- x' )  {: x lo hi :} x lo max hi min ;
: deg>rad ( deg -- rad )   pi * 180.0 / ;
: rad>deg ( rad -- deg )   180.0 * pi / ;
: within  ( n lo hi -- flag )  {: n lo hi :} lo n <= n hi < and ;
1 5 sqrt + 2 / constant phi

: gcd ( n1 n2 -- gcd )
  \ Greatest common divisor of two integers
  abs swap abs swap
  begin dup 0<> while swap over mod repeat drop ;

: lcm ( n1 n2 -- lcm )
  \ Least common multiple of two integers; zero if either is zero
  {: a b :}
  a 0= b 0= or if 0 else a b gcd a swap // b * abs then ;

\ --- Data Structures ---
: array ( n "name" -- )
  \ Define a zero-filled list: 5 array vec  vec 42 2 set drop  vec 2 get .
  [] swap 0 ?do 0 append loop constant ;

: enum ( start -- next )
  \ Define sequential constants: 0 enum RED enum GREEN enum BLUE drop
  dup constant 1+ ;

\ --- Collection Helpers ---

: empty? ( collection -- flag )
  len 0= ;

: first ( seq -- x )
  0 get ;

: last ( seq -- x )
  -1 get ;

: rest ( seq -- seq2 )
  1 over len slice ;

: take ( seq n -- seq2 )
  {: seq n :} seq 0 n 0 max slice ;

: skip ( seq n -- seq2 )
  {: seq n :} seq n 0 max seq len slice ;

: zip ( a b -- pairs )
  \ Pair elements up to the length of the shorter sequence.
  {: a b | result :}
  [] to result
  a len b len min 0 ?do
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

: merged ( dict1 dict2 -- dict3 )
  \ Copy dict1 and apply entries from dict2.
  swap copy swap update ;

\ --- Higher-Order List Utilities ---

: any? ( seq xt -- flag )
  {: seq pred :}
  seq for pred execute if true exit then endfor
  false ;

: all? ( seq xt -- flag )
  {: seq pred :}
  seq for pred execute 0= if false exit then endfor
  true ;

: find ( seq xt -- value found? )
  {: seq pred :}
  seq for dup pred execute if true exit then drop endfor
  none false ;


: sum ( list -- total )
  \ Sum all numbers in a Python list
  0 swap ' + each ;

: prod ( list -- product )
  \ Multiply all numbers in a Python list
  1 swap ' * each ;

: println ( x -- )
  \ Print item and a newline, with no trailing space
  0 .r cr ;

: average ( list -- mean )
  \ Arithmetic mean of a non-empty list
  dup len 0= abort" average requires a non-empty list"
  dup sum swap len / ;

\ --- String & Shell Shortcuts ---
: lines ( str -- list )
  \ Split on Unicode line boundaries, including LF, CRLF and CR.
  1 "str.splitlines" py-call ;

: unlines ( list -- str )
  \ Join list of strings with newlines
  nl join ;

: sh ( cmd$ -- )
  \ Execute shell command and discard exit code
  system drop ;

: sh? ( cmd$ -- ok? )
  \ Execute shell command and push True if exit code is 0
  system 0= ;

\ --- Scripting Helpers ---
: read-lines ( path -- list )
  slurp-file lines ;

: append-line ( x path -- )
  \ Add one line to a file: "done" "job.log" append-line
  {: x path :} x str nl + path append-file ;

: getenv-or ( name default -- value )
  \ Use default when the variable is unset or empty
  {: name default :}
  name getenv  dup "" == if drop default then ;

: args ( -- list )
  \ Script arguments, without the program name
  [] argc 1 ?do i arg append loop ;

: die ( message -- )
  \ Print to standard error and exit with status 1
  etype ecr 1 (bye) ;

\ --- Local Date and Time ---
: time ( -- s )
  \ Current local time in 24-hour HH:MM:SS format.
  time&date {: sec minute hour day month year :}
  [] hour append minute append sec append "{:02d}:{:02d}:{:02d}" format ;

: date ( -- s )
  \ Current local date in ISO YYYY-MM-DD format.
  time&date {: sec minute hour day month year :}
  [] year append month append day append "{:04d}-{:02d}-{:02d}" format ;
