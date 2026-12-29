"""Legacy preface renderer for the earlier QDF layout. The current builder reads preface.txt directly."""
from pathlib import Path
import textwrap


def preface_stream(total):
    source = (Path(__file__).resolve().parent / "preface.txt").read_text()
    title, body = source.strip().split("\n\n", 1)
    commands = ["0.1 0.2 0.33 rg 36 735 540 2 re f"]

    def escape(value):
        return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    def label(value, font, size, x, y, color):
        commands.append(f"BT /{font} {size} Tf {color} rg 1 0 0 1 {x} {y} Tm ({escape(value)}) Tj ET")

    label("PYFORTH  /  REFERENCE LIBRARY", "B", 11, 36, 755, "0.1 0.2 0.33")
    label(title, "B", 26, 36, 697, "0.1 0.2 0.33")
    y = 659
    for paragraph in body.split("\n\n"):
        for line in textwrap.wrap(" ".join(paragraph.split()), width=78):
            label(line, "H", 11, 36, y, "0.17 0.22 0.28")
            y -= 16
        y -= 13
    if y < 48:
        raise ValueError("Preface exceeds one page")
    label("PyForth quick reference", "H", 8, 36, 19, "0.32 0.38 0.45")
    label(f"2 / {total}", "B", 8, 540, 19, "0.32 0.38 0.45")
    return "\n".join(commands) + "\n"
