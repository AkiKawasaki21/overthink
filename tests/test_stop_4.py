"""Checks of the last proof's own tools: they must notice what a stranger must not find."""

import io

import pytest
from pypdf import PdfWriter

from overthink import stop_4
from tests.repos import commit, git

PAGE = """<html><head></head><body><h2 id="why">Why?</h2><a href="#why">why</a>
<a href="paper.pdf">Read</a> <a href="https://a.example/code">code</a></body></html>"""
ALLOWED = ("https://a.example/code",)


def test_the_abstract_ends_where_the_introduction_begins():
    pages = ["A title\nAbstract\nOne two  three\nfour.\n1 Introduction\nAn abstract is short.", "x"]
    assert stop_4.abstract_of(pages) == "One two three four."


@pytest.fixture
def site(tmp_path):
    (tmp_path / "index.html").write_text(PAGE)
    (tmp_path / "paper.pdf").write_bytes(b"%PDF")
    return tmp_path


def test_a_folder_that_needs_nothing_else(site):
    (site / ".DS_Store").write_text("")  # the Mac makes these, and git does not keep them
    passed, detail = stop_4.stands_alone(site, ALLOWED)
    assert passed and "index.html and paper.pdf" in detail


@pytest.mark.parametrize(
    ("old", "new", "words"),
    [
        ('href="paper.pdf"', 'href="../paper/paper.pdf"', "not in the folder"),
        ('href="#why"', 'href="#how"', "no place"),
        ("<html>", '<html><a href="https://b.example/">b</a>', "could open"),
        ("<html>", '<html><img src="https://a.example/code">', "could open"),
        ("<head>", '<head><link href="https://a.example/code">', "could open"),
        ("<head>", '<head><script src="https://a.example/code"></script>', "could open"),
        ('<a href="https://a.example/code">code</a>', "", "is missing"),
    ],
)
def test_a_page_that_needs_something_else(site, old, new, words):
    (site / "index.html").write_text(PAGE.replace(old, new))
    passed, detail = stop_4.stands_alone(site, ALLOWED)
    assert not passed and words in detail


def test_another_file_in_the_folder_is_noticed(site):
    (site / "notes.txt").write_text("hello")
    assert not stop_4.stands_alone(site, ALLOWED)[0]


README = """# Name

A little helps. A lot hurts.

![A line that falls and rises](picture.svg)

- [The paper](paper.pdf)
- [The page](page.html)

## More
"""


@pytest.fixture
def pictured(tmp_path):
    (tmp_path / "picture.svg").write_text("<svg/>")
    return tmp_path


def test_a_readme_that_begins_with_the_finding(pictured):
    assert stop_4.begins_with_the_finding(README, pictured, ("paper.pdf", "page.html"))[0]


@pytest.mark.parametrize(
    ("old", "new", "words"),
    [
        ("A lot hurts.", "A lot hurts. And more.", "two sentences"),
        ("picture.svg", "missing.svg", "picture"),
        ("A line that falls and rises", "", "picture"),
        ("## More", "![two](picture.svg)", "one picture"),
        ("- [The page](page.html)\n", "", "page.html"),
    ],
)
def test_a_readme_that_does_not(pictured, old, new, words):
    text = README.replace(old, new)
    passed, detail = stop_4.begins_with_the_finding(text, pictured, ("paper.pdf", "page.html"))
    assert not passed and words in detail


CREDITS = """One copy suggested the question, wrote the brief and the
rules, drafted most of the author's answers. The author picked the question, approved every stage,
and writes the introduction."""


def test_who_did_what():
    assert stop_4.wrong_credits(CREDITS) == []
    assert stop_4.wrong_credits(CREDITS.replace("suggested", "liked")) == ["suggested the question"]
    old = CREDITS + " The author chose the question."
    assert stop_4.wrong_credits(old) == ["still says 'the author chose the question'"]


HOME = "/Us" + "ers/somebody/notes"  # in two parts, so that the real scan does not find it here
MAIL = "somebody" + "@mail.example.net"


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-b", "main")
    commit(tmp_path, "a.md", "My name is Ada Lovelace.")
    commit(tmp_path, "notes/b.md", "nothing")
    return tmp_path


def test_the_scan_reads_old_versions_too(repo):
    commit(repo, "a.md", "My name is a secret.")
    looks = {"name": r"Ada|Lovelace"}
    assert stop_4.scan(repo, looks) == {"name": {"a.md"}}


@pytest.mark.parametrize("text", [HOME, MAIL, "ghp_" + "a" * 36, "+1 (718) 555-" + "0100"])
def test_what_nobody_may_find(repo, text):
    assert stop_4.scan(repo, stop_4.NEVER) == {}
    commit(repo, "notes/b.md", f"see {text} for more")
    commit(repo, "notes/b.md", "gone again")
    assert list(stop_4.scan(repo, stop_4.NEVER).values()) == [{"notes/b.md"}]


def test_the_scan_opens_pdfs(repo):
    paper, file = PdfWriter(), io.BytesIO()
    paper.add_blank_page(100, 100)
    paper.add_metadata({"/Author": "Ada Lovelace"})
    paper.write(file)
    (repo / "paper.pdf").write_bytes(file.getvalue())
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "m")
    assert stop_4.scan(repo, {"name": "Ada"}) == {"name": {"a.md", "paper.pdf"}}


def test_a_damaged_pdf_stops_the_scan(repo):
    (repo / "paper.pdf").write_bytes(b"%PDF-1.7 and then nothing \0")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "m")
    with pytest.raises(ValueError, match="paper.pdf"):
        stop_4.scan(repo, {"name": "Ada"})


def test_messages_are_read_as_well(repo):
    git(repo, "commit", "--allow-empty", "-m", f"from {MAIL}")
    assert stop_4.scan(repo, stop_4.NEVER) == {"a private address": {stop_4.MESSAGES}}


def test_every_place_has_to_be_on_the_list():
    text = "| Your name | [the paper](paper), LICENSE |\n| Your computer | BRIEF.md |\n"
    found = {"your name": {"paper/paper.typ", "LICENSE"}, "your computer": {"BRIEF.md"}}
    assert stop_4.not_listed(text, found) == []
    more = {**found, "your computer": {"BRIEF.md", "LOG.md"}, "your school": {"a.md"}}
    assert stop_4.not_listed(text, more) == ["your computer: LOG.md", "your school: a.md"]
