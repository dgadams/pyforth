#!/usr/bin/env python3
"""Update or check the page index for the task-based cheat sheet."""

import argparse
import json
from pathlib import Path

from build_cheat_sheet import wordpage

INDEX = Path(__file__).resolve().with_name('word-index.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Check without writing')
    args = parser.parse_args()
    expected = json.dumps(wordpage, indent=2, sort_keys=True) + '\n'
    if args.check:
        if not INDEX.exists() or INDEX.read_text() != expected:
            parser.exit(1, 'Word index is out of date. Run update_word_index.py.\n')
    else:
        INDEX.write_text(expected)


if __name__ == '__main__':
    main()
