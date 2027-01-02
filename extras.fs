\ Copyright (c) 2026 D.G. Adams
\ SPDX-License-Identifier: MIT

\ Optional helpers. Load after stdlib.fs.

: asin   ( x -- rad ) 1 "math.asin" py-call ;
: acos   ( x -- rad ) 1 "math.acos" py-call ;
: atan   ( x -- rad ) 1 "math.atan" py-call ;
: atan2  ( y x -- rad ) 2 "math.atan2" py-call ;
: hypot  ( x y -- r ) 2 "math.hypot" py-call ;
: log10  ( x -- r ) 1 "math.log10" py-call ;
: exp    ( x -- r ) 1 "math.exp" py-call ;
: isqrt  ( n -- r ) 1 "math.isqrt" py-call ;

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
: array ( n "name" -- )
  \ Define a zero-filled list: 5 array vec  vec 42 2 set drop  vec 2 get .
  [] swap 0 do 0 append loop constant ;

: enum ( start -- next )
  \ Define sequential constants: 0 enum RED enum GREEN enum BLUE drop
  dup constant 1+ ;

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

: prod  ( seq -- product )  1 swap ['] * each ;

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
