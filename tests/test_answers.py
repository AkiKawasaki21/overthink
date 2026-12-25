"""Checks that the six tests give the right answer on made-up results."""

import json

import pytest

from overthink import answers
from overthink.runs import Run, read_curves
from tests.made_up import PLAN, results


def simple(size, **changes):
    """Simple thinking in the default world: each question has the answer yes."""
    return {"gain": 0.4 + 0.01 * size, "floor": 0.02 / size, **changes}


SAFE = {"gain": 0.9, "floor": 0.0}


def world(change=None):
    """Where results come from. `change(family, size, thinking)` returns settings to override."""

    def source(family, size, thinking, timing):
        settings = simple(size) if thinking == "simple" else SAFE
        extra = change(family, size, thinking) if change else None
        run = Run(f"{family}-{size}", "full", thinking)
        return read_curves(results(run, **{**settings, **(extra or {})}), timing)

    return source


def only(wanted_family, wanted_size, wanted_thinking, **settings):
    """Override one game and one kind of thinking."""

    def change(family, size, thinking):
        same = (family, size, thinking) == (wanted_family, wanted_size, wanted_thinking)
        return settings if same else None

    return change


def answer(question, source):
    return answers.QUESTIONS[question].judge(PLAN, source, "once").answer


@pytest.mark.parametrize("question", ["1", "2", "3", "4", "5"])
def test_the_default_world_says_yes_to_everything(question):
    assert answer(question, world()) == "yes"


def test_one_game_where_thinking_is_worth_little_makes_question_1_a_no():
    assert answer("1", world(only("goofspiel", 4, "simple", gain=0.97))) == "no"


def test_question_2_needs_worth_to_shrink_with_size():
    same = world(lambda family, size, thinking: {"gain": 0.5, "floor": 0.0})
    assert answer("2", same) == "no"


def test_question_3_needs_harm_in_every_game():
    assert answer("3", world(only("leduc", 16, "simple", floor=0.0))) == "no"


def test_question_3_needs_harm_after_long_thinking_too():
    def source(*key):
        fixed = [
            curves._replace(thinking=tuple((*row[:-1], row[-1] / 100) for row in curves.thinking))
            for curves in world()(*key)
        ]
        return fixed

    assert answer("3", source) == "no"


def test_question_4_needs_the_stopping_loss_to_fall_with_size():
    same = world(lambda family, size, thinking: {"gain": 0.5, "floor": 0.004})
    assert answer("4", same) == "no"


@pytest.mark.parametrize("kind", ["resolving", "max_margin"])
def test_question_5_needs_both_safer_kinds_to_be_safe(kind):
    assert answer("5", world(only("liars_dice", 4, kind, floor=0.001))) == "no"


def test_a_game_that_is_never_trained_well_enough_is_not_a_no():
    slow = world(lambda family, size, thinking: {"speed": 1e9} if family == "goofspiel" else None)
    assert answer("1", slow) == "not reached"
    assert answer("3", slow) == "not reached"


def speeds(family, size, thinking):
    """Bigger games need more training."""
    return {"speed": float(size)}


@pytest.mark.parametrize("gain", [50.0, 1e-9])
def test_question_2_is_not_fooled_by_worth_it_cannot_measure(gain):
    # thinking worse than one pass, or better than all our training, says nothing about size
    def change(family, size, thinking):
        return {"gain": gain, "floor": 0.0, **speeds(family, size, thinking)}

    assert answer("2", world(change)) == "not reached"


def test_question_1_still_settles_worth_it_cannot_measure_exactly():
    terrible = world(lambda *game: {"gain": 50.0, "floor": 0.0, **speeds(*game)})
    superb = world(lambda *game: {"gain": 1e-9, "floor": 0.0, **speeds(*game)})
    assert answer("1", terrible) == "no"
    assert answer("1", superb) == "yes"


def test_question_4_is_not_fooled_when_thinking_always_hurts():
    always = world(lambda family, size, thinking: {"gain": 3.0, "floor": 0.0, "speed": 10 / size})
    assert answer("4", always) == "not reached"


def test_question_3_needs_to_see_the_bot_become_strong():
    head_start = world(lambda *game: {"gain": 5.0, "floor": 0.0, "speed": 1e-4})
    assert answer("3", head_start) == "not reached"


def test_question_4_reports_how_often_the_ratio_crosses():
    evidence = answers.QUESTIONS["4"].judge(PLAN, world(), "once").evidence
    assert evidence["leduc-16"]["crossings"] == 1


