\ Copyright (c) 2026 D.G. Adams
\ SPDX-License-Identifier: MIT

\ Default vocabulary. The interpreter also runs without this file.
"stdlib.fs" require

\ word definitions
: cls page clear ;

\ Compatibility names
synonym endif    then
synonym break    leave
synonym 0=       0==
synonym 0<>      0!=
synonym q        bye
