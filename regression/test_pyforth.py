# Copyright (c) 2026 D.G. Adams
# SPDX-License-Identifier: MIT

"""Unit tests for pyforth, including the cheat sheet examples."""

import ast
import gc
import hashlib
import json
from pathlib import Path
import contextlib
import errno
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

import pyforth
from pyforth import Forth, ForthThrow, DOCS, VERSION


class TestSaving(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'words.fs'
        self.vm = Forth()
        self.vm.feed_line(f'"{self.path.as_posix()}" to save-file')
        output = contextlib.redirect_stdout(io.StringIO())
        output.__enter__()
        self.addCleanup(output.__exit__, None, None, None)

    def test_named_python(self):
        """Named code is inert until invoked, including through old bindings."""
        from pfsh import Shell
        for vm in (Forth(), Shell()):
            vm.load_stream(io.StringIO('py:\ncalls = []\n;py'))
            block = ('  PY: Sq\n    # local scope\n\n    n = pop()\n'
                     '    def calc(): return n*n\n    calls.append(n)\n'
                     '    push(calc())\n  ;PY')
            vm.load_stream(io.StringIO(block))
            vm.feed_line("see sq help sq : old sq ; synonym alt sq ' sq")
            self.assertEqual(vm.lookup('sq').source_text, block)
            self.assertIn('sq', vm._all_word_names())
            self.assertEqual(vm.py_env['calls'], [])
            vm.feed_line('marker restore-sq')
            vm.load_stream(io.StringIO('py: sq\npush(0)\n;py'))
            with self.assertRaises(SyntaxError):
                vm.feed_line('immediate')
            vm.feed_line('2 swap execute 3 old 4 alt sq')
            self.assertEqual(vm.stack, [4, 9, 16, 0])
            vm.feed_line('restore-sq 5 sq')
            self.assertEqual(vm.py_env['calls'], [2, 3, 4, 5])
            self.assertNotIn('n', vm.py_env)

    def test_python_stack_diagram(self):
        """Optional stack diagrams are retained in Python word source."""
        vm = self.vm
        block = 'py: double ( n -- n )\npush(pop())\n;py'
        vm.load_stream(io.StringIO(block))
        vm.feed_line('see double help double 3 double')
        self.assertEqual(vm.pop(), 3)
        self.assertIn('py: double ( n -- n )', vm.lookup('double').source_text)
        self.assertIn('py: double ( n -- n )', vm._definition_text('double', vm.lookup('double')))
        vm.feed_line(f'"{self.path.as_posix()}" to save-file save-word double')
        fresh = Forth()
        fresh.load_file(self.path)
        self.assertIn('py: double ( n -- n )', fresh._definition_text('double', fresh.lookup('double')))
        for bad in ('py: broken ( n -- ) extra', 'py: broken n -- )',
                    'py: broken ( n -> n )'):
            with self.assertRaises(SyntaxError):
                Forth().feed_line(bad)

    def test_python_recovery(self):
        """Incomplete or invalid replacements must leave the old token intact."""
        vm = self.vm
        vm.feed_line(': good 1 ; checkpoint')
        for bad in ('py: good\n?', 'py: good\n?\n;py', 'py: good extra',
                    'py: if\npass\n;py', ': foo [\npy: good'):
            with self.assertRaises((SyntaxError, RuntimeError)):
                vm.load_stream(io.StringIO(bad))
            self.assertEqual(vm._changed_names(), [])
            vm.feed_line('good')
            self.assertEqual(vm.pop(), 1)
        vm.load_stream(io.StringIO('py: bad\n1/0\n;py'))
        with self.assertRaises(ZeroDivisionError):
            vm.feed_line('bad')
        vm.feed_line('good')

    def test_python_scope(self):
        """A failed final member cannot publish an earlier valid definition."""
        vm = self.vm
        vm.feed_line(': first-good 1 ;')
        for body, name in [('def f(): return multiplier', 'multiplier'),
                           ('push([i*m for i in range(3)])', 'm'),
                           ('push(math.pi)', 'math'), ('g = globals', 'globals'),
                           ('run = vm.execute_word', 'execute_word'),
                           ('if pop(): import os\npush(os.name)', 'os'),
                           ('x += 1', 'x'), ('push(x)\nx = 2', 'x'), ('push(len([]))', 'len')]:
            vm.load_stream(io.StringIO('py: last-bad\n' + body + '\n;py'))
            vm.py_env['len'] = lambda x: 123
            pending = vm._changed_names()
            with self.assertRaisesRegex(ValueError, 'last-bad.*' + name):
                vm.feed_line('save-words')
            self.assertEqual(pending, vm._changed_names())
            self.assertFalse(self.path.exists())

    def test_portability_conflicts(self):
        """Reject hidden bindings without publishing any part of a batch."""
        import builtins
        vm = self.vm
        vm.feed_line(': first-good 1 ;')
        cases = [
            ('synonym make constant 99 make 42', '42 constant probe'),
            (': make constant ; 99 make 42', '42 constant probe'),
            ('synonym make constant 99 make constant', '42 constant probe'),
            ('synonym make constant 7 make probe', 'py: probe\npush(42)\n;py'),
        ]
        for body in ('from builtins import vars as scope\npush(scope())',
                     'import builtins as b\npush(b.vars())',
                     'import builtins as vm\npush(vm.vars())',
                     'import builtins as b\nc = b\npush(c.abs(-3))',
                     'push(added_value)', 'push(abs(-3))',
                     'v = vm\npush(v._kind("first-good"))',
                     'v = vm\nw = v\npush(w._word_defined("first-good"))'):
            cases.append(('', 'py: probe\n' + body + '\n;py'))
        for prefix, source in cases:
            vm.load_stream(io.StringIO(source))
            for command in ('save-word probe', 'save-words'):
                with self.subTest(prefix=prefix, source=source, command=command):
                    vm._library = pyforth.Library()
                    self.path.write_text(prefix + '\n')
                    before = self.path.read_bytes(), vm._changed_names()
                    with unittest.mock.patch.object(builtins, 'abs', lambda n: 42), \
                            unittest.mock.patch.object(builtins, 'added_value', 42,
                                                       create=True):
                        with self.assertRaises(ValueError):
                            vm.feed_line(command)
                    self.assertEqual(before, (self.path.read_bytes(), vm._changed_names()))

    def test_uncertain_replay(self):
        """Reject rollback and escaped VM references before publishing a batch."""
        prefix = 'synonym make constant marker restore : make 1 ; '
        cases = [
            (prefix + 'restore 99 make 42', '42 constant probe'),
            (prefix + 'synonym undo restore undo 99 make 42',
             '42 constant probe'),
            ('', 'py: probe\ndef check(v): return v._word_defined("first-good")'
             '\npush(check(vm))\n;py'),
            ('', 'py: probe\nv, = (vm,)\npush(v._kind("first-good"))\n;py'),
            ('', 'py: probe\na = vm\ndef check(v): return v._kind("first-good")'
             '\npush(check(v=a))\n;py'),
        ]
        for header, source in cases:
            for command in ('save-word probe', 'save-words'):
                with self.subTest(header=header, source=source, command=command):
                    vm = Forth()
                    path = self.path.as_posix()
                    vm.feed_line(f'"{path}" to save-file : first-good 1 ;')
                    vm.load_stream(io.StringIO(source))
                    self.path.write_text(header + '\n')
                    before = self.path.read_bytes(), vm._changed_names()
                    with self.assertRaises(ValueError):
                        vm.feed_line(command)
                    self.assertEqual(self.path.read_bytes(), before[0])
                    self.assertEqual(vm._changed_names(), before[1])

    def test_unused_marker_and_stack_alias(self):
        """A marker declaration and direct stack access remain portable."""
        self.path.write_text('marker restore\n')
        self.vm.load_stream(io.StringIO('py: probe\na = vm\na.push(42)\n;py'))
        self.vm.feed_line('save-words')
        fresh = Forth()
        fresh.load_file(self.path)
        fresh.feed_line('probe')
        self.assertEqual(fresh.stack, [42])

    def test_repeat_constant(self):
        """A record cannot shadow its own literal or definer before replay."""
        for name in ('42', 'constant'):
            path = self.path.with_name(name + '.fs')
            for command in ('save-word ' + name, 'save-words'):
                vm = Forth()
                vm.feed_line(f'"{path.as_posix()}" to save-file')
                if path.exists():
                    vm.load_file(path)
                else:
                    vm.feed_line(f'42 constant {name}')
                vm.feed_line(command)
                before = path.read_bytes()
                vm.feed_line('save-word ' + name)
                self.assertEqual(path.read_bytes(), before)
                self.assertEqual(vm._changed_names(), [])

    def test_portable_bindings(self):
        """Resolve helper globals at safe call sites and respect imported names."""
        for body in ('x: int = 42\npush(x)',
                     'def f(): return g()\ndef g(): return 42\npush(f())',
                     'def f(): return n\nn = 42\npush(f())',
                     'def f(): return math.pi\nimport math\npush(f())',
                     'def f(eval): return eval + 1\npush(f(41))',
                     'import re as r\npush(r.compile("ab").pattern)',
                     'import codecs\npush(codecs.lookup("utf8").name)'):
            with self.subTest(body=body):
                self.vm.load_stream(io.StringIO('py: probe\n' + body + '\n;py'))
                self.vm.feed_line('save-word probe')
        for body in ('x: int\npush(x)', 'def f(): return n\nf()\nn = 42',
                     'def f(): return n\ndef g(x=f()): pass\nn = 42',
                     'def f(): return n\n@f\ndef g(): pass\nn = 42'):
            self.vm.load_stream(io.StringIO('py: probe\n' + body + '\n;py'))
            with self.assertRaises(ValueError):
                self.vm.feed_line('save-word probe')

    def test_manual_operands(self):
        """HELP arguments and synonym targets do not declare new names."""
        for prefix, number in [(': show help constant 42 ;', 42),
                               ('synonym make constant 99 make other', 99)]:
            path = self.path.with_name(str(number))
            path.write_text(prefix + '\n')
            self.vm.feed_line(
                f'"{path.as_posix()}" to save-file {number} constant probe '
                'save-word probe')
            fresh = Forth()
            fresh.load_file(path)
            fresh.feed_line('probe')
            self.assertEqual(fresh.pop(), number)

    def test_literal_declarations(self):
        """Check exact types because bool and int compare equal in Python."""
        pairs = [('2', 2), ('-7', -7), ('$ff', 255), ('0', 0),
                 ('3.14159', 3.14159), ('-0.0', -0.0), ('true', True),
                 ('false', False), ('none', None), ('"Hi λ\\"!"', 'Hi λ"!')]
        for i, (raw, _) in enumerate(pairs):
            declaration = f'{raw}  CONSTANT k{i}'
            self.vm.feed_line('1 drop ' + declaration + ' 2 drop')
            self.assertEqual(self.vm.lookup(f'k{i}').source_text, declaration)
        self.vm.feed_line('save-words')
        fresh = Forth()
        fresh.load_file(self.path)
        self.assertEqual(fresh.stack, [])
        for i, (_, expected) in enumerate(pairs):
            fresh.feed_line(f'k{i}')
            value = fresh.pop()
            self.assertIs(type(value), type(expected))
            self.assertEqual(repr(value), repr(expected))

    def test_computed_constants(self):
        """Lookalikes from generated input or dictionary calls lack provenance."""
        for source in ['42 dup constant k', '42\nconstant k', 'inf constant k',
                       ': maker constant ; 2 maker k', 'true if 2 constant k then',
                       '"2 constant k" evaluate', ': 7 7 ; 7 constant k',
                       '16 base ! 1 constant k']:
            vm = Forth()
            vm.load_stream(io.StringIO(source))
            self.assertIsNone(vm.lookup('k').source_text)
        self.vm.feed_line('16 base ! $10 constant ok save-word ok')
        self.assertEqual(self.vm.vars['base'], 16)

    def test_extend_legacy(self):
        """Fixture generated with the interpreter at annotated tag v2.6.1."""
        original = (ROOT / 'regression/fixtures/2.6.1.fs').read_bytes()
        self.path.write_bytes(original)
        vm = self.vm
        vm.load_file(self.path)
        vm.feed_line('save-word legacy')
        self.assertEqual(original, self.path.read_bytes())
        vm.load_stream(io.StringIO('checkpoint\npy: roots\nimport math as m\n'
                                   'n = pop()\ndef f(x): return m.sqrt(x*n)\n'
                                   'push([f(i) for i in range(2)])\n;py\n'
                                   '4 constant k : result legacy k roots ;'))
        with self.assertRaisesRegex(ValueError, 'dependency'):
            vm.feed_line('save-word result')
        vm.feed_line('save-words')
        fresh = Forth()
        fresh.load_file(self.path)
        fresh.feed_line('result')
        self.assertEqual(fresh.stack, [17, [0.0, 2.0]])

    def test_mixed_rebinding(self):
        """Old callers must keep the original version after replaying the file."""
        for declaration in ('{} constant item', 'py: item\npush({})\n;py'):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / 'mixed words.fs'
                vm = Forth()
                vm.feed_line(f'"{path.as_posix()}" to save-file')
                vm.load_stream(io.StringIO(declaration.format(1)))
                vm.feed_line(': old item ;')
                vm.load_stream(io.StringIO(declaration.format(2)))
                with self.assertRaisesRegex(ValueError, 'rebound'):
                    vm.feed_line('save-words')
                vm.load_stream(io.StringIO(declaration.format(1)))
                vm.feed_line(': old item ; save-words')
                vm.load_stream(io.StringIO(declaration.format(2)))
                vm.feed_line(': newer item ; save-words')
                fresh = Forth()
                fresh.load_file(path)
                fresh.feed_line('old newer')
                self.assertEqual(fresh.stack, [1, 2])

    def test_python_index(self):
        """A Python string can contain both Forth and record-looking text."""
        from pfsh import Shell
        vm = Shell()
        block = ('py: occupied\ns = """\n$ echo hello\n: fake ;\n'
                 'constant pretend\n\\\\ pyforth-save 0\n"""\npush(s)\n;py\n')
        vm.load_stream(io.StringIO(block))
        vm.feed_line('occupied')
        self.assertIn('$ echo hello', vm.pop())
        self.assertEqual(vm._mode(), 'INTERP')
        for header in ('py:', 'py: occupied', 'py: occupied ( n -- n )'):
            data = block.replace('py: occupied', header).encode()
            _, manual, _ = pyforth.Library._index(data)
            self.assertEqual(manual, set() if header == 'py:' else {header.split()[1]})
            with self.assertRaisesRegex(ValueError, 'unclosed'):
                pyforth.Library._index(data[:-4])
        for source in [block, '3 constant occupied']:
            self.path.write_text(source, encoding='utf-8')
            self.vm.feed_line('2 constant occupied')
            with self.assertRaisesRegex(ValueError, 'conflict'):
                self.vm.feed_line('save-words')

    def test_python_input_recovery(self):
        """Check interrupted input, failed REQUIRE and retry with a corrected file."""
        vm = self.vm
        vm.feed_line(': stable 9 ; checkpoint')
        token = vm.lookup('stable')
        vm.feed_line('py: stable')
        vm._cancel_input()
        vm.feed_line('stable')
        self.assertEqual(vm.pop(), 9)
        stream = unittest.mock.Mock()
        stream.readline.side_effect = ['py: stable\n', KeyboardInterrupt]
        with self.assertRaises(KeyboardInterrupt):
            vm.load_stream(stream)
        self.assertIsNone(vm.py_lines)
        path = self.path.as_posix()
        self.path.write_text('py: stable\n!\n;py', encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError, 'stable.*line 2'):
            vm.feed_line(f'"{path}" require')
        self.assertIs(vm.lookup('stable'), token)
        self.assertEqual(vm._changed_names(), [])
        self.path.write_text('py: stable\n1/0\n;py', encoding='utf-8')
        vm.feed_line(f'"{path}" require')
        with self.assertRaisesRegex(RuntimeError, r'stable\):2'):
            vm.load_stream(io.StringIO('stable'))
        vm.feed_line('1 2 +')
        self.assertEqual(vm.pop(), 3)

    def test_python_shell_and_aliases(self):
        """Check shell routing resumes and aliases keep their own display names."""
        from pfsh import Shell
        vm = Shell()
        vm.feed_line('py: route-demo')
        self.assertEqual(vm._completion_options(''), ['    '])
        vm.feed_line('push(1)')
        vm.feed_line(';py')
        self.assertIn('route-demo ', vm._completion_options('route-dem'))
        with unittest.mock.patch.object(vm, '_shell') as run:
            vm.feed_line('$$ echo routed')
            run.assert_called_once_with('echo routed')
        vm.feed_line('synonym detached route-demo : route-demo 2 ;')
        with contextlib.redirect_stdout(io.StringIO()) as out:
            vm.feed_line('see detached')
        self.assertIn('py: detached\npush(1)\n;py', out.getvalue())

    def test_record_boundaries(self):
        """Even a recomputed digest cannot turn a batch into a single declaration."""
        for source in [': a ; : b ;', ': a 1', '2 constant a 3 constant b',
                       'py: a\npass\n;py\npy: b\npass\n;py', 'py: a\npass']:
            word = pyforth.Word('a', None)
            word.source_text = source
            word.context = hashlib.sha256().hexdigest()
            record = pyforth.Library._record(word, word.fingerprint(), hashlib.sha256())
            with self.assertRaisesRegex(ValueError, 'conflict'):
                pyforth.Library._index(record.encode())

    def test_save_recursive_helper(self):
        """Distinguish recursion in the body from early reads in defaults."""
        vm = self.vm
        vm.load_stream(io.StringIO(
            'py: factorial\n'
            'def product(n):\n'
            '    return n * product(n-1) if n else 1\n'
            'vm.stack.append(product(pop()))\n;py'))
        vm.feed_line('save-words')
        fresh = Forth()
        fresh.load_file(self.path)
        fresh.feed_line('5 factorial')
        self.assertEqual(fresh.stack, [120])
        vm.load_stream(io.StringIO(
            'py: early\ndef f(n=f): return n\npush(f())\n;py'))
        with self.assertRaisesRegex(ValueError, 'early.*f at line 2'):
            vm.feed_line('save-words')

    def test_indirect_python_dependencies(self):
        """Reject indirect VM calls and replaced builtin namespaces."""
        for body, name in [('alias = vm\nalias.load_file("x")', 'load_file'),
                           ('alias = vm\nalias._eval("x")', '_eval'),
                           ('from builtins import eval as run', 'eval'),
                           ('push(len([]))', 'len')]:
            vm = self.vm
            vm.load_stream(io.StringIO('py: indirect\n' + body + '\n;py'))
            if name == 'len':
                vm.py_env['__builtins__'] = {'len': lambda _: 42}
            with self.assertRaisesRegex(ValueError, 'indirect.*' + name):
                vm.feed_line('save-words')
            self.assertFalse(self.path.exists())

    def test_record_parsed_operands(self):
        """A parsed delimiter or a locals comment cannot end a record."""
        self.vm.feed_line(': show-end help ; ; : show-start help : ;')
        self.vm.feed_line(': local {: n -- ; :} n ; save-words')
        original = self.path.read_bytes()
        fresh = Forth()
        fresh.load_file(self.path)
        fresh.feed_line(f'"{self.path.as_posix()}" to save-file save-words')
        self.assertEqual(self.path.read_bytes(), original)
        fresh.feed_line('42 local')
        self.assertEqual(fresh.pop(), 42)

    def test_reject_inline_python_syntax(self):
        """Keep PY: and ;PY out of bodies except as parsed operands."""
        for source in [': bad py: inner ;', ': bad ;py ;',
                       'false if py: inner then']:
            with self.assertRaisesRegex(RuntimeError, 'PY:|;PY'):
                self.vm.load_stream(io.StringIO(source))
            self.assertEqual(self.vm._changed_names(), [])
        self.vm.feed_line(': inspect help py: ; inspect')

    def test_mixed_interrupted_publication(self):
        """Retry both sides of publication without duplicating the batch."""
        vm = self.vm
        vm.feed_line(': original 5 ; save-words')
        original = self.path.read_bytes()
        vm.load_stream(io.StringIO('py: times\npush(pop()*pop())\n;py\n'
                                   '2 constant k : answer original k times ;'))
        names = ['times', 'k', 'answer']
        with unittest.mock.patch('os.replace', side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                vm.feed_line('save-words')
        self.assertEqual(vm._changed_names(), names)
        self.assertEqual(self.path.read_bytes(), original)
        self._interrupt_save(vm)
        published = self.path.read_bytes()
        self.assertTrue(published.startswith(original))
        self.assertEqual(vm._changed_names(), names)
        edited = published + b': external 0 ;\n'
        self.path.write_bytes(edited)
        with self.assertRaisesRegex(ValueError, 'changed on disk'):
            vm.feed_line('save-words')
        self.assertEqual(self.path.read_bytes(), edited)
        self.assertEqual(vm._changed_names(), names)
        self.path.write_bytes(published)
        vm.feed_line('save-words')
        self.assertEqual(self.path.read_bytes(), published)
        self.assertEqual(vm._changed_names(), [])
        fresh = Forth()
        fresh.load_file(self.path)
        fresh.feed_line('answer')
        self.assertEqual(fresh.stack, [10])

    def test_python_source_locations(self):
        """Keep the header and deepest failing helper line in diagnostics."""
        vm = self.vm
        with self.assertRaisesRegex(SyntaxError, 'demo.fs:2:.*py: missing'):
            vm.load_stream(io.StringIO('\npy: missing\npass'), 'demo.fs')
        self.assertEqual(vm._mode(), 'INTERP')
        source = 'py: bad\ndef fail():\n    return 1/0\nfail()\n;py\nbad'
        with self.assertRaisesRegex(RuntimeError, r'demo.fs \(py: bad\):3'):
            vm.load_stream(io.StringIO(source), 'demo.fs')
        stream = unittest.mock.Mock()
        stream.readline.side_effect = ['py: interrupted\n', OSError('read')]
        with self.assertRaises(OSError):
            vm.load_stream(stream)
        vm.feed_line('3 4 +')
        self.assertEqual(vm.stack, [7])
        self.assertEqual(vm._changed_names(), ['bad'])

    def test_interactive_python_cancel(self):
        """A cancelled replacement cannot consume the next prompt's input."""
        vm = self.vm
        vm.feed_line(': stable 7 ; checkpoint')
        lines = ['py: stable', 'push(8)', KeyboardInterrupt, 'stable',
                 'py: stable', 'push(9)', EOFError]
        with contextlib.ExitStack() as ctx:
            for method in ('_setup_readline', '_make_room_for_prompt',
                           '_draw_status'):
                ctx.enter_context(unittest.mock.patch.object(vm, method))
            ctx.enter_context(unittest.mock.patch('signal.signal'))
            ctx.enter_context(unittest.mock.patch.object(
                vm, '_read_line_input', side_effect=lines))
            vm.repl()
        self.assertEqual(vm.stack, [7])
        self.assertEqual(vm._mode(), 'INTERP')
        self.assertEqual(vm._changed_names(), [])

    def test_damaged_mixed_records(self):
        """Truncation, edits and reorderings must leave the bytes alone."""
        self.vm.load_stream(io.StringIO(
            'py: square\npush(pop()**2)\n;py\n3 constant k save-words'))
        data = self.path.read_bytes()
        rows = data.splitlines(keepends=True)
        for damaged in (data + b'\\ pyforth-save', data[:-4],
                        data.replace(b'**2', b'**3'),
                        b''.join(rows[4:] + rows[:4])):
            self.path.write_bytes(damaged)
            vm = Forth()
            vm.feed_line(f'"{self.path.as_posix()}" to save-file 4 constant n')
            with self.assertRaisesRegex(ValueError, 'conflict'):
                vm.feed_line('save-words')
            self.assertEqual(vm._changed_names(), ['n'])
            self.assertEqual(self.path.read_bytes(), damaged)

    def test_cancelled_and_failed_definitions_discard_tracking(self):
        for source, error in [(': unfinished missing', SyntaxError),
                              (': broken missing if ;', RuntimeError)]:
            with self.subTest(source=source):
                with self.assertRaises(error):
                    self.vm.load_stream(io.StringIO(source))
                self.assertIsNone(self.vm._tracker)
        self.vm.feed_line(': good 42 ; save-words')
        self.assertEqual(self.vm.lookup('good').dependencies, {})
        self.assertNotIn(b'missing', self.path.read_bytes())

    def test_paused_definition_keeps_its_own_tracker(self):
        self.vm.feed_line(': six 6 ; : answer [')
        tracker = self.vm._tracker
        self.assertIsNotNone(tracker)
        other = Forth()
        other.feed_line(': unrelated [undefined] absent-name')
        self.assertIsNot(other._tracker, tracker)
        self.vm.feed_line('six 7 * ] literal ; save-words')
        self.assertIsNone(self.vm._tracker)
        other.feed_line(';')
        self.assertEqual(other.lookup('unrelated').absent, {'absent-name'})
        self.assertEqual(self.vm.lookup('answer').absent, set())
        self.assertIs(self.vm.lookup('answer').dependencies['six'],
                      self.vm.lookup('six'))
        fresh = Forth()
        fresh.load_file(self.path)
        fresh.feed_line('answer')
        self.assertEqual(fresh.pop(), 42)

    def test_anonymous_definition_does_not_taint_next_word(self):
        self.vm.feed_line('7 :noname literal ; execute')
        self.assertEqual(self.vm.pop(), 7)
        self.assertIsNone(self.vm._tracker)
        self.vm.feed_line(': next-word 8 ; save-words')
        self.assertEqual(self.vm.lookup('next-word').source_text, ': next-word 8 ;')
        self.assertNotIn(b'noname', self.path.read_bytes())

    def test_dependency_fingerprint_preserves_first_use_order(self):
        self.vm.feed_line(': a 1 ; : b 2 ; : both b a b ;')
        both = self.vm.lookup('both')
        self.assertEqual(list(both.dependencies), ['b', 'a'])
        refs = self.vm.lookup('b').fingerprint() + self.vm.lookup('a').fingerprint()
        self.assertEqual(both.context, hashlib.sha256(refs.encode()).hexdigest())
        self.vm.feed_line(': another 4 ; save-words')
        self.assertEqual(list(both.dependencies), ['b', 'a'])

    def test_session_syntax_alias_blocks_save(self):
        self.vm.feed_line('synonym done then : example if 1 DONE ;')
        with self.assertRaisesRegex(ValueError, 'dependency done'):
            self.vm.feed_line('save-word example')
        self.assertFalse(self.path.exists())

    def test_compile_time_stack_boundaries(self):
        self.vm.feed_line('9 8 >r : safe [ 3 4 + 5 >r r> + ] literal ;')
        self.vm.feed_line('save-words')
        self.vm.feed_line(': reads [ 0 pick ] literal ;')
        self.vm.feed_line(': clears [ clear ] ;')
        self.vm.feed_line(': returns [ r> ] literal ;')
        for name, issue in [('reads', 'uses the session stack'),
                            ('clears', 'clears the session stack'),
                            ('returns', 'uses the return stack')]:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, issue):
                self.vm.feed_line('save-word ' + name)
        self.vm.feed_line(': clean 10 ; save-word clean')
        self.assertIsNone(self.vm.lookup('clean').save_issue)

    def test_invalid_batch_leaves_everything_pending(self):
        for source, error in [
                (': n 1 ; : old n ; : n 2 ;', 'rebound dependency n'),
                (': a missing ;', 'dependency missing'),
                (': good 1 ; 6 7 * constant k', 'Cannot save k'),
                (': original 2 ; synonym other original', 'Cannot save other'),
                (': maker constant ;', 'Cannot save maker')]:
            with self.subTest(source=source):
                self.vm.feed_line('checkpoint ' + source)
                pending = self.vm._changed_names()
                with self.assertRaisesRegex(ValueError, error):
                    self.vm.feed_line('save-words')
                self.assertFalse(self.path.exists())
                self.assertEqual(self.vm._changed_names(), pending)

    def test_append_to_unchained_library_without_final_newline(self):
        # Build an old-format record independently of the current writer.
        context = hashlib.sha256(b'').hexdigest()
        source = ': six 6 ;'
        digest = hashlib.sha256((context + source).encode()).hexdigest()
        original = (f': manual 8 ;\r\n\\ pyforth-save 1 {context} {digest}\n'
                    f'{source}').encode()
        self.path.write_bytes(original)
        self.vm.load_file(self.path)
        self.vm.feed_line('checkpoint : answer six 7 * ; save-words')
        data = self.path.read_bytes()
        self.assertTrue(data.startswith(original + b'\n\\ pyforth-save '))
        header = data[len(original) + 1:].splitlines()[0]
        self.assertEqual(header.split()[-1].decode(),
                         hashlib.sha256(digest.encode()).hexdigest())
        fresh = Forth()
        fresh.load_file(self.path)
        fresh.feed_line('manual answer')
        self.assertEqual(fresh.stack, [8, 42])
        fresh.feed_line(f'"{self.path.as_posix()}" to save-file save-word answer')
        self.assertEqual(self.path.read_bytes(), data)

    def test_duplicate_save_remembers_destination_across_switches(self):
        self.vm.feed_line(': six 6 ; save-words')
        other = Forth()
        other.feed_line(f'"{self.path.as_posix()}" to save-file : six 6 ;')
        with unittest.mock.patch('os.replace') as replace:
            other.feed_line('save-words')
            replace.assert_not_called()
        second = self.path.with_name('second.fs')
        other.feed_line(f'"{second.as_posix()}" to save-file save-word six')
        self.vm.feed_line(': seven 7 ; save-words')
        updated = self.path.read_bytes()
        other.feed_line(f'"{self.path.as_posix()}" to save-file : eight 8 ;')
        with self.assertRaisesRegex(ValueError, 'changed on disk'):
            other.feed_line('save-words')
        self.assertEqual(self.path.read_bytes(), updated)
        self.assertEqual(other._changed_names(), ['eight'])

    def test_empty_save_does_not_claim_destination(self):
        self.vm.feed_line('checkpoint save-words')
        self.assertFalse(self.path.exists())
        self.path.write_bytes(b': manual 8 ;')
        self.vm.feed_line(': nine 9 ; save-words')
        self.assertTrue(self.path.read_bytes().startswith(b': manual 8 ;\n'))

    def test_missing_or_reordered_saved_records(self):
        self.vm.feed_line(': a 1 ; : b a ; save-words')
        rows = self.path.read_bytes().splitlines(keepends=True)
        for damaged in (rows[2:], rows[2:] + rows[:2]):
            self.path.write_bytes(b''.join(damaged))
            vm = Forth()
            vm.feed_line(f'"{self.path.as_posix()}" to save-file : c 3 ;')
            with self.assertRaisesRegex(ValueError, 'conflict'):
                vm.feed_line('save-words')
            self.assertEqual(vm._changed_names(), ['c'])
            self.assertEqual(self.path.read_bytes(), b''.join(damaged))

    def test_negative_dictionary_query(self):
        self.vm.feed_line(': absent [undefined] later ; : later 1 ;')
        self.vm.feed_line('save-word later')
        original = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'later'):
            self.vm.feed_line('save-word absent')
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(self.vm._changed_names(), ['absent'])

    def test_explicit_base_and_self_contained_literals(self):
        self.vm.feed_line('99 hex : h $10 ; decimal : k [ 6 7 * ] literal ;')
        self.vm.feed_line('save-words')
        fresh = Forth()
        fresh.load_file(self.path)
        fresh.feed_line('h k')
        self.assertEqual(fresh.stack, [16, 42])
        self.assertEqual(self.vm.stack, [99])

    @unittest.skipUnless(os.name == 'posix', 'POSIX library locking')
    def test_concurrent_library_replacement(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        self.path.write_bytes(b'\\ initial\n')
        ready = Barrier(2, timeout=5)

        def save(name):
            vm = Forth()
            vm.feed_line(f'"{self.path.as_posix()}" to save-file : {name} 1 ;')
            try:
                vm.feed_line('save-words')
            except ValueError as err:
                self.assertIn('conflict', str(err))
                self.assertEqual(vm._changed_names(), [name])
                return False
            self.assertFalse(vm._changed_names())
            return True

        with unittest.mock.patch('os.fsync', side_effect=lambda fd: ready.wait()):
            with ThreadPoolExecutor(2) as pool:
                results = list(pool.map(save, ('first', 'second')))
        self.assertEqual(sum(results), 1)
        fresh = Forth()
        fresh.load_file(self.path)
        winner = ('first', 'second')[results.index(True)]
        self.assertEqual(fresh._changed_names(), [winner])
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    @unittest.skipUnless(os.name == 'posix', 'POSIX links')
    def test_linked_destinations_and_directory_retargeting(self):
        root = self.path.parent
        original = root / 'original'
        original.mkdir()
        link = root / 'link'
        link.symlink_to(original)
        self.vm.feed_line(f'"{link}/words.fs" to save-file : a 1 ;')
        link.unlink()
        link.symlink_to(root)
        self.vm.feed_line('save-words')
        self.assertFalse(self.path.exists())
        target = original / 'words.fs'
        before = target.read_bytes()
        os.link(target, self.path)
        self.vm.feed_line(': b 2 ;')
        with self.assertRaisesRegex(ValueError, 'hard-linked'):
            self.vm.feed_line('save-words')
        self.assertEqual(target.read_bytes(), before)
        self.assertEqual(self.vm._changed_names(), ['b'])

    def test_manual_edit_while_writing(self):
        self.path.write_text('\\ notes\n')
        self.vm.feed_line(': a 1 ;')
        def edit(_fd):
            self.path.write_text('\\ new notes\n')
        with unittest.mock.patch('os.fsync', side_effect=edit):
            with self.assertRaisesRegex(ValueError, 'conflict'):
                self.vm.feed_line('save-words')
        self.assertEqual(self.path.read_text(), '\\ new notes\n')
        self.assertEqual(self.vm._changed_names(), ['a'])
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_single_word_dependencies_and_destination_switch(self):
        self.vm.feed_line(': six 6 ; : answer [ six 7 * ] literal ;')
        with self.assertRaisesRegex(ValueError, 'dependency six'):
            self.vm.feed_line('save-word answer')
        self.assertFalse(self.path.exists())
        self.vm.feed_line('save-word six')
        other = self.path.with_name('other.fs')
        self.vm.feed_line(f'"{other.as_posix()}" to save-file')
        with self.assertRaisesRegex(ValueError, 'dependency six'):
            self.vm.feed_line('save-words')
        self.vm.feed_line('save-word six save-words')
        fresh = Forth()
        fresh.load_file(other)
        fresh.feed_line('answer')
        self.assertEqual(fresh.stack, [42])

    def test_rebinding_identical_source(self):
        self.vm.feed_line(': n 1 ; : read-n n ; save-words')
        self.vm.feed_line(': n 2 ; : read-n n ; save-words')
        fresh = Forth()
        fresh.load_file(self.path)
        fresh.feed_line('read-n')
        self.assertEqual(fresh.stack, [2])
        original = self.path.read_bytes()
        fresh.feed_line(f'"{self.path.as_posix()}" to save-file save-words')
        self.assertEqual(self.path.read_bytes(), original)

    def test_late_immediate_and_compile_time_dependency(self):
        self.vm.feed_line(': seven 7 ; save-words immediate')
        self.assertEqual(self.vm._changed_names(), ['seven'])
        self.vm.feed_line(': lucky seven literal ;')
        with self.assertRaisesRegex(ValueError, 'dependency seven'):
            self.vm.feed_line('save-word lucky')
        self.vm.feed_line('save-words')
        fresh = Forth()
        fresh.load_file(self.path)
        fresh.feed_line('lucky')
        self.assertEqual(fresh.stack, [7])

    def test_unwritable_file_and_retry(self):
        self.path.write_bytes(b'\\ notes\n')
        self.vm.feed_line(': square dup * ;')
        self.path.chmod(0o444)
        try:
            with self.assertRaises(PermissionError):
                self.vm.feed_line('save-words')
            self.assertEqual(self.vm._changed_names(), ['square'])
            self.assertEqual(self.path.read_bytes(), b'\\ notes\n')
        finally:
            self.path.chmod(0o644)
        self.vm.feed_line('save-words')
        self.assertEqual(self.vm._changed_names(), [])

    def _interrupt_save(self, vm, edit=False):
        replace = vm._library._replace

        def publish(path, original, data):
            replace(path, original, data)
            if edit:
                path.write_bytes(data + b': external 9 ;\n')
            raise KeyboardInterrupt

        with unittest.mock.patch.object(vm._library, '_replace', publish):
            with self.assertRaises(KeyboardInterrupt):
                vm.feed_line('save-words')

    def test_interrupted_save_retry_after_publication(self):
        from pfsh import Shell

        for launcher in (Forth, Shell):
            with self.subTest(launcher=launcher.__name__):
                path = self.path.with_name(launcher.__name__ + '.fs')
                vm = launcher()
                vm.feed_line(f'"{path.as_posix()}" to save-file checkpoint')
                vm.feed_line(': six 6 ; save-words : answer six 7 * ;')
                self._interrupt_save(vm)
                published = path.read_bytes()
                self.assertEqual(vm._changed_names(), ['answer'])
                with unittest.mock.patch.object(vm._library, '_replace') as write:
                    vm.feed_line('save-words')
                    write.assert_not_called()
                self.assertEqual(vm._changed_names(), [])
                self.assertEqual(path.read_bytes(), published)
                self.assertEqual(published.count(b': answer '), 1)
                fresh = launcher()
                fresh.load_file(path)
                fresh.feed_line('answer')
                self.assertEqual(fresh.stack, [42])

    def test_interrupted_save_rejects_external_edits(self):
        self.vm.feed_line(': first 1 ; save-words : second 2 ;')
        self._interrupt_save(self.vm, edit=True)
        edited = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'changed on disk'):
            self.vm.feed_line('save-words')
        self.assertEqual(self.path.read_bytes(), edited)
        self.assertEqual(self.vm._changed_names(), ['second'])

    def test_interrupted_save_rejects_edit_after_first_save(self):
        self.vm.feed_line(': first 1 ;')
        self._interrupt_save(self.vm)
        published = self.path.read_bytes()
        edited = published + b': external 9 ;\n'
        self.path.write_bytes(edited)
        with self.assertRaisesRegex(ValueError, 'changed on disk'):
            self.vm.feed_line('save-words')
        self.assertEqual(self.path.read_bytes(), edited)
        self.assertEqual(self.vm._changed_names(), ['first'])
        self.path.write_bytes(published)
        self.vm.feed_line('save-words')
        self.assertEqual(self.vm._changed_names(), [])

    def test_interrupted_save_before_publication(self):
        self.vm.feed_line(': first 1 ; save-words : second 2 ;')
        original = self.path.read_bytes()
        with unittest.mock.patch('os.replace', side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.vm.feed_line('save-words')
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(self.vm._changed_names(), ['second'])
        self.vm.feed_line('save-word second')
        self.assertEqual(self.vm._changed_names(), [])
        self.assertEqual(self.path.read_bytes().count(b': second '), 1)

    def test_manual_edits_and_failed_replacement(self):
        original = b'\\ original\n'
        self.path.write_bytes(original)
        self.vm.feed_line(': a 1 ;')
        with unittest.mock.patch('os.replace', side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                self.vm.feed_line('save-words')
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])
        self.assertEqual(self.vm._changed_names(), ['a'])
        self.vm.feed_line('save-words : b 2 ;')
        edited = self.path.read_bytes().replace(b': a 1 ;', b': a 9 ;')
        self.path.write_bytes(edited)
        for vm in (self.vm, Forth()):
            vm.feed_line(f'"{self.path.as_posix()}" to save-file : b 2 ;')
            with self.assertRaisesRegex(ValueError, 'conflict'):
                vm.feed_line('save-words')
            self.assertEqual(vm._changed_names(), ['b'])
            self.assertEqual(self.path.read_bytes(), edited)

    def test_protect_configuration_and_manual_names(self):
        home = str(self.path.parent)
        with unittest.mock.patch.dict(os.environ, HOME=home, USERPROFILE=home):
            self.vm.feed_line('"~/.config/pyforth/pyforth.fs" to save-file'
                              ' : test 1 ;')
            with self.assertRaisesRegex(ValueError, 'configuration'):
                self.vm.feed_line('save-words')
        self.path.write_text(': TEST 7 ;')
        self.vm.feed_line(f'"{self.path.as_posix()}" to save-file')
        with self.assertRaisesRegex(ValueError, 'conflict'):
            self.vm.feed_line('save-words')
        self.assertEqual(self.path.read_text(), ': TEST 7 ;')


