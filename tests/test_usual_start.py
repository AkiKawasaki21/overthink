"""Checks of the comparison between the usual start and our random starts."""

import json

import pytest

from overthink.patterns import MANY_STEPS, weak_ratio
from overthink.tables import number
from scripts import usual_start as look
from scripts.figures import load
from scripts.other_training import load_usual
from tests.test_other_training import made_up

GAMES = ["leduc-3", "leduc-6", "leduc-8", "liars_dice-3", "liars_dice-4"]


@pytest.fixture(scope="module")
def plan():
    return json.loads((look.ROOT / "plan.json").read_text())


@pytest.fixture(scope="module")
def found(plan):
    return look.collect(GAMES, plan)


def test_ratios_put_the_usual_start_above_the_line():
    ratios, worse = look.compare("leduc-6")
    place = load_usual("leduc-6", "resolving", "once").levels.index(64)
    ours = load("leduc-6", "resolving", "once")
    usual = load_usual("leduc-6", "resolving", "once").trained[place]
    assert ratios[64] == usual / ours.typical.trained[place] > 1
    assert min(ratios) == look.SETTLED and len(worse) == len(ratios) == 15


def test_solves_are_compared_with_the_training_of_the_same_bot():
    curves = made_up(lambda level, steps: steps / level / 2)
    assert look.after(curves, look.LENGTHS[look.SAME]) == [0.5] * len(look.SOLVED)
    assert look.after(curves, look.LENGTHS[look.FOUR]) == [2.0] * len(look.SOLVED)
    longest = look.after(curves, look.LENGTHS[look.LONGEST])
    assert longest == [512 / passes for passes in look.SOLVED]
    some = look.solves([0.5, 2.0, 1.0])
    assert some == (pytest.approx(1), 0.5, 2.0, 1, 3)


def test_our_starts_and_the_usual_one_stand_in_their_own_columns(found):
    pair = look.once(found, "liars_dice-3", "simple")
    plans = json.loads((look.ROOT / "results/thinking_kinds.json").read_text())
    planned = plans["once"]["simple"]["liars_dice-3"]["weak_worth"][0]
    assert pair.usual < 1 < pair.ours == pytest.approx(planned, rel=1e-6)
    rows = (look.ROOT / "results/usual_start.md").read_text().splitlines()
    row = next(one for one in rows if one.startswith("| Liar's Dice, 3 sides") and "| no |" in one)
    assert row.split(" | ")[1:3] == [number(pair.ours), number(pair.usual)]


def test_new_decks_have_only_the_two_kinds_that_were_run(plan):
    some = look.collect(["leduc-4", "leduc-14", "liars_dice-3"], plan)
    assert some.worths["leduc-14"].keys() == {"simple", "resolving"}
    assert some.worths["leduc-4"].keys() == {
        "simple",
        "resolving",
        "max_margin",
        "resolving_with_prior",
        "one_step",
    }


def test_the_usual_start_is_ranked_among_the_200_new_ones():
    stops = json.loads((look.ROOT / "results/more_starts.json").read_text())["stops"]
    late, small = look.stop_of("leduc-19"), look.stop_of("leduc-5")
    assert late.ours == pytest.approx(stops["leduc-19"]["new"]["centre"], rel=1e-6)
    assert late.usual > 2 * late.ours and late.later < 10 and late.new == 200
    assert small.later is None and small.new == 0 and small.usual > small.ours


def test_the_repair_starts_from_the_same_bot_as_the_main_run():
    found = look.repair("leduc-6")
    main_run = weak_ratio(MANY_STEPS)(load_usual("leduc-6", "simple", "every_move"))
    assert found.everywhere == pytest.approx(main_run, rel=1e-9)
    assert found.kept < 1 < found.everywhere


def test_other_games_have_their_own_count_of_safe_solves(found):
    assert found.solves["usual"][look.TWICE].cases == 3 * 2 * len(look.SOLVED)
    assert found.elsewhere["usual"][look.TWICE].cases == 2 * 2 * len(look.SOLVED)
    assert found.elsewhere["usual"][look.TWICE].helps < 2 * 2 * len(look.SOLVED)


@pytest.mark.parametrize("broken", [{"kept": 1.1}, {"kept": 0.98, "everywhere": 0.97}])
def test_a_repair_that_fails_from_the_usual_start_stops_the_report(found, broken):
    some = {**found.repairs, "leduc-6": found.repairs["leduc-6"]._replace(**broken)}
    with pytest.raises(ValueError, match="the repair works in every deck"):
        look.check(found._replace(repairs=some))


def test_a_sentence_that_is_no_longer_true_stops_the_report(found):
    look.check(found)
    row = {**found.solves["usual"]}
    row[look.TWICE] = row[look.TWICE]._replace(helps=3)
    with pytest.raises(ValueError, match="twice as many steps always help"):
        look.check(found._replace(solves={**found.solves, "usual": row}))
    with pytest.raises(ValueError, match="trains worse poker bots"):
        look.check(found._replace(poker=found.poker._replace(lowest=0.9)))


def test_a_missing_worth_is_an_error():
    assert look.span([2.0, 0.5]) == "0.500 to 2.00"
    with pytest.raises(ValueError, match="no value"):
        look.span([2.0, None])
