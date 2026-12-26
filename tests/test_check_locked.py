"""Checks of the second opinions on the locked games, on small open games."""

import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from overthink import proof
from overthink.answers import Verdict
from overthink.locks import ROOT
from overthink.runs import RUNS, Run, read_curves
from overthink.tables import Group, load_group
from scripts import check_locked
from scripts.check_solver import Found, with_plain_python
from tests.made_up import results


def group(**changes) -> Group:
    settings = {"gain": 0.5, "floor": 0.05, **changes}
    return Group(read_curves(results(Run("leduc-8", "full", "simple"), **settings), "once"))


def levels(places) -> list[float]:
    return [group().typical.levels[place] for place in places]


def test_the_runs_that_decide_are_around_the_weak_bot_and_the_stopping_point():
    """Training levels 1, 4, 16, 64 ...: weak after 3 passes, hurt after about 9."""
    simple = check_locked.deciding("simple", group())
    assert levels(simple) == [1, 4, 16]
    assert simple[0] == simple[1] == [32, 1024]  # break-even hands need every budget
    assert simple[2] == [1024]
    assert levels(check_locked.deciding("simple", group(floor=0.0))) == [1, 4]  # never hurt
    assert levels(check_locked.deciding("resolving", group())) == [1, 4]


@pytest.fixture(scope="module")
def repeated():
    """Leduc with 3 ranks, the first two random starts, worked out again in Python."""
    wanted = {
        ("simple", "once"): {2: [8, 1024], 3: [1024]},
        ("simple", "every_move"): {2: [8, 16]},
        ("resolving", "once"): {3: [64]},
    }
    with ThreadPoolExecutor(1) as pool:
        return check_locked.repeat_all(pool, 3, [1, 2], [1, 2, 3, 4, 6], wanted)


def test_python_repeats_a_real_run(repeated):
    """Not to the last digit: rounding errors grow over 1,024 steps, see results/rounding.md."""
    for timing in ("once", "every_move"):
        group = load_group(ROOT / RUNS, Run("leduc-3", "full", "simple"), timing)
        for again, saved in zip(repeated, group.seeds[:2], strict=True):
            assert list(again.trained) == [0, 1, 2, 3]  # no more than is wanted
            assert again.trained[3] == pytest.approx(saved.trained[3], rel=1e-9)
            key, column = ("simple", timing, 2, 8), saved.budgets.index(8)
            assert again.losses[key] == pytest.approx(saved.thinking[2][column])
            assert again.costs[key] == pytest.approx(saved.positions_per_hand[2][column])
        worst = check_locked.furthest({("simple", timing): Group(group.seeds[:2])}, repeated)
        assert 0 <= worst["losses"] < 1e-3 and 0 <= worst["costs"] < 1e-3


def test_a_nudge_changes_a_short_run_by_a_rounding_error_only():
    plain, nudged = (check_locked.train_again(3, 1, [4], shake)[0] for shake in (False, True))
    changes = [abs(a - b).max() for a, b in zip(plain.round1, nudged.round1, strict=True)]
    assert 0 < max(changes) < 1e-12


def test_pythons_numbers_take_the_place_of_the_saved_ones(repeated):
    saved = load_group(ROOT / RUNS, Run("leduc-3", "full", "simple"), "once").seeds[0]
    fake = repeated[0]._replace(trained={0: 9.0}, losses={("simple", "once", 2, 8): 7.0}, costs={})
    mixed = check_locked.with_python(saved, fake, "simple", "once")
    assert mixed.trained == (9.0, *saved.trained[1:])
    column = saved.budgets.index(8)
    assert mixed.thinking[2][column] == 7.0 and mixed.thinking[3] == saved.thinking[3]
    assert mixed.positions_per_hand == saved.positions_per_hand


def test_openspiel_scores_real_bots():
    gaps = check_locked.score_with_openspiel("goofspiel", 4, places=[3])
    assert {(gap.kind, gap.timing) for gap in gaps} >= {("", ""), ("simple", "every_move")}
    check_locked.check_shares(gaps)


def test_more_steps_make_a_safe_plan_safe():
    found = check_locked.think_longer("goofspiel", 4, 1024, "resolving", steps=(64, 4096))
    assert (found.passes, found.kind) == (1024, "resolving")
    assert found.ratios[64] > 1.5 > found.ratios[4096]
    text = check_locked.longer_table([found])
    assert "| 1,024 | resolving |" in text and "| 64 steps | 4,096 steps |" in text