class TestForth(unittest.TestCase):
    """Built-in unit test suite (run via: ./pyforth.py --test)."""

    def setUp(self):
        self.f = Forth()

    def eval_line(self, code_str):
        self.f.feed_tokens(self.f.tokenize(code_str))
        return self.f.stack

    def test_checkpoint_tracks_bindings_not_cell_writes(self):
        self.eval_line('1 value x variable v synonym twice dup checkpoint')
        self.eval_line('2 to x 3 v ! :noname 5 ; drop')
        self.assertEqual(self.f._changed_names(), [])
        self.eval_line('synonym twice dup synonym done then 4 constant n')
        self.eval_line(': dup 7 ; : unfinished')
        self.f._cancel_input()
        self.assertEqual(self.f._changed_names(), ['twice', 'done', 'n', 'dup'])

    def test_marker_across_checkpoint(self):
        self.eval_line(': x 1 ; marker undo : x 2 ; checkpoint undo')
        self.assertEqual(self.f._changed_names(), ['x'])
        self.assertEqual(self.eval_line('x'), [1])
        self.eval_line('checkpoint')
        self.assertEqual(self.f._changed_names(), [])

    def test_definition_source_boundaries(self):
        first = ': Msg "a ; b" ;  ( flag ) ImMeDiAtE'
        self.eval_line(first + ' : Other 2 ; other')
        self.assertEqual(self.f.lookup('msg').source_text, first)
        self.assertEqual(self.f.lookup('other').source_text, ': Other 2 ;')
        self.assertEqual(self.f.stack, [2])

    def test_definition_source_recovery(self):
        self.f.feed_line(': broken 1')
        self.f._cancel_input()
        self.f.feed_line('true if')
        self.f.feed_line('  : Good')
        self.f.feed_line('    ( comment )')
        self.f.feed_line('    42 ;')
        self.f.feed_line('then')
        self.assertEqual(self.f.lookup('good').source_text,
                         '  : Good\n    ( comment )\n    42 ;')
        self.assertNotIn('broken', self.f.words)

    def test_string_escapes(self):
        self.eval_line(r'"A\nB\tC\rD\a\b\f\v\\\"\'"')
        self.assertEqual(self.f.stack, ['A\nB\tC\rD\a\b\f\v\\"\''])

    def test_string_numeric_and_unicode_escapes(self):
        self.eval_line(r'"\0\101\x42\u03b1\U0001f642\N{SNOWMAN}"')
        self.assertEqual(self.f.stack, ['\0AB\u03b1\U0001f642\u2603'])

    def test_every_string_form_takes_escapes(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.eval_line(r'"a\tb" s" c\td" ." e\tf" .( g\th)')
        self.assertEqual(self.f.stack, ['a\tb', 'c\td'])
        self.assertEqual(out.getvalue(), 'e\tfg\th')
        with self.assertRaisesRegex(ForthThrow, 'i\tj'):
            self.eval_line(r'true abort" i\tj"')

    def test_compiled_strings_take_escapes(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.eval_line(r': greet "Hi\n" type s" there\n" type ." done\t!" ;')
            self.eval_line('greet')
        self.assertEqual(out.getvalue(), 'Hi\nthere\ndone\t!')

    def test_string_spaces_and_quotes(self):
        self.eval_line(r'" x" s"  y" "say \"hi\""')
        self.assertEqual(self.f.stack, [' x', ' y', 'say "hi"'])

    def test_unknown_escapes_are_kept(self):
        self.eval_line(r'"\d \z C:\\new"')
        self.assertEqual(self.f.stack, [r'\d \z C:\new'])

    def test_escape_boundaries(self):
        self.eval_line(r'"café \7777 \\n \d \N{SNOWMAN}"')
        self.assertEqual(self.f.stack, ['café \u01ff7 \\n \\d ☃'])
        for source in (r'"\N"', r'"\U123"', r'"\x０１"'):
            with self.subTest(source=source), self.assertRaises(SyntaxError):
                self.eval_line(source)

    def test_adjacent_string_words_and_literal_names(self):
        self.eval_line('s"one"s"two" char ( char "')
        self.assertEqual(self.f.stack, ['one', 'two', 40, 34])

    def test_removed_escape_words(self):
        self.assertEqual(self.eval_line(r'[defined] s\" [defined] .\"'),
                         [False, False])

    def test_invalid_strings(self):
        for source in (r'"\x1"', r'"\uD800"', r'"\U00110000"',
                       r'"\N{NOT A UNICODE NAME}"', '"missing', r'"open\"',
                       r's" open\"', r': bad "\x" ;'):
            with self.subTest(source=source), self.assertRaises(SyntaxError):
                self.eval_line(source)

    def test_arithmetic_and_mixed_types(self):
        self.assertEqual(self.eval_line('2 3 + 4 *'), [20])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('"Hi, " "Forth" +'), ["Hi, Forth"])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('2.5 4 *'), [10.0])

    def test_float_math_words(self):
        self.eval_line('16 sqrt')
        self.assertEqual(self.f.stack, [4.0])
        self.f.stack.clear()
        self.eval_line('pi 2 / sin')
        self.assertAlmostEqual(self.f.stack[0], 1.0)
        self.f.stack.clear()
        self.eval_line('2 8 **')
        self.assertEqual(self.f.stack, [256])

    def test_return_stack_words(self):
        self.eval_line('10 20 >r r@ + r> +')
        self.assertEqual(self.f.stack, [50])

    def test_multiline_definitions_and_see(self):
        self.eval_line(': cube ( n -- n^3 )')
        self.assertTrue(self.f.compiling)
        self.eval_line('  dup dup * *')
        self.eval_line('; 3 cube')
        self.assertFalse(self.f.compiling)
        self.assertEqual(self.f.stack, [27])
        self.assertEqual(self.f.words['cube'].source, ['dup', 'dup', '*', '*'])

    def test_multiline_interactive_blocks(self):
        self.eval_line('0 4 0 do')
        self.assertTrue(bool(self.f.pending_tokens))
        self.eval_line('  i +')
        self.eval_line('loop')
        self.assertFalse(bool(self.f.pending_tokens))
        self.assertEqual(self.f.stack, [6])

    def test_endif_alias(self):
        self.f.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'pyforth.fs'))
        self.assertEqual(self.eval_line('true if 1 else 2 endif false if 3 else 4 endif'),
                         [1, 4])
        self.f.stack.clear()
        self.assertEqual(
            self.eval_line(': choose if 1 if 2 else 3 endif else 4 then ; true choose'),
            [2],
        )

    def test_endif_multiline_and_help(self):
        self.f.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'pyforth.fs'))
        self.eval_line('true if')
        self.assertTrue(self.f.pending_tokens)
        self.eval_line('  7')
        self.eval_line('endif')
        self.assertFalse(self.f.pending_tokens)
        self.assertEqual(self.f.stack, [7])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.eval_line('help endif')
        self.assertIn('then: ( -- ) End of IF', out.getvalue())

    def test_recursive_countdown(self):
        """Nested calls must fit the original interpreter's recursion budget."""
        # Older CPython versions count an extra level for callable objects.
        depth = 112 if sys.version_info < (3, 12) else 130
        self.f.feed_line(f': down dup 0 > if 1 - recurse then ; {depth} down')
        self.assertEqual(self.f.stack, [0])

    def test_conditionals_case_and_loops(self):
        src = ': fact dup 1 > if dup 1 - recurse * then ; 5 fact'
        self.assertEqual(self.eval_line(src), [120])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('0 5 0 do i + loop'), [10])
        self.f.stack.clear()
        self.assertEqual(
            self.eval_line('0 10 0 do i 4 == if leave then i + loop'), [6]
        )
        self.f.stack.clear()
        self.assertEqual(
            self.eval_line('1 begin dup 10 < while 2 * repeat'), [16]
        )
        self.f.stack.clear()
        case_src = (
            ': kind case 1 of "a" endof 2 of "b" endof "c" endcase ; '
            '2 kind 9 kind'
        )
        self.assertEqual(self.eval_line(case_src), ["b", "c"])

    def test_exit_early_return(self):
        src = ': check dup 0 < if drop -1 exit then 2 * ; -5 check 4 check'
        self.assertEqual(self.eval_line(src), [-1, 8])

    def test_xt_defer_and_higher_order(self):
        self.eval_line("' + 2 3 rot execute")
        self.assertEqual(self.f.stack, [5])
        self.f.stack.clear()
        self.eval_line(": sq dup * ; defer op ' sq is op 4 op")
        self.assertEqual(self.f.stack, [16])
        self.f.stack.clear()
        self.eval_line("[] 1 append 2 append 3 append ' sq map")
        self.assertEqual(self.f.stack, [[1, 4, 9]])
        self.f.stack.clear()
        self.eval_line(': big 2 > ;')
        self.eval_line("[] 1 append 2 append 3 append 4 append ' big filter")
        self.assertEqual(self.f.stack, [[3, 4]])

    def test_string_and_sequence_words(self):
        res = self.eval_line('"a,b,c" "," split "-" join')
        self.assertEqual(res, ["a-b-c"])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('"  Hello  " strip upper'), ["HELLO"])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('"abcdef" 2 5 slice'), ["cde"])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('42 "val={}" format'), ["val=42"])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('5 1 range 2 get'), [3])
        self.f.stack.clear()
        self.assertEqual(
            self.eval_line('5 1 range 1 3 slice 3 in?'), [True]
        )

    def test_variables_collections_and_marker(self):
        self.eval_line('variable acc 10 acc ! 5 acc +! acc @')
        self.assertEqual(self.f.stack, [15])
        self.f.stack.clear()
        self.eval_line('marker -scratch : tmp 99 ; tmp')
        self.assertEqual(self.f.stack, [99])
        self.f.stack.clear()
        self.eval_line('-scratch')
        self.assertNotIn('tmp', self.f.words)
        self.eval_line('{} 42 "answer" set "answer" get')
        self.assertEqual(self.f.stack, [42])
        self.f.stack.clear()
        self.eval_line('[] 1 append 2 append len')
        self.assertEqual(self.f.stack, [2])

    def test_for_iterables_and_indices(self):
        self.assertEqual(self.eval_line('[] for 99 endfor'), [])
        self.assertEqual(self.eval_line('"abc" for i swap endfor'),
                         [0, 'a', 1, 'b', 2, 'c'])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('{} 10 "a" set 20 "b" set for endfor'),
                         ['a', 'b'])

    def test_for_nested_leave_and_cleanup(self):
        self.assertEqual(self.eval_line(
            ': pairs 2 0 range for drop 3 0 range for drop j i endfor endfor ; pairs'),
            [0, 0, 0, 1, 0, 2, 1, 0, 1, 1, 1, 2])
        self.assertEqual(self.f.loops, [])
        self.f.stack.clear()
        self.assertEqual(self.eval_line(
            '5 0 range for dup 2 == if drop leave then endfor'), [0, 1])
        self.assertEqual(self.f.loops, [])

    def test_for_multiline_and_errors(self):
        self.eval_line('0 3 0 range for')
        self.assertTrue(self.f.pending_tokens)
        self.eval_line('+')
        self.eval_line('endfor')
        self.assertEqual(self.f.stack, [3])
        self.assertFalse(self.f.pending_tokens)
        self.f.stack.clear()
        with self.assertRaises(SyntaxError):
            self.f.run_tokens(self.f.tokenize('[] for 1'))
        self.assertEqual(self.f.loops, [])

    def test_leave_and_continue_in_counted_and_for_loops(self):
        self.assertEqual(self.eval_line(
            '0 6 0 do i 2 == if continue then i 4 == if leave then i + loop'), [4])
        self.f.stack.clear()
        self.assertEqual(self.eval_line(
            '5 0 range for dup 2 == if drop continue then '
            'dup 4 == if drop leave then endfor'), [0, 1, 3])
        self.assertEqual(self.f.loops, [])

    def test_leave_and_continue_in_stepped_loop(self):
        self.assertEqual(self.eval_line(
            '0 6 0 do i 2 == if 2 continue then i + 2 +loop'), [4])
        self.assertEqual(self.f.loops, [])

    def test_leave_and_continue_in_begin_loops(self):
        for source in (
            '0 begin 1 + dup 2 == if continue then dup 4 == until',
            '0 begin 1 + dup 2 == if continue then dup 4 == if leave then again',
            '0 begin dup 5 < while 1 + dup 2 == if continue then '
            'dup 4 == if leave then repeat',
        ):
            with self.subTest(source=source):
                self.f.stack.clear()
                self.assertEqual(self.eval_line(source), [4])

    def test_loop_control_is_local_to_innermost_loop(self):
        self.assertEqual(self.eval_line(
            '0 3 0 do 4 0 do i 2 == if leave then 1 + loop loop'), [6])
        self.assertEqual(self.f.loops, [])
        self.f.stack.clear()
        self.assertEqual(self.eval_line(
            '0 3 0 do begin 1 + leave again i + loop'), [6])
        self.assertEqual(self.f.loops, [])

    def test_loop_control_through_word_and_catch(self):
        self.f.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'pyforth.fs'))
        self.assertEqual(self.eval_line(
            ": skip continue ; : stop break ; "
            "0 5 0 do i 1 == if ['] skip catch then "
            "i 3 == if ['] stop catch then i + loop"), [2])
        self.assertEqual(self.f.loops, [])
        for word in ('break', 'continue', 'leave'):
            with self.subTest(word=word), self.assertRaisesRegex(Exception, 'outside a loop'):
                self.eval_line(word)

    def test_list_operations(self):
        self.assertEqual(self.eval_line('[] 1 append 2 append [] 3 append extend'),
                         [[1, 2, 3]])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('[] 1 append 3 append 1 2 insert'), [[1, 2, 3]])
        self.assertEqual(self.eval_line('2 remove'), [[1, 3]])
        self.assertEqual(self.eval_line('dup 1 pop'), [[1], 3])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('[] 4 append 4 append dup 4 count swap 4 index'),
                         [2, 0])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('"abc" list copy 0 "z" insert'),
                         [['z', 'a', 'b', 'c']])

    def test_tuples_and_comments(self):
        self.assertEqual(self.eval_line('() ( empty tuple )'), [()])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('[] 10 append 20 append tuple'), [(10, 20)])
        self.assertEqual(self.eval_line('dup len swap 1 get'), [2, 20])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('"abc" tuple list'), [['a', 'b', 'c']])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('{} 42 "answer" set items for endfor'),
                         [('answer', 42)])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('[] tuple'), [()])

    def test_dictionary_operations(self):
        self.assertEqual(self.eval_line('{} 42 "answer" set "answer" in?'), [True])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('{} 42 "answer" set "missing" 9 get-default'), [9])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('{} 42 "answer" set dup values swap items'),
                         [[42], [('answer', 42)]])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('{} 1 "a" set {} 2 "b" set update "a" delete'),
                         [{'b': 2}])
        self.assertEqual(self.eval_line('items dict'), [{'b': 2}])

    def test_constant_and_value(self):
        self.eval_line('100 constant max-items max-items')
        self.assertEqual(self.f.stack, [100])
        self.f.stack.clear()
        self.eval_line('10 value counter counter 25 to counter counter')
        self.assertEqual(self.f.stack, [10, 25])
        self.f.stack.clear()

    def test_printed_comment_delimiters(self):
        for line in ('.(', '.( unfinished', '.(unfinished'):
            with self.assertRaisesRegex(SyntaxError, "Unclosed"):
                self.f.tokenize(line)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.eval_line('.(hello) .( world)')
        self.assertEqual(out.getvalue(), 'helloworld')

    def test_tokenizer_keeps_definition_source_spans(self):
        source = ': name char X constant answer'
        tokens = self.f.tokenize(source)
        self.assertEqual(tokens, [':', 'name', 'char', 'X', 'constant', 'answer'])
        self.assertEqual(tokens.spans, {0: (0, 1), 3: (12, 13),
                                        4: (14, 22), 5: (23, 29)})

    def test_missing_definition_name(self):
        with self.assertRaisesRegex(SyntaxError, "Missing name"):
            self.eval_line(': ;')

    def test_execution_token_display_and_call(self):
        self.eval_line("' dup :noname 42 ;")
        self.assertEqual(repr(self.f.stack), '[<xt dup>, <xt anonymous>]')
        self.assertEqual(self.eval_line('execute swap execute'), [42, 42])

    def test_constant_source(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.eval_line('42 constant answer help answer see answer')
        self.assertEqual(out.getvalue(),
                         '42 constant answer\n42 constant answer ')

    def test_comment_whitespace(self):
        self.assertEqual(self.eval_line('1 (\tcomment) 2 \\ rest'), [1, 2])

    def test_unclosed_plain_strings(self):
        for source in ('"missing', 's" missing', '." missing', 'abort" missing',
                       ': bad s" missing', ': bad ." missing'):
            with self.subTest(source=source), self.assertRaisesRegex(
                    SyntaxError, 'Unclosed string literal'):
                self.eval_line(source)

    def test_comments_and_loop_exit(self):
        self.assertEqual(self.eval_line('1 ( if ) 2 \\ then'), [1, 2])
        self.f.stack.clear()
        self.eval_line(': find 10 0 do i 3 == if i exit then loop -1 ;')
        self.assertEqual(self.eval_line('find'), [3])
        self.f.stack.clear()
        self.eval_line(': n case 1 of 2 case 2 of 20 endof endcase endof '
                       '0 endcase ;')
        self.assertEqual(self.eval_line('1 n 5 n'), [20, 0])

    def test_synonym(self):
        self.eval_line('synonym plus + 2 3 plus')
        self.assertEqual(self.f.stack, [5])
        self.f.stack.clear()
        self.eval_line('1 value n synonym m n 7 to m n')
        self.assertEqual(self.f.stack, [7])

    def test_defining_words_marker_and_new_words(self):
        self.eval_line(': enum dup constant 1 + ;')
        self.assertEqual(self.eval_line('0 enum a enum b drop a b'), [0, 1])
        self.f.stack.clear()
        self.eval_line(': sq dup * ; marker m : sq 0 ; m')
        self.assertEqual(self.eval_line('3 sq'), [9])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('17 5 /mod 0 ?dup 2 ?dup'),
                         [2, 3, 0, 2, 2])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('3 3 do i loop depth'), [0])


    def test_core_helpers(self):
        self.f.load_file(MODULAR / 'pyforth.fs')
        self.assertEqual(self.eval_line('5 1+ 1- 2 * 2 // 3 min 9 max'), [9])

    def test_python_block(self):
        for line in ('py:', '    def twice(x):', '        return x * 2',
                     '', '    push(1)', ';py'):
            self.f.feed_line(line)
        self.assertEqual(self.eval_line('1 "twice" py-call'), [2])

    def test_standard_additions(self):
        cases = {
            '6 3 xor  10 3 4 */  10 3 4 */mod': [5, 7, 2, 7],
            's" Hi"  char A  bl': ['Hi', 65, 32],
            ': a char z ; a': [122],
            ':noname 6 7 * ; execute': [42],
            's" 2 3 +" evaluate': [5],
            ": boom 9 9 5 throw ; 1 ' boom catch": [1, 5],
            ": ok 2 ; ' ok catch": [2, 0],
            ': chk dup 0 < abort" negative" ; -1 \' chk catch': [-1, -2],
            "' drop catch": ['Stack underflow'],
        }
        for code, expected in cases.items():
            self.f.stack.clear()
            self.assertEqual(self.eval_line(code), expected, code)
        with self.assertRaisesRegex(ForthThrow, 'bad'):
            self.eval_line('1 abort" bad"')


    def test_numeric_conversion_and_output(self):
        self.assertEqual(self.eval_line('hex FF decimal'), [255])
        self.f.stack.clear()
        self.assertEqual(self.eval_line(': n hex $FF ;'), [])
        # A base change inside a definition executes at runtime.
        self.assertEqual(self.eval_line('n decimal'), [255])

    def test_numeric_output_and_base_validation(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.eval_line('hex FF . decimal 42 5 .r')
        self.assertEqual(out.getvalue(), 'FF    42')
        self.assertEqual(self.eval_line('base @'), [10])
        with self.assertRaises(ValueError):
            self.eval_line('1 base !')
        self.assertEqual(self.f.vars['base'], 10)

    def test_assert(self):
        self.assertEqual(self.eval_line('1 assert'), [])
        with self.assertRaises(ForthThrow) as caught:
            self.eval_line('0 assert')
        self.assertEqual(caught.exception.code, -256)

    def test_removed_words(self):
        names = self.f._all_word_names()
        removed = """2over 2rot 2nip 2tuck -rot 2>r 2r> 2r@ rdepth 2constant create does> allot , here cell cells cell+ align aligned 2! 2@ 2variable fill erase move dump bounds on off <# # #s #> hold sign >number s>number? environment? u. u.r compare search /string -leading -trailing""".split()
        self.assertEqual([w for w in removed if w in names], [])

    def test_fetch_and_store_need_a_variable(self):
        for source in ('5 @', '1 "nope" !', '1 "nope" +!'):
            with self.subTest(source), self.assertRaises(NameError):
                self.eval_line(source)
            self.f._reset()

    def test_stepped_ranges(self):
        self.assertEqual(self.eval_line('1 20 2 range-step'), [list(range(1, 20, 2))])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('9 -1 -2 range-step'), [[9, 7, 5, 3, 1]])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('0 5 -1 range-step 5 0 1 range-step'), [[], []])
        self.f.stack.clear()
        with self.assertRaises(ValueError):
            self.eval_line('0 5 0 range-step')
        self.assertEqual(self.eval_line('5 1 range'), [[1, 2, 3, 4]])

    def test_collection_library_helpers(self):
        self.f.load_file(MODULAR / 'stdlib.fs')
        self.f.load_file(MODULAR / 'extras.fs')
        self.assertEqual(self.eval_line('5 0 range first 5 0 range last'), [0, 4])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('5 0 range 1 skip 5 0 range 2 take 5 0 range 2 skip'),
                         [[1, 2, 3, 4], [0, 1], [2, 3, 4]])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('5 0 range -1 take 5 0 range -1 skip [] len 0=='),
                         [[], [0, 1, 2, 3, 4], True])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('3 0 range "ab" zip'), [[(0, 'a'), (1, 'b')]])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('"ab" enumerate'), [[(0, 'a'), (1, 'b')]])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('[] [] 1 append append [] 2 append append flatten'),
                         [[1, 2]])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('[] [] 1 append append [] 1 append append unique'), [[[1]]])

    def test_collection_predicates_and_merge(self):
        self.f.load_file(MODULAR / 'stdlib.fs')
        self.f.load_file(MODULAR / 'extras.fs')
        self.assertEqual(self.eval_line(
            "3 0 range :noname 0 > ; any? 3 0 range :noname 0 > ; all? "
            "3 0 range :noname 0 > ; find [] :noname 0 > ; find [] :noname 0 > ; all?"),
            [True, False, 1, True, None, False, True])
        self.f.stack.clear()
        self.assertEqual(self.eval_line(
            '{} 1 "a" set dup {} 2 "a" set 3 "b" set merged'),
            [{'a': 1}, {'a': 2, 'b': 3}])

    def test_library_array(self):
        self.f.load_file(MODULAR / 'stdlib.fs')
        self.f.load_file(MODULAR / 'extras.fs')
        self.eval_line('3 array v v 42 1 set drop v')
        self.assertEqual(self.f.stack, [[0, 42, 0]])

    def test_loop_steps(self):
        self.assertEqual(self.eval_line('0 10 0 do i + 2 +loop'), [20])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('0 0 5 do i + -2 +loop'), [9])
        for code in ('5 0 do 0 +loop', '5 0 do -1 +loop',
                     '0 5 do 1 +loop', '0 5 do loop'):
            with self.subTest(code=code):
                self.f._reset()
                with self.assertRaises(ValueError):
                    self.eval_line(code)
                self.assertEqual(self.f.loops, [])

    def test_relative_include(self):
        with tempfile.TemporaryDirectory() as root:
            child = os.path.join(root, 'child.fs')
            parent = os.path.join(root, 'parent.fs')
            with open(child, 'w', encoding='utf-8') as handle:
                handle.write('42\n')
            with open(parent, 'w', encoding='utf-8') as handle:
                handle.write('"child.fs" include\n')
            self.f.load_file(parent)
            self.assertEqual(self.f.stack, [42])
            self.assertEqual(self.f.source_dirs, [])

    def test_redefinition_addresses_and_status(self):
        self.eval_line(': x 1 ; variable x')
        self.assertIsNone(self.f.words['x'].source)
        for bad in (': if ;', '1 constant then', '5 @'):
            with self.subTest(bad), self.assertRaises(
                    (SyntaxError, NameError)):
                self.eval_line(bad)
            self.f._reset()
        self.eval_line('"exit 3" system')
        self.assertEqual(self.f.stack, [3])

    def test_early_binding(self):
        self.f.load_file(MODULAR / 'pyforth.fs')
        self.eval_line(': a 1 ; : b a ; : a 2 ; b a')
        self.assertEqual(self.f.stack, [1, 2])
        self.f.stack.clear()
        self.eval_line(': sq dup * ; : sq sq 1+ ; 3 sq')
        self.eval_line(': f dup 1 > if dup 1- recurse * then ; : g f ;')
        self.eval_line(': f drop 0 ; 4 g')
        self.assertEqual(self.f.stack, [10, 24])

    def test_throw_location(self):
        with self.assertRaises(ForthThrow) as caught:
            self.f.load_stream(io.StringIO('1\n5 throw\n'), 'lib.fs')
        self.assertEqual(str(caught.exception), 'lib.fs:2: THROW 5')
        self.assertEqual(caught.exception.code, 5)

    def test_every_word_has_help(self):
        self.assertEqual(set(self.f._all_word_names()) - set(DOCS), set())

    def test_arguments_and_environment(self):
        self.f.args = ['prog', 'a', 'b']
        self.eval_line('argc next-arg argc 1 arg 9 arg next-arg next-arg')
        self.assertEqual(self.f.stack, [3, 'a', 2, 'b', '', 'b', ''])
        self.f.stack.clear()
        with unittest.mock.patch.dict(os.environ):
            self.eval_line('"hi" "PF_T" setenv "PF_T" getenv')
            self.eval_line('"PF_T" unsetenv "PF_T" getenv')
        self.assertEqual(self.f.stack, ['hi', ''])

    def test_script_arguments(self):
        with tempfile.TemporaryDirectory() as root:
            path = os.path.join(root, 'tool.fs')
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write('#!/usr/bin/env -S pyforth.py --script\n'
                             'next-arg type space accept type cr 3 (bye)\n')
            result = subprocess.run(
                [sys.executable, pyforth.__file__, '--script', path,
                 '--help'],
                input='in\n', text=True, capture_output=True, timeout=5,
                env={**os.environ, 'HOME': root},
            )
        self.assertEqual(result.stdout, '--help in\n', result.stderr)
        self.assertEqual(result.returncode, 3)

    def test_locals(self):
        self.f.load_file(MODULAR / 'pyforth.fs')
        self.eval_line(': f {: a b | c -- n :} a b - to c c c * ;')
        self.eval_line(': g {: a :} a 1 > if a 1- recurse a * else 1 then ;')
        self.eval_line('10 3 f 5 g')
        self.assertEqual(self.f.stack, [49, 120])
        with self.assertRaises(SyntaxError):
            self.eval_line(': h {: a')

    def test_files_shell_and_require(self):
        with tempfile.TemporaryDirectory() as root:
            # Backslashes in quoted Forth strings introduce escapes.
            data = (Path(root) / 'data.txt').as_posix()
            lib = (Path(root) / 'lib.fs').as_posix()
            self.eval_line(f'"1" "{lib}" write-file')
            self.eval_line(f'"{lib}" require "{lib}" require')
            self.eval_line(f'"hi" "{data}" write-file "{data}" read-file')
            separator = '&' if os.name == 'nt' else ';'  # cmd.exe vs sh
            self.eval_line(f'"echo out{separator} exit 2" sh> $?')
        self.assertEqual(self.f.stack, [1, 'hi', 'out', 2])

    def test_broken_pipe_and_stderr(self):
        with tempfile.TemporaryDirectory() as root:
            env = {**os.environ, 'HOME': root}
            cmd = [sys.executable, pyforth.__file__, '-e']
            with subprocess.Popen(
                    cmd + ['begin 1 . again'], env=env,
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE) as proc:
                proc.stdout.read(10)
                proc.stdout.close()
                self.assertEqual(proc.stderr.read(), b'')
                self.assertEqual(proc.wait(timeout=5), 141)
            result = subprocess.run(
                cmd + ['"bad" etype ecr'], env=env, input='',
                capture_output=True, text=True, timeout=5)
        self.assertEqual((result.stdout, result.stderr), ('', 'bad\n'))

    def test_config_files(self):
        with tempfile.TemporaryDirectory() as root:
            app = os.path.join(root, 'app')
            home = os.path.join(root, 'home')
            os.makedirs(app)
            os.makedirs(os.path.join(home, '.config', 'pyforth'))
            script = shutil.copy(pyforth.__file__, app)
            for directory in ('forth', 'shell'):
                shutil.copytree(MODULAR / directory, Path(app) / directory)
            link = os.path.join(root, 'link')
            try:
                os.symlink(script, link)
            except OSError:  # Windows needs extra rights to make links
                link = script
            for path, text in (
                    (os.path.join(app, 'pyforth.fs'), '1'),
                    (os.path.join(home, '.config', 'pyforth', 'pyforth.fs'), '2')):
                with open(path, 'w', encoding='utf-8') as handle:
                    handle.write(text + '\n')
            result = subprocess.run(
                [sys.executable, link, '-e', '.s'], input='',
                capture_output=True, text=True, timeout=5,
                env={**os.environ, 'HOME': home, 'USERPROFILE': home,
                     'PYTHONPATH': os.pathsep.join(filter(None, (
                         app, os.environ.get('PYTHONPATH', ''))))})
        self.assertEqual(result.stdout, '<2> 1 2 \n', result.stderr)

    def test_personal_symlink_keeps_bundled_require_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            personal = home / '.config' / 'pyforth' / 'pyforth.fs'
            personal.parent.mkdir(parents=True)
            try:
                personal.symlink_to(MODULAR / 'pyforth.fs')
            except (OSError, NotImplementedError) as error:
                self.skipTest(f"Cannot create symlinks: {error}")
            with unittest.mock.patch.object(Path, 'home', return_value=home):
                self.assertEqual(pyforth.config_files(), [str(MODULAR / 'pyforth.fs')])
            env = dict(os.environ, HOME=folder, USERPROFILE=folder)
            for launcher in ('pyforth.py', 'pfsh.py'):
                with self.subTest(launcher=launcher):
                    result = subprocess.run(
                        [sys.executable, MODULAR / launcher, '--no-repl',
                         '-e', '41 1+ .'], cwd=folder, env=env,
                        input='', text=True, capture_output=True, timeout=5)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.strip(), '42')

    def test_cli_stdin_and_options(self):
        with tempfile.TemporaryDirectory() as root:
            env = os.environ.copy()
            env['HOME'] = root
            cmd = [sys.executable, pyforth.__file__]
            def run(args, source=''):
                return subprocess.run(
                    cmd + args, input=source, text=True, capture_output=True,
                    timeout=5, env=env,
                )
            result = run(['--no-repl'], '2 3 + . cr\n')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, '5 \n')
            result = run(['-e', '10', '-'], '2 + . cr\n')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, '12 \n')
            result = run([], '1\nunknown-word\n')
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('<stdin>:2:', result.stderr)
            result = run(['--no-repl', '-e', ': x'])
            self.assertIn('Unclosed', result.stderr)
            self.assertIn('Usage:', run(['--help']).stdout)
            self.assertIn('Usage:', run(['-h']).stdout)
            self.assertIn('unknown option -z', run(['-z']).stderr)
            self.assertIn(VERSION, run(['--version']).stdout)


