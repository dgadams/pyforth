#!/usr/bin/env python3
"""Executable compatibility launcher for the modular PyForth package."""

from pathlib import Path as _Path
import sys as _sys

_modular = str(_Path(__file__).resolve().parent / "modular")
if _modular not in _sys.path:
    _sys.path.insert(0, _modular)
from modular import pyforth as _implementation

__file__ = _implementation.__file__
for _name in dir(_implementation):
    if not _name.startswith("__"):
        globals()[_name] = getattr(_implementation, _name)

if __name__ == "__main__":
    main()
