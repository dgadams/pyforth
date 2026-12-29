\ Copyright (c) 2026 dgadams
\ SPDX-License-Identifier: MIT

\ Optional shell vocabulary. CD must change the parent process, since
\ each command prefixed with $ runs in a fresh child shell.
py:
import glob as _glob
import shutil as _shutil

def _cd(path):
    previous = os.getcwd()
    os.chdir(os.path.expanduser(path))
    os.environ["OLDPWD"] = previous
    os.environ["PWD"] = os.getcwd()

def _matches(pattern):
    return sorted(_glob.glob(os.path.expanduser(pattern)))

def _which(name):
    return _shutil.which(name) or ""
;py

: cd    ( path -- )       1 "_cd" py-call ;
: pwd   ( -- )            cwd type cr ;
: glob  ( pattern -- xs ) 1 "_matches" py-call ;
: which ( name -- path )  1 "_which" py-call ;
: env   ( -- dict )       "dict(os.environ)" py-eval ;

\ A prompt template can be replaced with TO in the user's shell.fs.
"pfsh> " value prompt

py:
_dirs = []

def _pushd(path):
    previous = os.getcwd()
    _cd(path)
    _dirs.append(previous)

def _popd():
    if not _dirs:
        raise IndexError("Directory stack empty")
    # Keep the saved path if it has become inaccessible.
    _cd(_dirs[-1])
    _dirs.pop()

def _history():
    try:
        import readline
    except ImportError:
        return []
    count = readline.get_current_history_length()
    return [readline.get_history_item(i) for i in range(1, count + 1)]
;py

: pushd   ( path -- ) 1 "_pushd" py-call ;
: popd    ( -- )      0 "_popd" py-call ;
: dirs    ( -- list ) "[os.getcwd(), *_dirs[::-1]]" py-eval ;
: history ( -- list ) 0 "_history" py-call ;

\ An argv is a list of strings, starting with the executable name.
\ Only the last stage supplies the exit status. Capture keeps newlines.
: pipe    ( stages -- status )      false 2 "_pipeline" py-call ;
: pipe>   ( stages -- text status ) true  2 "_pipeline" py-call ;
: run     ( argv -- status )        [] swap append pipe ;
: capture ( argv -- text status )   [] swap append pipe> ;

\ POSIX job numbers belong to this session, not the system PID space.
: pipe&  ( stages -- id ) false true 3 "_pipeline" py-call ;
: spawn  ( argv -- id )   [] swap append pipe& ;
: jobs   ( -- )           0 "_jobs.show" py-call ;
: $!     ( -- id )        "_jobs.latest" py-eval ;
: wait   ( id -- status ) 1 "_jobs.wait" py-call ;
: fg     ( id -- status ) true 2 "_jobs.wait" py-call ;
: signal ( id name -- )   2 "_jobs.send" py-call ;
: bg     ( id -- )        "CONT" signal ;
: kill   ( id -- )        "TERM" signal ;
: pid    ( -- n )         0 "os.getpid" py-call ;
