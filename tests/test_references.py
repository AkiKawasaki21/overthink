"""Checks of the script that opens every cited work. Nothing here uses the internet."""

import json
import ssl
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

import pytest
import yaml

from scripts import references
from scripts.references import Page

ENTRY = {"title": "Solving Small Games", "url": "https://example.org/abs/1", "date": 2020}
CLAIM = {
    "pdf": "https://example.org/pdf/1",
    "we_say": "It solves small\n games.",
    "where": "abstract",
    "look_for": ["re-solving game", "ten times"],
}
PAPER = "<title>Solving  Small\nGames</title> We play the re-<br>solving game ten times."


def fake(pages):
    return lambda address: Page(200, address, "text/html", pages[address].encode())


def test_a_good_work_has_no_problems():
    found = references.check(ENTRY, CLAIM, fake({ENTRY["url"]: PAPER, CLAIM["pdf"]: PAPER}))
    assert references.problems(found) == []
    assert found["link"]["status"] == 200 and len(found["link"]["sha256"]) == 64


@pytest.mark.parametrize(
    ("page", "pdf", "problem"),
    [
        ("Please log in", PAPER, "the link does not show the title"),
        (PAPER, "Another paper: re-solving game, ten times", "the PDF does not show the title"),
        (PAPER, "Solving Small Games, ten times", "the PDF does not say 're-solving game'"),
    ],
)
def test_what_is_missing_is_named(page, pdf, problem):
    found = references.check(ENTRY, CLAIM, fake({ENTRY["url"]: page, CLAIM["pdf"]: pdf}))
    assert references.problems(found) == [problem]


def test_a_link_that_is_the_pdf_is_opened_once():
    asked = []

    def fetch(address):
        asked.append(address)
        return Page(200, address, "text/html", PAPER.encode())

    references.check(ENTRY, {**CLAIM, "pdf": ENTRY["url"]}, fetch)
    assert asked == [ENTRY["url"]]


def test_accents_hyphens_and_line_breaks_make_no_difference():
    assert references.letters("Re-solv-\ning Ondřej Kubíček") == "resolvingondrejkubicek"
    assert references.letters("of 41.41") == "of41.41"


def test_the_two_lists_must_name_the_same_works():
    with pytest.raises(ValueError, match="only in one"):
        references.same_works({"a": 1}, {"b": 1})
    works, claims = (
        yaml.safe_load(path.read_text()) for path in (references.REFERENCES, references.CLAIMS)
    )
    references.same_works(works, claims)
    assert all(claim["look_for"] and claim["where"] for claim in claims.values())


def test_the_saved_check_is_about_this_list_and_found_no_problem():
    works = yaml.safe_load(references.REFERENCES.read_text())
    saved = json.loads(references.CHECKED.read_text())
    assert set(saved) == set(works)
    for key, one in saved.items():
        assert references.problems(one) == [], key
        assert (one["url"], one["title"]) == (works[key]["url"], works[key]["title"])


def test_the_report_and_the_file_are_written(tmp_path, monkeypatch):
    for name, content in (("REFERENCES", {"a": ENTRY}), ("CLAIMS", {"a": CLAIM})):
        path = tmp_path / f"{name}.yml"
        path.write_text(yaml.safe_dump(content))
        monkeypatch.setattr(references, name, path)
    monkeypatch.setattr(references, "CHECKED", tmp_path / "checked.json")
    monkeypatch.setattr(references, "FOR_READERS", tmp_path / "works.md")
    good = fake({ENTRY["url"]: PAPER, CLAIM["pdf"]: PAPER})
    assert references.main(fetch=good) == 0
    assert "It solves small games." in (tmp_path / "works.md").read_text()
    bad = fake({ENTRY["url"]: PAPER, CLAIM["pdf"]: "nothing"})
    assert references.main(fetch=bad) == 1
    assert references.main(["a"], good) == 0


def test_a_page_may_shorten_the_title():
    page = fake({ENTRY["url"]: "Small Games", CLAIM["pdf"]: PAPER})
    assert references.problems(references.check(ENTRY, CLAIM, page))
    known = {**CLAIM, "title_at_the_link": "Small games"}
    assert references.problems(references.check(ENTRY, known, page)) == []


def test_the_reader_waits_between_two_requests_to_one_site(monkeypatch):
    waits = []

    class Answer:
        status = 200

        class headers:  # noqa: N801
            get_content_type = staticmethod(lambda: "text/html")

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        geturl = staticmethod(lambda: "https://example.org/")
        read = staticmethod(lambda: b"text")

    monkeypatch.setattr(urllib.request, "urlopen", lambda request, timeout: Answer())
    monkeypatch.setattr(references.time, "sleep", waits.append)
    reader = references.PoliteReader()
    assert reader("https://example.org/a").content == b"text"
    reader("https://example.org/b")
    reader("https://another.org/c")
    assert waits[0] == 0 and waits[1] > 2.9 and waits[2] == 0


def test_a_half_sent_certificate_is_checked_by_curl(monkeypatch):
    def refuse(*_, **__):
        raise urllib.error.URLError(ssl.SSLCertVerificationError("a part is missing"))

    page = references.Page(200, "https://example.org/a.pdf", "application/pdf", b"%PDF")
    monkeypatch.setattr(references.urllib.request, "urlopen", refuse)
    monkeypatch.setattr(references, "with_curl", lambda address: page)
    assert references.PoliteReader()("https://example.org/a.pdf") == page


def test_any_other_trouble_is_not_hidden(monkeypatch):
    def refuse(*_, **__):
        raise urllib.error.URLError("no such place")

    monkeypatch.setattr(references.urllib.request, "urlopen", refuse)
    with pytest.raises(urllib.error.URLError, match="no such place"):
        references.PoliteReader()("https://example.org/a.pdf")


def test_curl_never_skips_the_check_of_a_certificate(monkeypatch):
    seen = []

    def run(command, **_):
        seen.extend(command)
        Path(command[command.index("-o") + 1]).write_bytes(b"%PDF")
        return subprocess.CompletedProcess(command, 0, "200\nhttps://e.org/a\ntext/html; charset=x")

    monkeypatch.setattr(references.subprocess, "run", run)
    page = references.with_curl("https://e.org/a")
    assert page.status == 200 and page.kind == "text/html" and page.content == b"%PDF"
    assert not {"-k", "--insecure"} & set(seen)
    assert seen[:2] == ["/usr/bin/curl", "-q"]  # the Mac's own, without a settings file
    assert seen[seen.index("--proto-redir") + 1] == seen[seen.index("--proto") + 1] == "=https"
