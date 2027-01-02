\ Copyright (c) 2026 D.G. Adams
\ SPDX-License-Identifier: MIT

\ stdlib.fs — Utility library for pyforth.py

\ --- Stack and constants ---
: 1+   ( n -- n+1 ) {: n :} n 1 + ;
: 1-   ( n -- n-1 ) {: n :} n 1 - ;
: 0==  ( n -- flag ) {: n :} n 0 == ;
: 0!=  ( n -- flag ) {: n :} n 0 != ;

\ Bind both items together so underflow leaves the stack intact.
: 2drop ( a b -- )         {: a b :} ;
: 2over ( a b c d -- a b c d a b )
  {: a b c d :} a b c d a b ;

: 2dup  ( a b -- a b a b ) {: a b :} a b a b ;
: nip   ( a b -- b )       {: a b :} b ;
: tuck  ( a b -- b a b )   {: a b :} b a b ;
: -rot  ( a b c -- c a b ) rot rot ;

: between? ( n lo hi -- flag )
  {: n lo hi :} lo n <= n hi <= and ;

1 5 sqrt + 2 / constant phi  \ Golden ratio

\ --- Collection Helpers ---

: partition ( seq xt -- yes no )
  \ Test each item once and preserve its order in the matching list.
  {: seq pred | yes no :}
  [] to yes  [] to no
  seq for
    dup pred execute if yes else no then swap append drop
  endfor
  yes no ;

: first ( seq -- x )
  0 get ;

: last ( seq -- x )
  -1 get ;

: take ( seq n -- seq2 )
  {: seq n :} seq 0 n 0 max slice ;

: skip ( seq n -- seq2 )
  {: seq n :} seq n 0 max seq len slice ;

: sum   ( seq -- total )    0 swap ['] + each ;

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

\ --- Shell shortcuts ---
: sh ( cmd$ -- )
  \ Execute shell command and discard exit code
  system drop ;
: sh? ( cmd$ -- ok? )
  \ Execute shell command and push True if exit code is 0
  system 0== ;

\ push current pyforth version
py: version ( -- str )
    push(vm._py_namespace.__globals__["VERSION"])
;py
