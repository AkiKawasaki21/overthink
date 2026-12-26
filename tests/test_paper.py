"""Checks of the paper: every number comes from a results file, and no sentence outlives them."""

import json
import re
from copy import deepcopy

import pytest

from overthink import stop_3
from scripts import last_call_control as control
from scripts import paper, paper_facts, paper_numbers
from tests import needs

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
    points = (PAPER / "introduction.typ").read_text()
    assert points.startswith(paper.BY_THE_AUTHOR) or stop_3.only_bullet_points(points)[0]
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

    modules = (paper_numbers.advance, paper_numbers.patterns, paper_numbers.release)
    for module in (paper_numbers, *modules):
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
    found["leduc-5"]["once"]["expected"]["centre"] = 1.5


def a_model_that_misses(found):
    found["leduc-5"]["once"]["losses_off"] = 1.3


def a_share_that_grows(found):
    found["leduc-5"]["once"]["left"]["0.01"]["centre"] = 0.95


def a_share_that_stays(found):
    found["goofspiel-5"]["once"]["left"]["0.05"]["centre"] = 0.98


def a_better_usual_start(found):
    found["poker"]["lowest"] = 0.9


def as_long_as_the_training_helps(found):
    found["solves"]["usual"]["as many"]["average"] = 0.92


def more_to_gain_with_longer_solves(found):
    one = next(one for one in found["longer"] if one["kind"] == "resolving")
    one["ratios"]["65536"] = 0.9


def dice_like_poker(found):
    for name, row in found["passes_per_step"].items():
        if name.startswith("liars_dice"):
            for rate in row.values():
                rate["middle"] = 0.8


def a_repair_that_fails_from_the_usual_start(found):
    found["repairs"]["leduc-13"]["kept"] = 1.05


def a_repair_that_does_nothing(found):
    one = found["repairs"]["leduc-3"]
    one["kept"] = one["everywhere"]


def rates_that_fit_after_sampling(found):
    found["near"]["sampled"] = 40


def many_hands_in_a_new_deck(found):
    found["prices"]["simple"]["every_move"]["leduc-19"]["best"] = 35.0


def usual_decks_as_before(found):
    found["near"]["usual_decks"] = 9


def a_second_solver_that_disagrees(found):
    found["numbers"][1]["agrees"] = False


def another_doubt_of_the_second_solver(found):
    first, second = found["numbers"][:2]
    first["agrees"], second["agrees"] = True, False


def amounts_that_help(found):
    found["right"]["own_amount"] = 1


def a_deck_without_the_reason(found):
    found["right"]["shared_mix"] -= 1


def an_early_usual_start(found):
    found["stops"]["leduc-17"]["usual"] = 60.0


def twice_is_enough_elsewhere(found):
    for row in found["elsewhere"].values():
        row["twice as many"]["helps"] = row["twice as many"]["cases"]


def every_usual_deck_in_the_band(found):
    found["near"]["usual_new_decks"] = 5


def long_solves_never_pay(found):
    for by_timing in found["strong"].values():
        for row in by_timing.values():
            for hands in filter(None, row.values()):
                hands["centre"] = 0.3


def unsafe_solving_once_is_sure(found):
    found["once"]["simple"]["liars_dice-4"]["weak_worth"][1] = 1.01


def twice_is_not_enough(found):
    found["solves"]["usual"]["twice as many"]["helps"] -= 1


def the_usual_start_helps_in_dice(found):
    found["worths"]["liars_dice-3"]["simple"]["once"]["usual"] = 1.1


def a_new_deck_outside_the_span(found):
    found["worths"]["leduc-17"]["resolving"]["once"]["ours"] = 1.5


def a_turn_in_dice(found):
    found["nested"]["liars_dice-6"]["turns"] = True


def a_fix_that_fails(found):
    found["counts"]["0.25"]["last fold or call"] = 13


def long_solves_pay(found):
    found["prices"]["simple"]["once"]["leduc-20"]["long"] = 1.2


def honest_intervals(found):
    found["coverage"]["leduc-20"]["holds"] = 0.95


def another_exception(found):
    found["again"]["leduc-13"]["Strong bots, 1,024 steps"][0] = 1.2


def one_answer_is_all(found):
    found["saved_by_the_trained_answer"] = 0.2


def no_sure_network(found):
    found["other_turns"]["network"]["leduc-13"]["many"]["low"] = 0.9


