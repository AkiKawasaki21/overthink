"""Checks of the report scripts on made-up results with known answers."""

import json

import pytest

from overthink.runs import Run
from overthink.sweep import Group
from overthink.tables import load_group
from scripts import locked_time, side_questions, thinking_kinds, training_kinds
from tests.made_up import PLAN, results

GAMES = {
    "leduc": {"open": [3, 5, 8], "scored": [3, 8], "locked": [20]},
    "liars_dice": {"open": [3], "scored": [3], "locked": []},
}
SIZES = {"leduc": [3, 5, 8, 20], "liars_dice": [3]}
KINDS = {**PLAN["thinking"], "resolving_with_prior": ["once", "every_move"]}
WORLD = {
    **PLAN,
    "games": GAMES,
    "thinking": KINDS,
    "training": {name: {"seeds": 3, "sizes": SIZES} for name in ("full", "sampled", "network")},
}
SAFE = {"gain": 0.8, "floor": 0.0}
# thinking is worth less after sampled training, and nothing after network training
GAIN = {"full": 0.5, "sampled": 0.6, "network": 1.2}


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    """Every results file of a small world."""
    folder = tmp_path_factory.mktemp("runs")
    for training, gain in GAIN.items():
        for family, setup in GAMES.items():
            for size in setup["open"]:
                for kind, timings in KINDS.items():
                    write(folder, Run(f"{family}-{size}", training, kind), gain, timings)
    return folder


def write(folder, run, gain, timings):
    settings = SAFE if run.thinking != "simple" else {"gain": gain, "floor": 0.05}
    like = "simple" if run.thinking == "resolving_with_prior" else run.thinking
    content = results(Run(run.folder, "full", like), **settings)
    content |= {"training": run.training, "thinking": run.thinking}
    content["timings"] = {way: content["timings"][way] for way in timings}
    rows, columns = len(content["seeds"]), len(content["levels"])
    content["positions_visited"] = [[10.0] * columns] * rows
    content["arithmetic"] = [[5000.0] * columns] * rows
    path = folder / run.path
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(content))


def test_the_kinds_of_thinking_are_compared_in_every_game(runs):
    found = thinking_kinds.read_all(WORLD, runs)
    assert set(found["once"]) == set(KINDS) - {"one_step"}
    simple = found["once"]["simple"]["leduc-8"]
    assert simple["weak_worth"].centre > found["once"]["resolving"]["leduc-8"]["weak_worth"].centre
    assert simple["strong_ratio"].centre > 1
    text = "\n".join(thinking_kinds.report(found, WORLD))
    assert "Leduc, 8 ranks *" in text and "Leduc, 5 ranks |" in text


def test_other_training_is_judged_with_the_frozen_tests_on_its_own_games(runs):
    judged = training_kinds.plan_for(WORLD, "sampled")["games"]
    assert judged["leduc"]["scored"] == [3, 5, 8]
    answers = {name: training_kinds.judge(WORLD, runs, name) for name in GAIN}
    assert answers["full"]["1"]["once"].answer == "yes"
    assert answers["sampled"]["1"]["once"].answer == "yes"
    assert answers["network"]["1"]["once"].answer == "no"
    assert set(answers["full"]["1"]["once"].evidence) >= {"leduc-5", "liars_dice-3"}


def test_the_training_report_covers_everything(runs):
    verdicts = {"all": training_kinds.judge(WORLD, runs, "full")}
    ends = training_kinds.reach(WORLD, runs)
    first, last = ends["full"]["leduc-3"]
    assert first.centre > last.centre
    work = training_kinds.arithmetic(WORLD, runs)
    row = work["leduc-3"]
    assert row["network"].centre == pytest.approx(500.0)
    assert row["hands"] is None and row["hands_by_arithmetic"] is None  # thinking never pays
    found = training_kinds.numbers(WORLD, runs)
    text = "\n".join(training_kinds.report(verdicts, found, ends, work))
    assert "neural networks" in text and "Liar's Dice, 3 sides" in text


def test_the_side_questions_are_answered(runs):
    def load(game, kind, timing):
        return load_group(runs, Run(game, "full", kind), timing)

    safety = side_questions.safety(load, "leduc-3", "once")
    assert 0 < safety["kept"]["resolving"].centre < 1

    def load_worthless(game, kind, timing):
        return load_group(runs, Run(game, "network" if kind == "simple" else "full", kind), timing)

    nothing = side_questions.safety(load_worthless, "leduc-3", "once")
    assert nothing["worth"]["simple"].low < 1 and nothing["kept"]["resolving"] is None
    assert set(side_questions.CAUSE_BUDGETS) == {256, 1024, 4096}
    stored = side_questions.stored(load, "leduc-3", "once")["simple"]
    assert stored["hands"].centre > 0 and stored["stored"].centre > 0


def test_a_share_that_does_not_exist_says_so():
    assert side_questions.share(None) == side_questions.NO_SHARE


def test_locked_games_take_longer_when_there_is_more_to_do():
    speed = {"full": 1e-9, "simple": 1e-9, "one_step": 1e-6, "sampled": 1e-8, "network": 1e-6}
    plan = {**PLAN, "thinking": {"simple": ["once"], "one_step": ["every_move"]}}
    small, big = (locked_time.hours(plan, Group("leduc", n, "full"), speed) for n in (3, 8))
    assert 0 < small["training"] < big["training"]
    assert 0 < small["thinking"] < big["thinking"]
