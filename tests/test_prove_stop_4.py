"""The last proof must fail when something is not ready for strangers."""

import json
import shutil

import pytest

from scripts import prove_stop_4 as prove
from tests.changing import change
from tests.repos import commit, git


def paper_that_says(monkeypatch, abstract, rest=""):
    pages = [f"Title Abstract {abstract} 1 Introduction Words. {rest}"]
    monkeypatch.setattr(prove, "pdf_pages", lambda: pages)


# ---- the paper ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("words", "numbers", "passed"),
    [(162, 8, True), (163, 8, False), (100, 8, True), (100, 3, False), (100, 14, False)],
)
def test_the_abstract_is_counted(monkeypatch, words, numbers, passed):
    paper_that_says(monkeypatch, " ".join(["word"] * words + ["1,024"] * numbers))
    found, detail = prove.abstract_is_short()
    assert found is passed and detail == f"{words + numbers} words and {numbers} numbers"


@pytest.fixture
def works(tmp_path, monkeypatch):
    """The list of works and what the check of them found, where a test can change them."""
    for name in ("REFERENCES", "CHECKED"):
        copy = tmp_path / getattr(prove.references, name).name
        shutil.copy(getattr(prove.references, name), copy)
        monkeypatch.setattr(prove.references, name, copy)
    return tmp_path


def test_the_new_reference_was_opened(works):
    passed, detail = prove.new_references_opened()
    assert passed and "lisy2016" in detail


def test_a_new_reference_that_nobody_opened_fails(works):
    file = works / prove.references.CHECKED.name
    checked = json.loads(file.read_text())
    del checked["lisy2016"]
    file.write_text(json.dumps(checked))
    assert prove.new_references_opened() == (False, "lisy2016 was never opened")


def test_a_new_reference_that_only_a_comment_names_fails(tmp_path, monkeypatch):
    file = tmp_path / "paper.typ"
    text = prove.paper.SOURCE.read_text().replace("@lisy2016", "")
    file.write_text(text.replace("= Setup <sec-setup>", "= Setup <sec-setup>\n// @lisy2016\n"))
    monkeypatch.setattr(prove.paper, "SOURCE", file)
    assert prove.new_references_opened() == (False, "lisy2016 is not cited in Section 3")


def test_a_paper_without_the_new_reference_fails(works):
    change(works / prove.references.REFERENCES.name, "lisy2016:", "other2016:")
    assert not prove.new_references_opened()[0]


# ---- the second solver -------------------------------------------------------------------------


def test_the_second_solver_agrees_where_the_author_said():
    passed, detail = prove.second_solver_agrees()
    assert passed and "5 of the 8 numbers" in detail


@pytest.mark.parametrize("part", ["repairs", "stops", "usual"])
def test_a_deck_without_agreement_fails(monkeypatch, part):
    found = prove.read("second_solver")
    found[part].popitem()
    monkeypatch.setattr(prove, "read", lambda name: found)
    assert not prove.second_solver_agrees()[0]


def test_a_paper_that_does_not_link_the_second_solver_fails(monkeypatch):
    monkeypatch.setattr(prove.stop_4, "links_of", lambda pdf: set())
    assert prove.second_solver_agrees() == (False, "the paper does not link its code")


# ---- site/ -------------------------------------------------------------------------------------


@pytest.fixture
def site(tmp_path, monkeypatch):
    shutil.copytree(prove.SITE, tmp_path / "site")
    monkeypatch.setattr(prove, "SITE", tmp_path / "site")
    return tmp_path / "site"


def test_the_real_site_passes(site):
    assert prove.site_is_built()[0] and prove.site_works_alone()[0]


def test_a_site_changed_by_hand_fails(site):
    change(site / "index.html", "The quick bot", "The fast bot")
    assert not prove.site_is_built()[0]


def test_a_site_with_another_paper_fails(site):
    (site / "paper.pdf").write_bytes(b"%PDF an older one")
    assert not prove.site_is_built()[0]


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("</main>", '<img src="https://a.example/x.png"></main>'),
        ('href="paper.pdf"', 'href="../paper/paper.pdf"'),
        ("default-src 'none'", "default-src *"),
    ],
)
def test_a_site_that_needs_something_else_fails(site, old, new):
    change(site / "index.html", old, new)
    assert not prove.site_works_alone()[0]


# ---- README.md, credits, licenses, answers -----------------------------------------------------


