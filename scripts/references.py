"""Opens every work that the paper cites, at its source, and checks what we say about it.

For each entry of paper/references.yml it opens the link and looks for the title there. Then it
opens the PDF named in paper/claims.yml and looks for the title and for the words that our claim
rests on. The claims themselves were checked by reading. This only makes sure that no link is dead
and that no claim points to nothing.

Usage: ./run python scripts/references.py          all of them (two minutes, with polite pauses)
       ./run python scripts/references.py KEY...   only these, the others stay as they were
Writes paper/references_checked.json and paper/REFERENCES.md.
"""

import hashlib
import html
import io
import json
import logging
import re
import ssl
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlparse

import yaml
from pypdf import PdfReader

from overthink.tables import table

ROOT = Path(__file__).resolve().parent.parent
PAPER = ROOT / "paper"
REFERENCES, CLAIMS = PAPER / "references.yml", PAPER / "claims.yml"
CHECKED, FOR_READERS = PAPER / "references_checked.json", PAPER / "REFERENCES.md"

READER = "Mozilla/5.0 (compatible; reference check)"
PAUSE = 3.0  # seconds between two requests to the same site, as arXiv asks
PATIENCE = 90  # seconds for one request
CURL = "/usr/bin/curl"  # the one that comes with the Mac, not another one that was installed
TITLE_PAGES = 3  # a PDF names its title on one of its first pages


class Page(NamedTuple):
    """What a link gave back."""

    status: int
    address: str  # after all redirects
    kind: str
    content: bytes


Fetch = Callable[[str], Page]


class PoliteReader:
    """Opens web pages, and waits between two requests to the same site."""

    def __init__(self) -> None:
        self._last: dict[str, float] = {}

    def __call__(self, address: str) -> Page:
        site = urlparse(address).netloc.removeprefix("export.")
        time.sleep(max(0.0, self._last.get(site, -PAUSE) + PAUSE - time.monotonic()))
        request = urllib.request.Request(address, headers={"User-Agent": READER})
        try:
            with urllib.request.urlopen(request, timeout=PATIENCE) as answer:
                kind = answer.headers.get_content_type()
                return Page(answer.status, answer.geturl(), kind, answer.read())
        except urllib.error.URLError as error:
            if not isinstance(error.reason, ssl.SSLCertVerificationError):
                raise
            return with_curl(address)
        finally:
            self._last[site] = time.monotonic()


def with_curl(address: str) -> Page:
    """For servers that send only a part of their certificate. Python cannot check those, but curl
    of the Mac can. It still refuses a certificate that is wrong, and -q keeps it from reading a
    settings file that could change that."""
    with tempfile.TemporaryDirectory(dir=ROOT / ".cache") as folder:
        saved = Path(folder) / "page"
        shown = r"%{http_code}\n%{url_effective}\n%{content_type}"
        command = [CURL, "-q", "-sSL", "--fail", "--proto", "=https", "--proto-redir", "=https"]
        command += ["-A", READER, "--max-time", str(PATIENCE)]
        done = subprocess.run(
            [*command, "-o", str(saved), "-w", shown, address],
            capture_output=True,
            text=True,
            check=True,
        )
        status, end, kind = done.stdout.split("\n")
        return Page(int(status), end, kind.split(";")[0], saved.read_bytes())


