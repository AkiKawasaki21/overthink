"""Checks that the nine tests give the right answer on made-up results."""

import copy
import json
import math

import pytest

from overthink import answers
from overthink.measures import (
    STRONG_SHARE,
    WEAK_SHARE,
    average,
    strong_ratio,
    worth_or_limit_at,
)
from overthink.runs import Run, read_curves
from tests.made_up import PLAN, made_up_prediction, results


def simple(size, **changes):
    """Simple thinking in the default world: each question has the answer yes."""
    return {"gain": 0.4 + 0.01 * size, "floor": 0.02 / size, **changes}


SAFE = {"gain": 0.8, "floor": 0.0}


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


def answer(question, source, timing="once"):
    return answers.QUESTIONS[question].judge(PLAN, source, timing).answer


@pytest.mark.parametrize("question", list(answers.QUESTIONS))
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


@pytest.mark.parametrize("flat", ["leduc", "liars_dice"])
@pytest.mark.parametrize(("question", "floor"), [("2", 0.0), ("4", 0.004)])
def test_a_trend_must_show_in_both_games(question, floor, flat):
    never_changes = {"gain": 0.5, "floor": floor}
    source = world(lambda family, *_: never_changes if family == flat else None)
    assert answer(question, source) == "no"


@pytest.mark.parametrize("kind", ["resolving", "max_margin"])
def test_question_5_needs_both_safer_kinds_to_be_safe(kind):
    assert answer("5", world(only("liars_dice", 4, kind, floor=0.001))) == "no"


def scale_thinking(factor, *, family, thinking, timing, budget=None):
    """The default world, where one kind of thinking in one family leaves `factor` times the
    loss, for one way of thinking and perhaps only one budget."""

    def source(*key):
        found = world()(*key)
        if (key[0], key[2], key[3]) != (family, thinking, timing):
            return found
        budgets = found[0].budgets
        changed = [i for i, b in enumerate(budgets) if budget in (None, b)]
        return [
            curves._replace(
                thinking=tuple(
                    tuple(x * factor if i in changed else x for i, x in enumerate(row))
                    for row in curves.thinking
                )
            )
            for curves in found
        ]

    return source


def scale_until(target, read, **where):
    """`scale_thinking` with the factor that puts `read` for this game exactly on `target`."""

    def value(factor):
        seeds = scale_thinking(factor, **where)(
            where["family"], 4, where["thinking"], where["timing"]
        )
        return read(average(seeds))

    low, high = 0.1, 10.0
    rises = value(1.5) > value(1.0)
    for _ in range(50):
        middle = math.sqrt(low * high)
        too_high = value(middle) > target
        low, high = (low, middle) if too_high == rises else (middle, high)
    return scale_thinking(low, **where)


# question, kind of thinking, what is measured, steps, the mark in PLAN.md, yes lies above it
MARKS = [
    ("1", "simple", worth_or_limit_at(WEAK_SHARE, 1024), 1024, 1.25, True),
    ("3", "simple", strong_ratio(1024), 1024, 1.10, True),
    ("3", "simple", strong_ratio(4096), 4096, 1.10, True),
    ("5", "resolving", strong_ratio(1024), 1024, 1.05, False),
    ("5", "max_margin", strong_ratio(1024), 1024, 1.05, False),
    ("7", "resolving", worth_or_limit_at(WEAK_SHARE, 1024), 1024, 1.10, True),
    ("7", "resolving", worth_or_limit_at(STRONG_SHARE, 4096), 4096, 1.00, True),
]


@pytest.mark.parametrize("nudge", [0.99, 1.01])
@pytest.mark.parametrize(("question", "thinking", "read", "budget", "mark", "above"), MARKS)
def test_every_pass_mark_is_where_the_plan_puts_it(
    question, thinking, read, budget, mark, above, nudge
):
    source = scale_until(
        mark * nudge, read, family="goofspiel", thinking=thinking, timing="once", budget=budget
    )
    assert answer(question, source) == ("yes" if (nudge > 1) == above else "no")


