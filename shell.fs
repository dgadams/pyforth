\ Copyright (c) 2026 dgadams
\ SPDX-License-Identifier: MIT

\ PFSH supplies the OS and process words before loading this library.
[undefined] pipe& abort" Use pfsh.py or pyforth.py --shell to load shell.fs"

: pwd ( -- ) cwd type cr ;
"pfsh> " value prompt

\ A single command is a pipeline with one argument list.
: run     ( argv -- status )      [] swap append pipe ;
: capture ( argv -- text status ) [] swap append pipe> ;
: spawn   ( argv -- id )          [] swap append pipe& ;

\ Signals apply to a session job number and its entire process group.
: bg   ( id -- ) "CONT" signal ;
: kill ( id -- ) "TERM" signal ;
