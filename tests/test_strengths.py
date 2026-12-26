"""Checks of the table that says for which bots the turn from gain to loss holds."""

import json

import pytest

from overthink.intervals import Interval
from overthink.tables import RESULTS
from scripts import strengths


@pytest.fixture(scope="module")
def found():
    return strengths.look(["leduc-6"])


def test_a_weak_bot_gives_the_numbers_of_the_other_report(found):
    ratios, _ = found
    told = json.loads((RESULTS / "last_call.json").read_text())["ratios"]["leduc-6"]["nowhere"]
    for steps, one in ratios["leduc-6"][0.25].items():
        assert one._asdict() == pytest.approx(told[str(steps)], rel=1e-9)


def test_only_bots_near_the_weak_one_turn(found):
    counts = strengths.counts(found[0])
    assert counts[0.25]["both"] == counts[0.2]["both"] == 1
    assert counts[0.5] == {"few_help": 1, "many_hurt": 0, "both": 0}
    assert counts[0.01] == {"few_help": 0, "many_hurt": 1, "both": 0}


def test_a_stronger_bot_has_had_more_training(found):
    _, training = found
    passes = [training[share][0] for share in strengths.SHARES]
    assert passes == sorted(passes)


def test_a_number_that_does_not_exist_neither_helps_nor_hurts():
    assert not strengths.helps(None) and not strengths.hurts(None)
    assert strengths.helps(Interval(0.9, 0.8, 1.1)) and strengths.hurts(Interval(1.1, 0.9, 1.2))


def test_the_report_and_the_file_hold_every_strength(found):
    text = "\n".join(strengths.report(*found))
    assert all(f"| {share:.0%} |" in text for share in strengths.SHARES)
    content = json.loads(json.dumps(strengths.content_of(*found), allow_nan=False))
    assert set(content["counts"]) == {str(share) for share in strengths.SHARES}