@pytest.mark.parametrize("budget", [1024, 4096])
@pytest.mark.parametrize(("factor", "expected"), [(1.09, "yes"), (1.11, "no")])
def test_the_pass_mark_for_planning_again(factor, expected, budget):
    source = scale_thinking(
        factor, family="goofspiel", thinking="resolving", timing="every_move", budget=budget
    )
    assert answer("8", source, "every_move") == expected


def noisy(family, thinking, timing):
    """The default world, where the seeds of one kind of thinking disagree wildly. Their
    average is unchanged, so every middle value still passes."""

    def source(*key):
        found = world()(*key)
        if (key[0], key[2], key[3]) != (family, thinking, timing):
            return found
        return [
            curves._replace(
                thinking=tuple(tuple(x * factor for x in row) for row in curves.thinking)
            )
            for curves, factor in zip(found, (0.1, 1.0, 10.0), strict=True)
        ]

    return source


@pytest.mark.parametrize(
    ("question", "thinking", "timing"),
    [
        ("1", "simple", "once"),
        ("2", "simple", "once"),
        ("3", "simple", "once"),
        ("5", "resolving", "once"),
        ("5", "max_margin", "once"),
        ("7", "resolving", "once"),
        ("8", "resolving", "every_move"),
    ],
)
def test_a_middle_value_that_passes_is_not_enough(question, thinking, timing):
    source = noisy("liars_dice", thinking, timing)
    assert answer(question, source, timing) in ("no", "not reached")
    verdict = answers.QUESTIONS[question].judge(PLAN, source, timing)
    assert verdict.answer != "yes"


@pytest.mark.parametrize("budget", [1024, 4096])
def test_question_7_needs_weak_and_strong_bots_to_gain(budget):
    # weak bots are judged after 1,024 steps and strong ones after 4,096
    useless = scale_thinking(
        1.25, family="goofspiel", thinking="resolving", timing="once", budget=budget
    )
    assert answer("7", useless) == "no"
    assert answer("7", useless, "every_move") == "yes"


def test_question_7_only_looks_at_the_budgets_in_the_plan():
    odd = scale_thinking(1.25, family="leduc", thinking="resolving", timing="once", budget=32)
    assert answer("7", odd) == "yes"


def test_question_7_does_not_care_about_max_margin():
    assert answer("7", world(only("leduc", 4, "max_margin", gain=1.0))) == "yes"


@pytest.mark.parametrize(("factor", "expected"), [(1.05, "yes"), (1.15, "no"), (0.9, "yes")])
def test_question_8_allows_a_tenth_more_loss_for_planning_again(factor, expected):
    source = scale_thinking(factor, family="liars_dice", thinking="resolving", timing="every_move")
    assert answer("8", source, "every_move") == expected


def test_question_8_is_about_one_comparison_so_it_has_one_answer():
    assert answers.QUESTIONS["8"].timings == ("every_move",)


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


def superb_but_training_ends_early(speed):
    """Thinking beats all our training, which ends soon after the bots become weak."""
    settings = {"gain": 1e-9, "floor": 0.0, "speed": speed}
    return world(lambda family, *_: settings if family == "goofspiel" else None)


def test_a_limit_on_worth_can_prove_a_yes():
    # the weak bot has had at most a third of our training, so worth is at least 3
    assert answer("1", superb_but_training_ends_early(4**7 / 9)) == "yes"


def test_a_limit_on_worth_that_is_too_low_settles_nothing():
    # our training ends 1.1 times after the weak bot: worth could be anything above that
    assert answer("1", superb_but_training_ends_early(4**7 / 3.3)) == "not reached"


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


def safe_truth():
    return answers.safe_rate(world()("leduc", 20, "resolving", "once"))


def guess(all_sizes=1.0, small_sizes=1.0, safe_worth=1.0):
    """A prediction that misses every number by the given factors."""
    one_way = {
        "all_sizes": {name: value * all_sizes for name, value in truth().items()},
        "small_sizes": {name: value * small_sizes for name, value in truth().items()},
        "safe_worth": safe_truth() * safe_worth,
    }
    both = {timing: copy.deepcopy(one_way) for timing in answers.TIMINGS}
    return {**made_up_prediction(), "leduc-20": both}


