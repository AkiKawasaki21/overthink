"""Checks of the look at bots that start or train in another way."""

import json

import pytest

from overthink.measures import Curves
from overthink.patterns import RATE_STEPS
from overthink.runs import EVEN_START, read_curves
from scripts import other_training as other

GAME = "leduc-3"
STEPS = (*RATE_STEPS,)


def made_up(ratio):
    """Bots whose loss halves with every doubling. Thinking changes it by `ratio`(level, steps)."""
    levels = tuple(2**k for k in range(11))
    trained = tuple(1 / level for level in levels)
    return Curves(
        levels=levels,
        budgets=STEPS,
        random_play_loss=1.0,
        trained=trained,
        thinking=tuple(
            tuple(loss * ratio(level, steps) for steps in STEPS)
            for level, loss in zip(levels, trained, strict=True)
        ),
        positions_per_level=10.0,
        positions_per_hand=tuple((1.0,) * len(STEPS) for _ in levels),
    )


def test_the_usual_start_is_the_run_that_the_averages_leave_out():
    content = json.loads((other.folder_of(GAME) / GAME / "full-resolving.json").read_text())
    alone = other.usual_start(content, "once")
    place = content["seeds"].index(EVEN_START)
    assert list(alone.trained) == content["loss_trained"][place]
    assert all(alone.trained != one.trained for one in read_curves(content, "once"))


def test_rates_are_counted_in_full_passes():
    curves = made_up(lambda level, steps: (level / steps) ** 0.5)  # equal where level = steps
    found = other.rates(curves, positions_per_pass=20.0)
    assert found[64] == pytest.approx(0.5)  # a level visits half as many positions as a pass


def test_a_missing_rate_says_why():
    helps, hurts = made_up(lambda *_: 0.5), made_up(lambda *_: 2.0)
    assert set(other.rates(helps, 10.0).values()) == {other.ALWAYS}
    assert set(other.rates(hurts, 10.0).values()) == {other.NEVER}
    words = other.count_words([0.8, other.ALWAYS, other.ALWAYS, 5.0])
    assert "1 of 4 rates" in words and "In 2 cases it always helps" in words


def test_a_deck_counts_only_if_all_its_rates_are_close():
    close, far = dict.fromkeys(STEPS, 0.8), {**dict.fromkeys(STEPS, 0.8), 16: 0.1}
    some = {"a": {"once": close, "every_move": close}, "b": {"once": close, "every_move": far}}
    assert other.decks_wholly_near(some) == 1
    missing = {**close, 1024: other.ALWAYS}
    assert other.decks_wholly_near({"c": {"once": missing, "every_move": close}}) == 0


def test_a_turn_needs_a_few_steps_that_help():
    def turn(few, many):
        return other.turn_of_run(made_up(lambda _, steps: few if steps <= 32 else many)).turns

    assert turn(0.8, 1.2)
    assert not turn(1.1, 1.2)  # a few steps already hurt
    assert not turn(0.8, 0.9)  # many steps still help


def test_only_cells_with_two_rates_are_compared():
    usual = {GAME: {"once": {16: 1.0, 32: other.ALWAYS, 64: 4.0}}}
    random = {GAME: {"once": {16: 0.5, 32: 0.5, 64: 8.0}}}
    assert other.compare(usual, random) == (pytest.approx(2), pytest.approx(2), 1, 2)


def test_the_report_shows_every_kind(monkeypatch):
    plan = json.loads((other.ROOT / "plan.json").read_text())
    found = other.collect([GAME, "leduc-20"], plan)
    text = "\n".join(other.report(found))
    assert "## The usual start" in text and "## After sampled passes" in text
    assert "## After small neural networks" in text
    saved = json.loads(json.dumps(other.content_of(found), allow_nan=False))
    assert saved["other_turns"]["sampled"].keys() == {GAME, "leduc-20"}
    counts = {"usual", "usual_new", "usual_decks", "usual_new_decks", "sampled", "network"}
    assert saved["near"].keys() == counts
    assert saved["near"]["usual_new"] == 0 and "In the new decks alone" not in text


def test_the_new_decks_are_counted_alone_too():
    rates = {"leduc-14": {"once": {16: 0.8, 32: 5.0}}, GAME: {"once": {16: 0.8}}}
    assert "1 of 2 rates are that close" in other.new_decks_words(rates)[0]
