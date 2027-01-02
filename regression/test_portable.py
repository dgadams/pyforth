# Copyright (c) 2026 D.G. Adams
# SPDX-License-Identifier: MIT

"""Test the actual distribution without importing from the checkout."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
MODULAR = ROOT / 'modular'
sys.path.insert(0, str(MODULAR))
from forth import VERSION


class TestPortable(unittest.TestCase):
    def test_folder_and_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            output = home / 'release files'
            name = f'pyforth-{VERSION}'
            command = [sys.executable, str(ROOT / 'tools' / 'make_portable.py'),
                       '--output', str(output)]
            env = dict(os.environ, HOME=tmp, USERPROFILE=tmp, PYTHONPATH='',
                       PYTHONDONTWRITEBYTECODE='1')
            options = dict(cwd=home, env=env, capture_output=True, text=True,
                           timeout=30)
            subprocess.run(command, check=True, **options)
            folder = output / name
            expected = {'pyforth.py', 'pfsh.py', 'pyforth.fs', 'stdlib.fs',
                        'shell.fs', 'pyforth-reference.pdf',
                        'pyforth-reference.md', 'LICENSE'}
            for directory in ('forth', 'shell'):
                expected.update(path.relative_to(MODULAR).as_posix()
                                for path in (MODULAR / directory).rglob('*')
                                if path.is_file())
            actual = {path.relative_to(folder).as_posix()
                      for path in folder.rglob('*') if path.is_file()}
            self.assertEqual(actual, expected)
            with ZipFile(output / (name + '.zip')) as archive:
                self.assertCountEqual(archive.namelist(),
                                      [f'{name}/{file}' for file in expected])
                for file in expected:
                    if file.startswith(('forth/', 'shell/')):
                        original = MODULAR / file
                    elif file.endswith(('.pdf', '.md')):
                        original = ROOT / 'docs' / file
                    elif file == 'LICENSE':
                        original = ROOT / file
                    else:
                        original = MODULAR / file
                    self.assertEqual((folder / file).read_bytes(), original.read_bytes())
                    self.assertEqual(archive.read(f'{name}/{file}'), original.read_bytes())
                archive.extractall(home / 'unpacked')

            for location in (folder, home / 'unpacked' / name):
                for program in ('pyforth', 'pfsh'):
                    with self.subTest(location=location, program=program):
                        cli = [sys.executable, '-S', str(location / (program + '.py'))]
                        result = subprocess.run(cli + ['--version'], **options)
                        self.assertEqual(result.stdout.strip(), f'{program} {VERSION}')
                        result = subprocess.run(cli + [
                            '-e', '41 1+ . 0 0= . [defined] cd . cr', '--no-repl'
                        ], **options)
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(result.stdout.split(),
                                         ['42', 'True', str(program == 'pfsh')])

            subprocess.run(command, check=True, **options)
            personal = folder / 'mywords.fs'
            personal.write_text(': square dup * ;', encoding='utf-8')
            result = subprocess.run(command, **options)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('--output', result.stderr)
            self.assertEqual(personal.read_text(encoding='utf-8'), ': square dup * ;')
