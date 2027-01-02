# Copyright (c) 2026 D.G. Adams
# SPDX-License-Identifier: MIT

"""Exercise the extension interface with only the standalone interpreter."""

import contextlib
import io
import unittest

from pyforth import Forth


def install_example(vm):
    double = vm.define('double', lambda: vm.push(2 * vm.pop()))
    double.doc = '( n -- 2n ) Multiply by two'
    double.origin = 'example'
    vm.feed_line(': quadruple double double ;')
    quadruple = vm.lookup('quadruple')
    quadruple.doc = '( n -- 4n ) Multiply by four'
    quadruple.origin = 'example'
    vm.word_groups['example'] = ('double', 'quadruple')


class TestAddon(unittest.TestCase):
    def test_independent_extension(self):
        vm = Forth()
        install_example(vm)
        for name, result in [('double', 6), ('quadruple', 12)]:
            vm.push(3)
            vm.execute_word(name)
            self.assertEqual(vm.pop(), result)

        with contextlib.redirect_stdout(io.StringIO()) as out:
            vm.feed_line('help double help quadruple')
        self.assertEqual(out.getvalue().splitlines(), [
            'double: ( n -- 2n ) Multiply by two',
            'quadruple: ( n -- 4n ) Multiply by four'])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            vm.feed_line('words-in example')
        self.assertEqual(out.getvalue().split(), ['double', 'quadruple'])

        plain = Forth()
        for name in ('double', 'quadruple'):
            with self.assertRaises(NameError):
                plain.lookup(name)
        with self.assertRaisesRegex(NameError, 'Unknown category: example'):
            plain.feed_line('words-in example')

    def test_prompt_follows_current_binding(self):
        vm = Forth()
        vm.feed_line('"custom> " to prompt')
        self.assertEqual(vm.prompt_template(), 'custom> ')
        vm.feed_line('17 to prompt')
        self.assertEqual(vm.prompt_template(), vm.default_prompt)
        vm.feed_line('"new> " value prompt')
        self.assertEqual(vm.prompt_template(), 'new> ')
        vm.feed_line(': prompt 42 ;')
        self.assertEqual(vm.prompt_template(), vm.default_prompt)

    def test_terminal_uses_host_template(self):
        class Example(Forth):
            def prompt_template(self):
                return '{mode} [{depth}] '

        vm = Example()
        vm.push(7)
        self.assertEqual(vm._prompt_str(), 'INTERP [1] ')
        vm.feed_line(': unfinished')
        self.assertEqual(vm._prompt_str(), 'COMPILE [1] ')