class TestNewWords(unittest.TestCase):
    def test_defined_is_resolved_at_compile_time(self):
        forth = Forth()
        forth.feed_line('[defined] dup [undefined] missing')
        forth.feed_line(': check [defined] future [undefined] dup ; : future 1 ; check')
        self.assertEqual(forth.stack, [True, True, False, False])

    def test_file_lines_and_errors(self):
        forth = Forth()
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'lines.txt')
            forth.push(path)
            forth.feed_line('w/o create-file')
            handle, ior = forth.stack
            self.assertEqual(ior, 0)
            forth.stack.clear()
            forth.push('hello')
            forth.push(handle)
            forth.feed_line('write-line')
            self.assertEqual(forth.stack.pop(), 0)
            forth.push('')
            forth.push(handle)
            forth.feed_line('write-line')
            self.assertEqual(forth.stack.pop(), 0)
            forth.push(handle)
            forth.feed_line('close-file')
            self.assertEqual(forth.stack.pop(), 0)
            forth.push(path)
            forth.feed_line('r/o open-file')
            handle, ior = forth.stack
            self.assertEqual(ior, 0)
            forth.stack.clear()
            for expected in [('hello', True, 0), ('', True, 0), ('', False, 0)]:
                forth.push(handle)
                forth.feed_line('read-line')
                self.assertEqual(tuple(forth.stack), expected)
                forth.stack.clear()
            forth.push(handle)
            forth.feed_line('close-file')
            self.assertEqual(forth.stack.pop(), 0)
            forth.push(os.path.join(directory, 'missing'))
            forth.feed_line('r/o open-file')
            handle, ior = forth.stack
            self.assertIsNone(handle)
            self.assertNotEqual(ior, 0)

    def test_open_write_mode_does_not_truncate(self):
        forth = Forth()
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'existing.txt')
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write('abc')
            forth.push(path)
            forth.feed_line('w/o open-file')
            handle, ior = forth.stack
            self.assertEqual(ior, 0)
            handle.close()
            with open(path, encoding='utf-8') as handle:
                self.assertEqual(handle.read(), 'abc')

    def test_monotonic_milliseconds(self):
        forth = Forth()
        with unittest.mock.patch('pyforth.time.monotonic_ns',
                                 side_effect=[1_234_999_999, 1_238_000_000]):
            forth.feed_line('mono-ms mono-ms')
        self.assertEqual(forth.stack, [1234, 1238])

    def test_string_prefix_and_suffix(self):
        forth = Forth()
        forth.feed_line('"hello.fs" "hello" starts-with? "hello.fs" ".fs" ends-with?')
        forth.feed_line('"Hello" "hello" starts-with? "" "" ends-with?')
        self.assertEqual(forth.stack, [True, True, False, True])

    def test_path_helpers(self):
        forth = Forth()
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'example.txt')
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write('hello')
            forth.push(directory)
            forth.push('example.txt')
            forth.feed_line('path-join')
            self.assertEqual(forth.pop(), path)
            forth.push(path)
            forth.feed_line('file-exists?')
            forth.push(directory)
            forth.feed_line('dir-exists?')
            forth.push(directory)
            forth.feed_line('file-exists?')
            forth.push(os.path.join(directory, 'missing'))
            forth.feed_line('dir-exists?')
        self.assertEqual(forth.stack, [True, True, False, False])

    def test_reduce_left_to_right(self):
        forth = Forth()
        forth.feed_line("[] 10 append 3 append 2 ' - reduce [] 42 ' + reduce")
        self.assertEqual(forth.stack, [-11, 42])
        with self.assertRaises(TypeError):
            forth.feed_line('[] 0 123 reduce')

    def test_lines_universal_boundaries(self):
        forth = Forth()
        forth.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'stdlib.fs'))
        for source, expected in [
            ('', []), ('a\r\nb\rc\n', ['a', 'b', 'c']),
            ('a\n\n', ['a', '']), ('a\u2028b', ['a', 'b']),
        ]:
            with self.subTest(source=source):
                forth.push(source)
                forth.feed_line('lines')
                self.assertEqual(forth.pop(), expected)

    def test_numeric_and_loop_boundaries(self):
        forth = Forth()
        forth.feed_line('hex FF decimal 0x10 + 0b11 +')
        self.assertEqual(forth.pop(), 274)
        forth.feed_line('0 0 5 do 1 + -1 +loop')
        self.assertEqual(forth.pop(), 5)
        forth.feed_line('0 5 5 do 1 + loop')
        self.assertEqual(forth.pop(), 0)

    def test_epoch_milliseconds(self):
        forth = Forth()
        with unittest.mock.patch('pyforth.time.time_ns', return_value=1_700_000_000_123_999_999):
            forth.feed_line('epoch')
        self.assertEqual(forth.stack, [1_700_000_000_123])
        self.assertIs(type(forth.stack[0]), int)

    def test_time_date(self):
        forth = Forth()
        forth.feed_line('time&date')
        sec, minute, hour, day, month, year = forth.stack
        self.assertTrue(0 <= sec <= 61 and 0 <= minute < 60 and 0 <= hour < 24)
        self.assertTrue(1 <= day <= 31 and 1 <= month <= 12 and year >= 1970)


