"""The last proof must fail when someone cheats on the page or in the paper."""

import json
import shutil

import pytest

from overthink import stop_3
from scripts import page
from scripts import prove_stop_3 as prove
from tests import changing, needs


@pytest.fixture
def copied(tmp_path, monkeypatch):
    """The page in a folder of its own, where it can be changed and built again."""
    shutil.copytree(prove.PAGE, tmp_path / "page")
    monkeypatch.setattr(prove, "PAGE", tmp_path / "page")
    monkeypatch.setattr(page, "PAGE", tmp_path / "page")
    return tmp_path / "page"


def change(folder, name, old, new):
    changing.change(folder / name, old, new)


def build(folder):
    (folder / "index.html").write_text(page.build(*(page.read(name) for name in page.READS)))


def test_the_real_page_passes(copied):
    build(copied)
    assert prove.page_from_the_results()[0]
    assert prove.page_loads_nothing()[0]


def test_a_page_changed_by_hand_fails(copied):
    build(copied)
    change(copied, "index.html", "The quick bot", "The fast bot")
    assert not prove.page_from_the_results()[0]


@pytest.mark.parametrize(
    ("name", "old", "new"),
    [
        ("template.html", "They do", "It won 73 times. They do"),
        ("template.html", "They do", '<i title="won 73 times">They</i> do'),
        ("page.js", '"Our test bots do not', '"Our 20 test bots do not'),
        ("page.css", ".duel h2 {", '.duel::after { content: "over 9 decks"; } .duel h2 {'),
    ],
)
def test_a_number_typed_into_the_page_fails(copied, name, old, new):
    change(copied, name, old, new)
    build(copied)
    passed, detail = prove.page_from_the_results()
    assert not passed and "typed by hand" in detail


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("</main>", '<img src="https://example.org/a.png"></main>'),
        ("</main>", "<!-- quiet --></main>"),
        ("</main>", '<iframe srcdoc="x"></iframe></main>'),
        ('<meta http-equiv="Content-Security-Policy" content="[[csp]]">', "<p hidden>[[csp]]</p>"),
        (
            '<meta http-equiv="Content-Security-Policy" content="[[csp]]">',
            '<!-- <meta http-equiv="Content-Security-Policy" content="[[csp]]"> -->',
        ),
    ],
)
def test_a_page_that_could_reach_the_internet_fails(copied, old, new):
    change(copied, "template.html", old, new)
    build(copied)
    assert not prove.page_loads_nothing()[0]


@pytest.fixture
def paper_text(tmp_path, monkeypatch):
    for name in prove.TEXTS:
        shutil.copy(prove.PAPER / name, tmp_path)
    monkeypatch.setattr(prove, "PAPER", tmp_path)
    return tmp_path


def test_a_paper_that_hides_the_coin_toss_fails(paper_text):
    assert prove.told_next_to_the_answer()[0]
    hidden = "/* The prediction and its luck. */"
    text = (paper_text / "paper.typ").read_text()
    begin, end = text.index("*The prediction and its luck.*"), text.index("coin toss.") + 10
    (paper_text / "paper.typ").write_text(f"{text[:begin]}/* {text[begin:end]} */{text[end:]}")
    assert prove.told_next_to_the_answer()[1].startswith("the paper does not say together")
    (paper_text / "paper.typ").write_text(text)
    change(paper_text, "paper.typ", "close to a coin toss", hidden)
    assert not prove.told_next_to_the_answer()[0]


def test_prose_around_the_introduction_fails(paper_text):
    assert prove.introduction_is_approved()[0]
    change(paper_text, "paper.typ", prove.INCLUDED, f"We study poker.\n\n{prove.INCLUDED}")
    assert prove.introduction_is_approved()[1] == "paper.typ adds something to the introduction"


def test_the_introduction_has_the_approved_words(paper_text):
    file = paper_text / "introduction.typ"
    first, _, words = file.read_text().partition("\n")
    file.write_text(first + "\n" + words.replace(". ", ".\n"))  # other lines, the same words
    assert prove.introduction_is_approved()[0]
    change(paper_text, "introduction.typ", "a few iterations", "many iterations")
    assert prove.introduction_is_approved()[1] == "these are not the words that the author approved"