@pytest.fixture
def root(tmp_path, monkeypatch):
    """Copies of the documents, where a test can change them."""
    for name in ("README.md", "EXPLAIN.md", "DECISIONS.md", "LICENSE"):
        shutil.copy(prove.ROOT / name, tmp_path / name)
    for name in ("paper/LICENSE.md", "page/LICENSE.md", "results/finding.svg"):
        (tmp_path / name).parent.mkdir(exist_ok=True)
        shutil.copy(prove.ROOT / name, tmp_path / name)
    monkeypatch.setattr(prove, "ROOT", tmp_path)
    return tmp_path


def test_the_real_documents_pass(root):
    checks = (prove.readme_begins_well, prove.credits_are_exact, prove.licensed, prove.answered)
    assert [check() for check in checks if not check()[0]] == []


def test_a_readme_that_says_the_opposite_fails(root):
    change(root / "README.md", "loses less to", "loses more to")
    assert prove.readme_begins_well() == (False, "it begins with another finding")


def test_an_old_picture_in_the_readme_fails(root):
    change(root / "README.md", "![Line chart for 14", "![Line chart for 9")
    assert not prove.readme_begins_well()[0]


@pytest.mark.parametrize("name", ["README.md", "EXPLAIN.md"])
def test_too_much_credit_for_the_author_fails(root, name):
    with (root / name).open("a") as file:
        file.write("\nThe author chose the question.\n")
    passed, detail = prove.credits_are_exact()
    assert not passed and detail.startswith(name)


def test_too_much_credit_in_the_paper_fails(monkeypatch):
    paper_that_says(monkeypatch, "Words.", "The author asked the question.")
    assert prove.credits_are_exact()[1].startswith("the paper")


@pytest.mark.parametrize("name", ["LICENSE", "paper/LICENSE.md", "page/LICENSE.md"])
def test_a_missing_license_fails(root, name):
    (root / name).write_text("All rights reserved.")
    assert not prove.licensed()[0]


def test_an_open_answer_fails(root):
    change(root / "DECISIONS.md", "- **Your answer:** Aleksa Vujosevic,", "- **Your answer:**\n\n")
    assert prove.answered() == (False, "question 22 has no answer")


# ---- personal things and the history -----------------------------------------------------------


@pytest.fixture
def history(root):
    git(root, "init", "-b", "main")
    who = ("-c", "user.name=t", "-c", "user.email=1+t@users.noreply.github.com")
    git(root, "add", "-A")
    git(root, *who, "commit", "-m", "m")
    return root


def test_a_person_with_a_private_address_fails(root):
    git(root, "init", "-b", "main")
    commit(root, "notes.md")
    passed, detail = prove.nothing_private()
    assert not passed and "example" not in detail  # the proof itself must not show an address


def made_up_list(root):
    """A RELEASE.md with every personal thing in these copies. The real one is not on GitHub."""
    found = prove.stop_4.scan(root, prove.stop_4.LISTED)
    rows = [f"| {what} | {', '.join(sorted(places))} |" for what, places in found.items()]
    (root / "RELEASE.md").write_text("\n".join([*prove.stop_4.RELEASE_PARTS, *rows]))


def test_a_personal_thing_that_is_not_on_the_list_fails(history):
    made_up_list(history)
    assert prove.list_is_complete()[0]
    commit(history, "notes.md", "by Aleks" + "a")
    assert prove.list_is_complete() == (False, "missing in RELEASE.md: your name: notes.md")


def test_the_list_is_only_on_the_authors_computer(history):
    assert prove.list_is_complete() == (False, "RELEASE.md is only on the author's computer")


def test_a_change_of_what_judges_the_results_is_seen(tmp_path, monkeypatch):
    git(tmp_path, "init", "-b", "main")
    for name in prove.JUDGES:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")
    commit(tmp_path, "other.md")
    git(tmp_path, "tag", prove.APPROVED)
    monkeypatch.setattr(prove, "ROOT", tmp_path)
    commit(tmp_path, "other.md", "changed")
    assert prove.judges_unchanged()[0]
    commit(tmp_path, "GUESSES.md", "changed")
    assert prove.judges_unchanged() == (False, "changed: GUESSES.md")


def push(kind, time):
    return {"activity_type": kind, "timestamp": time, "ref": "refs/heads/main"}


def test_a_rewritten_history_is_seen():
    began = "2026-12-25T10:37:43Z"
    old = [push("force_push", began), push("push", "2026-12-26T01:00:00Z")]
    since = prove.datetime.fromisoformat("2026-12-25T07:31:00-05:00")
    assert prove.stop_4.rewritten(old, since) == []
    late = push("force_push", "2026-12-26T02:00:00Z")
    assert prove.stop_4.rewritten([late, *old], since) == [
        "refs/heads/main at 2026-12-26T02:00:00Z"
    ]
