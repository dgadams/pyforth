"""Unit tests for pyforth, including the cheat sheet examples."""

import contextlib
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


class TestForth(unittest.TestCase):
    """Built-in unit test suite (run via: ./pyforth.py --test)."""

    def setUp(self):
        self.f = Forth()

    def eval_line(self, code_str):
        self.f.feed_tokens(self.f.tokenize(code_str))
        return self.f.stack

    def test_escaped_strings(self):
        self.eval_line(r's\" A\nB\tC\rD\a\b\f\v\\\"\'"')
        self.assertEqual(self.f.stack, ['A\nB\tC\rD\a\b\f\v\\"\''])

    def test_escaped_string_numeric_and_unicode(self):
        self.eval_line(r's\" \0\101\x42\u03b1\U0001f642\N{SNOWMAN}"')
        self.assertEqual(self.f.stack, ['\0ABα🙂☃'])

    def test_escaped_strings_compile_and_print(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.eval_line(r': greet s\" Hi\nthere" ; greet .\" done\t!"')
        self.assertEqual(self.f.stack, ['Hi\nthere'])
        self.assertEqual(out.getvalue(), 'done\t!')

    def test_escaped_strings_preserve_ordinary_literals(self):
        self.eval_line(r'"C:\new\test" s" C:\new\test" s\" C:\\new\\test"')
        self.assertEqual(self.f.stack, [r'C:\new\test'] * 3)
        self.eval_line(r'S\" \"quoted\""')
        self.assertEqual(self.f.stack[-1], '"quoted"')

    def test_escaped_string_word_help_and_discovery(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.eval_line(r'help s\" help .\"')
        self.assertIn('Push a string with escapes', out.getvalue())
        self.assertIn('Print a string with escapes', out.getvalue())
        self.assertEqual(self.eval_line(r'[defined] s\" [undefined] .\"'), [True, False])

    def test_invalid_escaped_strings(self):
        for source in (r's\" \z"', r's\" \x1"', r's\" \uD800"',
                       r's\" \U00110000"', r's\" \400"',
                       r's\" \N{NOT A UNICODE NAME}"', r's\" missing',
                       r': bad s\" \q" ;'):
            with self.subTest(source=source), self.assertRaises(SyntaxError):
                self.eval_line(source)

    def test_arithmetic_and_mixed_types(self):
        self.assertEqual(self.eval_line('2 3 + 4 *'), [20])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('"Hi, " "Forth" +'), ["Hi, Forth"])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('2.5 4 *'), [10.0])

    def test_pair_and_pick_roll_stack_words(self):
        self.assertEqual(self.eval_line('1 2 2dup 2swap 2drop'), [1, 2])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('10 20 30 2 pick'), [10, 20, 30, 10])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('10 20 30 2 roll'), [20, 30, 10])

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
        self.assertEqual(self.f.word_sources['cube'], ['dup', 'dup', '*', '*'])

    def test_multiline_interactive_blocks(self):
        self.eval_line('0 4 0 do')
        self.assertTrue(bool(self.f.pending_tokens))
        self.eval_line('  i +')
        self.eval_line('loop')
        self.assertFalse(bool(self.f.pending_tokens))
        self.assertEqual(self.f.stack, [6])

    def test_endif_alias(self):
        self.assertEqual(self.eval_line('true if 1 else 2 endif false if 3 else 4 endif'),
                         [1, 4])
        self.f.stack.clear()
        self.assertEqual(
            self.eval_line(': choose if 1 if 2 else 3 endif else 4 then ; true choose'),
            [2],
        )

    def test_endif_multiline_and_help(self):
        self.eval_line('true if')
        self.assertTrue(self.f.pending_tokens)
        self.eval_line('  7')
        self.eval_line('endif')
        self.assertFalse(self.f.pending_tokens)
        self.assertEqual(self.f.stack, [7])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.eval_line('help endif')
        self.assertIn('equivalent to THEN', out.getvalue())

    def test_conditionals_case_and_loops(self):
        src = ': fact dup 1 > if dup 1 - recurse * then ; 5 fact'
        self.assertEqual(self.eval_line(src), [120])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('0 5 0 do i + loop'), [10])
        self.f.stack.clear()
        self.assertEqual(
            self.eval_line('0 10 0 do i 4 = if leave then i + loop'), [6]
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
        src = ': check dup 0< if drop -1 exit then 2 * ; -5 check 4 check'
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
        self.assertEqual(self.eval_line('"abcdef" 2 3 substr'), ["cde"])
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

    def test_constant_value_and_create_does(self):
        self.eval_line('100 constant max-items max-items')
        self.assertEqual(self.f.stack, [100])
        self.f.stack.clear()
        self.eval_line('10 value counter counter 25 to counter counter')
        self.assertEqual(self.f.stack, [10, 25])
        self.f.stack.clear()
        self.eval_line('create buf 10 , 20 , 30 , buf 1 + @')
        self.assertEqual(self.f.stack, [20])
        self.f.stack.clear()
        self.eval_line(': adder create , does> @ + ; 5 adder add5 10 add5')
        self.assertEqual(self.f.stack, [15])

    def test_comment_whitespace(self):
        self.assertEqual(self.eval_line('1 (\tcomment) 2 \\ rest'), [1, 2])

    def test_unclosed_plain_strings(self):
        for source in ('"missing', 's" missing', '." missing', 'abort" missing',
                       ': bad s" missing', ': bad ." missing'):
            with self.subTest(source=source), self.assertRaisesRegex(
                    SyntaxError, 'Unclosed string literal'):
                self.eval_line(source)

    def test_comments_and_unloop(self):
        self.assertEqual(self.eval_line('1 ( if ) 2 \\ then'), [1, 2])
        self.f.stack.clear()
        self.eval_line(': find 10 0 do i 3 = if i unloop exit then loop -1 ;')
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
        self.assertEqual(self.eval_line('3 3 ?do i loop depth'), [0])


    def test_core_helpers(self):
        self.assertEqual(self.eval_line('5 1+ 1- 2* 2/ 3 min 9 max'), [9])
        self.f.stack.clear()
        self.assertEqual(self.eval_line('1 2 3 -rot'), [3, 1, 2])

    def test_python_block(self):
        for line in ('py:', '    def twice(x):', '        return x * 2',
                     '', '    push(1)', ';py'):
            self.f.feed_line(line)
        self.assertEqual(self.eval_line('1 "twice" py-call'), [2])

    def test_standard_additions(self):
        cases = {
            '6 3 xor  10 3 4 */  10 3 4 */mod': [5, 7, 2, 7],
            '1 2 2>r 2r@ 2r>': [1, 2, 1, 2],
            's" Hi"  char A  bl': ['Hi', 65, 32],
            ': a [char] z ; a': [122],
            ':noname 6 7 * ; execute': [42],
            's" 2 3 +" evaluate': [5],
            ": boom 9 9 5 throw ; 1 ' boom catch": [1, 5],
            ": ok 2 ; ' ok catch": [2, 0],
            ': chk dup 0< abort" negative" ; -1 \' chk catch': [-1, -2],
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
        self.f.stack.clear()
        self.assertEqual(
            self.eval_line('42 <# #s #> 0 s" 123x" >number'),
            ['42', 123, 'x'],
        )
        self.f.stack.clear()
        self.assertEqual(
            self.eval_line('s" 42" s>number? s" bad" s>number?'),
            [42, True, 0, False],
        )

    def test_numeric_output_and_base_validation(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.eval_line('hex FF u. decimal 42 5 u.r')
        self.assertEqual(out.getvalue(), 'FF    42')
        self.assertEqual(self.eval_line('base @'), [10])
        with self.assertRaises(ValueError):
            self.eval_line('1 base !')
        self.assertEqual(self.f.vars['base'], 10)

    def test_pairs_assertions_and_capabilities(self):
        self.assertEqual(
            self.eval_line('create p 0 , 0 , 12 34 p 2! p 2@'),
            [12, 34],
        )
        self.assertEqual(self.f.data_space, [34, 12])
        self.f.stack.clear()
        self.assertEqual(
            self.eval_line('1 assert s" max-base" environment?'),
            [36, True],
        )
        with self.assertRaises(ForthThrow) as caught:
            self.eval_line('0 assert')
        self.assertEqual(caught.exception.code, -256)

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
        self.assertNotIn('x', self.f.word_sources)
        for bad in (': if ;', '1 constant then', '10 , -1 @', '5 @'):
            with self.subTest(bad), self.assertRaises(
                    (SyntaxError, IndexError)):
                self.eval_line(bad)
            self.f._reset()
        self.eval_line('"exit 3" system')
        self.assertEqual(self.f.stack, [3])

    def test_early_binding(self):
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
        self.eval_line(': f {: a b | c -- n :} a b - to c c c * ;')
        self.eval_line(': g {: a :} a 1 > if a 1- recurse a * else 1 then ;')
        self.eval_line('10 3 f 5 g')
        self.assertEqual(self.f.stack, [49, 120])
        with self.assertRaises(SyntaxError):
            self.eval_line(': h {: a')

    def test_files_shell_and_require(self):
        with tempfile.TemporaryDirectory() as root:
            data = os.path.join(root, 'data.txt')
            lib = os.path.join(root, 'lib.fs')
            self.eval_line(f'"1" "{lib}" write-file')
            self.eval_line(f'"{lib}" require "{lib}" require')
            self.eval_line(f'"hi" "{data}" write-file "{data}" slurp-file')
            self.eval_line('"echo out; exit 2" sh> $?')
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
            os.makedirs(os.path.join(home, '.config'))
            script = shutil.copy(pyforth.__file__, app)
            link = os.path.join(root, 'link')
            os.symlink(script, link)
            for path, text in (
                    (os.path.join(app, 'pyforth.conf'), '1'),
                    (os.path.join(home, '.config', 'pyforth.conf'), '2')):
                with open(path, 'w', encoding='utf-8') as handle:
                    handle.write(text + '\n')
            result = subprocess.run(
                [sys.executable, link, '-e', '.s'], input='',
                capture_output=True, text=True, timeout=5,
                env={**os.environ, 'HOME': home})
        self.assertEqual(result.stdout, '<2> 1 2 \n', result.stderr)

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
            self.assertIn(VERSION, run(['--version']).stdout)


class TestNewWords(unittest.TestCase):
    def test_pair_shuffles(self):
        forth = Forth()
        for source, expected in (
            ('1 2 3 4 5 6 2rot', [3, 4, 5, 6, 1, 2]),
            ('1 2 3 4 2nip', [3, 4]),
            ('1 2 3 4 2tuck', [3, 4, 1, 2, 3, 4]),
        ):
            forth.stack.clear()
            forth.feed_line(source)
            self.assertEqual(forth.stack, expected)

    def test_pairs_and_ranges(self):
        forth = Forth()
        forth.feed_line('10 20 2constant pair pair 2variable v 7 8 v 2! v 2@')
        self.assertEqual(forth.stack, [10, 20, 7, 8])
        forth.stack.clear()
        forth.feed_line('create buf 5 allot buf 5 9 fill buf 1 + buf 4 move')
        forth.feed_line('buf 5 bounds')
        limit, start = forth.stack
        self.assertEqual(limit - start, 5)
        self.assertEqual(forth.data_space[start:limit], [9] * 5)
        forth.stack.clear()
        forth.feed_line('buf 3 erase')
        self.assertEqual(forth.data_space[start:limit], [0, 0, 0, 9, 9])
        forth.feed_line('variable flag flag on flag @ flag off flag @')
        self.assertEqual(forth.stack, [True, False])

    def test_strings(self):
        forth = Forth()
        forth.feed_line('"abc" "abd" compare "abc" "b" search "abc" "z" search')
        forth.feed_line('"abc" 2 /string "  a  " -leading -trailing')
        self.assertEqual(forth.stack, [-1, 'bc', True, 'abc', False, 'c', 'a'])
        with self.assertRaises(ValueError):
            forth.feed_line('"abc" 4 /string')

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

    def test_overlapping_move_and_invalid_range(self):
        forth = Forth()
        forth.feed_line('create b 4 allot 1 b ! 2 b 1 + ! 3 b 2 + ! 4 b 3 + !')
        forth.feed_line('b b 1 + 3 move')
        self.assertEqual(forth.data_space, [1, 1, 2, 3])
        with self.assertRaises(IndexError):
            forth.feed_line('b b 3 + 2 move')
        self.assertEqual(forth.data_space, [1, 1, 2, 3])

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
        forth.feed_line('0 5 5 ?do 1 + loop')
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
        forth.feed_line('48 18 gcd -48 18 gcd 0 0 gcd')
        forth.feed_line('48 18 lcm -4 6 lcm 0 0 lcm 0 5 lcm')
        self.assertEqual(forth.stack, [6, 6, 0, 144, 12, 0, 0])
        forth.feed_line('phi phi')
        self.assertAlmostEqual(forth.stack[-1], 1.618033988749895)
        self.assertEqual(forth.stack[-2], forth.stack[-1])

    def test_average_empty_list(self):
        forth = Forth()
        forth.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'stdlib.fs'))
        forth.feed_line("[] 2 append 4 append average [] ' average catch")
        self.assertEqual(forth.stack, [3.0, [], -2])

    def test_append_line(self):
        forth = Forth()
        forth.load_file(os.path.join(os.path.dirname(pyforth.__file__), 'stdlib.fs'))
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
        forth.feed_line('3 3 do 99 loop 3 3 ?do 99 loop')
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
        root = os.path.dirname(pyforth.__file__)
        for name, expected in (('pyforth-examples.html', html.encode('utf-8')),
                               ('pyforth-examples.pdf', pdf)):
            path = os.path.join(root, name)
            if os.path.isfile(path):
                with open(path, 'rb') as handle:
                    self.assertEqual(handle.read(), expected, name)


# Executable examples used by generate_examples.py to build the reference.
STACK_EXAMPLES = [
    ('1 2 3 4 5 6 2rot', [3, 4, 5, 6, 1, 2]),
    ('"abc" "b" search', ['bc', True]),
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
    ('5 1+ 5 1- 5 2* 5 2/',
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
    ('4 cell+',
     [5]),
    ('2 2 = 2 3 <>',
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
    ('1 2 3 4 2swap 2over',
     [3, 4, 1, 2, 3, 4]),
    ('0 ?dup 5 ?dup',
     [0, 5, 5]),
    ('10 20 30 2 pick 2 roll',
     [10, 30, 10, 20]),
    ('1 2 3 clear 7 8 depth',
     [7, 8, 2]),
    ('1 2 >r r@ r> +',
     [1, 4]),
    ('1 2 2>r 2r@ 2r>',
     [1, 2, 1, 2]),
    ('10 >r rdepth r>',
     [1, 10]),
    ('42 <# # #>',
     ['2']),
    ('42 <# #s #>',
     ['42']),
    ('0 <# 65 hold #>',
     ['A']),
    ('-42 dup >r abs <# #s r> sign #>',
     ['-42']),
    ('0 s" 123x" >number',
     [123, 'x']),
    ('s" 42" s>number?',
     [42, True]),
    ('s" nope" s>number?',
     [0, False]),
    (': sq dup * ; 7 sq',
     [49]),
    (': fact dup 1 > if dup 1 - recurse * then ;\n5 fact',
     [120]),
    (': f dup 0< if drop 0 exit then 2 * ;\n-4 f 4 f',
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
    ('3 0> if "pos" else "neg" then',
     ['pos']),
    (': kind case\n1 of "one" endof\n2 of "two" endof\n"many" endcase ;\n2 kind 9 kind',
     ['two', 'many']),
    ('3 3 ?do i . loop depth',
     [0]),
    (': find 10 0 do i 3 = if i unloop exit\nthen loop -1 ; find',
     [3]),
    ('0 begin 1 + dup 5 = until',
     [5]),
    ('1 begin dup 100 < while 2 * repeat',
     [128]),
    (': c 0 begin 1 + dup 3 = if exit then\nagain ; c',
     [3]),
    ('create t 10 , 20 , 30 , t 1 + @ here',
     [20, 3]),
    ('create buf 3 cells allot 9 buf 2 + !\nbuf 2 + @',
     [9]),
    (': adder create , does> @ + ;\n5 adder add5 10 add5',
     [15]),
    ('create p 0 , 0 , 12 34 p 2! p 2@',
     [12, 34]),
    ('cell align 3 aligned',
     [1, 3]),
    ('[] 5 append 6 append 1 get',
     [6]),
    ('{} 42 "answer" set',
     [{'answer': 42}]),
    ('[] 3 append 1 append sort dup reverse',
     [[1, 3], [3, 1]]),
    ('"abc" 1 get "abcdef" 1 4 slice "abc" "b" in?',
     ['b', 'bcd', True]),
    ('5 1 range',
     [[1, 2, 3, 4]]),
    ('{} 1 "a" set keys "xy" len',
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
    ('"abcdef" 2 3 substr',
     ['cde']),
    ('42 "val={}" format',
     ['val=42']),
    ('char A : a [char] z ; a',
     [65, 122]),
    ('bl s" 2 3 +" evaluate',
     [32, 5]),
    (": sq dup * ; [] 1 append 2 append ' sq map",
     [[1, 4]]),
    (": big 1 > ; [] 1 append 2 append ' big filter",
     [[2]]),
    (": boom 5 throw ; ' boom catch",
     [5]),
    (': chk dup 0< abort" negative" ; -1 \' chk catch',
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
]
PRINTED_EXAMPLES = [
    ('decimal 255 hex .', 'FF '),
    ('decimal 8 octal .', '10 '),
    ('decimal 5 binary .', '101 '),
    ('16 base ! A . decimal', 'A '),
    ('1 2 3 . .s', '3 <2> 1 2 '),
    ('2.5 typeof', 'float '),
    ('5 0 do i . loop', '0 1 2 3 4 '),
    ('0 10 do i . -3 +loop', '10 7 4 1 '),
    ('10 0 do i 3 = if leave then i . loop', '0 1 2 '),
    ("[] 1 append 2 append ' . each", '1 2 '),
]


class TestCheatSheet(unittest.TestCase):
    def run_example(self, source):
        forth = Forth()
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


if __name__ == "__main__":
    unittest.main()
