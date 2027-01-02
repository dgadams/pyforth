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
sys.path.insert(0, str(ROOT))
from pyforth import VERSION

FILES = ('pyforth.py', 'pfsh.py', 'pyforth.fs', 'stdlib.fs', 'shell.fs',
         'docs/pyforth-reference.pdf', 'docs/pyforth-reference.md', 'LICENSE')


def matches(folder, stage):
    if folder.is_symlink() or not folder.is_dir():
        return False
    if {p.name for p in folder.iterdir()} != {p.name for p in stage.iterdir()}:
        return False
    return all(not p.is_symlink() and p.is_file()
               and p.read_bytes() == (stage / p.name).read_bytes()
               for p in folder.iterdir())


def build(output):
    name = f'pyforth-{VERSION}'
    output.mkdir(parents=True, exist_ok=True)
    folder = output / name
    archive = output / (name + '.zip')
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        stage = Path(tmp) / name
        stage.mkdir()
        package = Path(tmp) / archive.name
        with ZipFile(package, 'w') as bundle:
            for relative in FILES:
                source = ROOT / relative
                target = stage / source.name
                shutil.copyfile(source, target)
                mode = 0o755 if target.suffix == '.py' else 0o644
                target.chmod(mode)
                # Stable dates, Unix modes and forward slashes on every host.
                entry = ZipInfo(f'{name}/{target.name}')
                entry.create_system = 3
                entry.external_attr = (0o100000 | mode) << 16
                bundle.writestr(entry, target.read_bytes(), ZIP_DEFLATED)

        # Someone may have used the last build as a working installation.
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
