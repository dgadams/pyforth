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

\ --- Data Structures via CREATE ... DOES> ---
: array ( n -- )
  \ Create a 1D zero-initialized array: 5 array vec -> ( idx -- addr )
  create cells allot
  does> swap cells + ;

: enum ( start -- next )
  \ Define sequential constants: 0 enum RED enum GREEN enum BLUE drop
  dup constant 1+ ;

: counter ( start -- )
  \ Create a self-incrementing word: 0 counter next-id -> ( -- n )
  create ,
  does> dup @ dup 1+ rot ! ;

\ --- Higher-Order List Utilities ---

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
  name getenv  dup "" = if drop default then ;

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
