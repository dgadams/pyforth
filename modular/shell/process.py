"""PFSH process execution.

Exports: Native pipeline, process, and job execution methods
Layout: Stages -> processes -> output and status
"""

import contextlib
import difflib
import errno
import fnmatch
import glob
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .jobs import _Job, _Jobs, _foreground, _terminal_fd
from forth import Forth
from forth.words.core import WordSpec, _method, _push_from
from forth.terminal import readline, termios
from .parser import (
    _ASSIGNMENT, _BUILTINS, _CHAIN, _NAME, _OPERATOR, _PART, _REDIRECT,
    _SHELL_WORDS, _UNSUPPORTED, _VARIABLE, _Command, _CommandGroup,
    _Redirect, _Stage, _UnsupportedSyntax, _executables, _expand_text,
    _expand_word, _parse_commands, _parameter, _path_options, _redirect_files,
    _span_end, _tokens,
)
from .words import SHELL_DOCS, _SHELL_VOCABULARY


class ShellProcess:
    """Method family mixed into Shell."""

    def _shell(self, command, **options):
        """Run a shell command with terminal handoff when available."""
        if not options and _terminal_fd() is not None:
            code = self._pipeline([['/bin/sh', '-c', str(command)]], False)
            return subprocess.CompletedProcess(command, code)
        return super()._shell(command, **options)

    def _pipeline(self, stages, capture, background=False, redirects=None,
                  environments=None):
        """Run argv lists concurrently and return the final stage's status."""
        # Validate the entire pipeline before starting any side effects.
        if not isinstance(stages, (list, tuple)) or not stages:
            raise ValueError("Expected a nonempty list of commands")
        for argv in stages:
            if (not isinstance(argv, (list, tuple)) or not argv
                    or not all(isinstance(s, str) and '\0' not in s
                               for s in argv) or not argv[0]):
                raise ValueError("Expected a program and string arguments")

        if background and os.name != 'posix':
            raise NotImplementedError("Job control requires POSIX")
        fd = None if self._worker else _terminal_fd()
        if fd is not None and capture:
            # A stopped writer cannot close a pipe. Spool interactive
            # captures so waitpid can report a stop without waiting for EOF.
            with tempfile.TemporaryFile() as output:
                code = self._run_stages(stages, fd, False, output)
                output.seek(0)
                self.push(output.read().decode('utf-8', errors='replace'))
                return code
        target = subprocess.PIPE if capture else None
        # Release the row before spawning, even for fast terminal writers.
        with self.lend_display(not background and fd is not None):
            return self._run_stages(stages, fd, background, target, redirects,
                                    environments)

    def _run_stages(self, stages, fd, background, output_target,
                    redirects=None, environments=None):
        """Launch a pipeline, then manage its group or collect its output."""
        managed = background or fd is not None
        children = []
        stream = None
        try:
            stream = self._start_pipeline_stages(
                stages, children, fd, background, output_target,
                redirects, environments, managed)
            if managed:
                return self._manage_job(children, stages, environments,
                                        background, fd)
            output = self._collect_output(children)
        except BaseException:
            self._stop_pipeline_children(children)
            raise
        finally:
            if stream is not None:
                stream.close()

        return self._finish_pipeline(children, output, output_target)

    def _start_pipeline_stages(self, stages, children, fd, background,
                               output_target, redirects, environments,
                               managed):
        """Start stages in order and close each parent pipe after handoff."""
        stream = None
        try:
            for index, argv in enumerate(stages):
                last = index == len(stages) - 1
                target = output_target if last else subprocess.PIPE
                options = self._stage_options(children, index, environments,
                                              managed)
                source = stream
                if not index and (
                    self._capturing or background and fd is None
                ):
                    source = subprocess.DEVNULL
                child, reader = self._spawn_stage(
                    argv, source, target, options, last,
                    redirects[index] if redirects else None)
                children.append(child)
                # Only the next child should hold the read end. Otherwise an
                # early reader exit can leave its producer blocked.
                if stream is not None:
                    stream.close()
                stream = reader or child.stdout
        except BaseException:
            if stream is not None:
                stream.close()
            raise
        return stream

    @staticmethod
    def _stage_options(children, index, environments, managed):
        """Build environment and process-group options for one child."""
        options = {}
        if environments:
            options['env'] = environments[index]
        if managed:
            group = children[0].pid if children else 0
            if sys.version_info >= (3, 11):
                options['process_group'] = group
            else:
                options['preexec_fn'] = lambda: os.setpgid(0, group)
        return options

    @staticmethod
    def _stop_pipeline_children(children):
        """Stop and reap children when a later stage fails to launch."""
        for child in children:
            if child.poll() is None:
                with contextlib.suppress(OSError):
                    child.kill()
        for child in children:
            child.wait()

    def _finish_pipeline(self, children, output, output_target):
        """Publish the final status and any captured output."""
        self.status = children[-1].returncode
        if output_target == subprocess.PIPE:
            self.push(output.decode('utf-8', errors='replace'))
        return self.status

    def _spawn_stage(self, argv, source, target, options, last, redirects):
        """Start one child and transfer its optional pipe reader to the caller.

        Close the reader on redirect or launch failure before unwinding the
        stage's temporary files. The caller owns the previous stage's stream.
        """
        # With redirection we need both pipe ends before opening
        # files, since either end can be overridden by the command.
        reader = None
        with contextlib.ExitStack() as stack:
            if redirects is not None:
                if not last:
                    read_fd, write_fd = os.pipe()
                    reader = os.fdopen(read_fd, 'rb')
                    target = stack.enter_context(os.fdopen(write_fd, 'wb'))
                try:
                    source, target, options['stderr'] = _redirect_files(
                        stack, redirects, source, target,
                        self._substitute)
                except BaseException:
                    self.status = 1
                    if reader:
                        reader.close()
                    raise
            try:
                child = subprocess.Popen(argv, stdin=source,
                                         stdout=target, **options)
            except OSError as err:
                if reader:
                    reader.close()
                self.status = 127 if err.errno == errno.ENOENT else 126
                raise
        return child, reader

    def _manage_job(self, children, stages, environments, background, fd):
        """Register a background group or wait for a foreground group.

        Keep stopped jobs available for resumption. Display the original
        command instead of the interpreter arguments for child shells.
        """
        label = ' | '.join(
            argv[-1] if environments and environments[i]
            and '_PFSH_CHILD' in environments[i] else shlex.join(argv)
            for i, argv in enumerate(stages))
        job = _Job(children, label)
        if background:
            self.status = 0
            return self.jobs.remember(job)
        self.jobs.foreground(job, fd)
        if job.stopped:
            number = self.jobs.remember(job)
            self._out(f'[{number}] Stopped {job.label}\n')
        self.status = self.jobs.result(job)
        return self.status

    @staticmethod
    def _collect_output(children):
        """Drain the final pipe before waiting so a full pipe cannot block."""
        output, _ = children[-1].communicate()
        for child in children[:-1]:
            child.wait()
        return output

    def _capture(self):
        """Capture shell output with job control on a controlling terminal."""
        if _terminal_fd() is None:
            return super()._capture()
        self._pipeline([['/bin/sh', '-c', str(self.pop())]], True)
        self.push(self.pop().rstrip('\n'))
