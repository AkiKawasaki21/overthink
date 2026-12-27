"""Puts the demo page and the paper side by side into site/, ready for any website.

The two files find each other by name only. So the folder works wherever it is put, and also
without a website: open site/index.html. The page is the one of page/, but the addresses of the code
and of the license are links there. Nothing is loaded from them. A reader has to click.

Usage: ./run python scripts/site.py    (after scripts/paper.py and scripts/page.py)
Writes site/index.html and site/paper.pdf.
"""

import shutil

from scripts import page, paper

ADDRESS = "https://akikawasaki21.github.io/overthink/"  # where GitHub Pages shows this folder
SITE = page.ROOT / "site"
INDEX, PDF = SITE / "index.html", SITE / page.PAPER_ONLINE


def main() -> int:
    SITE.mkdir(exist_ok=True)
    INDEX.write_text(page.build(*(page.read(name) for name in page.READS), online=True))
    shutil.copyfile(paper.PDF, PDF)
    for path in (INDEX, PDF):
        print(f"{path.relative_to(page.ROOT)}: {path.stat().st_size / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
