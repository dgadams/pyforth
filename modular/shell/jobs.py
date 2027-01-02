"""PFSH process groups and job control.

Exports: _Job, _Jobs, _terminal_fd, and _foreground.
"""

import contextlib
import os
import signal
import sys
import time

try:
    import termios
except ImportError:  # Windows has no POSIX terminal modes.
    termios = None


class _Job:
    """One process group. Only this class waits on its direct children."""

    def __init__(self, children, label):
        """Track each child by PID and retain the last stage for its status."""
        self.children = {child.pid: child for child in children}
        self.group = children[0].pid
        self.last = children[-1]
        self.label = ''.join(c if c.isprintable() else '?' for c in label)
        self.stopped = {}
        self.modes = None

    def update(self, block=False):
        """Collect process-group events and update each child's state.

        When waiting, block only while at least one child can still run. Drain
        pending events after a stop so the caller sees a consistent group state
        before choosing whether to return the terminal.
        """
        flags = os.WUNTRACED | os.WCONTINUED
        while self.children:
            waiting = block and len(self.stopped) < len(self.children)
            pid, status = os.waitpid(
                -self.group, flags if waiting else flags | os.WNOHANG)
            if not pid:
                break
            if os.WIFSTOPPED(status):
                self.stopped[pid] = os.WSTOPSIG(status)
            else:
                self.stopped.pop(pid, None)
                if not os.WIFCONTINUED(status):
                    child = self.children.pop(pid)
                    child.returncode = os.waitstatus_to_exitcode(status)

    @property
    def state(self):
        """Describe the pipeline as running, fully stopped or finished."""
        if not self.children:
            return f'Done ({self.last.returncode})'
        if len(self.stopped) == len(self.children):
            return 'Stopped'
        return 'Running'

    def send(self, sig):
        """Signal the process group and clear stop records on continuation."""
        if not self.children:
            raise ValueError("Job already finished")
        os.killpg(self.group, sig)
        if sig == signal.SIGCONT:
            self.stopped.clear()


def _terminal_fd():
    """Only take over a controlling terminal we currently own."""
    if os.name == 'posix' and sys.stdin.isatty():
        with contextlib.suppress(OSError, ValueError):
            fd = sys.stdin.fileno()
            if os.tcgetpgrp(fd) == os.getpgrp():
                return fd
    return None


@contextlib.contextmanager
def _foreground(job, fd):
    """Lend the terminal to a group and reclaim it even after a stop."""
    if fd is None:
        yield
        return
    modes = termios.tcgetattr(fd)
    # The shell is in the background when it calls tcsetpgrp to reclaim.
    mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTTOU})
    try:
        os.tcsetpgrp(fd, job.group)
        if job.modes is not None:
            termios.tcsetattr(fd, termios.TCSADRAIN, job.modes)
        yield
    finally:
        try:
            os.tcsetpgrp(fd, os.getpgrp())
            if job.stopped:
                job.modes = termios.tcgetattr(fd)
            termios.tcsetattr(fd, termios.TCSADRAIN, modes)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, mask)


class _Jobs:
    """Translate session-local job numbers to owned process groups."""

    def __init__(self, out, lend_display):
        """Initialize the job table with callbacks for output and display
        handoff.
        """
        self._out = out
        self._lend_display = lend_display
        self.table = {}
        self.latest = 0

    def remember(self, job):
        """Assign the next session job number and remember the pipeline."""
        self.latest += 1
        self.table[self.latest] = job
        return self.latest

    def refresh(self):
        """Poll every known job without waiting for further events."""
        for job in self.table.values():
            job.update()

    def show(self):
        """Display the current state and command label for each job."""
        self.refresh()
        for number, job in self.table.items():
            self._out(f'[{number}] {job.state} {job.group} {job.label}\n')

    def get(self, number):
        """Validate the job number and refresh its state before use."""
        if type(number) is not int or number not in self.table:
            raise ValueError(f"Unknown job: {number}")
        job = self.table[number]
        job.update()
        return job

    def send(self, number, name):
        """Resolve a signal name and deliver it to the selected job.

        Resume stopped children after TERM so they can process it. A group that
        exits between signals needs no further action.
        """
        if os.name != 'posix':
            raise NotImplementedError("Job control requires POSIX")
        key = str(name).upper().removeprefix('SIG')
        sig = getattr(signal, 'SIG' + key, None)
        if not isinstance(sig, signal.Signals):
            raise ValueError(f"Unknown signal: {name}")
        job = self.get(number)
        job.send(sig)
        if sig == signal.SIGTERM and job.stopped:
            with contextlib.suppress(ProcessLookupError):
                job.send(signal.SIGCONT)

    def wait(self, number, foreground=False):
        """Wait for a job and remove it only after all children have exited.

        Foreground waits lend the terminal to the process group. A stopped job
        stays in the table so it can be resumed later.
        """
        job = self.get(number)
        if foreground and job.children:
            fd = _terminal_fd()
            with self._lend_display(fd is not None):
                self.foreground(job, fd)
        else:
            job.update(block=True)
        if not job.children:
            del self.table[number]
        return self.result(job)

    def foreground(self, job, fd):
        """Transfer terminal control and continue a job only if stopped."""
        with _foreground(job, fd):
            # A fast reader may have received SIGTTIN before the handoff.
            # Check after the handoff. Sending CONT to a running command
            # can trigger its signal handlers even though it never stopped.
            job.update()
            if job.stopped:
                with contextlib.suppress(ProcessLookupError):
                    job.send(signal.SIGCONT)
            job.update(block=True)

    @staticmethod
    def result(job):
        """Return the stop status or the final stage's exit code."""
        if job.stopped:
            return 128 + next(iter(job.stopped.values()))
        return job.last.returncode

    @staticmethod
    def _finished_after_hangup(job):
        """Allow a bounded delay for exit events after a hangup."""
        # On macOS, SIGCONT can fail with EPERM while the group exits.
        # Allow a bounded interval for waitpid to report every exit.
        for delay in (0, .001, .002, .004, .008, .016):
            if delay:
                time.sleep(delay)
            job.update()
            if not job.children:
                return True
        return False

    def close(self):
        """Hang up remaining jobs and wake stopped groups before shutdown.

        On macOS a group can disappear during SIGCONT. Suppress a permission
        failure only if every child is confirmed to have exited.
        """
        # Wake stopped jobs so they can handle the hangup before exit.
        self.refresh()
        for job in self.table.values():
            if not job.children:
                continue
            try:
                job.send(signal.SIGHUP)
            except ProcessLookupError:
                continue
            try:
                job.send(signal.SIGCONT)
            except ProcessLookupError:
                continue
            except PermissionError:
                if (sys.platform != 'darwin'
                        or not self._finished_after_hangup(job)):
                    raise
