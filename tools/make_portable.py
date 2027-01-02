#!/usr/bin/env python3
# Copyright (c) 2026 D.G. Adams
# SPDX-License-Identifier: MIT

"""Build a self-contained PyForth folder and ZIP for machines with Python."""

import argparse
from pathlib import Path
import shutil
import sys
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
MODULAR = ROOT / 'modular'
sys.path.insert(0, str(MODULAR))
from forth import VERSION

ROOT_FILES = ('pyforth.fs', 'stdlib.fs', 'shell.fs')
PACKAGE_DIRS = ('forth', 'shell')
DOC_FILES = ('docs/pyforth-reference.pdf', 'docs/pyforth-reference.md')


def copied_files(stage):
    """Copy active launchers, packages, startup files, docs, and license."""
    for name in ('pyforth.py', 'pfsh.py', *ROOT_FILES):
        shutil.copyfile(MODULAR / name, stage / name)
    for directory in PACKAGE_DIRS:
        shutil.copytree(MODULAR / directory, stage / directory)
    for name in DOC_FILES:
        shutil.copyfile(ROOT / name, stage / Path(name).name)
    shutil.copyfile(ROOT / 'LICENSE', stage / 'LICENSE')
    for name in ('pyforth.py', 'pfsh.py'):
        (stage / name).chmod(0o755)


def matches(folder, stage):
    """Return whether an existing portable folder matches this build."""
    if folder.is_symlink() or not folder.is_dir():
        return False
    actual = {path.relative_to(folder) for path in folder.rglob('*')}
    expected = {path.relative_to(stage) for path in stage.rglob('*')}
    if actual != expected:
        return False
    for relative in expected:
        existing = folder / relative
        built = stage / relative
        if existing.is_symlink() or existing.is_dir() != built.is_dir():
            return False
        if existing.is_file() and existing.read_bytes() != built.read_bytes():
            return False
    return True


def build(output):
    name = f'pyforth-{VERSION}'
    output.mkdir(parents=True, exist_ok=True)
    folder = output / name
    archive = output / (name + '.zip')
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        stage = Path(tmp) / name
        stage.mkdir()
        package = Path(tmp) / archive.name
        copied_files(stage)
        with ZipFile(package, 'w') as bundle:
            for source in sorted(path for path in stage.rglob('*')
                                 if path.is_file()):
                relative = source.relative_to(stage).as_posix()
                mode = 0o755 if relative in ('pyforth.py', 'pfsh.py') else 0o644
                entry = ZipInfo(f'{name}/{relative}')
                entry.create_system = 3
                entry.external_attr = (0o100000 | mode) << 16
                bundle.writestr(entry, source.read_bytes(), ZIP_DEFLATED)

        if folder.exists() or folder.is_symlink():
            if not matches(folder, stage):
                raise SystemExit(f'{folder} differs from this build. '
                                 'Use --output with a fresh directory.')
        else:
            stage.rename(folder)
        package.replace(archive)
    print(folder)
    print(archive)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'dist',
                        help='Parent of the versioned folder and ZIP')
    build(parser.parse_args().output)
