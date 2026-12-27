"""Builds the paper: numbers and figures from the results files, then the PDF with Typst.

Usage: paper/get_typst.sh                  once, downloads Typst into this folder
       ./run python scripts/paper.py       numbers, figures and PDF
       ./run python scripts/paper.py pdf   only the PDF, after a change of the words
Writes paper/numbers.json, paper/figures/*.svg and paper/paper.pdf.
"""

import subprocess
import sys
from pathlib import Path

from pypdf import PdfReader

from scripts import figures, paper_numbers

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "paper" / "paper.typ"
PDF = ROOT / "paper" / "paper.pdf"
MOST_PAGES = 8
# The first line of paper/introduction.typ.
DRAFTED_BY = "// The introduction. Claude drafted it, and the author approved it."


def typst(root: Path = ROOT) -> Path:
    """The Typst that paper/get_typst.sh put into this folder."""
    found = sorted((root / ".cache" / "typst").glob("*/typst"))
    if not found:
        raise FileNotFoundError("run paper/get_typst.sh first")
    return found[-1]


def compile_to(target: Path) -> int:
    """Writes the PDF and returns its number of pages. Uses only the fonts that Typst brings."""
    done = subprocess.run(
        [str(typst()), "compile", "--ignore-system-fonts", str(SOURCE), str(target)],
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode or "warning" in done.stderr:
        raise RuntimeError(done.stderr)
    return len(PdfReader(target).pages)


def main(only_the_pdf: bool = False) -> int:
    if not only_the_pdf:
        paper_numbers.main()
        figures.main()
    pages = compile_to(PDF)
    print(f"{PDF.relative_to(ROOT)}: {pages} pages")
    if pages > MOST_PAGES:
        print(f"That is more than the {MOST_PAGES} pages that are allowed.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main("pdf" in sys.argv[1:]))