def test_an_introduction_that_does_not_say_who_drafted_it_fails(paper_text):
    change(paper_text, "introduction.typ", "Claude drafted it", "The author wrote it")
    assert prove.introduction_is_approved()[1] == "it does not say who drafted it"


def test_sliders_that_begin_elsewhere_fail(monkeypatch):
    found = json.loads((prove.ROOT / "results" / "two_sliders.json").read_text())
    assert prove.sliders_begin_with_the_harm()[0]
    monkeypatch.setattr(prove, "read", lambda _: {**found, "begin": {"training": 8, "steps": 16}})
    assert not prove.sliders_begin_with_the_harm()[0]


def test_every_check_has_its_own_name_and_breaks_loudly(monkeypatch):
    names = [name for name, _ in prove.CHECKS]
    assert len(set(names)) == len(names) >= 20
    monkeypatch.setattr(prove, "read", lambda _: {})
    assert not stop_3.guarded("x", prove.guesses_counted).passed


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    """Numbers and figures, made once from the results files. That takes some seconds."""
    folder = tmp_path_factory.mktemp("figures")
    prove.figures.draw_all(folder)
    return prove.paper_numbers.content(), folder


@pytest.fixture
def paper_copy(made, tmp_path, monkeypatch):
    """The paper in a folder of its own. Typst reads its files from there."""
    numbers, drawn = made
    folder = tmp_path / "paper"
    shutil.copytree(prove.PAPER, folder)
    monkeypatch.setattr(prove.paper_numbers, "content", lambda: numbers)
    monkeypatch.setattr(prove.figures, "draw_all", lambda _: sorted(drawn.iterdir()))
    monkeypatch.setattr(prove, "PAPER", folder)
    monkeypatch.setattr(prove.paper, "SOURCE", folder / "paper.typ")
    monkeypatch.setattr(prove.paper, "PDF", folder / "paper.pdf")
    monkeypatch.setattr(prove.paper_numbers, "NUMBERS", folder / "numbers.json")
    monkeypatch.setattr(prove.figures, "FOLDER", folder / "figures")
    return folder


@needs.typst
def test_the_real_paper_passes(paper_copy):
    assert prove.built_from_the_results()[0]
    assert prove.every_number_known()[0]


@pytest.mark.parametrize(
    ("name", "old", "new", "detail"),
    [
        ("numbers.json", '"text": "69"', '"text": "70"', "numbers.json is not"),
        ("figures/worth.svg", "known decks", "all decks", "worth.svg is not"),
        pytest.param(
            *("paper.typ", "Two facts weaken this.", "One fact weakens this."),
            "was not built from",
            marks=needs.typst,
        ),
    ],
)
def test_a_paper_that_does_not_fit_its_parts_fails(paper_copy, name, old, new, detail):
    change(paper_copy, name, old, new)
    passed, words = prove.built_from_the_results()
    assert not passed and detail in words


def test_an_extra_figure_fails(paper_copy):
    (paper_copy / "figures" / "nice.svg").write_text("<svg/>")
    assert prove.built_from_the_results() == (
        False,
        "paper/figures holds other files than the script draws",
    )


def test_a_number_typed_into_the_paper_fails(paper_copy):
    change(paper_copy, "paper.typ", "Two facts weaken this.", "In 99 of 100 cases.")
    assert "typed by hand" in prove.every_number_known()[1]


def test_a_printed_number_that_no_script_read_fails(paper_copy):
    path = paper_copy / "numbers.json"
    found = json.loads(path.read_text())
    del found["facts"]["stop-limit"]  # the PDF still prints it
    path.write_text(json.dumps(found))
    passed, detail = prove.every_number_known()
    assert not passed and "107" in detail


def test_runs_that_disagree_fail(monkeypatch):
    monkeypatch.setattr(prove.made_again, "all_repeats", lambda: [])
    monkeypatch.setattr(prove.made_again, "all_that_disagree", lambda: ["last_call leduc-5"])
    assert prove.runs_made_again() == (False, "different: last_call leduc-5")