class TestLibraryAndRuntime(unittest.TestCase):
    def test_formatted_local_date_and_time(self):
        forth = Forth()
        forth.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'stdlib.fs'))
        forth.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'extras.fs'))
        fixed = pyforth.time.struct_time((2024, 2, 3, 4, 5, 6, 5, 34, -1))
        with unittest.mock.patch('pyforth.time.localtime', return_value=fixed):
            forth.feed_line('hex time date decimal')
        self.assertEqual(forth.stack, ['04:05:06', '2024-02-03'])

    def test_catch_restores_both_stacks(self):
        forth = Forth()
        stack, rstack = forth.stack, forth.rstack
        forth.feed_line(": fail drop r> drop 5 throw ; 10 >r 42 ' fail catch r>")
        self.assertEqual(forth.stack, [42, 5, 10])
        self.assertIs(forth.stack, stack)
        self.assertIs(forth.rstack, rstack)
        self.assertEqual(forth.rstack, [])

    def test_catch_restores_after_python_error(self):
        forth = Forth()
        forth.feed_line(": fail drop drop ; 42 ' fail catch")
        self.assertEqual(forth.stack, [42, 'Stack underflow'])

    def test_descending_loop_requires_step_before_body(self):
        forth = Forth()
        with self.assertRaisesRegex(ValueError, 'Descending DO requires'):
            forth.feed_line('[] 0 3 do 99 append loop')
        self.assertEqual(forth.stack, [[]])
        self.assertEqual(forth.loops, [])
        forth.feed_line('drop 0 3 do i -1 +loop')
        self.assertEqual(forth.stack, [3, 2, 1])

    def test_additional_math_words(self):
        forth = Forth()
        forth.load_file(MODULAR / 'stdlib.fs')
        forth.load_file(MODULAR / 'extras.fs')
        forth.feed_line('3 4 hypot 81 isqrt 0 1 atan2')
        self.assertEqual(forth.stack, [5.0, 9, 0.0])
        forth.stack.clear()
        forth.feed_line(f'{10**40} isqrt')
        self.assertEqual(forth.stack, [10**20])
        with self.assertRaises(ValueError):
            forth.feed_line('-1 isqrt')

    def test_library_math_helpers(self):
        forth = Forth()
        forth.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'stdlib.fs'))
        forth.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'extras.fs'))
        forth.feed_line('48 18 gcd -48 18 gcd 0 0 gcd')
        forth.feed_line('48 18 lcm -4 6 lcm 0 0 lcm 0 5 lcm')
        self.assertEqual(forth.stack, [6, 6, 0, 144, 12, 0, 0])
        forth.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'extras.fs'))
        forth.feed_line('phi phi')
        self.assertAlmostEqual(forth.stack[-1], 1.618033988749895)
        self.assertEqual(forth.stack[-2], forth.stack[-1])

    def test_average_empty_list(self):
        forth = Forth()
        forth.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'stdlib.fs'))
        forth.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'extras.fs'))
        forth.feed_line("[] 2 append 4 append average [] ' average catch")
        self.assertEqual(forth.stack, [3.0, [], -2])

    def test_append_line(self):
        forth = Forth()
        forth.load_file(MODULAR / 'stdlib.fs')
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'job.log')
            forth.push('first')
            forth.push(path)
            forth.run_tokens(['append-line'])
            forth.push('second')
            forth.push(path)
            forth.run_tokens(['append-line'])
            with open(path, encoding='utf-8') as handle:
                self.assertEqual(handle.read(), 'first\nsecond\n')
        self.assertEqual(forth.stack, [])

    def test_loop_indices_in_called_words(self):
        forth = Forth()
        forth.feed_line(': idx i ; : outer j ;')
        forth.feed_line('2 0 do 2 0 do idx outer loop loop')
        self.assertEqual(forth.stack, [0, 0, 1, 0, 0, 1, 1, 1])
        self.assertEqual(forth.loops, [])

    def test_take_is_atomic(self):
        forth = Forth()
        forth.push(42)
        with self.assertRaisesRegex(IndexError, 'Stack underflow'):
            forth._take(2)
        self.assertEqual(forth.stack, [42])
        self.assertEqual(forth._take(0), [])
        self.assertEqual(forth.stack, [42])

    def test_equal_loop_bounds(self):
        forth = Forth()
        forth.feed_line('3 3 do 99 loop')
        self.assertEqual(forth.stack, [])
        self.assertEqual(forth.loops, [])

    def test_compiled_tick_binds_original_word(self):
        forth = Forth()
        forth.feed_line(": a 1 ; : get-a ['] a ; : a 2 ; get-a execute a")
        self.assertEqual(forth.stack, [1, 2])

    def test_compiled_tick_requires_defined_word(self):
        forth = Forth()
        with self.assertRaisesRegex(NameError, 'Undefined word: missing'):
            forth.feed_line(": get-missing ['] missing ;")

    def test_generated_references(self):
        from generate_examples import render_pdf, render_reference, write_references
        with tempfile.TemporaryDirectory() as directory:
            write_references(directory)
            html_path = os.path.join(directory, 'pyforth-examples.html')
            pdf_path = os.path.join(directory, 'pyforth-examples.pdf')
            with open(html_path, encoding='utf-8') as handle:
                html = handle.read()
            with open(pdf_path, 'rb') as handle:
                pdf = handle.read()
        self.assertEqual(html, render_reference())
        self.assertEqual(pdf, render_pdf())
        self.assertIn('<h1>PyForth executable examples</h1>', html)
        self.assertTrue(pdf.startswith(b'%PDF-1.4'))
        self.assertIn(b'%%EOF', pdf)

        # If generated copies are present in the project, check for drift too.
        root = os.path.dirname(__file__)
        for name, expected in (('pyforth-examples.html', html.encode('utf-8')),
                               ('pyforth-examples.pdf', pdf)):
            path = os.path.join(root, name)
            if os.path.isfile(path):
                with open(path, 'rb') as handle:
                    self.assertEqual(handle.read(), expected, name)


