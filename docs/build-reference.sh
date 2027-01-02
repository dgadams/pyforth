#!/usr/bin/env bash
# Copyright (c) 2026 D.G. Adams
# SPDX-License-Identifier: MIT

set -euo pipefail

# Run from the project root, even when invoked from another directory.
project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_root"

if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3.9 or newer is required." >&2
    exit 1
fi

if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))'; then
    echo "Python 3.9 or newer is required." >&2
    exit 1
fi

python_command="$(command -v python3)"
if ! "$python_command" -c 'from reportlab.pdfgen import canvas' >/dev/null 2>&1; then
    environment_dir="$project_root/.venv-docs"
    if [[ ! -d "$environment_dir" ]]; then
        echo "Creating .venv-docs..."
        "$python_command" -m venv "$environment_dir"
    fi
    python_command="$environment_dir/bin/python3"
    if [[ ! -x "$python_command" ]]; then
        echo "No python3 found in .venv-docs. Check the virtual environment." >&2
        exit 1
    fi
    if ! "$python_command" -c 'from reportlab.pdfgen import canvas' >/dev/null 2>&1; then
        echo "Installing ReportLab in .venv-docs..."
        "$python_command" -m pip install reportlab
    fi
fi

echo "Updating and checking the index and source bundle..."
"$python_command" docs/manual.py --update-index
"$python_command" docs/manual.py --check-index

echo "Building the PDF reference..."
"$python_command" docs/manual.py "$@"
echo "Building the Markdown reference..."
"$python_command" docs/manual.py --format markdown
echo "Reference build complete."
