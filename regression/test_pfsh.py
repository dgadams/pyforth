# Copyright (c) 2026 D.G. Adams
# SPDX-License-Identifier: MIT

"""PFSH integration, command-line compatibility and terminal tests."""

import contextlib
import errno
import io
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

import pfsh
import pyforth
from pfsh import Shell
from pyforth import Forth
from forth import terminal as terminal_module
from shell import jobs as jobs_module
from shell import session as session_module

MODULAR = Path(pyforth.__file__).resolve().parent
ROOT = MODULAR.parent
CONTENT = ROOT / 'docs' / 'content'


@unittest.skipUnless(os.name == 'posix', 'POSIX job signals')
class TestJobCleanup(unittest.TestCase):
    def setUp(self):
        self.jobs = pfsh._Jobs(print, contextlib.nullcontext)
        self.job = unittest.mock.Mock(children={42: object()})
        self.jobs.remember(self.job)
        platform = unittest.mock.patch.object(sys, 'platform', 'darwin')
        platform.start()
        self.addCleanup(platform.stop)
        sleep = unittest.mock.patch('time.sleep')
        self.sleep = sleep.start()
        self.addCleanup(sleep.stop)

    def exit_on_update(self, count):
        def update():
            if self.job.update.call_count == count:
                self.job.children.clear()
        return update

    def test_close_recovers_and_continues(self):
        self.job.send.side_effect = [None, PermissionError]
        # Initial refresh sees a live child. The first recheck reaps it.
        self.job.update.side_effect = self.exit_on_update(2)
        other = unittest.mock.Mock(children={43: object()})
        self.jobs.remember(other)
        self.jobs.close()
        expected = [unittest.mock.call(signal.SIGHUP),
                    unittest.mock.call(signal.SIGCONT)]
        self.assertEqual(self.job.send.call_args_list, expected)
        self.assertEqual(other.send.call_args_list, expected)
        self.sleep.assert_not_called()

    def test_close_waits_for_delayed_exit(self):
        self.job.send.side_effect = [None, PermissionError]
        self.job.update.side_effect = self.exit_on_update(3)
        self.jobs.close()
        self.assertFalse(self.job.children)
        self.sleep.assert_called_once()

    def test_close_keeps_permission_error_for_live_child(self):
        self.job.send.side_effect = [None, PermissionError]
        with self.assertRaises(PermissionError):
            self.jobs.close()
        self.assertTrue(self.job.children)
        self.assertLessEqual(sum(c.args[0] for c in self.sleep.call_args_list),
                             .032)

    def test_close_propagates_hangup_denial(self):
        self.job.send.side_effect = PermissionError
        with self.assertRaises(PermissionError):
            self.jobs.close()
        self.job.send.assert_called_once_with(signal.SIGHUP)
        self.sleep.assert_not_called()

    def test_close_ignores_missing_group(self):
        self.job.send.side_effect = ProcessLookupError
        self.jobs.close()
        self.sleep.assert_not_called()

    @unittest.mock.patch.object(sys, 'platform', 'linux')
    def test_close_preserves_other_platform_errors(self):
        self.job.send.side_effect = [None, PermissionError]
        with self.assertRaises(PermissionError):
            self.jobs.close()
        self.sleep.assert_not_called()


class TestJobs(unittest.TestCase):
    @unittest.skipUnless(os.name == 'posix', 'POSIX signals')
    def test_term_resumes_only_stopped_jobs(self):
        """A stopped group can exit between TERM and the follow-up CONT."""
        jobs = pfsh._Jobs(print, contextlib.nullcontext)
        job = unittest.mock.Mock(stopped={})
        number = jobs.remember(job)
        jobs.send(number, 'sigterm')
        job.send.assert_called_once_with(signal.SIGTERM)
        job.send.reset_mock()
        job.stopped = {42: signal.SIGSTOP}
        job.send.side_effect = [None, ProcessLookupError()]
        jobs.send(number, 'TERM')
        self.assertEqual(job.send.call_args_list, [
            unittest.mock.call(signal.SIGTERM),
            unittest.mock.call(signal.SIGCONT),
        ])

    @unittest.skipUnless(os.name == 'posix', 'POSIX job control')
    def test_default_job_and_explicit_job(self):
        """BG selects the highest live ID while FG honors an explicit ID."""
        shell = Shell()
        shell.jobs.table.update(dict.fromkeys([7, 2]))
        with unittest.mock.patch.object(shell.jobs, 'send') as send, \
                unittest.mock.patch.object(shell.jobs, 'wait', return_value=4) as wait:
            shell.feed_line('$ bg')
            send.assert_called_once_with(7, 'CONT')
            shell.feed_line('$ fg %2')
            wait.assert_called_once_with(2, foreground=True)
            self.assertEqual(shell.status, 4)

    def test_listing_refreshes_in_number_order(self):
        lines = []
        jobs = pfsh._Jobs(lines.append, contextlib.nullcontext)
        for number, name in enumerate(('first', 'second'), 1):
            job = unittest.mock.Mock(group=100 + number, label=name)
            job.update.side_effect = lambda job=job: setattr(job, 'state', 'Running')
            self.assertEqual(jobs.remember(job), number)
        jobs.show()
        self.assertEqual(lines, ['[1] Running 101 first\n',
                                 '[2] Running 102 second\n'])

    def test_wait_retains_stopped_and_collects_terminated(self):
        jobs = pfsh._Jobs(print, contextlib.nullcontext)
        job = unittest.mock.Mock(children={42: object()}, stopped={42: 19})
        number = jobs.remember(job)
        self.assertEqual(jobs.wait(number), 128 + 19)
        self.assertIs(jobs.table[number], job)
        job.stopped.clear()
        job.children.clear()
        job.last.returncode = -15
        self.assertEqual(jobs.wait(number), -15)
        self.assertFalse(jobs.table)
        self.assertEqual(jobs.remember(unittest.mock.Mock()), number + 1)

    def test_foreground_error_releases_display(self):
        events = []

        @contextlib.contextmanager
        def lend_display(active):
            events.append(active)
            try:
                yield
            finally:
                events.append('restored')

        jobs = pfsh._Jobs(print, lend_display)
        number = jobs.remember(unittest.mock.Mock(children={42: object()}))
        with unittest.mock.patch.object(jobs_module, '_terminal_fd', return_value=0), \
                unittest.mock.patch.object(jobs, 'foreground', side_effect=OSError):
            with self.assertRaises(OSError):
                jobs.wait(number, foreground=True)
        self.assertEqual(events, [True, 'restored'])
        self.assertIn(number, jobs.table)