def test_a_clear_no_beats_not_reached():
    def change(family, size, thinking):
        return {"speed": 1e9} if family == "goofspiel" else {"gain": 0.99, "floor": 0.0}

    assert answer("1", world(change)) == "no"


def truth():
    return answers.three_numbers(world()("leduc", 20, "simple", "once"))


def guess(all_sizes=1.0, small_sizes=1.0):
    """A prediction that misses every number by the given factors."""
    return {
        "leduc-20": {
            timing: {
                "all_sizes": {name: value * all_sizes for name, value in truth().items()},
                "small_sizes": {name: value * small_sizes for name, value in truth().items()},
            }
            for timing in answers.TIMINGS
        }
    }


def rule(prediction, source=None):
    return answers.rule_predicts(source or world(), "once", prediction).answer


def test_a_perfect_prediction_passes():
    assert rule(guess()) == "yes"


def test_a_prediction_off_by_a_third_fails():
    assert rule(guess(all_sizes=1.33)) == "no"
    assert rule(guess(all_sizes=1 / 1.33)) == "no"


def test_the_long_jump_must_beat_copying_the_eight_rank_values():
    assert rule(guess(small_sizes=1.2)) == "yes"
    assert rule(guess(small_sizes=50.0)) == "no"


def test_a_number_that_barely_changes_must_still_be_predicted():
    still = world(lambda family, size, thinking: simple(8))
    copied = answers.three_numbers(still("leduc", 8, "simple", "once"))
    assert copied["worth"] == pytest.approx(truth_in(still)["worth"])
    wrong = {"leduc-20": {"once": {"all_sizes": truth_in(still), "small_sizes": truth_in(still)}}}
    assert rule(wrong, still) == "yes"
    wrong["leduc-20"]["once"]["small_sizes"] = {k: v * 1.3 for k, v in truth_in(still).items()}
    assert rule(wrong, still) == "no"


def test_a_number_that_does_not_exist_must_be_predicted_as_missing():
    # thinking that only hurts never pays for itself, so there are no break-even hands
    useless = world(lambda family, size, thinking: {"gain": 1.5, "floor": 0.0})
    real = truth_in(useless)
    assert real["break_even_hands"] is None
    right = {"leduc-20": {"once": {"all_sizes": real, "small_sizes": real}}}
    assert rule(right, useless) == "yes"
    invented = {**real, "break_even_hands": 3.0}
    wrong = {"leduc-20": {"once": {"all_sizes": invented, "small_sizes": real}}}
    assert rule(wrong, useless) == "no"


def test_leaving_a_real_number_out_of_the_prediction_fails():
    missing = guess()
    missing["leduc-20"]["once"]["small_sizes"]["worth"] = None
    assert rule(missing) == "no"


@pytest.mark.parametrize("nonsense", [0, -1.0])
def test_a_prediction_must_be_a_positive_number_or_missing(nonsense):
    bad = guess()
    bad["leduc-20"]["once"]["all_sizes"]["worth"] = nonsense
    with pytest.raises(ValueError):
        rule(bad)


def truth_in(source):
    return answers.three_numbers(source("leduc", 20, "simple", "once"))


def test_the_prediction_is_read_from_the_document():
    text = "# Prediction\n\nWords.\n\n```json\n" + json.dumps(guess()) + "\n```\nMore words.\n"
    assert answers.read_prediction(text) == guess()
    with pytest.raises(ValueError):
        answers.read_prediction("# Prediction\n\nabout 2")


def test_all_answers_cover_every_question_and_timing(tmp_path):
    save_world(tmp_path)
    text = "```json\n" + json.dumps(guess()) + "\n```"
    found = answers.all_answers(PLAN, tmp_path, text)
    assert list(found) == ["1", "2", "3", "4", "5", "6"]
    for by_timing in found.values():
        assert {timing: v.answer for timing, v in by_timing.items()} == {
            "once": "yes",
            "every_move": "yes",
        }
        assert all(v.evidence for v in by_timing.values())
        json.dumps({timing: v._asdict() for timing, v in by_timing.items()}, allow_nan=False)


def save_world(folder):
    for family, setup in PLAN["games"].items():
        for size in {*setup["open"], *setup["locked"]}:
            for thinking in PLAN["thinking"]:
                run = Run(f"{family}-{size}", "full", thinking)
                settings = simple(size) if thinking == "simple" else SAFE
                (folder / run.path).parent.mkdir(exist_ok=True)
                (folder / run.path).write_text(json.dumps(results(run, **settings)))