def letters(text: str) -> str:
    """Only letters and digits, so that line breaks, hyphens and accents make no difference."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9.]", "", plain.lower())


def text_of(page: Page, pages: int | None = None) -> str:
    """The words of a web page or of a PDF, all of it or its first pages."""
    if page.content.startswith(b"%PDF"):
        found = PdfReader(io.BytesIO(page.content)).pages
        return "\n".join(one.extract_text() for one in found[:pages])
    return html.unescape(re.sub(r"<[^>]*>", " ", page.content.decode("utf-8", "replace")))


def seen(page: Page) -> dict[str, object]:
    return {
        "status": page.status,
        "address": page.address,
        "kind": page.kind,
        "bytes": len(page.content),
        "sha256": hashlib.sha256(page.content).hexdigest(),
    }


def check(entry: Mapping, claim: Mapping, fetch: Fetch) -> dict[str, object]:
    """Opens the link and the PDF of one work, and says what was found there."""
    title = letters(claim.get("title_in_the_pdf", entry["title"]))
    title_there = letters(claim.get("title_at_the_link", entry["title"]))
    link = fetch(entry["url"])
    pdf = link if claim["pdf"] == entry["url"] else fetch(claim["pdf"])
    words = letters(text_of(pdf))
    return {
        "title": entry["title"],
        "url": entry["url"],
        "opened": datetime.now(UTC).isoformat(timespec="seconds"),
        "link": seen(link),
        "title_on_the_page": title_there in letters(text_of(link, TITLE_PAGES)),
        "pdf": claim["pdf"],
        "pdf_opened": seen(pdf),
        "title_in_the_pdf": title in letters(text_of(pdf, TITLE_PAGES)),
        "words_found": {word: letters(word) in words for word in claim["look_for"]},
    }


def problems(one: Mapping) -> list[str]:
    """Everything that is wrong with one checked work. Nothing if all is well."""
    wrong = []
    if one["link"]["status"] != 200 or one["pdf_opened"]["status"] != 200:
        wrong.append("a link did not open")
    if not one["title_on_the_page"]:
        wrong.append("the link does not show the title")
    if not one["title_in_the_pdf"]:
        wrong.append("the PDF does not show the title")
    wrong += [
        f"the PDF does not say {word!r}" for word, is_in in one["words_found"].items() if not is_in
    ]
    return wrong


def report(works: Mapping, claims: Mapping, found: Mapping) -> str:
    rows = []
    for key, entry in works.items():
        state = "; ".join(problems(found[key])) or "opened, says it"
        rows.append(
            [
                f"[{entry['title']}]({entry['url']}), {entry['date']}",
                " ".join(claims[key]["we_say"].split()),
                claims[key]["where"],
                state,
            ]
        )
    days = sorted({str(one["opened"])[:10] for one in found.values()})
    return "\n\n".join(
        [
            "# What the paper says about other works",
            "Made by `scripts/references.py`, which opened every link and every PDF on "
            f"{' and '.join(days)}. I read each place named here. The script only checks that the "
            "link works, that it shows the title, and that the PDF has the words that the claim "
            "rests on.",
            table(["Work", "What we say", "Where it says so", "Checked"], rows),
        ]
    )


def same_works(works: Mapping, claims: Mapping) -> None:
    if set(works) != set(claims):
        raise ValueError(f"only in one of the two lists: {sorted(set(works) ^ set(claims))}")


def check_all(works: Mapping, claims: Mapping, fetch: Fetch) -> dict[str, dict[str, object]]:
    found = {}
    for key, entry in works.items():
        found[key] = check(entry, claims[key], fetch)
        print(f"{key}: {'; '.join(problems(found[key])) or 'fine'}", flush=True)
    return found


def main(keys: Sequence[str] = (), fetch: Fetch | None = None) -> int:
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    works, claims = (yaml.safe_load(path.read_text()) for path in (REFERENCES, CLAIMS))
    same_works(works, claims)
    before = json.loads(CHECKED.read_text()) if keys else {}
    again = {key: works[key] for key in keys or works}
    new = check_all(again, claims, fetch or PoliteReader())
    found = {key: new.get(key) or before[key] for key in works}
    CHECKED.write_text(json.dumps(found, indent=1) + "\n")
    FOR_READERS.write_text(report(works, claims, found) + "\n")
    bad: Sequence[str] = [key for key, one in found.items() if problems(one)]
    print(f"{len(found) - len(bad)} of {len(found)} works opened, and they say what we say")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
