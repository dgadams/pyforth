# Copyright (c) 2026 D.G. Adams
# SPDX-License-Identifier: MIT

import contextlib
import io
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import pyforth
from pfsh import Shell
from pyforth import Forth

MODULAR = Path(pyforth.__file__).resolve().parent
ROOT = MODULAR.parent


class CompilerExtensions(unittest.TestCase):
    def test_reference_examples(self):
        source = (ROOT / 'docs' / 'extensions.md').read_text(encoding='utf-8')
        blocks = []
        language, body = None, []
        for line in source.splitlines():
            if line.startswith('```'):
                if language is None:
                    language, body = line[3:].strip(), []
                else:
                    blocks.append((language, '\n'.join(body)))
                    language, body = None, []
            elif language is not None:
                body.append(line)

        python_blocks = [code for language, code in blocks if language == 'python']
        for index, code in enumerate(python_blocks):
            with self.subTest(language='python', example=index), \
                    contextlib.redirect_stdout(io.StringIO()):
                exec(compile(code, f'extensions-example-{index}', 'exec'),
                     {'vm': Forth()})

        forth_blocks = [code for language, code in blocks if language == 'forth']
        expected = ['5.0', '0', pyforth.VERSION]
        self.assertEqual(len(forth_blocks), len(expected))
        for index, (code, result) in enumerate(zip(forth_blocks, expected)):
            with self.subTest(language='forth', example=index), \
                    contextlib.redirect_stdout(io.StringIO()) as output:
                vm = Forth()
                for line in code.splitlines():
                    vm.feed_line(line)
                self.assertEqual(output.getvalue().strip(), result)

    def test_example_both_launchers(self):
        for cls in (Forth, Shell):
            with self.subTest(cls=cls), contextlib.redirect_stdout(io.StringIO()) as out:
                vm = cls()
                vm.load_file(ROOT / 'examples/compiler.fs')
                self.assertEqual(out.getvalue().split(), ['7200', '2', '512'])
                self.assertEqual(vm.stack, [])

    def test_brackets_and_state(self):
        vm = Shell()
        vm.feed_line(': flag state if 9 else 8 then ; immediate')
        vm.feed_line('state : test flag literal [ state')
        self.assertEqual(vm._mode(), 'BRACKET')
        self.assertEqual(vm.stack, [False, False])
        vm.feed_line('6 7 * ] literal ; test')
        self.assertEqual(vm.stack, [False, False, 9, 42])
        vm.feed_line(':noname [ 8 ] literal ; execute')
        self.assertEqual(vm.pop(), 8)

    def test_definitions_inside_interpreted_blocks(self):
        for block in ('true if : n 42 ; then n',
                      '1 0 do : n 42 ; loop n',
                      'true if :noname 42 ; execute then',
                      '1 case 1 of : n 42 ; endof endcase n',
                      'begin : n 42 ; true until n',
                      '"a" for drop : n 42 ; endfor n'):
            with self.subTest(block=block):
                vm = Forth()
                vm.feed_line(block)
                self.assertEqual(vm.stack, [42])
                self.assertEqual(vm._mode(), 'INTERP')

    def test_multiline_bracket_control(self):
        vm = Shell()
        vm.feed_line(': result [ true if')
        vm.feed_line('42 else 0 then ] literal ; result')
        self.assertEqual(vm.stack, [42])

    def test_incomplete_shell_expression(self):
        vm = Shell()
        vm.push(7)
        with self.assertRaises(ValueError):
            vm._forth_expression(': unfinished [ 42')
        self.assertEqual(vm.stack, [7])
        self.assertEqual(vm._mode(), 'INTERP')

    def test_binding_and_python(self):
        vm = Forth()
        vm.feed_line('"vm" py-eval')
        self.assertIs(vm.pop(), vm)
        xt = vm.define('Ten', lambda: vm.push(10))
        self.assertIs(vm.lookup('TEN'), xt)

        def emit():
            vm.compile_literal(vm.next_token())
            vm.compile_call('ten')

        vm.define_immediate('emit-name', emit)
        vm.feed_line(': example emit-name MiXeD ; : ten 11 ;')
        vm.execute_word('example')
        vm.execute_word('ten')
        self.assertEqual(vm.stack, ['MiXeD', 10, 11])

    def test_invalid_input_and_recovery(self):
        vm = Forth()
        vm.define_immediate('operand', vm.next_token)
        for line in ('immediate', 'literal', '[', ']', ': x ] ;',
                     ': x [ 1 ;', ': x [ : y ;', ': x operand ;', ': x ['):
            with self.subTest(line=line), self.assertRaises((RuntimeError, SyntaxError)):
                vm.load_stream(io.StringIO(line))
            self.assertEqual(vm._mode(), 'INTERP')
            self.assertNotIn('x', vm.words)
            with self.assertRaises(SyntaxError):
                vm.next_token()
        with self.assertRaises(SyntaxError):
            vm.compile_literal(3)
        vm.feed_line(': x 17 ; x')
        self.assertEqual(vm.pop(), 17)


class TerminalStyles(unittest.TestCase):
    def test_prompt(self):
        vm = Shell()
        with patch('socket.gethostname', return_value='mac.local'), \
                patch('getpass.getuser', return_value='a\nb'), \
                patch.dict(os.environ, NO_COLOR='1'):
            vm.status = 3
            self.assertEqual(vm._prompt_str(),
                             f'a?b@mac {Path.cwd()} [0] (3) pfsh> '.replace(
                                 str(Path.home()), '~', 1))
            vm.feed_line('"{mode} {hostname} {pid} {version} {time}" to prompt')
            vm.feed_line(': foo')
            self.assertEqual(vm._prompt_str().split()[:-1],
                             ['COMPILE', 'mac.local', str(os.getpid()), pyforth.VERSION])

    def test_prompt_fallback(self):
        vm = Shell()
        expected = vm._prompt_str()
        vm.feed_line('123 to prompt')
        self.assertEqual(vm._prompt_str(), expected)
        vm.feed_line(': prompt 1 ;')
        self.assertEqual(vm._prompt_str(), expected)

    def test_colors_preserve_existing_words(self):
        vm = Shell()
        vm.load_file(MODULAR / 'pyforth.fs')
        vm.load_file(MODULAR / 'extras.fs')
        original = vm.words.copy()
        vm.load_file(MODULAR / 'colors.fs')
        for name, word in original.items():
            self.assertIs(vm.lookup(name), word, name)
        with contextlib.redirect_stdout(io.StringIO()):
            vm.feed_line('reverse-video "abc" reverse normal')
        self.assertEqual(vm.stack, ['cba'])

    def test_styles(self):
        vm = Forth()
        vm.load_file(MODULAR / 'colors.fs')
        with contextlib.redirect_stdout(io.StringIO()) as out:
            vm.feed_line('red ." plain" normal')
            self.assertEqual(out.getvalue(), 'plain')
            with patch.object(out, 'isatty', return_value=True), \
                    patch.dict(os.environ, TERM='xterm'):
                os.environ.pop('NO_COLOR', None)
                vm.feed_line('bright-green bold ." ok" normal')
                self.assertEqual(out.getvalue(), 'plain\033[92m\033[1mok\033[0m')
                vm.feed_line('"{cyan}ok{reset}" to prompt')
                self.assertEqual(vm._prompt_str(), '\033[36mok\033[0m')
                os.environ['NO_COLOR'] = '1'
                self.assertEqual(vm._prompt_str(), 'ok')
