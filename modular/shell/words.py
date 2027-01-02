"""PFSH word specifications.

Exports: SHELL_DOCS and _SHELL_VOCABULARY.
"""

import os
import shutil
from forth.words.core import WordSpec, _method, _push_from
from forth.terminal import readline

# Words without a binding are defined in shell.fs.
_SHELL_VOCABULARY = {
    'cd': WordSpec(
        '( path -- ) Change directory and update PWD and OLDPWD',
        bind=lambda vm: lambda: vm._cd(vm.pop())),
    'glob': WordSpec(
        '( pattern -- list ) Return sorted matching paths, expanding ~',
        bind=_method('_glob')),
    'which': WordSpec(
        '( name -- path ) Find an executable on PATH or return ""',
        bind=_push_from(lambda vm: shutil.which(vm.pop()) or '')),
    'env': WordSpec(
        '( -- dict ) Copy the current environment',
        bind=_push_from(lambda vm: dict(os.environ))),
    'pushd': WordSpec(
        '( path -- ) Change directory and save the previous directory',
        bind=_method('_pushd')),
    'popd': WordSpec(
        '( -- ) Return to the most recently saved directory',
        bind=_method('_popd')),
    'dirs': WordSpec(
        '( -- list ) Current directory, then saved paths newest first',
        bind=_push_from(lambda vm: [os.getcwd(), *reversed(vm._dirs)])),
    'history': WordSpec(
        '( -- list ) Input history, oldest first, or [] if unavailable',
        bind=_method('_history')),
    'history-clear': WordSpec(
        '( -- ) Clear readline history for this session',
        bind=lambda vm: lambda: readline and readline.clear_history()),
    'pipe': WordSpec(
        '( stages -- status ) Run argument lists as a native pipeline',
        bind=_push_from(lambda vm: vm._pipeline(vm.pop(), False))),
    'pipe>': WordSpec(
        '( stages -- text status ) Capture the final stage as UTF-8 text',
        bind=_push_from(lambda vm: vm._pipeline(vm.pop(), True))),
    'pipe&': WordSpec(
        '( stages -- id ) Start a background pipeline (POSIX)',
        bind=_push_from(lambda vm: vm._pipeline(vm.pop(), False, True))),
    'jobs': WordSpec(
        '( -- ) Print tracked jobs and their current states',
        bind=_method('jobs.show')),
    '$!': WordSpec(
        '( -- id ) Most recently assigned job number, initially zero',
        bind=_push_from(lambda vm: vm.jobs.latest)),
    'wait': WordSpec(
        '( id -- status ) Wait for a job to stop or finish (POSIX)',
        bind=_method('_wait_word')),
    'fg': WordSpec(
        '( id -- status ) Resume a job in the foreground and wait (POSIX)',
        bind=lambda vm: lambda: vm._wait_word(foreground=True)),
    'signal': WordSpec(
        '( id name -- ) Send a named signal to a job group (POSIX)',
        bind=lambda vm: lambda: vm.jobs.send(*vm._take(2))),
    'pid': WordSpec(
        '( -- n ) Process ID of this interpreter',
        bind=_push_from(lambda vm: os.getpid())),
    'pwd': WordSpec(
        '( -- ) Print the current directory and a newline'),
    'run': WordSpec(
        '( argv -- status ) Run a program with literal string arguments'),
    'capture': WordSpec(
        '( argv -- text status ) Capture stdout, keeping final newlines'),
    'spawn': WordSpec(
        '( argv -- id ) Start a background process (POSIX)'),
    'bg': WordSpec(
        '( id -- ) Resume a job in the background (POSIX)'),
    'kill': WordSpec(
        '( id -- ) Request termination of a job group with TERM (POSIX)'),
}
SHELL_DOCS = {name: spec.doc for name, spec in _SHELL_VOCABULARY.items()}