def a_better_short_solve(found):
    found["ratios"]["leduc-5"]["nowhere"]["16"]["centre"] = 0.6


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
        ("speeds", faster_solves, "training and solving improve about equally fast"),
        ("speeds", a_model_that_misses, "the model describes the losses"),
        ("speeds", a_share_that_grows, "what is left of the loss hardly depends on training"),
        ("speeds", a_share_that_stays, "the share rises above one"),
        ("locked_checks", more_to_gain_with_longer_solves, "almost nothing to gain"),
        ("patterns", dice_like_poker, "in Liar's Dice the rate is often lower"),
        ("usual_start", a_better_usual_start, "the usual start trains worse poker blueprints"),
        ("usual_start", as_long_as_the_training_helps, "as long as the training is no gain"),
        ("usual_start", twice_is_not_enough, "twice as many iterations always help"),
        ("usual_start", twice_is_enough_elsewhere, "in the other games twice as many often fail"),
        (
            "usual_start",
            a_repair_that_fails_from_the_usual_start,
            "the repair works from the usual",
        ),
        ("usual_start", a_repair_that_does_nothing, "the repair works from the usual"),
        ("usual_start", an_early_usual_start, "from the usual start it stops later there"),
        ("second_solver", a_second_solver_that_disagrees, "all but one of the numbers"),
        ("second_solver", another_doubt_of_the_second_solver, "the other one is the shaky one"),
        ("in_step", amounts_that_help, "random sizes of the regrets bring nothing"),
        ("in_step", a_deck_without_the_reason, "loses part of the gain in every deck"),
        ("other_training", rates_that_fit_after_sampling, "hardly any rate fits"),
        ("other_training", usual_decks_as_before, "fewer decks keep to it"),
        ("price", many_hands_in_a_new_deck, "the most hands are those of the plan's games"),
        ("other_training", every_usual_deck_in_the_band, "fewer decks keep to it"),
        ("price", long_solves_never_pay, "for a strong blueprint they can pay"),
        ("thinking_kinds", unsafe_solving_once_is_sure, "one game leaves unsafe solving once open"),
        ("usual_start", the_usual_start_helps_in_dice, "hurts in two sizes of Liar's Dice"),
        ("usual_start", a_new_deck_outside_the_span, "the new decks lie inside this span"),
        ("usual_start", a_turn_in_dice, "the turn shows in no other game"),
        ("last_call_strengths", a_fix_that_fails, "the fix works for every weak blueprint"),
        ("last_call", a_better_short_solve, "the fix gains little over a short solve"),
        ("price", long_solves_pay, "long solves do not pay for one hand"),
        ("more_starts", honest_intervals, "too narrow in the largest deck"),
        ("side_questions", another_exception, "only strong blueprints in one do worse"),
        ("one_hand", one_answer_is_all, "a part of the harm, and not most of it"),
        ("other_training", no_sure_network, "one deck turns with both whole intervals"),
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


@pytest.mark.parametrize(
    ("name", "text", "words"),
    [
        ("weak-training", "6 to 11", "fewer than ten iterations"),
        ("usual-rate", "1.24", "about one from the usual start"),
        ("harm-once", "0.324 to 0.680", "solving once helps more"),
    ],
)
def test_a_word_of_the_abstract_that_is_no_longer_true_stops_the_paper(name, text, words):
    facts = paper_numbers.collect()
    paper_numbers.release.words_of_the_abstract(facts)
    with pytest.raises(ValueError, match=words):
        paper_numbers.release.words_of_the_abstract(
            {**facts, name: facts[name]._replace(text=text)}
        )


def test_spans_and_shares_are_written_like_in_the_reports():
    assert paper_facts.span([1.319, 1.161, 1.2]) == "1.16 to 1.32"
    assert paper_facts.percent(0.25) == "25%" and paper_facts.percent(0.001, 1) == "0.1%"
    assert paper_facts.listed([3, 5, 8]) == "3, 5 and 8" and paper_facts.listed([3]) == "3"


def test_a_missing_typst_is_named(tmp_path):
    with pytest.raises(FileNotFoundError, match="get_typst"):
        paper.typst(tmp_path)


def test_the_text_that_stands_in_for_the_introduction():
    points = "// a comment\n- *One.* Two three @a2017 @b2020c.\n- Four @a2017.\n"
    text = paper.stand_in(points, 250)
    assert len(text.split()) == 250 + 2 and text.split()[-2:] == ["@a2017", "@b2020c"]
    assert text.count("\n\n") == 2 and "comment" not in text and "*" not in text


@needs.typst
def test_a_long_introduction_needs_another_page():
    assert paper.pages_with_introduction(400) <= paper.MOST_PAGES
    assert paper.pages_with_introduction(900) > paper.MOST_PAGES


@needs.typst
def test_the_saved_pdf_is_the_one_that_this_text_gives(tmp_path):
    again = tmp_path / "paper.pdf"
    assert paper.compile_to(again) <= paper.MOST_PAGES
    assert again.read_bytes() == paper.PDF.read_bytes()
