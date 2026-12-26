"""Checks of the paper: every number comes from a results file, and no sentence outlives them."""

import json
import re
from copy import deepcopy

import pytest

from overthink import stop_3
from scripts import last_call_control as control
from scripts import paper, paper_facts, paper_numbers

PAPER = paper_facts.ROOT / "paper"
TEXTS = ("paper.typ", "introduction.typ")
HISTORY = "the history of this repository"  # where the two commits are looked up


@pytest.fixture(scope="module")
def saved():
    return json.loads(paper_numbers.NUMBERS.read_text())


def source() -> str:
    """The text of the paper without its comments."""
    text = "\n".join((PAPER / name).read_text() for name in TEXTS)
    return re.sub(r"(?m)^//.*$", "", text)


def test_the_saved_numbers_are_up_to_date(saved):
    assert saved == paper_numbers.content()


def test_no_number_is_typed_into_the_text():
    assert stop_3.typed_digits(source()) == []


def test_every_name_in_the_text_has_a_number_and_every_number_is_used(saved):
    asked = set(re.findall(r'#?\bn\("([a-z0-9_-]+)"\)', source()))
    rows = set(re.findall(r'\brows\("([a-z0-9_-]+)"\)', source()))
    assert asked <= set(saved["facts"]) and rows == set(saved["tables"])
    # some numbers only go into a table that a script puts together
    for_tables = {name for name in saved["facts"] if re.match(r"q\d-", name)}
    assert set(saved["facts"]) - asked - for_tables == set()


def test_every_number_names_the_file_it_comes_from(saved):
    sources = {fact["source"] for fact in [*saved["facts"].values(), *saved["tables"].values()]}
    assert HISTORY in sources
    for name in {name for source in sources - {HISTORY} for name in source.split(", ")}:
        assert (paper_facts.ROOT / name).exists(), name


def test_the_introduction_is_left_to_the_author():
    assert stop_3.only_bullet_points((PAPER / "introduction.typ").read_text())[0]
    text = (PAPER / "paper.typ").read_text()
    assert stop_3.section(text, "Introduction") == '#include "introduction.typ"'


def changed(monkeypatch, name, change):
    """The results files, one of them with other numbers."""
    real = paper_facts.read

    def read(asked):
        found = deepcopy(real(asked))
        if asked == name:
            change(found)
        return found

    for module in (paper_numbers, paper_numbers.advance, paper_numbers.patterns):
        monkeypatch.setattr(module, "read", read)


def set_guess(letter):
    return lambda found: found["counts"][letter].update(holds=False)


def no_harm(found):
    found["ratios"]["leduc-5"]["nowhere"]["1024"]["centre"] = 0.9


def other_harm(found):
    found["ratios"]["leduc-5"]["check or raise"]["1024"]["centre"] = 1.01


def no_undoing(found):
    found["guess_d_right"]["leduc-17"] = False


def another_miss(found):
    """A curve that was right, now wrong. Every miss was about solving once."""
    one = next(one for one in found["a"] if one["name"] == "break_even_hands")
    one["real"] = 2 * one["guess"]
    found["counts"]["a"]["right"]["right"] -= 1


def late_stop(found):
    found["stops"]["leduc-16"]["new"]["centre"] = 140.0


def slow_solves(found):
    found["leduc-5"]["once"]["growth"]["centre"] = 0.5


def faster_solves(found):
    row = found["leduc-5"]["once"]
    row["solving"]["centre"] = 2 * row["training"]["centre"]


def a_share_that_grows(found):
    found["leduc-5"]["once"]["left_better"]["0.01"]["centre"] = 0.95


def only_the_ace_raises(found):
    found["views"]["1024"]["perfect_opponent_raises_with"] = [False] * 5 + [True]


def calling_never_pays(found):
    found["views"]["16"]["calling_is_worth"] = -8.0


def short_resolving_is_not_enough(found):
    found["other_rates"]["sampled"]["leduc-8"]["once"]["256"] = 2.0


def faster_start(found):
    found["compared"]["usual"] = 1.3


def long_solves_hurt_after_sampling(found):
    found["other_turns"]["sampled"]["leduc-13"]["many"]["centre"] = 1.2


def a_bad_first_plan(found):
    found["ratios"]["weak"]["leduc-8"][control.PLANNED_LAST]["centre"] = 1.1


def once_no_better(found):
    found["ratios"]["weak"]["leduc-8"][control.ONCE]["centre"] = 0.9


def a_wide_loss_again(found):
    found["answers"]["8"]["every_move"]["evidence"]["leduc-4, weak bots"][2] = 1.2


def no_turn(found):
    found["counts"]["0.25"]["many_hurt"] = 13


def unsafe(found):
    found["once"]["max_margin"]["leduc-5"]["weak_worth"][1] = 0.99


@pytest.mark.parametrize(
    ("name", "change", "sentence"),
    [
        ("new_decks", set_guess("b"), "guess \\(b\\) holds"),
        ("new_decks", set_guess("c"), "guess \\(c\\) holds"),
        ("last_call", no_harm, "long solves hurt in every deck"),
        ("last_call", other_harm, "keeping another answer makes it worse"),
        ("last_call", no_undoing, "guess \\(d\\) holds"),
        ("new_decks", another_miss, "every miss is about where unsafe solving once stops"),
        ("more_starts", late_stop, "the early decks are the missed ones and the copied one"),
        ("speeds", slow_solves, "break-even training grows nearly in proportion"),
        ("speeds", faster_solves, "both powers are close"),
        ("speeds", a_share_that_grows, "what is left of the loss hardly depends on training"),
        ("one_hand", only_the_ace_raises, "the best response raises with every card"),
        ("one_hand", calling_never_pays, "after a few iterations calling pays"),
        ("other_training", short_resolving_is_not_enough, "long resolving always helped"),
        ("other_training", faster_start, "about one pass per step"),
        ("other_training", long_solves_hurt_after_sampling, "the only one where many hurt"),
        ("answers", a_wide_loss_again, "nested resolving stays below the mark"),
        ("last_call_control", a_bad_first_plan, "the first solve answers as well"),
        ("last_call_control", once_no_better, "solving once is better still"),
        ("strengths", no_turn, "weak blueprints turn in every deck"),
        ("thinking_kinds", unsafe, "and weak ones"),
    ],
)
def test_a_sentence_that_the_results_no_longer_support_stops_the_paper(
    monkeypatch, name, change, sentence
):
    changed(monkeypatch, name, change)
    with pytest.raises(ValueError, match=sentence):
        paper_numbers.collect()


def test_spans_and_shares_are_written_like_in_the_reports():
    assert paper_facts.span([1.319, 1.161, 1.2]) == "1.16 to 1.32"
    assert paper_facts.percent(0.25) == "25%" and paper_facts.percent(0.001, 1) == "0.1%"
    assert paper_facts.listed([3, 5, 8]) == "3, 5 and 8" and paper_facts.listed([3]) == "3"


def test_a_missing_typst_is_named(tmp_path):
    with pytest.raises(FileNotFoundError, match="get_typst"):
        paper.typst(tmp_path)


@pytest.mark.skipif(not (paper.ROOT / ".cache" / "typst").exists(), reason="Typst is not here")
def test_the_saved_pdf_is_the_one_that_this_text_gives(tmp_path):
    again = tmp_path / "paper.pdf"
    assert paper.compile_to(again) <= paper.MOST_PAGES
    assert again.read_bytes() == paper.PDF.read_bytes()
