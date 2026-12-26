"""Builds the paper: numbers and figures from the results files, then the PDF with Typst.

Usage: paper/get_typst.sh                  once, downloads Typst into this folder
       ./run python scripts/paper.py       numbers, figures and PDF
       ./run python scripts/paper.py pdf   only the PDF, after a change of the words
Writes paper/numbers.json, paper/figures/*.svg and paper/paper.pdf.
"""

import re
import shutil
import subprocess
import sys
import tempfile
from itertools import cycle, islice
from pathlib import Path

from pypdf import PdfReader

from scripts import figures, paper_numbers

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "paper" / "paper.typ"
PDF = ROOT / "paper" / "paper.pdf"
MOST_PAGES = 8
PARAGRAPH = 100  # words, for the text that stands in for the introduction
BY_THE_AUTHOR = "// Written by the author."  # first line of an introduction that is no longer ours


def typst(root: Path = ROOT) -> Path:
    """The Typst that paper/get_typst.sh put into this folder."""
    found = sorted((root / ".cache" / "typst").glob("*/typst"))
    if not found:
        raise FileNotFoundError("run paper/get_typst.sh first")
    return found[-1]


def compile_to(target: Path, source: Path | None = None) -> int:
    """Writes the PDF and returns its number of pages. Uses only the fonts that Typst brings."""
    done = subprocess.run(
        [str(typst()), "compile", "--ignore-system-fonts", str(source or SOURCE), str(target)],
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode or "warning" in done.stderr:
        raise RuntimeError(done.stderr)
    return len(PdfReader(target).pages)


def stand_in(points: str, words: int) -> str:
    """So many words in place of the introduction: those of its own bullet points, again and again,
    in paragraphs. Cites the same works, so that the list of sources stays as long."""
    text = re.sub(r"(?m)^//.*$|^- ", "", points)
    works = re.findall(r"@[a-z]+\d+[a-z]?", text)
    plain = re.sub(r"[*#]|@[a-z]+\d+[a-z]?", "", text).split()
    some = list(islice(cycle(plain), words))
    paragraphs = [" ".join(some[at : at + PARAGRAPH]) for at in range(0, words, PARAGRAPH)]
    return "\n\n".join(paragraphs) + " " + " ".join(dict.fromkeys(works)) + "\n"


def pages_with_introduction(words: int) -> int:
    """How many pages the paper gets if the author writes an introduction of this length. Works on a
    copy."""
    with tempfile.TemporaryDirectory(dir=ROOT / ".cache") as folder:
        copy = Path(folder) / "paper"
        shutil.copytree(SOURCE.parent, copy, ignore=shutil.ignore_patterns("*.pdf"))
        file = copy / "introduction.typ"
        file.write_text(stand_in(file.read_text(), words))
        return compile_to(copy / PDF.name, copy / SOURCE.name)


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
