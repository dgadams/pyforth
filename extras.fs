\ Copyright (c) 2026 dgadams
\ SPDX-License-Identifier: MIT

\ Optional helpers. Load after stdlib.fs.

: sq    ( n -- n^2 )       dup * ;
: cube  ( n -- n^3 )       dup sq * ;
: even? ( n -- flag )      2 mod 0== ;
: odd?  ( n -- flag )      2 mod 0!= ;
: deg>rad ( deg -- rad )   pi * 180.0 / ;
: rad>deg ( rad -- deg )   180.0 * pi / ;

: clamp ( x lo hi -- x' )  {: x lo hi :} x lo max hi min ;

: within  ( n lo hi -- flag )  {: n lo hi :} lo n <= n hi < and ;

: gcd ( n1 n2 -- gcd )
  \ Greatest common divisor of two integers
  abs swap abs swap
  begin dup 0!= while swap over mod repeat drop ;

: lcm ( n1 n2 -- lcm )
  \ Least common multiple of two integers; zero if either is zero
  {: a b :}
  a 0== b 0== or if 0 else a b gcd a swap // b * abs then ;

\ --- Collection helpers ---
: merged ( dict1 dict2 -- dict3 )
  \ Copy dict1 and apply entries from dict2.
  swap copy swap update ;

: average ( list -- mean )
  \ Arithmetic mean of a non-empty list
  dup len 0== abort" average requires a non-empty list"
  dup sum swap len / ;

: empty? ( collection -- flag )
  len 0== ;
: rest ( seq -- seq2 )
  1 skip ;

\ --- Shell shortcuts ---
: sh ( cmd$ -- )
  \ Execute shell command and discard exit code
  system drop ;
: sh? ( cmd$ -- ok? )
  \ Execute shell command and push True if exit code is 0
  system 0== ;
: ls  ( -- ) "ls -lh" sh ;
: pwd ( -- ) "pwd" sh ;
