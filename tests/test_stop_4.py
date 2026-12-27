"""Checks of the last proof's own tools: they must notice what a stranger must not find."""

import io

import pytest
from pypdf import PdfWriter
from pypdf.annotations import Link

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


@pytest.mark.parametrize("name", ["notes.txt", ".env"])
def test_another_file_in_the_folder_is_noticed(site, name):
    (site / name).write_text("hello")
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


CREDITS = """One copy of Claude suggested the question, wrote the brief and the
rules, and drafted the introduction and most of the author's answers. The author picked the question
and approved every stage."""


def test_who_did_what():
    assert stop_4.wrong_credits(CREDITS) == []
    assert stop_4.wrong_credits(CREDITS.replace("suggested", "liked")) == [stop_4.THE_AI_DID]
    assert stop_4.wrong_credits(CREDITS.replace("approved", "saw")) == [stop_4.THE_AUTHOR_DID]
    old = CREDITS + " The author chose the question."
    assert stop_4.wrong_credits(old) == [stop_4.TOO_MUCH]
    assert stop_4.wrong_credits(CREDITS + " We do not know why.") == [
        "still says 'do not know why'"
    ]


def test_the_introduction_is_not_by_the_author():
    silent = CREDITS.replace("the introduction and ", "")
    assert stop_4.wrong_credits(silent) == [stop_4.THE_AI_DID]
    old = CREDITS.replace(
        "question\nand approved every stage",
        "question, approved every stage, and writes the introduction",
    )
    assert stop_4.wrong_credits(old) == [stop_4.TOO_MUCH]
    assert stop_4.wrong_credits(CREDITS + " The author wrote its introduction.") == [
        stop_4.TOO_MUCH
    ]
    for more in (
        "The introduction was written by the author.",
        "The introduction is by the author.",
        "Aleks" + "a writes the introduction.",
    ):
        assert stop_4.wrong_credits(f"{CREDITS} {more}") == [stop_4.TOO_MUCH]
    for words in ("except the introduction", "except for the introduction"):
        rest = f"{CREDITS} Another copy drafted every section {words}."
        assert stop_4.wrong_credits(rest) == [f"still says {words!r}"]


def test_all_the_right_words_about_the_wrong_one():
    everything = CREDITS.replace("One copy of Claude", "The author").replace(". The author", ", ")
    assert stop_4.wrong_credits(everything) == [stop_4.THE_AI_DID, stop_4.TOO_MUCH]
    assert stop_4.wrong_credits(CREDITS + " The author set the rules.") != []
    more = " The author also asked the research question and wrote all the rules."
    assert stop_4.wrong_credits(CREDITS + more) != []
    swapped = "A copy of the AI helped. " + CREDITS.replace("One copy of Claude", "The author")
    assert stop_4.wrong_credits(swapped) == [stop_4.THE_AI_DID, stop_4.TOO_MUCH]


def test_the_part_of_the_author_belongs_to_the_author():
    other = CREDITS.replace("The author picked", "The author helped. Claude picked")
    assert stop_4.wrong_credits(other) == [stop_4.THE_AUTHOR_DID]


def test_the_author_may_be_the_one_who_was_talked_to():
    told = CREDITS.replace("One copy of Claude", "One copy, in a chat with the author,")
    assert stop_4.wrong_credits(told) == []


# In two parts, so that the real scan does not find them here.
HOME = "/Us" + "ers/somebody/notes"
MAIL = "somebody" + "@mail.example.net"
PRIVATE = [
    *(HOME, "C:\\Us" + "ers\\somebody", "-Us" + "ers-somebody-project", "/Vol" + "umes/Disk"),
    *(MAIL, "Somebody" + "@MAIL.EXAMPLE.NET", "somebody at gma" + "il.com"),
    *("+1 (718) 555-" + "0100", "(718) 555-" + "0100", "718-555-" + "0100"),
    *("+381 64 " + "1234567", "+44 7700 " + "900123", "+381 (64) " + "123-45-67"),
    *("718.555." + "0100", "718 555 " + "0100", "+1718" + "5550100", "+33 1 23 " + "45 67 89"),
    *("gh" + "p_" + "a" * 36, "github_" + "pat_" + "a1" * 20, "BEGIN PRI" + "VATE KEY"),
]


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


@pytest.mark.parametrize("text", PRIVATE)
def test_what_nobody_may_find(repo, text):
    assert stop_4.scan(repo, stop_4.NEVER) == {}
    commit(repo, "notes/b.md", f"see {text} for more")
    commit(repo, "notes/b.md", "gone again")
    assert {"notes/b.md"} in stop_4.scan(repo, stop_4.NEVER).values()


def test_a_copy_of_a_file_is_seen(repo):
    commit(repo, "copy/c.md", "My name is Ada Lovelace.")
    git(repo, "mv", "a.md", "moved.md")
    commit(repo, "d.md")
    assert stop_4.scan(repo, {"name": "Ada"}) == {"name": {"a.md", "copy/c.md", "moved.md"}}


def test_names_of_files_and_branches_are_read(repo):
    git(repo, "branch", "ada-tries-this")
    assert stop_4.scan(repo, {"name": "ada"}) == {"name": {stop_4.NAMES}}
    commit(repo, "ada.md", "nothing")
    git(repo, "branch", "-D", "ada-tries-this")
    assert stop_4.scan(repo, {"name": "ada"}) == {"name": {stop_4.NAMES}}


def test_a_file_that_is_no_text_stops_the_scan(repo):
    (repo / "old.doc").write_bytes(b"A\0d\0a\0")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "m")
    with pytest.raises(ValueError, match="old.doc"):
        stop_4.scan(repo, {"name": "Ada"})


def test_the_scan_opens_pdfs(repo):
    paper, file = PdfWriter(), io.BytesIO()
    paper.add_blank_page(100, 100)
    paper.add_metadata({"/Author": "Ada Lovelace"})
    paper.add_annotation(0, Link(rect=(1, 1, 9, 9), url="https://a.example/hidden"))
    paper.write(file)
    (repo / "paper.pdf").write_bytes(file.getvalue())
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "m")
    assert stop_4.scan(repo, {"name": "Ada"}) == {"name": {"a.md", "paper.pdf"}}
    assert stop_4.scan(repo, {"link": "hidden"}) == {"link": {"paper.pdf"}}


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
    text = "| Your name | [the paper](paper), LICENSE |\n| **Your computer** | BRIEF.md. |\n"
    found = {"your name": {"paper/paper.typ", "LICENSE"}, "your computer": {"BRIEF.md"}}
    assert stop_4.not_listed(text, found) == []
    more = {**found, "your computer": {"BRIEF.md", "LOG.md"}, "your school": {"a.md"}}
    assert stop_4.not_listed(text, more) == ["your computer: LOG.md", "your school: a.md"]
    told = {"your computer": {stop_4.MESSAGES}}
    assert stop_4.not_listed(text, told) == [f"your computer: {stop_4.MESSAGES}"]
    assert stop_4.not_listed(text.replace("BRIEF.md", stop_4.MESSAGES), told) == []