@pytest.mark.parametrize(("miss", "expected"), [(1.0, "yes"), (1.09, "yes"), (1.11, "no")])
def test_question_9_allows_the_safe_rate_to_miss_by_a_tenth(miss, expected):
    for factor in (miss, 1 / miss):
        found = answers.safe_rate_holds(world(), "once", guess(safe_worth=factor))
        assert found.answer == expected


def test_a_prediction_without_the_safe_rate_is_incomplete():
    answers.check_prediction(guess(), PLAN)
    for broken in ("all_sizes", "small_sizes", "safe_worth"):
        missing = guess()
        del missing["leduc-20"]["every_move"][broken]
        with pytest.raises((ValueError, KeyError)):
            answers.check_prediction(missing, PLAN)


@pytest.mark.parametrize("game", ["leduc-20", "liars_dice-6", "goofspiel-5"])
def test_a_prediction_must_cover_every_locked_game(game):
    missing = guess()
    del missing[game]
    with pytest.raises(ValueError):
        answers.check_prediction(missing, PLAN)


def rule(prediction, source=None):
    return answers.rule_predicts(source or world(), "once", prediction).answer


def test_a_perfect_prediction_passes():
    assert rule(guess()) == "yes"


@pytest.mark.parametrize(("miss", "expected"), [(1.24, "yes"), (1.26, "no")])
def test_question_6_allows_the_rule_to_miss_by_a_quarter(miss, expected):
    assert rule(guess(all_sizes=miss)) == expected
    assert rule(guess(all_sizes=1 / miss)) == expected


def test_the_long_jump_must_beat_copying_the_eight_rank_values():
    assert rule(guess(small_sizes=1.2)) == "yes"
    assert rule(guess(small_sizes=50.0)) == "no"


def same_as_eight_ranks():
    """A world where nothing about simple thinking changes with size, except its cost."""
    return world(lambda family, size, thinking: simple(8))


@pytest.mark.parametrize(("miss", "expected"), [(1.0, "yes"), (1.24, "yes"), (1.26, "no")])
def test_a_number_that_barely_changes_must_still_be_predicted(miss, expected):
    still = same_as_eight_ranks()
    real = truth_in(still)
    assert answers.three_numbers(still("leduc", 8, "simple", "once"))["worth"] == pytest.approx(
        real["worth"]
    )
    for name in ("stopping_point", "worth"):
        jump = {**real, name: real[name] * miss}
        prediction = {"leduc-20": {"once": {"all_sizes": real, "small_sizes": jump}}}
        assert rule(prediction, still) == expected


def test_when_copying_is_already_close_the_rule_need_not_beat_it():
    nearly_still = world(lambda family, size, thinking: simple(9 if size == 20 else 8))
    real = truth_in(nearly_still)
    copied = answers.three_numbers(nearly_still("leduc", 8, "simple", "once"))
    assert 1 < copied["worth"] / real["worth"] < 1.2
    jump = {name: value * 1.2 for name, value in real.items()}
    prediction = {"leduc-20": {"once": {"all_sizes": real, "small_sizes": jump}}}
    assert rule(prediction, nearly_still) == "yes"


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
    assert list(found) == [str(number) for number in range(1, 10)]
    for key, by_timing in found.items():
        assert set(by_timing) == ({"every_move"} if key == "8" else {"once", "every_move"})
        assert {verdict.answer for verdict in by_timing.values()} == {"yes"}
        assert all(v.evidence for v in by_timing.values())
        json.dumps({timing: v._asdict() for timing, v in by_timing.items()}, allow_nan=False)


def test_open_answers_leave_out_what_only_the_locked_games_can_settle(tmp_path):
    save_world(tmp_path)
    assert list(answers.open_answers(PLAN, tmp_path)) == ["1", "2", "3", "4", "5", "7", "8"]


def save_world(folder):
    for family, setup in PLAN["games"].items():
        for size in {*setup["open"], *setup["locked"]}:
            for thinking in PLAN["thinking"]:
                run = Run(f"{family}-{size}", "full", thinking)
                settings = simple(size) if thinking == "simple" else SAFE
                (folder / run.path).parent.mkdir(exist_ok=True)
                (folder / run.path).write_text(json.dumps(results(run, **settings)))