# Executable examples used by generate_examples.py to build the reference.
STACK_EXAMPLES = [
    ('[defined] dup [undefined] missing', [True, True]),
    ('3 4 hypot 81 isqrt 0 1 atan2', [5.0, 9, 0.0]),
    ('42 -7 2.5',
     [42, -7, 2.5]),
    ('"hello world"',
     ['hello world']),
    ('true false none',
     [True, False, None]),
    ('[] {}',
     [[], {}]),
    ('1 ( skipped ) 2 \\ rest',
     [1, 2]),
    ('base @',
     [10]),
    ('255 16 to-base',
     ['FF']),
    ('s" FF" 16 base-to',
     [255]),
    ('%101 #25 $FF',
     [5, 25, 255]),
    ('0xFF 0b101 0o10',
     [255, 5, 8]),
    ('2 3 + 4 * 7 2 / 10 4 -',
     [20, 3.5, 6]),
    ('17 5 // 17 5 mod',
     [3, 2]),
    ('2 10 ** 3 2 **',
     [1024, 9]),
    ('5 negate -3 abs',
     [-5, 3]),
    ('5 1+ 5 1- 5 2 * 5 2 //',
     [6, 4, 10, 2]),
    ('3 9 min 3 9 max',
     [3, 9]),
    ('17 5 /mod',
     [2, 3]),
    ('10 3 4 */ 10 3 4 */mod',
     [7, 2, 7]),
    ('6 3 xor 1 4 lshift 32 2 rshift',
     [5, 16, 8]),
    ('16 sqrt 0 exp 1 ln 1000 log10',
     [4.0, 1.0, 0.0, 3.0]),
    ('0 sin 0 cos 0 tan',
     [0.0, 1.0, 0.0]),
    ('0 asin 1 acos 0 atan',
     [0.0, 0.0, 0.0]),
    ('2.7 floor 2.2 ceil 2.5 round',
     [2, 3, 2]),
    ('2 2 == 2 3 !=',
     [True, True]),
    ('true false and true false or true invert',
     [False, True, False]),
    ('1 dup 2 drop',
     [1, 1]),
    ('1 2 swap 3 4 over',
     [2, 1, 3, 4, 3]),
    ('1 2 3 rot',
     [2, 3, 1]),
    ('1 2 nip 3 4 tuck',
     [2, 4, 3, 4]),
    ('1 2 2dup 3 4 2drop',
     [1, 2, 1, 2]),
    ('0 ?dup 5 ?dup',
     [0, 5, 5]),
    ('1 2 3 clear 7 8 depth',
     [7, 8, 2]),
    ('1 2 >r r@ r> +',
     [1, 4]),
    (': sq dup * ; 7 sq',
     [49]),
    (': fact dup 1 > if dup 1 - recurse * then ;\n5 fact',
     [120]),
    (': f dup 0 < if drop 0 exit then 2 * ;\n-4 f 4 f',
     [0, 8]),
    ('100 constant max max',
     [100]),
    ('10 value n n 25 to n n',
     [10, 25]),
    (': sq dup * ; marker m : sq 0 ; m\n3 sq',
     [9]),
    (': enum dup constant 1+ ;\n0 enum a enum b drop a b',
     [0, 1]),
    ('synonym plus + 2 3 plus',
     [5]),
    (':noname 6 7 * ; execute',
     [42]),
    ("2 3 ' + execute",
     [5]),
    (": run 2 3 ['] * execute ; run",
     [6]),
    (": sq dup * ; defer op ' sq is op 4 op",
     [16]),
    ('3 0 > if "pos" else "neg" then',
     ['pos']),
    (': kind case\n1 of "one" endof\n2 of "two" endof\n"many" endcase ;\n2 kind 9 kind',
     ['two', 'many']),
    ('3 3 do i . loop depth',
     [0]),
    (': find 10 0 do i 3 == if i exit\nthen loop -1 ; find',
     [3]),
    ('0 begin 1 + dup 5 == until',
     [5]),
    ('1 begin dup 100 < while 2 * repeat',
     [128]),
    (': c 0 begin 1 + dup 3 == if exit then\nagain ; c',
     [3]),
    ('[] 5 append 6 append 1 get',
     [6]),
    ('{} 42 "answer" set',
     [{'answer': 42}]),
    ('[] 3 append 1 append sort dup reverse',
     [[1, 3], [3, 1]]),
    ('"abc" 1 get "abcdef" 1 4 slice "abc" "b" in?',
     ['b', 'bcd', True]),
    ('3 0 range 0 swap for + endfor', [3]),
    ('{} 42 "answer" set "answer" in?', [True]),
    ('[] 1 append 2 append 1 pop', [2]),
    ('{} 1 "a" set {} 2 "b" set update values', [[1, 2]]),
    ('5 1 range',
     [[1, 2, 3, 4]]),
    ('{} 1 "a" set list "xy" len',
     [['a'], 2]),
    ('"ab" "cd" + "-" 5 *',
     ['abcd', '-----']),
    ('"abc" len 42 str "7" int "2.5" float',
     [3, '42', 7, 2.5]),
    ('"Ab" upper "Ab" lower "  x  " strip',
     ['AB', 'ab', 'x']),
    ('"a,b,c" "," split "-" join',
     ['a-b-c']),
    ('"a-b" "-" "+" replace',
     ['a+b']),
    ('"a" nl + "b" + nl split',
     [['a', 'b']]),
    ('"abcdef" 2 5 slice',
     ['cde']),
    ('42 "val={}" format',
     ['val=42']),
    ('char A : a char z ; a',
     [65, 122]),
    ('bl s" 2 3 +" evaluate',
     [32, 5]),
    (": sq dup * ; [] 1 append 2 append ' sq map",
     [[1, 4]]),
    (": big 1 > ; [] 1 append 2 append ' big filter",
     [[2]]),
    (": boom 5 throw ; ' boom catch",
     [5]),
    (': chk dup 0 < abort" negative" ; -1 \' chk catch',
     [-1, -2]),
    ("' abort catch",
     [-1]),
    (": bad 0 assert ; ' bad catch",
     [-256]),
    ("' drop catch",
     ['Stack underflow']),
    ('"sum(range(10))" py-eval',
     [45]),
    ('2 8 2 "math.pow" py-call',
     [256.0]),
    ('py:\n    def hyp(a, b):\n        return math.hypot(a, b)\n;py\n3 4 2 "hyp" py-call',
     [5.0]),
    ('variable x 5 x ! 2 x +! x @', [7]),
]
PRINTED_EXAMPLES = [
    ('decimal 255 hex .', 'FF '),
    ('decimal 8 octal .', '10 '),
    ('decimal 5 binary .', '101 '),
    ('16 base ! A . decimal', 'A '),
    ('1 2 3 . .s', '3 <2> 1 2 '),
    ('2.5 typeof', 'float '),
    ('3 0 range for . endfor', '0 1 2 '),
    ('5 0 do i . loop', '0 1 2 3 4 '),
    ('0 10 do i . -3 +loop', '10 7 4 1 '),
    ('10 0 do i 3 == if leave then i . loop', '0 1 2 '),
    ("[] 1 append 2 append ' . each", '1 2 '),
]