class TestShellMode(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.env = dict(os.environ, HOME=str(self.home),
                        USERPROFILE=str(self.home), PYFORTH_TEST='sample')

    def pfsh(self, *args, source=''):
        return self.cli(*args, source=source, program=pfsh.__file__)

    def cli(self, *args, source='', program=pyforth.__file__):
        return subprocess.run(
            [sys.executable, program, *args], cwd=self.home,
            env=self.env, input=source, capture_output=True, text=True,
            timeout=10)

    def test_save_round_trip_in_both_launchers(self):
        for program in (pyforth.__file__, pfsh.__file__):
            with self.subTest(program=program):
                path = self.home / (Path(program).stem + '.fs')
                prefix = b'\\ keep this comment\r\n: unrelated 5 ;'
                path.write_bytes(prefix)
                answer = ': AnSwEr ( -- n )\n    [ 6 7 * ] literal\n;'
                result = self.cli(program=program, source=(
                    f'"./{path.name}" to save-file checkpoint\n'
                    ': square dup * ; : fourth square square ;\n'
                    'save-word SQUARE changed save-words save-words\n'
                    f'{answer}\n'
                    ': seven 7 ; immediate : lucky seven literal ;\n'
                    'save-words save-word answer\n'))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines(), [
                    f'Saved 1 word to {path}', 'fourth',
                    f'Saved 1 word to {path}', f'Saved 0 words to {path}',
                    f'Saved 3 words to {path}', f'Saved 0 words to {path}'])
                data = path.read_bytes()
                self.assertTrue(data.startswith(prefix))
                self.assertEqual(data.count(answer.encode()), 1)
                self.assertEqual(data.count(b': square'), 1)
                fresh = self.cli(program=program, source=(
                    f'save-file len . "./{path.name}" require '
                    '3 fourth . answer . lucky . unrelated . cr\n'))
                self.assertEqual(fresh.returncode, 0, fresh.stderr)
                self.assertEqual(fresh.stdout.split(), ['0', '81', '42', '7', '5'])

    def test_save_rejects_session_dependent_source(self):
        for launcher in (Forth, Shell):
            for source, error in [
                    ('hex : h 10 ; decimal', 'base'),
                    ('42 : k literal ;', 'stack'),
                    ('3 : k [ 2 * ] literal ;', 'stack'),
                    ('42 : k [ depth ] literal ;', 'stack'),
                    ('42 >r : k [ r@ ] literal ;', 'stack')]:
                with self.subTest(launcher=launcher, source=source):
                    path = self.home / 'test.fs'
                    vm = launcher()
                    vm.feed_line(f'"{path.as_posix()}" to save-file')
                    vm.feed_line(source)
                    pending = vm._changed_names()
                    with self.assertRaisesRegex(ValueError, error):
                        vm.feed_line('save-words')
                    self.assertEqual(vm._changed_names(), pending)
                    self.assertFalse(path.exists())

    def test_save_destination_lifetime(self):
        with contextlib.ExitStack() as ctx:
            ctx.callback(os.chdir, os.getcwd())
            ctx.enter_context(unittest.mock.patch.dict(os.environ, self.env))
            ctx.enter_context(contextlib.redirect_stdout(io.StringIO()))
            for launcher in (Forth, Shell):
                folder = self.home / launcher.__name__
                folder.mkdir()
                os.chdir(folder)
                vm = launcher()
                vm.feed_line(': a 1 ;')
                for command in ('save-word a', 'save-words'):
                    with self.assertRaisesRegex(ValueError, 'to save-file'):
                        vm.feed_line(command)
                    self.assertEqual(vm._changed_names(), ['a'])
                    self.assertEqual(list(folder.iterdir()), [])
                vm.feed_line('"./a.fs" to save-file save-words')
                os.chdir(self.home)
                vm.feed_line('checkpoint : b a ; save-words')
                self.assertIn(': b a ;', (folder / 'a.fs').read_text())
                self.assertFalse((self.home / 'a.fs').exists())
                other = self.home / (launcher.__name__ + '.fs')
                vm.feed_line(f': select-file "~/{other.name}" to save-file ;')
                vm.feed_line('checkpoint : c 3 ; select-file save-words')
                self.assertIn(': c 3 ;', other.read_text())
                self.assertNotIn(': c 3 ;', (folder / 'a.fs').read_text())

    def test_change_tracking_in_both_launchers(self):
        config = self.home / '.config' / 'pyforth'
        config.mkdir(parents=True)
        (config / 'pyforth.fs').write_text(': personal 1 ;\n', encoding='utf-8')
        (config / 'shell.fs').write_text(': private-shell 2 ;\n', encoding='utf-8')
        for program in (pyforth.__file__, pfsh.__file__):
            with self.subTest(program=program):
                result = self.cli(program=program, source=(
                    'changed personal . cr\n'
                    ': first 1 ; : second 2 ; : first 1 ; changed changed\n'
                    'checkpoint changed 8 . cr\n'
                    ': personal 1 ; marker undo : third 3 ; undo changed\n'
                    'checkpoint marker back : first 4 ; back changed 9 . cr\n'
                    'first second . . cr\n'))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.split(), [
                    '1', 'second', 'first', 'second', 'first', '8',
                    'personal', '9', '2', '1'])

    def test_named_definition_source_round_trip(self):
        definition = (": AnSwEr ( -- n )\n"
                      "    \\ compile this once\n"
                      "\n"
                      "    [ 6 7 * ] LiTeRaL\n"
                      ";")
        for program in (pyforth.__file__, pfsh.__file__):
            with self.subTest(program=program):
                capture = self.cli(program=program, source=(
                    definition + '\npy:\n'
                    'print(vm.lookup("answer").source_text)\n;py\n'))
                self.assertEqual(capture.returncode, 0, capture.stderr)
                self.assertEqual(capture.stdout, definition + '\n')
                (self.home / 'words.fs').write_text(capture.stdout, encoding='utf-8')
                reload = self.cli(program=program, source=(
                    '"./words.fs" require answer . cr\n'))
                self.assertEqual(reload.returncode, 0, reload.stderr)
                self.assertEqual(reload.stdout.strip(), '42')

    @unittest.skipUnless(os.name == 'posix', 'POSIX job examples')
    def test_job_guide(self):
        pages = json.loads((CONTENT / 'guides.json').read_text(encoding='utf-8'))
        page = next(p for p in pages if p['title'] == 'Background jobs and signals')
        source = '\n'.join(line for section in page['sections']
                           for line in section['code'])
        result = self.cli(program=pfsh.__file__, source=source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('[1]', result.stdout)
        self.assertTrue(result.stdout.endswith('0 \n0 \n'), result.stdout)

    @unittest.skipUnless(os.name == 'posix', 'POSIX process groups')
    def test_background_command(self):
        result = self.pfsh(source=(
            '$ echo "literal &"\n$ exit 7 &\n$! wait . $? . cr\njobs\n'))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r'^literal &\n\[1\] \d+\n7 7 \n$')

    @unittest.skipUnless(os.name == 'posix', 'POSIX process groups')
    def test_pipeline_group_and_last_exit(self):
        f = Shell()
        f.push([[sys.executable, '-c', 'print("x"*300000)'],
                [sys.executable, '-c',
                 'import sys; sys.exit(9 if len(sys.stdin.read())>300000 else 1)']])
        f.feed_line('pipe&')
        job = f.jobs.table[f.stack[-1]]
        self.assertNotEqual(job.group, os.getpgrp())
        f.feed_line('wait $?')
        self.assertEqual(f.stack, [9, 9])
        self.assertFalse(f.jobs.table)
        self.assertFalse(job.children)

    def test_managed_pipeline_status(self):
        shell = Shell()
        shell.status = 42
        children = [unittest.mock.Mock(pid=1, returncode=3),
                    unittest.mock.Mock(pid=2, returncode=7)]
        with unittest.mock.patch.object(subprocess, 'Popen', side_effect=children), \
                unittest.mock.patch.object(shell.jobs, 'foreground'):
            code = shell._run_stages([['first'], ['last']], 0, False, None)
        self.assertEqual((code, shell.status), (7, 7))

    @unittest.skipUnless(os.name == 'posix', 'POSIX process groups')
    def test_background_status_and_redirected_jobs(self):
        shell = Shell()
        shell.status = 42
        target = self.home / 'jobs.txt'
        with contextlib.redirect_stdout(io.StringIO()):
            shell.feed_line('$ exit 6 &')
            shell.feed_line('$! $?')
            self.assertEqual(shell.stack, [1, 0])
            shell.jobs.table[1].update(block=True)
            shell.feed_line(f'$ jobs > "{target}"')
        self.assertIn('[1] Done (6)', target.read_text())
        shell.feed_line('$ wait %1')
        self.assertEqual(shell.status, 6)
        self.assertFalse(shell.jobs.table)

    def test_child_refresh_before_input(self):
        shell = Shell()
        shell._reading = True
        with unittest.mock.patch.object(shell.jobs, 'refresh') as refresh:
            def read():
                refresh.assert_called_once_with()
                return ''

            with unittest.mock.patch.object(Forth, '_read_line_input',
                                            side_effect=read) as read_line:
                shell._read_line_input()
            read_line.assert_called_once_with()
        self.assertTrue(shell._reading)

    def test_child_notification_guard(self):
        shell = Shell()
        notify = shell._child_changed

        def refresh():
            self.assertFalse(shell._reading)
            notify()

        with unittest.mock.patch.object(shell.jobs, 'refresh',
                                        side_effect=refresh) as update:
            notify()
            update.assert_not_called()
            shell._reading = True
            notify()
            update.assert_called_once_with()
            self.assertTrue(shell._reading)

    def test_child_refresh_failure_restores_reading(self):
        shell = Shell()
        shell._reading = True
        with unittest.mock.patch.object(shell.jobs, 'refresh',
                                        side_effect=OSError('refresh failed')):
            with self.assertRaisesRegex(OSError, 'refresh failed'):
                shell._child_changed()
        self.assertTrue(shell._reading)

    @unittest.skipUnless(os.name == 'posix', 'POSIX child notifications')
    def test_child_handler_restored_on_repl_exit(self):
        shell = Shell()
        previous = object()
        for error in (None, KeyboardInterrupt):
            with self.subTest(error=error), unittest.mock.patch.object(
                    signal, 'signal', return_value=previous) as install:
                with unittest.mock.patch.object(Forth, 'repl', side_effect=error):
                    if error:
                        with self.assertRaises(error):
                            shell.repl()
                    else:
                        shell.repl()
                self.assertEqual(install.call_args_list, [
                    unittest.mock.call(signal.SIGCHLD, shell._child_changed),
                    unittest.mock.call(signal.SIGCHLD, previous),
                ])

    @unittest.skipUnless(os.name == 'posix', 'POSIX process groups')
    def test_job_controls(self):
        result = self.pfsh(source=(
            'py:\nimport sys\n'
            'push([[sys.executable, "-c", "import time; time.sleep(30)"]] * 2)\n'
            ';py\npipe& dup "STOP" signal dup wait . cr jobs\n'
            'dup bg jobs dup kill wait . cr jobs\n'))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('[1] Stopped ', result.stdout)
        self.assertIn('[1] Running ', result.stdout)
        self.assertTrue(result.stdout.endswith('-15 \n'), result.stdout)

    @unittest.skipUnless(os.name == 'posix', 'POSIX process groups')
    def test_completed_job_and_invalid_ids(self):
        f = Shell()
        f.push([sys.executable, '-c', 'raise SystemExit(4)'])
        f.feed_line('spawn')
        job = f.jobs.table[1]
        job.update(block=True)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            f.feed_line('jobs')
        self.assertIn('[1] Done (4)', out.getvalue())
        with self.assertRaises(ValueError):
            f.jobs.send(1, 'TERM')
        f.feed_line('fg $?')
        self.assertEqual(f.stack, [4, 4])
        with unittest.mock.patch.object(os, 'killpg') as send:
            for bad in (0, -1, 1, True, '1', os.getpid()):
                with self.assertRaises(ValueError):
                    f.jobs.send(bad, 'INT')
            with self.assertRaises(ValueError):
                f.jobs.send(2, 'NOTASIGNAL')
            send.assert_not_called()

    @unittest.skipUnless(os.name == 'posix', 'POSIX process groups')
    def test_exit_hangs_up_stopped_jobs(self):
        f = Shell()
        f.push([sys.executable, '-c', 'import time; time.sleep(10)'])
        f.feed_line('spawn dup "SIGSTOP" signal dup wait drop')
        f.jobs.close()
        f.feed_line('wait')
        self.assertEqual(f.stack, [-1])

    @unittest.skipUnless(os.name == 'posix', 'POSIX controlling terminal')
    def test_terminal_job_control(self):
        import fcntl
        import pty
        import select
        import struct
        import termios
        import time

        # Establish a separate controlling terminal in a fresh interpreter.
        setup = ('import os,fcntl,termios,sys,signal; os.setsid(); '
                 'signal.signal(signal.SIGINT, signal.SIG_IGN); '
                 'fcntl.ioctl(0, termios.TIOCSCTTY, 0); '
                 'os.execv(sys.executable, [sys.executable] + sys.argv[1:])')
        # Let the PTY dimensions take precedence over inherited shell hints.
        self.env.pop("LINES", None)
        self.env.pop("COLUMNS", None)
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        try:
            # A fresh Linux PTY can report 0x0 on Python 3.9. Start with
            # a real display size before the editor resizes it to 32 rows.
            fcntl.ioctl(slave, termios.TIOCSWINSZ,
                        struct.pack("HHHH", 24, 80, 0, 0))
            proc = subprocess.Popen(
                [sys.executable, '-c', setup, pfsh.__file__],
                stdin=slave, stdout=slave, stderr=slave, env=self.env,
                cwd=self.home)
        finally:
            os.close(slave)

        def receive(marker=b'pfsh> ', *, after=None):
            buf = b''
            deadline = time.monotonic() + 6
            # libedit can redraw the prompt while completing or recalling
            # input. Wait for the prompt following the command's output.
            while marker not in (buf.partition(after)[2] if after else buf):
                remaining = max(0, deadline - time.monotonic())
                self.assertTrue(select.select([master], [], [], remaining)[0],
                                buf[-500:])
                data = os.read(master, 4096)
                self.assertTrue(data, buf[-500:])
                buf += data
            return buf

        try:
            receive()
            if pyforth.readline is not None:
                os.write(master, b': completion-demo 817 ;\n')
                receive()
                os.write(master, b'completion-dem\t . cr\n')
                receive(after=b'817 \r\n')
                os.write(master, b'\x1b[A\n')
                receive(after=b'817 \r\n')
            # Simulate an editor resetting margins and resizing the display.
            (self.home / 'editor.py').write_text(
                'import fcntl, struct, termios\n'
                'fcntl.ioctl(1, termios.TIOCSWINSZ, struct.pack("HHHH", 32, 80, 0, 0))\n'
                'print("\\033[1;32rEDITOR", end="")\n')
            os.write(master, b'$ "' + os.fsencode(sys.executable) + b'" editor.py\n')
            output = receive()
            before, after = output.split(b'EDITOR')
            self.assertIn(b'\x1b[r', before)
            self.assertIn(b'\x1b[1;31r', after)
            self.assertIn(b'\x1b[32;1H\x1b[7m', after)
            os.write(master, b'printf blue | tr a-z A-Z\n')
            self.assertIn(b'BLUE', receive())
            os.write(master, b': printf 73 ; printf . cr\n')
            self.assertIn(b'73 \r\n', receive())
            os.write(master, b'$ printf explicit | tr a-z A-Z\n')
            self.assertIn(b'EXPLICIT', receive())
            # Synchronize on the child's actual foreground ownership, not
            # the PTY master's platform-dependent tcgetpgrp behavior.
            (self.home / 'reader.py').write_text(
                'import os, time\n'
                'print("READY", flush=True)\n'
                'for i in range(600):\n'
                '    if os.tcgetpgrp(0) == os.getpgrp():\n'
                '        print("ACTIVE", flush=True)\n'
                '    time.sleep(.02)\n')
            os.write(master, b'$$ exec "' + os.fsencode(sys.executable) +
                     b'" reader.py\n')
            receive(b'READY\r\n')
            os.write(master, b'\x1a')
            self.assertIn(b'[1] Stopped', receive())
            os.write(master, b'1 bg jobs\n')
            self.assertIn(b'[1] Running', receive())
            os.write(master, b'1 fg . cr\n')
            receive(b'ACTIVE\r\n')
            os.write(master, b'\x03')
            resumed = receive()
            self.assertIn(b'-2 ', resumed)
            self.assertIn(b'\x1b[1;31r', resumed)
            os.write(master, b'42 . cr\n')
            self.assertIn(b'42 \r\n', receive())
            os.write(master, b'bye\n')
            # Drain terminal teardown output before waiting on macOS.
            deadline = time.monotonic() + 5
            while proc.poll() is None and time.monotonic() < deadline:
                if select.select([master], [], [], .1)[0]:
                    try:
                        if not os.read(master, 4096):
                            break
                    except OSError as err:
                        if err.errno != errno.EIO:
                            raise
                        break
            self.assertEqual(proc.wait(timeout=2), 0)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()

    @unittest.skipUnless(os.name == 'posix', 'POSIX signals')
    def test_foreground_resumes_only_stopped_jobs(self):
        jobs = pfsh._Jobs(print, contextlib.nullcontext)
        job = unittest.mock.Mock()
        job.stopped = {}
        with unittest.mock.patch.object(jobs_module, '_foreground',
                                        return_value=contextlib.nullcontext()):
            jobs.foreground(job, 0)
            job.send.assert_not_called()
            job.stopped = {42: pyforth.signal.SIGTTIN}
            jobs.foreground(job, 0)
            job.send.assert_called_once_with(pyforth.signal.SIGCONT)

    def test_bundled_script_from_another_directory(self):
        result = self.cli('--script', str(ROOT / 'examples' / 'core.fs'))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('base-to', result.stdout)

    @unittest.skipUnless(os.name == 'posix', 'POSIX example programs')
    def test_shell_reference_examples(self):
        lines = (CONTENT / 'word-examples.txt').read_text(encoding='utf-8')
        examples = dict(line.split('|', 1) for line in lines.splitlines())
        for word in pfsh.SHELL_DOCS:
            with self.subTest(word=word):
                result = self.cli('--no-repl', '-e', examples[word],
                                  program=pfsh.__file__)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_cli_selects_shell_tests(self):
        result = self.cli('--test', '-v', '-k', 'test_shell_library_is_forth')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('test_shell_library_is_forth', result.stderr)
        self.assertIn('Ran 1 test', result.stderr)

    def test_pfsh_test_selector(self):
        result = self.pfsh('--test',
                          'TestShellMode.test_shell_library_is_forth')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Ran 1 test', result.stderr)

    def test_entry_points_and_arguments(self):
        config = self.home / '.config' / 'pyforth'
        config.mkdir(parents=True)
        (config / 'pyforth.fs').write_text(
            '[undefined] cd assert 12 value before-shell')
        (config / 'shell.fs').write_text(
            '[defined] cd assert : after-shell before-shell 1 + ;')
        script = self.home / 'example.fs'
        script.write_text('after-shell . 1 arg type cr\n$ echo ready\n')
        for program in (pyforth.__file__, pfsh.__file__):
            result = self.cli('--shell', program=program)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('unknown option --shell', result.stderr)
        result = self.cli('--script', str(script), '--shell', program=pfsh.__file__)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '13 --shell\nready\n')
        result = self.cli('--', '--shell', source='[defined] cd . 1 arg type')
        self.assertEqual(result.stdout, 'False --shell\n', result.stderr)

    def test_shell_vocabulary_is_isolated(self):
        core = Forth()
        shell = Shell()
        for vm in (core, shell):
            vm.load_file(MODULAR / 'pyforth.fs')
        plain = set(core._all_word_names())
        extended = set(shell._all_word_names())
        self.assertIn(f"PFSH adds {len(extended - plain)} words", Shell.cli_notes)
        self.assertEqual(plain | set(pfsh.SHELL_DOCS), extended)
        self.assertEqual(extended - plain, set(pfsh.SHELL_DOCS))
        self.assertTrue({'sh', 'sh?', 'sh>', '$?', 'system', 'cwd'} <= plain)
        self.assertNotIn('_pipeline', core._py_namespace())
        self.assertFalse(hasattr(core, 'jobs'))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            shell.feed_line('words-in shell')
        self.assertEqual(out.getvalue().split(), sorted(pfsh.SHELL_DOCS))
        for name, description in pfsh.SHELL_DOCS.items():
            with contextlib.redirect_stdout(io.StringIO()) as out:
                shell.feed_line('help ' + name)
            self.assertEqual(out.getvalue(), f'{name}: {description}\n')
        with contextlib.redirect_stdout(io.StringIO()) as out:
            shell.feed_line(': cd 17 ; help cd')
        self.assertEqual(out.getvalue(), ': cd 17 ;\n')

    def test_shell_help_survives_personal_redefinition(self):
        config = self.home / '.config' / 'pyforth'
        config.mkdir(parents=True)
        (config / 'shell.fs').write_text(
            'synonym old-cd cd : cd 17 ; : pwd 42 ;\n', encoding='utf-8')
        result = self.pfsh(source='help old-cd help cd help pwd\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            'cd: ' + pfsh.SHELL_DOCS['cd'], ': cd 17 ;', ': pwd 42 ;'])

    def test_command_session_errors_and_status(self):
        self.assertEqual(pfsh._exit_status(-15), 143)
        self.assertEqual(pfsh._exit_status(7), 7)
        config = self.home / '.config' / 'pyforth'
        config.mkdir(parents=True)
        (config / 'pyforth.fs').write_text('unknown-startup-word\n', encoding='utf-8')
        for result, prefix in ((self.cli('--no-repl'), 'Error: '),
                               (self.pfsh('-c', 'echo unused'), 'pfsh: ')):
            self.assertEqual(result.returncode, 1)
            self.assertTrue(result.stderr.startswith(prefix), result.stderr)
            self.assertIn('unknown-startup-word', result.stderr)
            self.assertEqual(result.stdout, '')

    def test_lend_display_restores_resized_terminal_on_error(self):
        vm = Forth()
        vm.status_enabled = True
        vm._bar_row = 24
        with unittest.mock.patch.object(sys, 'stdout') as output, \
                unittest.mock.patch.object(terminal_module, 'term_rows_cols',
                                           side_effect=[(24, 80), (32, 80)]):
            output.isatty.return_value = True
            with vm.lend_display(False):
                self.assertEqual(vm._bar_row, 24)
            output.write.assert_not_called()
            with self.assertRaises(KeyboardInterrupt):
                with vm.lend_display():
                    self.assertIsNone(vm._bar_row)
                    raise KeyboardInterrupt
            self.assertEqual(vm._bar_row, 32)
            self.assertIn('\033[1;31r', output.write.call_args.args[0])

    def test_expression_cleanup_and_recovery(self):
        vm = Shell()
        vm.feed_line(': twice dup + ; 7 8 >r')
        vm.new_name = 'outer'
        saved = vm.stack, vm.rstack, vm.loops, vm.locals
        for source in ('drop', '1 >r 2', ': incomplete [ 42'):
            with self.subTest(source=source):
                with self.assertRaisesRegex(ValueError, 'Forth expression:'):
                    vm._forth_expression(source)
                self.assertEqual(vm._forth_expression('21 twice'), '42')
                for original, current in zip(saved, (vm.stack, vm.rstack,
                                                      vm.loops, vm.locals)):
                    self.assertIs(original, current)
                self.assertEqual((vm.stack, vm.rstack, vm.new_name), ([7], [8], 'outer'))
        vm.feed_line('r> +')
        self.assertEqual(vm.stack, [15])

    def test_shell_instances_keep_separate_bindings(self):
        first, second = Shell(), Shell()
        self.assertIsNot(first.lookup('cd'), second.lookup('cd'))
        first.feed_line(': cd 17 ;')
        with contextlib.redirect_stdout(io.StringIO()) as out:
            second.feed_line('help cd')
        self.assertEqual(out.getvalue(), 'cd: ' + pfsh.SHELL_DOCS['cd'] + '\n')
        with self.assertRaisesRegex(NameError, 'Unknown category: shell'):
            Forth().feed_line('words-in shell')

    def test_word_metadata_and_categories_are_local(self):
        first, second = Shell(), Shell()
        for name in ('prompt', 'save-file', 'dup'):
            word = first.lookup(name)
            self.assertIsInstance(word, pyforth.Word)
            self.assertEqual(word.origin, 'core')
            self.assertEqual(word.doc, pyforth.CORE_VOCABULARY[name].doc)
        for name, doc in pfsh.SHELL_DOCS.items():
            word = first.lookup(name)
            self.assertEqual((word.origin, word.doc), ('shell', doc))

        first.lookup('dup').doc = 'Local help'
        first.word_groups['output'] = ('dup',)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            first.feed_line('help dup words-in output')
        self.assertEqual(out.getvalue(), 'dup: Local help\ndup\n')
        core = Forth()
        for vm in (second, core):
            self.assertEqual(vm.lookup('dup').doc, pyforth.DOCS['dup'])
            self.assertNotIn('dup', vm.word_groups['output'])
        self.assertNotIn('shell', core.word_groups)

    def test_extension_program_name(self):
        class Example(Forth):
            program = 'example'

        with contextlib.redirect_stdout(io.StringIO()) as out:
            pyforth.main(Example, arguments=['--version'])
            pyforth.main(Example, arguments=['--help'])
        self.assertTrue(out.getvalue().startswith(
            f'example {pyforth.VERSION}\nUsage: example.py '))

    def test_launcher_help_and_version(self):
        for program in (pyforth.__file__, pfsh.__file__):
            with self.subTest(program=program):
                version = self.cli('--version', program=program)
                self.assertEqual(version.returncode, 0, version.stderr)
                self.assertEqual(version.stdout.strip(),
                                 f'{Path(program).stem} {pyforth.VERSION}')
                help_text = self.cli('--help', program=program)
                self.assertEqual(help_text.returncode, 0, help_text.stderr)
                self.assertTrue(help_text.stdout.startswith(
                    f'Usage: {Path(program).name} '))
                self.assertEqual('shell.fs' in help_text.stdout,
                                 program == pfsh.__file__)

    def test_adjacent_shell_library_protection(self):
        for name in ('pyforth.py', 'pfsh.py', 'pyforth.fs', 'stdlib.fs', 'shell.fs'):
            shutil.copyfile(MODULAR / name, self.home / name)
        for directory in ('forth', 'shell'):
            shutil.copytree(MODULAR / directory, self.home / directory)
        library = self.home / 'shell.fs'
        original = library.read_bytes()
        # Run the protected case first so both start with the original file.
        for name in ('pfsh.py', 'pyforth.py'):
            with self.subTest(program=name):
                result = self.cli(program=self.home / name, source=(
                    '"./shell.fs" to save-file checkpoint\n'
                    ': sample 1 ; save-words\n'))
                data = library.read_bytes()
                if name == 'pfsh.py':
                    self.assertIn('Cannot save to startup configuration', result.stderr)
                    self.assertEqual(data, original)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertTrue(data.startswith(original))
                    self.assertIn(b': sample 1 ;', data[len(original):])

    def test_standalone_interpreter(self):
        path = self.home / 'pyforth.py'
        shutil.copyfile(pyforth.__file__, path)
        shutil.copytree(MODULAR / 'forth', self.home / 'forth')
        shutil.copyfile(MODULAR / 'pyforth.fs', self.home / 'pyforth.fs')
        shutil.copyfile(MODULAR / 'stdlib.fs', self.home / 'stdlib.fs')
        result = self.cli('-e', '2 3 + . [defined] cd .', program=path)
        self.assertEqual(result.stdout, '5 False \n', result.stderr)
        result = self.cli('--shell', program=path)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unknown option --shell', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def test_shell_library_is_forth(self):
        source = (MODULAR / 'shell.fs').read_text()
        for token in ('py:', ';py', 'py-call', 'py-eval'):
            self.assertNotIn(token, source.lower())
        with self.assertRaisesRegex(pyforth.ForthThrow, 'pfsh'):
            Forth().load_file(MODULAR / 'shell.fs')
        with unittest.mock.patch.object(Forth, '_eval',
                                        side_effect=AssertionError):
            shell = Shell()
            shell.feed_line('dirs len pid')
            self.assertEqual(shell.stack, [1, os.getpid()])
            self.assertEqual(shell._kind('run'), 'user')
            self.assertEqual(shell._kind('pipe'), 'builtin')

    def test_process_words_are_optional(self):
        f = Forth()
        for name in ('run', 'capture', 'pipe', 'pipe>'):
            self.assertFalse(f._word_defined(name))
        result = self.pfsh('-e', '[defined] run [defined] pipe> .s')
        self.assertEqual(result.stdout.strip(), '<2> True True', result.stderr)

    @unittest.skipUnless(os.name == 'posix', 'POSIX printf and tr')
    def test_native_pipeline_guide(self):
        pages = json.loads((CONTENT / 'guides.json').read_text(encoding='utf-8'))
        page = next(p for p in pages
                    if p['title'] == 'Direct execution and native pipelines')
        source = '\n'.join(line for section in page['sections']
                           for line in section['code'])
        result = self.cli(program=pfsh.__file__, source=source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'one argument\n0 \n0 $HOME *\n'
                         'HELLO WORLD\n0 \n0 HELLO WORLD\n0 \n')

    def test_literal_arguments_and_capture(self):
        f = Shell()
        args = ['', 'a b', '$HOME', '*', ';', '|', 'a"b', 'π']
        code = ('import sys; sys.stdout.buffer.write('
                '("|".join(sys.argv[1:]) + "\\n\\n").encode()); sys.exit(7)')
        f.push([sys.executable, '-c', code, *args])
        f.feed_line('capture $?')
        self.assertEqual(f.stack, ['|'.join(args) + '\n\n', 7, 7])

    def test_run_and_pipe_inherit_stdout(self):
        # Use the running Python executable even if it is not on PATH.
        command = '[] "__import__(\'sys\').executable" py-eval append "-c" append '
        emit = command + '"print(42)" append'
        read = command + '"import sys; print(int(sys.stdin.read())+1)" append'
        result = self.pfsh(source=(
            emit + ' run . cr\n[] ' + emit + ' append ' + read +
            ' append pipe . $? . cr\n'))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '42\n0 \n43\n0 0 \n')

    def test_capture_keeps_stderr_separate(self):
        result = self.pfsh(source=(
            '[] "__import__(\'sys\').executable" py-eval append "-c" append '
            '"import sys; print(55, file=sys.stderr); sys.exit(9)" append '
            'capture . len . $? . cr\n'))
        self.assertEqual(result.stdout, '9 0 9 \n')
        self.assertEqual(result.stderr, '55\n')

    def test_large_native_pipeline(self):
        # Use a timeout so a wait-before-read regression cannot hang CI.
        result = self.pfsh(source="""py:
import sys
def stage(code):
    return [sys.executable, '-c', 'import sys; ' + code]
push([stage("print('a'*300000); sys.exit(3)"),
      stage("print(sys.stdin.read().upper().strip())"),
      stage("print(sys.stdin.read().strip()); sys.exit(6)")])
;py
pipe> . dup 0 get . strip len . $? . cr
""")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '6 A 300000 6 \n')

    def test_validate_before_spawn(self):
        f = Shell()
        with unittest.mock.patch.object(subprocess, 'Popen') as spawn:
            for stages in ([], 'echo', ['echo'], [[]], [['']], [['a', 1]],
                           [['a'], ['b', 'bad\0arg']]):
                f.push(stages)
                with self.assertRaises(ValueError):
                    f.feed_line('pipe>')
            spawn.assert_not_called()

    def test_launch_failure_reaps_producer(self):
        f = Shell()
        children = []
        popen = subprocess.Popen

        def launch(*args, **kwargs):
            child = popen(*args, **kwargs)
            children.append(child)
            return child

        f.push([[sys.executable, '-c', 'import time; time.sleep(10)'],
                [str(self.home / 'nonexistent')]])
        with unittest.mock.patch.object(subprocess, 'Popen', launch):
            with self.assertRaises(FileNotFoundError):
                f.feed_line('pipe')
        self.assertEqual(f.status, 127)
        self.assertEqual(len(children), 1)
        self.assertIsNotNone(children[0].returncode)
        self.assertTrue(children[0].stdout.closed)

    def test_directory_stack(self):
        (self.home / 'a').mkdir()
        (self.home / 'b').mkdir()
        result = self.pfsh(source=(
            '"a" pushd "../b" pushd dirs . cr\n'
            'popd pwd popd pwd dirs len . cr\n'))
        self.assertEqual(result.returncode, 0, result.stderr)
        paths = [str(self.home / name) for name in ('b', 'a', '.')]
        self.assertEqual(result.stdout.splitlines(),
                         [repr(paths) + ' ', *paths[1:], '1 '])

    def test_failed_directory_changes_preserve_stack(self):
        f = Shell()
        with contextlib.ExitStack() as ctx:
            ctx.callback(os.chdir, os.getcwd())
            ctx.enter_context(unittest.mock.patch.dict(os.environ))
            old = self.home / 'old'
            old.mkdir()
            os.chdir(old)
            with self.assertRaises(IndexError):
                f.feed_line('popd')
            with self.assertRaises(OSError):
                f.feed_line('"missing" pushd')
            f.feed_line('".." pushd')
            old.rmdir()
            with self.assertRaises(OSError):
                f.feed_line('popd')
            f.feed_line('dirs')
            self.assertEqual(f.pop(), [str(self.home), str(old)])
            old.mkdir()
            f.feed_line('popd')
            self.assertEqual(Path.cwd(), old)

    def test_shared_prompt_startup(self):
        config = self.home / '.config'
        (config / 'pyforth').mkdir(parents=True)
        (config / 'pyforth' / 'pyforth.fs').write_text('"shared> " to prompt')
        for program in (pyforth.__file__, pfsh.__file__):
            result = self.cli('-e', 'prompt type', program=program)
            self.assertEqual(result.stdout.strip(), 'shared>', result.stderr)
        (config / 'pyforth/shell.fs').write_text('"custom> " to prompt')
        self.assertEqual(self.pfsh('-e', 'prompt type').stdout.strip(), 'custom>')
        self.assertEqual(self.cli('-e', 'prompt type').stdout.strip(), 'shared>')

    def test_shortcwd_prompt(self):
        home = self.home
        sibling = home.with_name(home.name + '-other')
        with unittest.mock.patch.object(Path, 'home', return_value=home):
            for f in (Forth(), Shell()):
                f.feed_line('"{shortcwd} | {cwd}" to prompt')
                for path, expected in ((home, '~'),
                                       (home / 'work' / 'repo', str(Path('~') / 'work' / 'repo')),
                                       (sibling, str(sibling)),
                                       (home.parent, str(home.parent))):
                    with unittest.mock.patch('os.getcwd', return_value=str(path)):
                        self.assertEqual(f._prompt_str(), f'{expected} | {path}')
                with unittest.mock.patch('os.getcwd', side_effect=OSError):
                    self.assertEqual(f._prompt_str(), '? | ?')

    def test_braced_completion_at_cursor(self):
        """Keep an argument prefix and ignore operators after the cursor."""
        shell = Shell()
        with unittest.mock.patch.object(session_module, 'readline') as reader, \
                unittest.mock.patch.dict(os.environ, clear=True,
                                         PFSH_STEP_ZERO='sample'):
            before = '$ echo '
            text = 'value=${PFSH_STEP_'
            reader.get_line_buffer.return_value = before + text + ' | git log'
            reader.get_begidx.return_value = len(before)
            self.assertEqual(shell._completion_options(text),
                             ['value=${PFSH_STEP_ZERO}'])

    @unittest.skipUnless(os.name == 'posix', 'POSIX job control')
    def test_job_completion_after_signal(self):
        """Sort jobs numerically and preserve the typed percent sign."""
        shell = Shell()
        shell.jobs.table.update(dict.fromkeys([12, 2, 1]))
        with unittest.mock.patch.object(session_module, 'readline') as reader:
            before = '$ true && kill -TERM '
            reader.get_begidx.return_value = len(before)
            for text, expected in [('', ['1 ', '2 ', '12 ']),
                                   ('%1', ['%1 ', '%12 ']), ('2', ['2 '])]:
                reader.get_line_buffer.return_value = before + text
                self.assertEqual(shell._completion_options(text), expected)

    def test_completion_prompt_width(self):
        """Keep ANSI out of libedit and mark only styling on GNU readline."""
        shell = Shell()
        colored = '\033[1;32mhost\033[0m \033[97mpfsh> \033[0m'
        mock = unittest.mock
        with contextlib.ExitStack() as stack:
            patch = stack.enter_context
            editor = patch(mock.patch.object(terminal_module, 'readline'))
            patch(mock.patch.object(sys.stdin, 'isatty', return_value=True))
            patch(mock.patch.object(sys.stdout, 'isatty', return_value=True))
            render = patch(mock.patch.object(shell, '_prompt_str'))
            output = patch(mock.patch.object(shell, '_out'))
            read = patch(mock.patch('builtins.input', return_value='words'))
            editor.__doc__ = 'libedit readline'
            render.return_value = colored
            self.assertEqual(shell._read_line_input(), 'words')
            read.assert_called_once_with('pfsh> ')
            output.assert_called_once_with('\033[1;32mhost\033[0m\n')
            output.reset_mock()
            render.return_value = 'host pfsh> '
            shell._read_line_input()
            read.assert_called_with('host pfsh> ')
            output.assert_not_called()
            editor.__doc__ = 'GNU readline'
            render.return_value = colored
            shell._read_line_input()
            read.assert_called_with('\001\033[1;32m\002host\001\033[0m\002 '
                                    '\001\033[97m\002pfsh> \001\033[0m\002')
            output.assert_not_called()

    def test_prompt_template(self):
        for f, default in ((Forth(), '=> '), (Shell(), 'pfsh> ')):
            if isinstance(f, Shell):
                with unittest.mock.patch.dict(os.environ, NO_COLOR='1'):
                    self.assertTrue(f._prompt_str().endswith(' [0] pfsh> '))
            else:
                self.assertEqual(f._prompt_str(), default)
            f.feed_line('42 "{cwd} {depth} {status} {other}> " to prompt')
            f.status = 7
            self.assertEqual(f._prompt_str(), f'{os.getcwd()} 1 7 {{other}}> ')
            self.assertEqual(f.stack, [42])
            f.feed_line(': sample')
            self.assertEqual(f._prompt_str(), '.. ')

    @unittest.skipUnless(os.name == 'posix', 'POSIX path syntax')
    def test_tab_completion(self):
        f = Shell()
        exe = self.home / 'test-command'
        exe.touch(mode=0o700)
        (self.home / 'test-data').touch()
        (self.home / 'two words').touch()
        (self.home / 'folder').mkdir()
        with contextlib.ExitStack() as ctx:
            ctx.callback(os.chdir, os.getcwd())
            os.chdir(self.home)
            ctx.enter_context(unittest.mock.patch.dict(os.environ, PATH='.'))
            reader = ctx.enter_context(unittest.mock.patch.object(
                session_module, 'readline'))

            def complete(before, text):
                reader.get_line_buffer.return_value = before + text
                reader.get_begidx.return_value = len(before)
                return f._completer(text, 0)

            self.assertEqual(complete('', 'PUSH'), 'pushd ')
            self.assertEqual(complete('$ ', 'test-'), 'test-command ')
            self.assertIsNone(f._completer('test-', 1))
            self.assertEqual(complete('$ cat x | ', 'test-'), 'test-command ')
            self.assertEqual(complete('$ cat ', 'two'), "'two words' ")
            self.assertEqual(complete('"two ', 'wo'), 'words" ')
            self.assertEqual(complete('', '"fol'), '"folder/')
            self.assertEqual(complete('', '/mod'), '/mod ')

    @unittest.skipIf(pyforth.readline is None, 'requires readline')
    def test_history_round_trip(self):
        # Isolate the process-global readline buffer and exit callbacks.
        code = """
import pfsh
f = pfsh.Shell()
f._setup_readline()
f.feed_line('history .')
pfsh.readline.add_history('42 2 /')
"""
        self.env['XDG_STATE_HOME'] = str(self.home)
        for expected in ('[]', "['42 2 /']"):
            run = subprocess.run([sys.executable, '-c', code], cwd=ROOT,
                                 env=self.env, capture_output=True,
                                 text=True, timeout=10)
            self.assertEqual(run.stdout.strip(), expected, run.stderr)
        folder = self.home / 'pyforth'
        files = list(folder.glob('history*'))
        self.assertEqual(len(files), 1)
        path = files[0]
        self.assertIn(path.name, ('history', 'history.gnu'))
        self.assertTrue(path.is_file())
        if os.name == 'posix':
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_gnu_history_import(self):
        """Seed GNU history once from decoded libedit entries."""
        mock = unittest.mock
        old, new = mock.Mock(), mock.Mock()
        old.get_current_history_length.side_effect = [1, 2]
        old.get_history_item.return_value = '42 2 /'
        history = str(self.home / 'history')
        Path(history).write_bytes(b'_HiStOrY_V2_\n')
        with mock.patch.object(terminal_module, '_libedit_history', old), \
                mock.patch.object(terminal_module, 'readline', new), \
                mock.patch.object(terminal_module, '_history_paths',
                                  return_value=(history, 'legacy')):
            target = terminal_module._load_history()
            self.assertEqual(target, history + '.gnu')
            old.get_history_item.assert_called_once_with(2)
            Path(target).touch()
            self.assertEqual(terminal_module._load_history(), target)
            old.read_history_file.assert_called_once_with(history)
            new.add_history.assert_called_once_with('42 2 /')
            new.read_history_file.assert_called_once_with(target)

    def test_opt_in_and_startup_order(self):
        config = self.home / '.config'
        (config / 'pyforth').mkdir(parents=True)
        (config / 'pyforth' / 'pyforth.fs').write_text('10 value seed')
        (config / 'pyforth/shell.fs').write_text(
            ': local-word seed 2 + ; [defined] glob assert')
        check = '[defined] cd [defined] local-word .s'
        normal = self.cli('-e', check)
        self.assertEqual(normal.stdout.strip(), '<2> False False', normal.stderr)
        shell = self.pfsh('-e', 'local-word ' + check)
        self.assertEqual(shell.stdout.strip(), '<3> 12 True True', shell.stderr)
        self.assertNotEqual(self.cli('-e', '$ echo disabled').returncode, 0)
        self.assertNotIn('--shell', self.cli('--help').stdout)

    def test_status_stack_and_hex(self):
        result = self.pfsh('-e', '42', '-e', '$$ exit 7',
                          source='$? $ff .s cr\n  $ echo hello\n$? . cr\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(),
                         ['<3> 42 7 255 ', 'hello', '0 '])

    def test_directory_and_glob(self):
        directory = self.home / 'two words'
        directory.mkdir()
        for name in ('b.fs', 'a.fs', 'other.txt'):
            (directory / name).touch()
        result = self.pfsh(source=(
            '"~/two words" cd pwd\n'
            '"*.fs" glob . cr "*.missing" glob . cr\n'
            'env "PWD" get cwd == . cr\n'
            '$ echo child\n'))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(),
                         [str(directory), "['a.fs', 'b.fs'] ", '[] ',
                          'True ', 'child'])

    def test_env_snapshot_and_which(self):
        f = Shell()
        with unittest.mock.patch.dict(os.environ, PYFORTH_TEST='sample'):
            f.feed_line('env "changed" "PYFORTH_TEST" set drop')
            self.assertEqual(os.environ['PYFORTH_TEST'], 'sample')
        f.push(sys.executable)
        f.feed_line('which "pyforth-missing-92ac74" which')
        self.assertEqual(Path(f.stack[0]).resolve(), Path(sys.executable).resolve())
        self.assertEqual(f.stack[1], '')

    def test_prefix_only_on_top_level_lines(self):
        f = Shell()
        with unittest.mock.patch.object(f, '_shell') as run:
            f.feed_line('  $$\techo "a b" | cat > out\n')
            run.assert_called_once_with('echo "a b" | cat > out')
            run.reset_mock()
            for line in (': never', '$ echo nope', ';', 'false if',
                         '$ echo nope', 'then', 'py:', 's = """',
                         '$ echo nope', '"""', ';py', '$   '):
                f.feed_line(line)
            run.assert_not_called()

    @unittest.skipUnless(os.name == 'posix', 'POSIX shell syntax')
    def test_script_pipeline_and_child_directory(self):
        script = self.home / 'task.fs'
        script.write_text('$ printf "a b" | tr a-z A-Z > result\n'
                          '$$ cd /\npwd\n$ cd /\n$ pwd\n')
        result = self.cli('--script', str(script), program=pfsh.__file__)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [str(self.home), '/'])
        self.assertEqual((self.home / 'result').read_text(), 'A B')

    @unittest.skipUnless(os.name == 'posix', 'POSIX routing')
    def test_command_routes(self):
        f = Shell()
        f.push(42)
        with unittest.mock.patch.object(f, '_pipeline') as direct, \
                unittest.mock.patch.object(f, '_shell') as child:
            f.feed_line(r'''$ tool "one two" '' a\ b 'x|y' \*''')
            direct.assert_called_once_with(
                [['tool', 'one two', '', 'a b', 'x|y', '*']], False, False,
                redirects=None, environments=None)
            for cmd in ('eval true', 'echo `pwd`'):
                f.feed_line('$ ' + cmd)
                child.assert_called_with(cmd)
            f.feed_line('$$ cd /')
            child.assert_called_with('cd /')
            direct.assert_called_once()
        self.assertEqual(f.stack, [42])

    @unittest.skipUnless(os.name == 'posix', 'POSIX routing')
    def test_session_environment(self):
        result = self.pfsh(source="""
$ export PYFORTH_TEST="one two" COPY=ok
$ printenv PYFORTH_TEST
$$ unset PYFORTH_TEST
$ export COPY="$PYFORTH_TEST!"
$ printenv COPY
$ unset PYFORTH_TEST COPY
$ printenv COPY
$? . cr
""")
        self.assertEqual(result.stdout.splitlines(), ['one two', 'one two!', '1 '],
                         result.stderr)

    @unittest.skipUnless(os.name == 'posix', 'POSIX routing')
    def test_filename_expansion(self):
        for name in ('b;echo.txt', 'a b.txt', '.hidden.txt'):
            (self.home / name).touch()
        result = self.pfsh(source=r"""$ printf '%s\n' *.txt "*.txt" \*.txt *.xyz""")
        self.assertEqual(result.stdout.splitlines(),
                         ['a b.txt', 'b;echo.txt', '*.txt', '*.txt', '*.xyz'])

    @unittest.skipUnless(os.name == 'posix', 'POSIX routing')
    def test_command_errors_preserve_stack(self):
        commands = ('cd missing', 'export BAD-NAME=1', 'unset X=1',
                    'wait %99', 'kill 999 &', 'pfsh-missing-92ac74')
        source = '42\n' + ''.join('$ ' + cmd + '\n$? . cr\n' for cmd in commands)
        result = self.pfsh(source=source + '. cr\n')
        self.assertEqual(result.stdout.split(), ['1'] * 5 + ['127', '42'],
                         result.stderr)

    @unittest.skipUnless(os.name == 'posix', 'POSIX jobs')
    def test_session_jobs(self):
        result = self.pfsh(source="""
$ sleep 30 &
$ kill -STOP %1
$ wait 1
$ jobs
$ bg
$ kill 1
$ wait %1
$? . cr
$ exit 7 &
$ fg
$? . cr
$ exit 8 &
$ exit 9 &
$ wait
$? . cr
$ jobs
""")
        self.assertIn('Stopped', result.stdout, result.stderr)
        self.assertTrue(result.stdout.endswith('0 \n'), result.stdout)
        self.assertEqual([s for s in result.stdout.splitlines() if not s.startswith('[')],
                         ['-15 ', '7 ', '0 '], result.stderr)

    @unittest.skipUnless(os.name == 'posix', 'POSIX routing')
    def test_routing_guide(self):
        pages = json.loads((CONTENT / 'guides.json').read_text(encoding='utf-8'))
        page = next(p for p in pages if p['title'] == 'PFSH command routing')
        source = '\n'.join(line for section in page['sections']
                           for line in section['code'])
        result = self.cli(program=pfsh.__file__, source=source)
        self.assertEqual(result.stdout.splitlines(),
                         ['blue sky', 'one.txt', '*.txt', str(self.home), 'BLUE'],
                         result.stderr)

    @unittest.skipUnless(os.name == 'posix', 'POSIX interactive commands')
    def test_forth_first(self):
        f = Shell()
        for line in ('ls -l', 'ls|sort', 'cd /tmp', 'export A=2', 'unset A'):
            self.assertTrue(f._implicit(line), line)
        for line in ('pwd', 'cd', '42 .', '$FF .', '"ls" type', 'dup',
                     '1.25 .', 'no-such-command-a813', ': foo', 'py:'):
            self.assertFalse(f._implicit(line), line)
        f.feed_line('synonym old-cd cd')
        self.assertFalse(f._implicit('old-cd /tmp'))
        f.feed_line(': ls 41 ; : cd 12 ;')
        self.assertEqual(f.lookup('old-cd').origin, 'shell')
        self.assertEqual(f.lookup('cd').origin, 'user')
        self.assertFalse(f._implicit('ls -l'))
        self.assertFalse(f._implicit('cd /tmp'))
        with unittest.mock.patch('builtins.input', return_value='echo hi'):
            f.feed_line(': unfinished')
            self.assertEqual(f._read_line_input(), 'echo hi')
        for args in ([], ['-e', 'touch unsafe']):
            result = self.pfsh(*args, source='' if args else 'touch unsafe\n')
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((self.home / 'unsafe').exists())

    @unittest.skipUnless(os.name == 'posix', 'POSIX native shell')
    def test_native_plan(self):
        f = Shell()
        with unittest.mock.patch.object(f, '_pipeline') as run, \
                unittest.mock.patch.object(f, '_shell') as shell, \
                unittest.mock.patch.dict(os.environ, SAMPLE='a | b'):
            f.feed_line(r"""$ echo "$SAMPLE" 'a|b' a\|b|cat|sort""")
            run.assert_called_once_with(
                [['echo', 'a | b', 'a|b', 'a|b'], ['cat'], ['sort']],
                False, False,
                redirects=None, environments=None)
            f.feed_line('$ echo $SAMPLE >out && cat <out; true')
            self.assertEqual(run.call_count, 4)
            shell.assert_not_called()
            f.feed_line('$$ echo hi | sort')
            shell.assert_called_once_with('echo hi | sort')

    @unittest.skipUnless(os.name == 'posix', 'POSIX native shell')
    def test_redirects_and_chains(self):
        (self.home / 'two words').mkdir()
        result = self.pfsh(source=r"""
42
$ cd "two words" && export MSG="blue sky" ; printf '%s\n' "$MSG" > "my file"
$ false && touch skipped || printf 'red\n' >> "my file"
$ cat < "my file" | tr a-z A-Z | sort > sorted
$ cat sorted
$ cat missing 2>err || echo recovered
$ cat missing >combined 2>&1
$ cat missing 2>&1 >empty | wc -l
$ true || echo no > skipped && echo yes
$ cat <missing || echo failed
$? . . cr
""")
        self.assertEqual(result.stdout.split(),
                         'BLUE SKY RED recovered 1 yes failed 0 42'.split(),
                         result.stderr)
        directory = self.home / 'two words'
        for name in ('err', 'combined'):
            self.assertIn('missing', (directory / name).read_text())
        self.assertFalse((directory / 'skipped').exists())
        self.assertEqual((directory / 'empty').read_text(), '')

    @unittest.skipUnless(os.name == 'posix', 'POSIX native shell')
    def test_native_background_pipeline(self):
        result = self.pfsh(source="""$ printf abc | tr a-z A-Z > log &
$ wait 1
$? . cr
$ cat log
""")
        self.assertTrue(result.stdout.startswith('[1]'), result.stderr)
        self.assertTrue(result.stdout.rstrip().endswith('0 \nABC'), result.stdout)

    @unittest.skipUnless(os.name == 'posix', 'POSIX native shell')
    def test_expansion_is_data(self):
        result = self.pfsh(source=r"""
$ export V='a b; touch unsafe' && printf '<%s>\n' $V "$V" '$V' \$V
$ export V=new; echo "$V"
$ printf '%s' data > input | wc -c
$ cat <input
""")
        self.assertEqual(result.stdout.splitlines()[:5],
                         ['<a b; touch unsafe>'] * 2 + ['<$V>', '<$V>', 'new'])
        self.assertEqual(result.stdout.split()[-2:], ['0', 'data'])
        self.assertFalse((self.home / 'unsafe').exists())

    @unittest.skipUnless(os.name == 'posix', 'POSIX native shell')
    def test_native_command_guide(self):
        pages = json.loads((CONTENT / 'guides.json').read_text(encoding='utf-8'))
        page = next(p for p in pages if p['title'] == 'Native command lines')
        source = '\n'.join(line for section in page['sections']
                           for line in section['code'])
        result = self.pfsh(source=source)
        self.assertEqual(result.stdout.splitlines(),
                         ['BLUE SKY', 'RED', 'YELLOW', 'recovered', 'done'],
                         result.stderr)

    @unittest.skipUnless(os.name == 'posix', 'POSIX completion')
    def test_command_completion_context(self):
        f = Shell()
        (self.home / 'demo file').touch()
        (self.home / 'demo folder').mkdir()
        tool = self.home / 'demo-tool'
        tool.touch(mode=0o700)
        f.feed_line("$ alias say='echo hello'")
        f.jobs.table[12] = None
        with unittest.mock.patch.object(session_module, 'readline') as reader, \
                unittest.mock.patch.dict(os.environ, PATH=str(self.home),
                                         DEMO_ENV='ok'):
            def options(before, text):
                reader.get_line_buffer.return_value = before + text
                reader.get_begidx.return_value = len(before)
                return f._completion_options(text)
            self.assertIn('demo-tool ', options('', 'demo'))
            self.assertIn('say ', options('', 'sa'))
            self.assertIn('checkout ', options('$ git ', 'che'))
            self.assertEqual(options('$ wait ', '%1'), ['%12 '])
            self.assertEqual(options('demo-tool ', '$DEMO_'), ['$DEMO_ENV'])
            for op in ('|', '&&', '||', ';'):
                self.assertIn('demo-tool ', options('demo-tool ' + op + ' ', 'dem'))
            path = str(self.home / 'demo')
            self.assertEqual(len(options('cd ', path)), 1)
            self.assertEqual(len(options('demo-tool > ', path)), 3)
            self.assertIn('$DEMO_ENV', options('cd ', '$DEMO_'))
            f.feed_line(': cd 17 ;')
            self.assertNotIn('$DEMO_ENV', options('cd ', '$DEMO_'))

    @unittest.skipIf(pyforth.readline is None, 'requires readline')
    def test_history_limits_and_clear(self):
        code = """
import pfsh
f = pfsh.Shell()
f._setup_readline()
for line in ['first', 'second', 'third', 'third']:
    f._remember_line(line)
f.feed_line('history . history-clear history .')
"""
        self.env.update(XDG_STATE_HOME=str(self.home), PFSH_HISTSIZE='2')
        run = subprocess.run([sys.executable, '-c', code], cwd=ROOT,
                             env=self.env, capture_output=True, text=True)
        self.assertEqual(run.stdout.strip(), "['second', 'third'] []", run.stderr)

    @unittest.skipUnless(os.name == 'posix', 'POSIX command expansion')
    def test_nested_substitution_and_isolation(self):
        result = self.pfsh(source=r"""
$ export VALUE=outer
$ echo "$(export VALUE=inner; echo "$VALUE" | tr a-z A-Z)"
$ echo "$VALUE"
$ echo "$(printf '%s' "$(printf nested)")"
$ echo "$(cd /; pwd)"
$ pwd
$ printf '<%s>\n' "$(printf 'a b\n\n')" '$(echo literal)'
$ false && echo $(touch unsafe)
$ echo "$(printf 'x; touch unsafe')"
""")
        self.assertEqual(result.stdout.splitlines(),
                         ['INNER', 'outer', 'nested', '/', str(self.home),
                          '<a b>', '<$(echo literal)>', 'x; touch unsafe'],
                         result.stderr)
        self.assertFalse((self.home / 'unsafe').exists())

    @unittest.skipUnless(os.name == 'posix', 'POSIX native pipeline')
    def test_reuse_pipeline_plan(self):
        """Expansion must preserve assignments for later runs of the plan."""
        shell = Shell()
        stages = pfsh._parse_commands(
            'A=one B=two tool | C=three next')[0].stages
        with unittest.mock.patch.object(shell, '_launch') as launch:
            for _ in range(2):
                shell._execute_stages(stages, False)
                commands, _, _, envs = launch.call_args.args
                self.assertEqual(commands, [['tool'], ['next']])
                self.assertEqual((envs[0]['A'], envs[0]['B']), ('one', 'two'))
                self.assertEqual(envs[1]['C'], 'three')

    @unittest.skipUnless(os.name == 'posix', 'POSIX commands')
    def test_temporary_environment(self):
        f = Shell()
        self.assertTrue(f._implicit('A=1 B=2 printenv A'))
        result = self.pfsh(source=r"""
$ PYFORTH_TEST="two words" EXTRA=ok env | grep -E "^(PYFORTH_TEST|EXTRA)=" | sort
$ PYFORTH_TEST=stage printenv PYFORTH_TEST | cat
$ printenv PYFORTH_TEST
$ PYFORTH_TEST=lost pfsh-missing-92ac74 || printenv PYFORTH_TEST
""")
        self.assertEqual(result.stdout.splitlines(),
                         ['EXTRA=ok', 'PYFORTH_TEST=two words', 'stage', 'sample', 'sample'],
                         result.stderr)

    @unittest.skipUnless(os.name == 'posix', 'POSIX parameters')
    def test_parameter_operators(self):
        result = self.pfsh(source=r"""
$ unset MISSING
$ export EMPTY="" FILE=dir/sub/a.txt
$ echo "${MISSING:-${FILE##*/}}" "${FILE#*/}" "${FILE%.*}" "${FILE%%/*}"
$ echo "${#FILE}" "${EMPTY:-empty}" "${EMPTY-present}" "${FILE:+yes}"
$ echo "${MISSING:=saved}" && echo "$MISSING"
$ echo "${EMPTY:?required}" || echo recovered
$ echo "${FILE:-$(touch unwanted)}"
""")
        self.assertEqual(result.stdout.splitlines(),
                         ['a.txt sub/a.txt dir/sub/a dir', '13 empty  yes',
                          'saved', 'saved', 'recovered', 'dir/sub/a.txt'],
                         result.stderr)
        self.assertIn('required', result.stderr)
        self.assertFalse((self.home / 'unwanted').exists())

    @unittest.skipUnless(os.name == 'posix', 'POSIX aliases')
    def test_aliases(self):
        result = self.pfsh(source=r"""
$ alias hi='echo hello'
$ hi friend | tr a-z A-Z
$ echo "$(hi again)"
$ alias hi
$ unalias hi
$ alias hi || echo removed
""")
        self.assertEqual(result.stdout.splitlines(),
                         ['HELLO FRIEND', 'hello again', "hi='echo hello'", 'removed'],
                         result.stderr)

    @unittest.skipUnless(os.name == 'posix', 'POSIX redirects')
    def test_additional_redirects(self):
        result = self.pfsh(source=r"""
$ cat <<< "a b" 1>input
$ cat 0<input | tr a-z A-Z
$ echo first &>both
$ cat missing &>>both
$ echo warning >&2
$ echo separate 2>err 1>&2
""")
        self.assertEqual(result.stdout, 'A B\n', result.stderr)
        self.assertEqual(result.stderr, 'warning\n')
        self.assertEqual((self.home / 'err').read_text(), 'separate\n')
        log = (self.home / 'both').read_text()
        self.assertTrue(log.startswith('first\n'))
        self.assertIn('missing', log)

    @unittest.skipUnless(os.name == 'posix', 'POSIX glob expansion')
    def test_ambiguous_redirect_preserves_targets(self):
        """Reject a multi-match target before truncating either file."""
        for name in ('out-a', 'out-b'):
            (self.home / name).write_text('keep')
        result = self.pfsh('-c', 'echo replacement > out-*')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('ambiguous redirect', result.stderr)
        for name in ('out-a', 'out-b'):
            self.assertEqual((self.home / name).read_text(), 'keep')
        self.assertFalse((self.home / 'out-*').exists())

    @unittest.skipUnless(os.name == 'posix', 'POSIX native shell')
    def test_redirect_copy_survives_stdout_reassignment(self):
        """Duplicating stdout for stderr captures its current destination."""
        result = self.pfsh('-c', 'sh -c "echo out; echo err >&2" >first 2>&1 >last')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((result.stdout, result.stderr), ('', ''))
        self.assertEqual((self.home / 'first').read_text(), 'err\n')
        self.assertEqual((self.home / 'last').read_text(), 'out\n')

    def test_command_rejects_extra_arguments(self):
        """An extra argument prevents execution on every platform."""
        result = self.pfsh('-c', 'echo bad > unexpected', 'extra')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Usage:', result.stderr)
        self.assertFalse((self.home / 'unexpected').exists())

    @unittest.skipUnless(os.name == 'posix', 'POSIX command status')
    def test_command_signal_status(self):
        """Command mode maps a signaled child to the shell exit convention."""
        result = self.pfsh('-c', "sh -c 'kill -TERM $$'")
        self.assertEqual(result.returncode, 128 + signal.SIGTERM, result.stderr)

    @unittest.skipUnless(os.name == 'posix', 'POSIX command launcher')
    def test_command_launcher(self):
        result = self.pfsh('-c', 'cat | tr a-z A-Z', source='blue\n')
        self.assertEqual(result.stdout, 'BLUE\n', result.stderr)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.pfsh('-c', 'false').returncode, 1)
        self.assertEqual(self.pfsh('-c', 'pfsh-no-such-command-17').returncode, 127)
        self.assertIn('Usage:', self.pfsh('-c').stderr)
        self.assertIn('unknown option', self.cli('-c', 'true').stderr)

    @unittest.skipUnless(os.name == 'posix', 'POSIX shell guide')
    def test_shell_expansion_guide(self):
        pages = json.loads((CONTENT / 'guides.json').read_text(encoding='utf-8'))
        page = next(p for p in pages if p['title'] == 'Shell expansion and aliases')
        source = '\n'.join(line for section in page['sections']
                           for line in section['code'])
        result = self.pfsh(source=source)
        self.assertEqual(result.stdout.splitlines(),
                         ['BLUE', 'temporary', 'local', 'report', 'HELLO WORLD'],
                         result.stderr)

    @unittest.skipUnless(os.name == 'posix', 'POSIX expansion')
    def test_forth_expressions_use_live_words_and_private_stacks(self):
        result = self.pfsh('--strict', source=r"""
: square dup * ;
12 value amount
77 88 >r
$ echo "Total $[amount square]" $[10 20 +]
$ echo $["two words"] '$[1 2 +]' $[[] len]
$ false && echo $[drop]
$ echo $[dup] || echo underflow
$ echo $[1 2] || echo extra
$ echo $[1 >r 2] || echo unbalanced
$ echo $[5 4 +]
r> .s cr
""")
        self.assertEqual(result.stdout.splitlines(),
                         ['Total 144 30', 'two words $[1 2 +] 0', 'underflow',
                          'extra', 'unbalanced', '9', '<2> 77 88 '], result.stderr)

    @unittest.skipUnless(os.name == 'posix', 'POSIX expansion')
    def test_special_parameters(self):
        script = self.home / 'special.fs'
        script.write_text(r"""
$ false || echo "status=$?"
$ printf '<%s>\n' "$0" "$1" "$2" "$9" "$#"
$ echo "$$"
pid . cr
$ true &
$ wait $!
$ echo "$! $?"
$ echo '$?' \$! '$$'
""")
        result = self.pfsh('--strict', '--script', str(script), 'two words', 'B')
        lines = result.stdout.splitlines()
        self.assertEqual(lines[:6], ['status=1', f'<{script}>', '<two words>',
                                     '<B>', '<>', '<2>'], result.stderr)
        self.assertEqual(lines[6], lines[7].strip())
        self.assertEqual(lines[-2:], ['1 0', '$? $! $$'])

    @unittest.skipUnless(os.name == 'posix', 'POSIX command capture')
    def test_fast_capture_without_interpreter(self):
        f = Shell(strict=True)
        f.feed_line('37')
        f.status = 7
        with unittest.mock.patch.object(f, '_child_command',
                                        side_effect=AssertionError):
            self.assertEqual(f._substitute('(', 'pwd'), os.getcwd())
            self.assertEqual(f._substitute('(', 'printf blue | tr a-z A-Z'), 'BLUE')
            self.assertEqual(f._substitute('(', 'cat'), '')
            self.assertEqual(f._substitute('(', 'printf "%s" "$?"'), '7')
        self.assertEqual(f.stack, [37])
        self.assertEqual(f.status, 7)

    @unittest.skipUnless(os.name == 'posix', 'POSIX background chains')
    def test_native_chain_as_one_job(self):
        result = self.pfsh('--strict', '--trace', source=r"""
$ alias say='echo hello'
$ cd / && say | tr a-z A-Z > "$HOME/out" && false || exit 8 &
$ wait 1
$ echo "status=$? job=$!"
$ pwd
$ cat out
""")
        self.assertEqual(result.stdout.splitlines()[1:],
                         ['status=8 job=1', str(self.home), 'HELLO'], result.stderr)
        self.assertIn('[background]', result.stderr)
        self.assertNotIn('[shell]', result.stderr)

    @unittest.skipUnless(os.name == 'posix', 'POSIX command flags')
    def test_strict_and_trace(self):
        result = self.pfsh('--trace', '--strict', '-c',
                           'touch should-not-exist; echo `pwd`')
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.home / 'should-not-exist').exists())
        self.assertIn('unsupported syntax', result.stderr)
        result = self.pfsh('--strict', '--trace', source=r"""
$ pwd
$ echo direct
$ printf pipes | cat
$$ echo forced
"echo traditional" sh
""")
        self.assertEqual(result.stdout.splitlines(),
                         [str(self.home), 'direct', 'pipesforced', 'traditional'],
                         result.stderr)
        for route in ('builtin', 'direct', 'pipeline', 'shell'):
            self.assertIn(f'[{route}]', result.stderr)
        self.assertEqual(self.pfsh('--strict', '-c', '$$ exit 4').returncode, 4)
        self.assertEqual(self.pfsh('-c', 'echo `printf old`').stdout, 'old\n')

    @unittest.skipUnless(os.name == 'posix', 'POSIX session commands')
    def test_native_session_commands(self):
        (self.home / 'sample.fs').write_text(': twice 2 * ;\n')
        result = self.pfsh('--strict', source=r"""
$ source sample.fs
$ alias say='echo hello'
$ type twice say umask
$ which cat
$ umask 027; umask
$ touch private
$ echo $[21 twice]
$ source missing.fs || echo missing
""")
        lines = result.stdout.splitlines()
        self.assertEqual(lines[:3], ['twice is a Forth word',
                                     'say is an alias for echo hello',
                                     'umask is a PFSH builtin'], result.stderr)
        self.assertEqual(lines[3], shutil.which('cat'))
        self.assertEqual(lines[4:], ['0027', '42', 'missing'])
        self.assertEqual((self.home / 'private').stat().st_mode & 0o777, 0o640)

    @unittest.skipUnless(os.name == 'posix', 'POSIX session replacement')
    def test_exit_and_exec(self):
        self.assertEqual(self.pfsh(source='$ exit 7\n$ echo no\n').returncode, 7)
        self.assertEqual(self.pfsh('-c', 'false; exit').returncode, 1)
        result = self.pfsh('--strict', source='$ exec echo replaced > out\n$ echo no\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '')
        self.assertEqual((self.home / 'out').read_text(), 'replaced\n')
        result = self.pfsh(source='$ exec missing-2046 > out\n$ echo restored\n')
        self.assertEqual(result.stdout, 'restored\n')

    @unittest.skipUnless(os.name == 'posix', 'POSIX suggestions')
    def test_unknown_command_suggestion(self):
        result = self.pfsh('--strict', '-c', 'grpe')
        self.assertEqual(result.returncode, 127)
        self.assertIn('Did you mean grep?', result.stderr)
        with self.assertRaisesRegex(NameError, 'Did you mean grep'):
            Shell().feed_line('grpe file')

    @unittest.skipUnless(os.name == 'posix', 'POSIX PFSH guide')
    def test_expression_guide(self):
        pages = json.loads((CONTENT / 'guides.json').read_text(encoding='utf-8'))
        page = next(p for p in pages if p['title'] == 'Forth inside PFSH commands')
        source = '\n'.join(line for section in page['sections']
                           for line in section['code'])
        result = self.pfsh('--strict', '--trace', source=source)
        self.assertEqual(result.stdout.splitlines(),
                         ['Area is 144', 'Status 1', 'square is a Forth word', 'BLUE'],
                         result.stderr)
        self.assertIn('[capture]', result.stderr)

    @unittest.skipUnless(os.name == 'posix', 'POSIX status expansion')
    def test_status_in_redirect(self):
        result = self.pfsh('--strict', '-c', 'false; echo saved > "status-$?"')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.home / 'status-1').read_text(), 'saved\n')
