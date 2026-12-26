"""Checks of the side question about planning again, on real results."""

import pytest

from overthink.locks import ROOT
from overthink.runs import RUNS, Run
from overthink.tables import load_group
from scripts import side_questions


def load(game, kind, timing):
    return load_group(ROOT / RUNS, Run(game, "full", kind), timing)


def test_planning_again_is_cheap_only_with_enough_steps():
    found = side_questions.again(load, "goofspiel-5")
    assert list(found) == [
        "Weak bots, 1,024 steps",
        "Strong bots, 1,024 steps",
        "Strong bots, 4,096 steps",
    ]
    short, long = found["Strong bots, 1,024 steps"], found["Strong bots, 4,096 steps"]
    assert short.low > 1.05 and long.centre < 1  # 1.96 times the loss becomes 2.24 times


def test_the_words_name_the_worst_game_of_each_column():
    rows = {game: side_questions.again(load, game) for game in ("leduc-3", "goofspiel-5")}
    text = side_questions.worst_again(rows)
    assert "Goofspiel, 5 cards" in text and "strong bots, 1,024 steps: 1.14" in text


def test_a_missing_value_is_not_the_worst():
    game = {"Weak bots, 1,024 steps": None}
    with pytest.raises(ValueError, match="nothing to compare"):
        side_questions.worst_again({"leduc-3": game})