class TestCheatSheet(unittest.TestCase):
    def run_example(self, source):
        forth = Forth()
        forth.load_file(MODULAR / 'pyforth.fs')
        forth.load_file(MODULAR / 'extras.fs')
        with contextlib.redirect_stdout(io.StringIO()) as out:
            forth.load_stream(io.StringIO(source), 'example')
        return forth.stack, out.getvalue()

    def test_stack_results(self):
        for source, expected in STACK_EXAMPLES:
            with self.subTest(source):
                self.assertEqual(self.run_example(source)[0], expected)

    def test_printed_results(self):
        for source, expected in PRINTED_EXAMPLES:
            with self.subTest(source):
                self.assertEqual(self.run_example(source)[1], expected)


class TestRegressions(unittest.TestCase):
    def setUp(self):
        self.f = Forth()

    def run_source(self, source):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.f.load_stream(io.StringIO(source), 'regression')
        return out.getvalue()

    def test_caught_compile_error_resumes_interpretation(self):
        self.f.feed_line(""": try ": bad if ;" evaluate ; ' try catch 7""")
        self.assertFalse(self.f.compiling)
        self.assertEqual(self.f.stack, ['Unmatched IF', 7])

    def test_inline_syntax_alias(self):
        self.f.feed_line('synonym done then true if 1 done')
        self.assertEqual(self.f.stack, [1])

    def test_duplicate_locals(self):
        with self.assertRaisesRegex(SyntaxError, 'Duplicate local'):
            self.f.feed_line(': bad {: a | A :} a ;')

    def test_capture_words(self):
        with contextlib.redirect_stdout(io.StringIO()) as expected:
            self.f.feed_line('words')
        with contextlib.redirect_stdout(io.StringIO()) as actual:
            self.f.feed_line("' words >string")
        self.assertEqual(actual.getvalue(), '')
        self.assertEqual(self.f.stack, [expected.getvalue()])

    def test_capture_stack_and_nested_output(self):
        self.f.feed_line("2 3 ' + >string")
        self.assertEqual(self.f.stack, [5, ''])
        self.f.feed_line(""": inner ." hi" cr ;
            : outer ['] inner >string type ." end" ;
            ' outer >string""")
        self.assertEqual(self.f.pop(), 'hi\nend')
        self.assertFalse(self.f._midline)

    def test_capture_error_restores_output(self):
        self.f.feed_line(': fail ." hidden" 42 throw ;')
        with contextlib.redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(ForthThrow):
                self.f.feed_line("' fail >string")
            self.assertFalse(self.f._midline)
            self.f.feed_line('." visible"')
        self.assertEqual(output.getvalue(), 'visible')
        self.assertEqual(self.f.stack, [])
        with self.assertRaises(TypeError):
            self.f.feed_line('123 >string')

    def test_shell_shortcuts(self):
        self.f.load_file(MODULAR / 'stdlib.fs')
        self.assertTrue({'ls', 'pwd'}.isdisjoint(self.f.words))
        self.f.feed_line('42 "exit 3" sh $? "exit 0" sh? "exit 1" sh?')
        self.assertEqual(self.f.stack, [42, 3, True, False])
        self.f.load_file(MODULAR / 'extras.fs')
        self.assertTrue({'ls', 'pwd'}.isdisjoint(self.f.words))

    def test_getenv_or(self):
        self.f.load_file(MODULAR / 'stdlib.fs')
        with unittest.mock.patch.dict(os.environ, {'EMPTY': '', 'SET': 'ok'}, clear=True):
            for name in ('MISSING', 'EMPTY', 'SET'):
                self.f.feed_line(f'"{name}" "default" getenv-or')
        self.assertEqual(self.f.stack, ['default', 'default', 'ok'])

    def test_vocabulary_layers(self):
        simple = set('2dup 2drop nip tuck 1+ 1- 0== 0!='.split())
        optional = set('asin acos atan atan2 hypot log10 exp isqrt zip '
                       'array enum enumerate flatten unique any? all? find '
                       'prod'.split())
        self.assertTrue(simple.isdisjoint(self.f.words))
        self.f.load_file(MODULAR / 'pyforth.fs')
        self.assertTrue(simple.issubset(self.f.words))
        self.assertTrue(optional.isdisjoint(self.f.words))
        for name in simple:
            initial = [] if name in ('1+', '1-', '0==', '0!=') else [1]
            self.f.stack[:] = initial
            with self.assertRaises(IndexError):
                self.f.feed_line(name)
            self.assertEqual(self.f.stack, initial)
        self.f.load_file(MODULAR / 'extras.fs')
        self.assertTrue(optional.issubset(self.f.words))

    def test_zero_comparisons(self):
        self.f.load_file(MODULAR / 'stdlib.fs')
        self.run_source(': check dup 0== swap 0!= ; 0 check -1 check')
        self.assertEqual(self.f.stack, [True, False, False, True])
        self.f.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'pyforth.fs'))
        self.run_source('clear 0 0= 0 0<> 42 0= 42 0<>')
        self.assertEqual(self.f.stack, [True, False, False, True])

    def test_indexed_stack_words(self):
        self.f.load_file(MODULAR / 'stdlib.fs')
        self.run_source('1 2 3 4 2over 0 pick 0 roll')
        self.assertEqual(self.f.stack, [1, 2, 3, 4, 1, 2, 2])
        self.run_source('clear 1 2 3 2 roll 1 pick')
        self.assertEqual(self.f.stack, [2, 3, 1, 3])
        for word in ('pick', 'roll'):
            for depth, error in [(-1, ValueError), (1.5, ValueError),
                                 (True, ValueError), (1, IndexError)]:
                self.f.stack[:] = [42, depth]
                with self.assertRaises(error):
                    self.f.run_tokens([word])
                self.assertEqual(self.f.stack, [42, depth])

    def test_key_order_and_substrings(self):
        self.run_source('{} 1 "b" set 2 "a" set keys '
                        '"café" "fé" contains? "abc" "A" contains?')
        self.assertEqual(self.f.stack, [['b', 'a'], True, False])
        for source in ('[] keys', '[] 1 contains?'):
            with self.assertRaises(TypeError):
                self.f.run_tokens(self.f.tokenize(source))

    def test_sort_and_partition(self):
        self.f.load_file(MODULAR / 'stdlib.fs')
        self.run_source("""[] -2 append 1 append 2 append dup ' abs sort-by
            : positive 0 > ;
            dup ' positive partition""")
        self.assertEqual(self.f.stack, [[-2, 1, 2], [1, -2, 2], [1, 2], [-2]])
        self.run_source("clear [] ' positive partition")
        self.assertEqual(self.f.stack, [[], []])
        self.assertIsNot(*self.f.stack)
        self.run_source('clear 1 1 3 between? 3 1 3 between? 4 1 3 between?')
        self.assertEqual(self.f.stack, [True, True, False])

    def test_directory_and_file_size(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sample.txt'
            path.write_bytes('é'.encode('utf-8'))
            self.f.push(str(path))
            self.run_source('file-size cwd')
            self.assertEqual(self.f.stack, [2, os.getcwd()])

    def test_configured_exit_alias(self):
        self.f.load_file(MODULAR / 'pyforth.fs')
        self.assertFalse(self.f._word_defined('quit'))
        self.assertIs(self.f.words['q'], self.f.words['bye'])
        with self.assertRaises(SystemExit) as err:
            self.run_source('q')
        self.assertEqual(err.exception.code, 0)

    def test_configured_cls(self):
        self.f.load_file(MODULAR / 'pyforth.fs')
        self.run_source('1 2 page')
        self.assertEqual(self.f.stack, [1, 2])
        self.run_source('cls')
        self.assertEqual(self.f.stack, [])

    def test_list_append_and_pop(self):
        self.f.load_file(MODULAR / 'pyforth.fs')
        for name in ('push', '??'):
            self.assertFalse(self.f._word_defined(name))
        self.run_source('[] 10 append 20 append dup -1 pop')
        self.assertEqual(self.f.stack, [[10], 20])

    def test_config_aliases_and_library(self):
        aliases = 'endif break 0= 0<> q'.split()
        self.assertFalse(set(aliases).intersection(self.f._all_word_names()))
        self.f.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'pyforth.fs'))
        self.assertTrue(set(aliases).issubset(self.f._all_word_names()))
        self.run_source(': t 5 0 do i 2 == if break endif i loop ; t '
                        '{} 42 "k" set "k" in? char X')
        self.assertEqual(self.f.stack, [0, 1, True, 88])
        self.run_source('clear 1 2 3 -rot 4 2swap')
        self.assertEqual(self.f.stack, [2, 4, 3, 1])
        self.f.load_file(MODULAR / 'extras.fs')
        self.run_source('clear [] "" append dup :noname ; any? swap :noname ; all?')
        self.assertEqual(self.f.stack, [False, False])

    def test_parsing_arguments_are_not_definers(self):
        self.run_source(': show help variable help char help if ; show 99')
        self.assertEqual(self.f.stack, [99])

    def test_invalid_definitions_fail_at_semicolon(self):
        for body in ('if', 'if else else then', 'if do then loop', 'repeat',
                     'begin repeat', 'begin while until', 'case 1 of endcase',
                     'for loop', 'do', 'else', 'endof'):
            for prefix in (': invalid', ':noname'):
                with self.subTest(body=body, prefix=prefix), self.assertRaises(RuntimeError):
                    self.run_source(f'{prefix} {body} ;')
                self.assertNotIn('invalid', self.f.words)
                self.assertFalse(self.f.compiling)

    def test_binding_and_rollback(self):
        self.run_source("1 value x synonym y x : old x ; : put to x ; "
                        "2 value x 3 put old x y "
                        "variable v 4 v ! : addr v ; variable v 5 v ! addr @ v @ "
                        "defer d ' dup is d : call d ; : bind is d ; "
                        "defer d ' drop is d ' negate bind 6 call 7 d")
        self.assertEqual(self.f.stack, [3, 2, 3, 4, 5, -6])
        self.run_source("clear marker m 9 to x 8 v ! ' dup is d m x v @ 7 d")
        self.assertEqual(self.f.stack, [2, 5])

    def test_alias_rollback_and_comparison_spelling(self):
        self.run_source('marker m synonym done then\ntrue if 1 done m\n'
                        '[defined] done 2 2 == 2 3 !=')
        self.assertEqual(self.f.stack, [1, False, True, True])

    def test_compiled_nested_branches_need_no_rescan(self):
        self.f.load_file(MODULAR / 'pyforth.fs')
        self.run_source(': branches 3 0 do i case '
                        '0 of 2 0 range for j + endfor endof '
                        '1 of true if 10 else 20 then endof '
                        '2 begin 1- dup 0== until endcase loop ;')
        with unittest.mock.patch.object(self.f, '_link_blocks',
                                        side_effect=AssertionError("rescanned")):
            self.run_source('branches branches')
        self.assertEqual(self.f.stack, [0, 1, 10, 0] * 2)
        self.assertEqual(self.f.loops, [])

    def test_registry_matches_interpreter(self):
        vocabulary = pyforth.CORE_VOCABULARY
        self.assertEqual(set(vocabulary), set(self.f._all_word_names()))
        self.assertEqual(set(self.f.words),
                         {name for name, spec in vocabulary.items()
                          if spec.bind is not None})

    def test_registration_metadata(self):
        definers = {'variable', 'value', 'constant', 'defer'}
        readers = {"'", 'to', 'save-word', 'marker', 'is', 'help', 'see',
                   'words-in', 'words-like'}
        for name, word in self.f.words.items():
            with self.subTest(name=name):
                spec = pyforth.CORE_VOCABULARY[name]
                count = 2 if name == 'synonym' else int(name in readers | definers)
                expected = (count, name in definers)
                self.assertEqual((spec.names, spec.defines), expected)
                self.assertEqual((word.names, word.defines), expected)

    def test_registration_binds_each_vm(self):
        other = Forth()
        self.f.push(7)
        other.push(8)
        self.f.words['dup']()
        self.assertEqual(self.f.stack, [7, 7])
        self.assertEqual(other.stack, [8])

    def test_registration_nested_definers(self):
        self.run_source(': make constant ; : wrap make ; 42 wrap answer answer')
        self.assertEqual(self.f.stack, [42])
        for name in ('make', 'wrap'):
            word = self.f.words[name]
            self.assertEqual((word.names, word.defines), (1, True))
        answer = self.f.words['answer']
        self.assertEqual((answer.names, answer.defines), (0, False))

    def test_default_file_and_clock_words(self):
        self.f.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'pyforth.fs'))
        for name in ('phi', 'date', 'time', 'read-lines', 'read-file'):
            self.assertIn(name, self.f.words)
        for name in ('?do', '[char]', 'has-key?', 'slurp-file'):
            self.assertNotIn(name, self.f._all_word_names())
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'sample.txt')
            with open(path, 'wb') as handle:
                handle.write(b'alpha\r\n\nbeta')
            self.f.stack.extend([path, path])
            self.run_source('read-lines swap read-file')
            self.assertEqual(self.f.stack, [['alpha', '', 'beta'], 'alpha\n\nbeta'])

    def test_optional_helpers(self):
        for path in ('pyforth.fs', 'extras.fs'):
            self.f.load_file(os.path.join(os.path.dirname(pyforth.__file__), path))
        self.run_source('3 sq 2 cube 3 odd? 4 even? 3 0 range rest [] empty?')
        self.assertEqual(self.f.stack, [9, 8, True, True, [1, 2], True])

    def test_reserved_base(self):
        for source in ('1 constant base', ': base 1 ;', 'defer base', 'synonym base dup'):
            with self.subTest(source=source), self.assertRaises(RuntimeError):
                self.run_source(source)
        self.run_source('base @')
        self.assertEqual(self.f.stack, [10])

    def test_words_in_lists_category(self):
        self.assertIn('swap', self.run_source('words-in stack'))

    def test_parsed_names_do_not_open_blocks(self):
        self.assertIn('if:', self.run_source('help if'))
        self.run_source('see loop')
        self.assertFalse(self.f.pending_tokens)

    def test_char_accepts_syntax_characters(self):
        self.f.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'pyforth.fs'))
        self.run_source('char ( char " : x char ; ; x')
        self.assertEqual(self.f.stack, [ord('('), ord('"'), ord(';')])

    def test_compiled_tick_inside_interactive_block(self):
        self.run_source("7 8 true if ['] drop execute then")
        self.assertEqual(self.f.stack, [7])

    def test_base_cannot_be_redefined(self):
        with self.assertRaises(RuntimeError):
            self.run_source('variable base')
        self.assertEqual(self.f.vars['base'], 10)

    def test_help_shows_user_redefinition(self):
        self.assertEqual(self.run_source(': dup 1 ; help dup'), ': dup 1 ;\n')

    def test_failed_file_handle_returns_ior(self):
        self.run_source('none close-file "x" none write-line none read-line')
        closed, written, line, flag, ior = self.f.stack
        self.assertTrue(closed and written and ior)
        self.assertEqual((line, flag), ('', False))

    def test_failed_include_keeps_loop_indices(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'bad.fs')
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write('no-such-word\n')
            self.f.vars['path'] = path
            out = self.run_source(
                ": t 3 0 do s\" path\" @ ['] include catch drop drop i . loop ; t")
        self.assertEqual(out, '0 1 2 ')

    def test_to_and_is_reject_redefined_names(self):
        for source in ('5 value v : v 9 ; 7 to v',
                       "defer d : d 1 ; ' dup is d"):
            with self.subTest(source), self.assertRaises(RuntimeError):
                self.run_source(source)

    def test_see_names_deferred_action(self):
        out = self.run_source("defer d see d ' dup is d see d")
        self.assertIn('action: unset', out)
        self.assertIn('action: dup', out)

    def test_windows_closed_pipe_is_broken_pipe(self):
        closed = OSError(errno.EINVAL, 'Invalid argument')
        with unittest.mock.patch.object(pyforth.os, 'name', 'nt'), \
                unittest.mock.patch('builtins.print', side_effect=closed), \
                self.assertRaises(BrokenPipeError):
            self.f._out('x')

    def test_windows_streams_use_utf8(self):
        stream = unittest.mock.Mock(errors='strict')
        with unittest.mock.patch.object(pyforth.os, 'name', 'nt'), \
                unittest.mock.patch.multiple(
                    pyforth.sys, stdin=stream, stdout=stream, stderr=stream):
            pyforth._use_utf8()
        stream.reconfigure.assert_called_with(encoding='utf-8', errors='strict')

    def test_windows_prompt_leaves_spare_line(self):
        screen = unittest.mock.Mock()
        screen.isatty.return_value = True
        self.f._bar_row = 24
        with unittest.mock.patch.object(pyforth.os, 'name', 'nt'), \
                unittest.mock.patch.object(
                    pyforth, 'term_rows_cols', return_value=(24, 80)), \
                unittest.mock.patch.object(pyforth.sys, 'stdout', screen):
            self.f._make_room_for_prompt()
        screen.write.assert_called_once_with('\n\033[A')

    def test_history_paths_follow_xdg(self):
        with unittest.mock.patch.dict(os.environ, {'XDG_STATE_HOME': '/state'}):
            history, _ = pyforth._history_paths()
        self.assertEqual(history, os.path.join('/state', 'pyforth', 'history'))


