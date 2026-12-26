"""Checks of the second opinions on the locked games, on small open games."""

import json

import pytest

from overthink import proof
from overthink.fast import FastGame
from overthink.locks import ROOT
from overthink.runs import Run, read_curves
from overthink.tables import Group
from scripts import check_locked
from scripts.check_solver import Found
from tests.made_up import results


def group(**changes) -> Group:
    settings = {"gain": 0.5, "floor": 0.05, **changes}
    return Group(read_curves(results(Run("leduc-8", "full", "simple"), **settings), "once"))


def test_the_levels_that_decide_are_around_the_weak_bot_and_the_stopping_point():
    curves = group().typical  # levels 1, 4, 16, 64 ...: weak after 3 passes, hurt after about 9
    found = check_locked.deciding_places(group())
    assert [curves.levels[place] for place in found] == [1, 4, 16]
    always_helps = check_locked.deciding_places(group(floor=0.0))
    assert [curves.levels[place] for place in always_helps] == [1, 4]


@pytest.mark.parametrize(("kind", "timing"), [("simple", "once"), ("resolving", "once")])
def test_python_repeats_a_real_run(kind, timing):
    """Leduc with 3 ranks, the first random start: the saved losses come out again.

    Not to the last digit. Rounding errors grow over 1,024 steps, see results/rounding.md.
    """
    content = json.loads((ROOT / f"results/runs/leduc-3/full-{kind}.json").read_text())
    places = [2, 5]
    gaps = check_locked.repeat_start(3, 1, {(kind, timing): places})
    assert [(gap.kind, gap.timing, gap.passes) for gap in gaps] == [
        (kind, timing, content["levels"][place]) for place in places
    ]
    assert all(gap.share < 1e-3 for gap in gaps)


def test_openspiel_scores_real_bots():
    gaps = check_locked.score_with_openspiel("goofspiel", 4, places=[3])
    assert {(gap.kind, gap.timing) for gap in gaps} >= {("", ""), ("simple", "every_move")}
    assert all(gap.share < 1e-6 for gap in gaps)


def test_a_disagreement_stops_the_report():
    fine = Found("leduc", 20, proof.PYTHON[0], 1e-12, "3 bots")
    check_locked.check_limits([fine])
    with pytest.raises(ValueError, match="leduc-20"):
        check_locked.check_limits([fine, fine._replace(difference=1e-3)])
    with pytest.raises(ValueError, match="leduc-20"):
        check_locked.check_limits([fine._replace(difference=float("nan"))])


def test_the_report_shows_the_largest_difference_of_each_kind():
    gap = check_locked.Gap("leduc-20", "simple", "once", 96, 1e-7)
    text = "\n".join(
        check_locked.report(
            [Found("leduc", 20, proof.PYTHON[0], 1e-12, "3 bots")],
            [gap, gap._replace(passes=128, share=2.5e-5)],
            [gap._replace(game="liars_dice-6", kind="", timing="", share=0.0)],
        )
    )
    assert "| Simple | once | 96, 128 | 2 | 0.0025% |" in text
    assert "| Liar's Dice, 6 sides | none |" in text


def test_the_plain_solver_can_check_one_kind_at_a_time():
    from scripts.check_solver import with_plain_python

    assert FastGame("goofspiel", 4).positions > 0
    found = with_plain_python("goofspiel", 4, runs=((2, 2),), kinds=("resolving",))
    assert {one.method for one in found} == {*proof.PYTHON, proof.COST}
    assert all("(resolving)" in one.details for one in found if one.method != proof.PYTHON[0])
    assert all(one.difference < 1e-9 for one in found)
