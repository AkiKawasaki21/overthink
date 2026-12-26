"""Checks of the comparison with the second reviewer's own solver."""

import json

import pytest

from overthink.intervals import Interval
from overthink.measures import stopping_level
from overthink.tables import measure, show
from scripts import second_solver as look

QUICK = ("repair", "starts")  # the proof also runs the slow ones


@pytest.fixture(scope="module")
def found():
    return look.collect(look.few_starts(QUICK))


def test_its_saved_runs_give_what_its_readme_says():
    """The project's own measures against the reviewer's, on the same saved runs."""
    readme = (look.FOLDER / "README.md").read_text()
    for ranks, words in ((15, "52.4 (48.5 to 56.7)"), (20, "102 (88.9 to 117)")):
        group = look.saved("once", ranks, "once")
        assert show(measure(group, stopping_level(look.STEPS))) == words
        assert f"| {ranks} ranks |" in readme and words in readme


def test_the_usual_start_is_never_averaged():
    assert len(look.saved("repair", 6, "every_move").seeds) == 20
    assert len(look.saved("repair", 6, "every_move", usual=True).seeds) == 1
    assert len(look.saved("once", 20, "once").seeds) == 105


def test_it_runs_here_and_repeats_its_own_training(found):
    for command, one in found.again.items():
        assert (one.ranks, one.starts) == look.TRY[command]
        assert one.early_off < 1e-9 and one.training_off < 0.02 and one.typical_off < 1e-4
    assert look.TRY.keys() == look.COLUMNS.keys()


@pytest.mark.parametrize(
    ("one", "other", "meet"),
    [
        (Interval(1.0, 0.9, 1.1), Interval(1.2, 1.1, 1.3), True),
        (Interval(1.0, 0.9, 1.1), Interval(1.3, 1.2, 1.4), False),
        (Interval(1.3, 1.2, 1.4), Interval(1.0, 0.9, 1.1), False),
    ],
)
def test_two_intervals_meet(one, other, meet):
    assert look.meet(one, other) is meet


def test_five_of_the_eight_numbers_agree(found):
    assert len(found.numbers) == 8
    assert sum(one.agrees for one in found.numbers) == 5
    asked = {(one.name, one.timing): one for one in found.numbers}
    shaky = asked["stopping_point", "once"]
    assert shaky.meets and not shaky.still_right  # the same within the noise, but another answer
    assert [key for key, one in asked.items() if one.theirs is None] == [
        ("break_even_hands", "once"),
        ("break_even_hands", "every_move"),
    ]


def test_the_two_solvers_agree_where_there_is_no_luck(found):
    """From the usual start both train the same bots, although they share no code."""
    assert all(one.training_off < 1e-8 for one in found.repairs.values())
    assert all(one.ratios_off < 1e-3 for one in found.repairs.values())


@pytest.mark.parametrize(
    ("changed", "words"),
    [
        ({"numbers": 4}, "five of the eight numbers agree"),
        ({"repairs": Interval(1.01, 0.9, 1.1)}, "the trained answer turns harm into help"),
        ({"stops": Interval(110.0, 100.0, 120.0)}, "the curve fails with 15 and 18 ranks"),
        ({"usual": Interval(1.1, 0.9, 1.2)}, "the usual start is worse"),
    ],
)
def test_a_sentence_that_is_no_longer_true_stops_the_report(found, changed, words):
    ((name, value),) = changed.items()
    if name == "numbers":
        other = found._replace(numbers=[one._replace(theirs=None) for one in found.numbers])
    elif name == "repairs":
        one = found.repairs[10]._replace(kept=look.Pair(value, value))
        other = found._replace(repairs={**found.repairs, 10: one})
    elif name == "stops":
        other = found._replace(stops={**found.stops, 15: look.Stop(value, value, 115.0)})
    else:
        one = found.usual[10]._replace(gain=look.Pair(value, value))
        other = found._replace(usual={**found.usual, 10: one})
    with pytest.raises(ValueError, match=words):
        look.report(other)


def test_the_saved_report_says_what_the_paper_says():
    content = json.loads((look.RESULTS / f"{look.NAME}.json").read_text())
    assert content["agree"] == 5 and content["asked"] == 8
    assert list(content["repairs"]) == [f"leduc-{ranks}" for ranks in (6, 10, 14, 15, 18)]