class TestDictionaryAndStorage(unittest.TestCase):
    def setUp(self):
        self.f = Forth()

    def test_old_variable_address_survives_redefinition(self):
        self.f.load_file(MODULAR / 'pyforth.fs')
        self.f.feed_line('variable v 7 v ! v variable v 9 v ! v')
        old, current = self.f.stack
        self.assertNotEqual(old, current)
        self.f.feed_line('2dup ==')
        self.assertFalse(self.f.pop())
        self.f.feed_line('swap @ swap @')
        self.assertEqual(self.f.stack, [7, 9])

    def test_synonym_and_python_share_the_original_cell(self):
        self.f.feed_line('variable a synonym other a : old a @ ;')
        self.f._py_namespace()['vars']['a'] = 7
        self.f.feed_line('variable a 12 a ! 1 other +! old a @')
        self.assertEqual(self.f.stack, [8, 12])
        self.assertEqual(self.f.vars['other'], 8)

    def test_execution_token_type_name(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.f.feed_line("' dup typeof : twice dup + ; ' twice typeof")
        self.assertEqual(out.getvalue().split(), ['Word', 'Word'])

    def test_alias_help_tracks_the_bound_definition(self):
        self.f.load_file(MODULAR / 'pyforth.fs')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.f.feed_line('synonym add-item append : append 99 ; help add-item see add-item')
            self.f.feed_line(': src dup ; synonym d src : src drop ; help d see d')
        self.assertIn('Add x to the end', out.getvalue())
        self.assertNotIn('99', out.getvalue())
        self.assertEqual(out.getvalue().count(': d dup ;'), 2)
        self.f.feed_line('[] 3 add-item d')
        self.assertEqual(self.f.stack, [[3], [3]])

    def test_marker_preserves_hidden_and_retained_definitions(self):
        self.f.feed_line('1 value v : get-v v ; : set-v to v ; 2 value v')
        self.f.feed_line("marker m 10 set-v 3 value v ' v m execute get-v v")
        self.assertEqual(self.f.stack, [3, 1, 2])

    def test_obsolete_storage_is_collectible(self):
        for source in ('1 value x', 'variable x', 'defer x'):
            with self.subTest(source=source):
                f = Forth()
                initial = len(f._cells)
                for _ in range(1000):
                    f.feed_line(source)
                gc.collect()
                self.assertEqual(len(f._cells), initial + 1)

    def test_marker_restores_prompt(self):
        self.f.feed_line('marker reset : change "test> " to prompt ; change')
        self.assertEqual(self.f._prompt_str(), 'test> ')
        self.f.feed_line('reset')
        self.assertEqual(self.f._prompt_str(), '=> ')

    def test_last_compiled_body_does_not_pin_replaced_cells(self):
        initial = len(self.f._cells)
        self.f.feed_line('1 value v : reader v ; 2 constant v 3 constant reader')
        gc.collect()
        self.assertEqual(len(self.f._cells), initial)

    def test_two_swap_is_atomic(self):
        self.f.feed_line('7 >r 1 2 3')
        with self.assertRaises(IndexError):
            self.f.feed_line('2swap')
        self.assertEqual(self.f.stack, [1, 2, 3])
        self.assertEqual(self.f.rstack, [7])
        self.f.feed_line('4 2swap')
        self.assertEqual(self.f.stack, [3, 4, 1, 2])

    def test_py_call_rejects_invalid_count_before_evaluation(self):
        for count in (-1, 1.5, True, '1'):
            self.f.stack[:] = [99, count, 'list']
            with unittest.mock.patch.object(self.f, '_eval') as evaluate:
                with self.assertRaises(ValueError):
                    self.f.feed_line('py-call')
                evaluate.assert_not_called()
            self.assertEqual(self.f.stack, [99])

    def test_read_only_create_never_touches_path(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'file'
            for existing in (False, True):
                if existing:
                    path.write_bytes(b'preserve me')
                self.f.push(str(path))
                self.f.feed_line('r/o create-file')
                self.assertEqual(self.f.stack, [None, errno.EINVAL])
                self.f.stack.clear()
                self.assertEqual(path.exists(), existing)
                if existing:
                    self.assertEqual(path.read_bytes(), b'preserve me')

    def test_library_bindings_and_optional_helpers(self):
        self.f.load_file(MODULAR / 'pyforth.fs')
        optional = 'clamp within gcd lcm average merged'.split()
        for word in optional + '2* 2/ 0< 0> tuple? unloop shift-args unlines'.split():
            self.assertFalse(self.f._word_defined(word), word)
        self.f.feed_line('"abc" first "abc" last {} 1 "x" set keys')
        self.assertEqual(self.f.stack, ['a', 'c', ['x']])
        self.f.load_file(MODULAR / 'extras.fs')
        for word in optional:
            self.assertTrue(self.f._word_defined(word), word)
        self.f.feed_line('clear 7 1 5 clamp 2 1 3 within')
        self.assertEqual(self.f.stack, [5, True])
        self.f.feed_line('clear : + - ; : * - ; [] 2 append 3 append dup sum swap prod')
        self.assertEqual(self.f.stack, [5, 6])


MODULAR = Path(pyforth.__file__).resolve().parent
ROOT = MODULAR.parent
CONTENT = ROOT / 'docs' / 'content'


class TestReference(unittest.TestCase):
    def test_source_width_and_registration(self):
        source_path = MODULAR / 'forth' / 'words' / 'core.py'
        source = source_path.read_text(encoding='utf-8')
        for i, line in enumerate(source.splitlines(), 1):
            self.assertLessEqual(len(line.expandtabs()), 80,
                                 f'forth/words/core.py:{i}')
        # Check the source dictionary before Python overwrites repeated keys.
        registry = next(n.value for n in ast.parse(source).body
                        if isinstance(n, ast.Assign)
                        and getattr(n.targets[0], 'id', '') == 'CORE_VOCABULARY')
        names, factories = set(), {}
        for key, entry in zip(registry.keys, registry.values):
            name = key.value
            self.assertNotIn(name, names)
            names.add(name)
            self.assertIsInstance(entry, ast.Call)
            self.assertEqual(entry.func.id, 'WordSpec')
            self.assertEqual(len(entry.args), 1, name)
            fields = {kw.arg: kw.value for kw in entry.keywords}
            if 'bind' not in fields:
                continue  # Parser syntax has no implementation factory.
            # SAVE-WORD and SAVE-WORDS share an action but parse
            # different numbers of names.
            spec = pyforth.CORE_VOCABULARY[name]
            factory = (ast.dump(fields['bind']), spec.names, spec.defines)
            other = factories.setdefault(factory, name)
            self.assertEqual(name, other, f'Use an alias for {other}')

    def test_reference_coverage(self):
        f = Forth()
        f.load_file(MODULAR / 'pyforth.fs')
        names = set(f._all_word_names())
        index = json.loads((CONTENT.parent / 'word-index.json').read_text())
        from pfsh import SHELL_DOCS
        self.assertEqual(set(index), names | set(SHELL_DOCS))
        guide = (CONTENT.parent / 'vocabulary.md').read_text(encoding='utf-8')
        entries = {line.split('`')[1] for line in guide.splitlines()
                   if line.startswith('| `')}
        self.assertEqual(entries, set(index))
        library = json.loads((CONTENT / 'library-words.json').read_text(
            encoding='utf-8'))['words']
        self.assertEqual(set(library), {f._resolve(n) for n in names} - DOCS.keys())
        for name, help_text in DOCS.items():
            self.assertRegex(help_text, r'^\([^)]*--[^)]*\) .+', name)
        for name, entry in library.items():
            self.assertIn('--', entry['effect'], name)
            self.assertTrue(entry['description'], name)

    def run_example(self, name, source, shell=False):
        # Sandbox relative file examples, supply keyboard input and fake
        # shell responses. Nothing reads the user's start-up configuration.
        if shell:
            from pfsh import Shell
            f = Shell()
        else:
            f = Forth()
        f.load_file(MODULAR / 'pyforth.fs')
        f.args = ['tool.fs', 'notes.txt']
        shell_result = subprocess.CompletedProcess([], 0, 'hello\n')
        output = io.StringIO()
        with tempfile.TemporaryDirectory() as folder, contextlib.ExitStack() as ctx:
            ctx.callback(os.chdir, os.getcwd())
            os.chdir(folder)
            shutil.copyfile(MODULAR / 'stdlib.fs', 'stdlib.fs')
            shutil.copyfile(MODULAR / 'extras.fs', 'extras.fs')
            shutil.copyfile(MODULAR / 'colors.fs', 'colors.fs')
            Path('notes.txt').write_text('one\ntwo\n')
            ctx.enter_context(contextlib.redirect_stdout(output))
            ctx.enter_context(contextlib.redirect_stderr(io.StringIO()))
            ctx.enter_context(unittest.mock.patch('sys.stdin', io.StringIO('A\n')))
            ctx.enter_context(unittest.mock.patch.dict(os.environ))
            ctx.enter_context(unittest.mock.patch.object(f, '_shell',
                                                          return_value=shell_result))
            if shell:
                ctx.enter_context(unittest.mock.patch.object(f, '_pipeline'))
            exit_status = None
            try:
                f.load_stream(io.StringIO(source), name)
            except SystemExit as err:
                exit_status = err.code
            expected = {'die': 1, '(bye)': 0, 'q': 0, 'bye': 0,
                        'Startup and the prompt': 0, 'Exit the prompt': 0}
            self.assertEqual(exit_status, expected.get(name))
            self.assertFalse(f.loops)
            self.assertFalse(f.rstack)
        return f.stack, output.getvalue()

    def test_extras_examples(self):
        lines = (CONTENT / 'extras-examples.txt').read_text(encoding='utf-8')
        for line in lines.splitlines():
            word, source = line.split('|', 1)
            with self.subTest(word=word):
                self.run_example(word, '"extras.fs" require\n' +
                                 source.replace('~NL~', '\n'))

    def test_word_examples(self):
        from pfsh import SHELL_DOCS
        lines = (CONTENT / 'word-examples.txt').read_text(encoding='utf-8')
        seen = set()
        for line in lines.splitlines():
            word, source = line.split('|', 1)
            self.assertNotIn(word, seen)
            seen.add(word)
            if word in SHELL_DOCS:
                # Executed in separate PFSH processes in test_pfsh.py.
                continue
            with self.subTest(word=word):
                stack, _ = self.run_example(word, source.replace('~NL~', '\n'))
                if word in ('again', 'begin', 'until'):
                    self.assertEqual(stack, [3])
        f = Forth()
        f.load_file(MODULAR / 'pyforth.fs')
        self.assertEqual(seen, set(f._all_word_names()) | set(SHELL_DOCS))

    def test_chapter_examples_and_printed_results(self):
        chapters = json.loads((CONTENT / 'chapters.json').read_text(encoding='utf-8'))
        examples = list(chapters.items())
        for name in ('primer', 'guides'):
            pages = json.loads((CONTENT / (name + '.json')).read_text(encoding='utf-8'))
            for page in pages:
                examples.extend((page['chapter'], block) for block in page['sections']
                                if 'expected' in block)
        for chapter, block in examples:
            for shell in ((True,) if chapter == 'PFSH' else (False, True)):
                with self.subTest(example=block['heading'], shell=shell):
                    stack, output = self.run_example(
                        block['heading'], '\n'.join(block['code']), shell=shell)
                    # Spacing and line breaks are part of the printing lesson.
                    actual = output if block.get('exact') else output.strip()
                    self.assertEqual(actual, block['expected'])
                    self.assertEqual(stack, [])

    def test_source_loading_walkthrough(self):
        from pfsh import Shell

        pages = json.loads((CONTENT / 'guides.json').read_text(encoding='utf-8'))
        lessons = [p for p in pages if p.get('walkthrough') == 'loading']
        self.assertEqual(len(lessons), 3)
        for launcher in (Forth, Shell):
            with tempfile.TemporaryDirectory() as home, contextlib.ExitStack() as ctx:
                ctx.callback(os.chdir, os.getcwd())
                ctx.enter_context(unittest.mock.patch.dict(
                    os.environ, HOME=home, USERPROFILE=home))
                demo = Path(home).resolve() / 'demo'
                (demo / 'app').mkdir(parents=True)
                os.chdir(demo)
                vm = launcher(startup=True)
                for page in lessons:
                    for block in page['sections']:
                        with self.subTest(launcher=launcher, step=block['heading']):
                            if block.get('restart'):
                                vm = launcher(startup=True)
                            source = '\n'.join(block['code']) + '\n'
                            if 'file' in block:
                                mode = 'a' if block.get('append') else 'w'
                                with open(block['file'], mode, encoding='utf-8') as f:
                                    f.write(source)
                                continue
                            # Adapt the printed macOS home to the isolated home.
                            source = source.replace('/Users/doug', Path(home).as_posix())
                            with contextlib.redirect_stdout(io.StringIO()) as out:
                                for line in source.splitlines():
                                    vm.feed_line(line)
                            expected = block['output'].replace('cwd', str(demo))
                            self.assertEqual(out.getvalue().strip(), expected.strip())
                            self.assertEqual(Path.cwd(), demo)
                            self.assertFalse(vm.stack)

    def test_saving_walkthrough(self):
        from pfsh import Shell

        pages = json.loads((CONTENT / 'guides.json').read_text(encoding='utf-8'))
        lesson = next(p for p in pages if p.get('walkthrough') == 'saving')
        create, extend = [b['code'] for b in lesson['sections'] if 'code' in b]
        for writer, reader in ((Forth, Shell), (Shell, Forth)):
            with tempfile.TemporaryDirectory() as home, contextlib.ExitStack() as ctx:
                ctx.callback(os.chdir, os.getcwd())
                os.chdir(home)
                ctx.enter_context(unittest.mock.patch.dict(os.environ, HOME=home,
                                                           USERPROFILE=home))
                with contextlib.redirect_stdout(io.StringIO()):
                    vm = writer(startup=True)
                    for line in create:
                        vm.feed_line(line)
                path = Path('mywords.fs')
                original = path.read_bytes()
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    vm = reader(startup=True)
                    for line in extend:
                        vm.feed_line(line)
                self.assertEqual(out.getvalue().split()[:5],
                                 ['81', 'cube', 'Saved', '1', 'word'])
                self.assertTrue(path.read_bytes().startswith(original))
                self.assertEqual(vm._changed_names(), [])
                fresh = writer(startup=True)
                fresh.feed_line('"./mywords.fs" require 3 fourth 3 cube')
                self.assertEqual(fresh.stack, [81, 27])

    def test_mixed_walkthrough(self):
        """Run the printed lines through actual CLI processes in both directions."""
        pages = json.loads((CONTENT / 'guides.json').read_text(encoding='utf-8'))
        lesson = next(p for p in pages if p.get('walkthrough') == 'mixed')
        create, extend, check = [s['code'] for s in lesson['sections']]
        for writer, reader in [('pyforth', 'pfsh'), ('pfsh', 'pyforth')]:
            for single in (False, True):
                with tempfile.TemporaryDirectory(prefix='mixed words ') as home:
                    def run(program, lines):
                        """Each invocation must start without personal libraries."""
                        result = subprocess.run(
                            [sys.executable, str(ROOT / (program + '.py')), '-r'],
                            input='\n'.join(lines) + '\n', cwd=home, text=True,
                            capture_output=True, timeout=20,
                            env=dict(os.environ, HOME=home, USERPROFILE=home))
                        self.assertEqual(result.returncode, 0, result.stderr)
                        return result.stdout

                    names = ['square', 'scale-factor', 'sum-squares', 'scaled-sum']
                    lines = create.copy()
                    if single:
                        i = lines.index('save-words')
                        lines[i:i+1] = ['save-word ' + n for n in names]
                    first = run(writer, lines)
                    self.assertEqual(first.split()[:6], ['25', '50'] + names)
                    self.assertIn('Saved 0 words', first)
                    path = Path(home) / 'math.fs'
                    original = path.read_bytes()
                    self.assertEqual(original.count(b'pyforth-save'), 4)
                    second = run(reader, extend)
                    self.assertIn('py: square', second)
                    self.assertIn('2 constant scale-factor', second)
                    self.assertIn('200 next-result Saved 1 word', ' '.join(second.split()))
                    self.assertTrue(path.read_bytes().startswith(original))
                    last = run(writer, [check[0], check[0], 'depth . cr', check[1]])
                    self.assertEqual(last.split(), ['0', '201'])

    def test_topic_and_guide_examples(self):
        for file in ('sections', 'primer', 'guides'):
            pages = json.loads((CONTENT / (file + '.json')).read_text(
                encoding='utf-8'))
            for page in pages:
                if page.get('walkthrough') in ('loading', 'saving', 'mixed'):
                    continue  # Dedicated walkthrough tests share files across steps.
                if page['title'] in ('Direct execution and native pipelines',
                                     'PFSH command routing',
                                     'Native command lines',
                                     'Shell expansion and aliases',
                                     'Forth inside PFSH commands',
                                     'Background jobs and signals'):
                    # Run the POSIX examples together in a real CLI below.
                    continue
                if file == 'sections':
                    with self.subTest(topic=page['title']):
                        self.run_example(page['title'], page['example'],
                                         shell=page['title'].startswith('PFSH only'))
                    continue
                for section in page['sections']:
                    if "steps" in section or "expected" in section:
                        continue  # Printed results are tested separately.
                    # Terminal commands are instructions, not Forth source.
                    source = '\n'.join(line for line in section['code']
                                       if not line.startswith(('python3 ', 'py ', 'cd ')))
                    if source:
                        name = section['heading']
                        with self.subTest(section=name):
                            _, output = self.run_example(
                                name, source, shell=page.get('group') == 'PFSH')
                            if name == 'Pair and visit values':
                                self.assertEqual(output.splitlines(),
                                                 ['a -> 1', 'b -> 2', 'c -> 3'])


if __name__ == "__main__":
    unittest.main()