def test_a_safe_kind_that_stays_harmful_stops_the_report():
    fine = check_locked.Longer(1024, "resolving", {1024: 2.8, 65536: 1.01})
    check_locked.check_longer([fine])
    for bad in (1.2, float("nan")):
        with pytest.raises(ValueError, match="resolving"):
            check_locked.check_longer([fine, fine._replace(ratios={1024: 2.8, 65536: bad})])


def test_a_disagreement_stops_the_report():
    fine = Found("leduc", 20, proof.PYTHON[0], 1e-12, "3 bots")
    check_locked.check_limits([fine])
    for bad in (1e-3, float("nan")):
        with pytest.raises(ValueError, match="leduc-20"):
            check_locked.check_limits([fine, fine._replace(difference=bad)])
    gap = check_locked.Gap("goofspiel-5", "", "", 4, 1e-15)
    check_locked.check_shares([gap])
    for bad in (1e-3, float("nan")):
        with pytest.raises(ValueError, match="goofspiel-5"):
            check_locked.check_shares([gap, gap._replace(share=bad)])
    pair = check_locked.Pair("worth", "once", 1.478, 1.42, 1.54, 1.479, 1.477)
    check_locked.check_pairs([pair])
    for bad in (1.49, float("nan")):  # 1.49 is a fifth of the way to the end of the interval
        with pytest.raises(ValueError, match="worth"):
            check_locked.check_pairs([pair._replace(python=bad)])


def test_other_answers_from_pythons_numbers_stop_the_report():
    fine = {"6": {"once": Verdict("yes", {})}, "9": {"once": Verdict("no", {})}}
    check_locked.check_answers(fine, fine)
    with pytest.raises(ValueError, match="test 6, once"):
        check_locked.check_answers(fine, {**fine, "6": {"once": Verdict("no", {})}})


def test_the_frozen_code_reads_pythons_numbers_for_20_ranks_only():
    fake = Group(["only for this test"])
    load = check_locked.load_with({("simple", "once"): fake})
    assert load("leduc", 20, "simple", "once") is fake
    assert load("leduc", 8, "simple", "once").typical.levels[0] == 1  # the saved results


def test_the_nudge_shows_what_rounding_alone_can_do(repeated):
    one = repeated[0]
    key = next(iter(one.losses))
    moved = one._replace(losses={**one.losses, key: one.losses[key] * 0.985})
    assert check_locked.moved_by_nudge([one], [one]) == 0
    assert check_locked.moved_by_nudge([one, one], [one, moved]) == pytest.approx(0.015)


def test_the_report_shows_both_programs_side_by_side():
    pairs = [check_locked.Pair("worth", "once", 1.47821, 1.42, 1.54, 1.47929, 1.47741)]
    gap = check_locked.Gap("liars_dice-6", "simple", "once", 48, 1e-15)
    short = [Found("leduc", 20, proof.PYTHON[0], 1e-12, "3 bots")]
    worst = {"losses": 2.5e-5, "costs": 1e-12, "nudge": 0.0152}
    longer = [check_locked.Longer(1024, "resolving", {1024: 2.8, 65536: 1.01})]
    parts = short, pairs, worst, [gap], longer
    text = "\n".join(check_locked.report(*parts))
    saved = json.loads(json.dumps(check_locked.as_content(*parts)))
    assert check_locked.from_content(saved) == parts  # so the text can be written again
    row = "| once | 1.4782 (1.42 to 1.54) | 1.4793 | 1.4774 | 1.8% |"
    assert f"| Worth of simple thinking for a weak bot {row}" in text
    assert "0.0025%" in text and "moved by up to 1.5%" in text
    assert "| Liar's Dice, 6 sides | simple, once |" in text


def test_the_plain_solver_can_check_one_kind_at_a_time():
    found = with_plain_python("goofspiel", 4, runs=((2, 2),), kinds=("resolving",))
    assert {one.method for one in found} == {*proof.PYTHON, proof.COST}
    assert all("(resolving)" in one.details for one in found if one.method != proof.PYTHON[0])
    assert all(one.details.startswith("1 bot,") for one in found)
    assert all(one.difference < 1e-9 for one in found)
