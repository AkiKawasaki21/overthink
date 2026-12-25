"""The six tests in PLAN.md, as code.

Answers are always worked out afresh from the results files, never typed in. All six use
full training passes and simple thinking with a fixed 1,024 steps, unless they say otherwise.
"""

import json
import re
from collections.abc import Callable, Iterable, Mapping
from functools import cache
from pathlib import Path
from typing import NamedTuple

from overthink.intervals import Interval
from overthink.measures import (
    LONG_BUDGET,
    Curves,
    Read,
    average,
    crossings_of,
    growth,
    measured,
    stopping_level,
    stopping_loss,
    strong_ratio,
    weak_hands,
    weak_worth,
    weak_worth_or_limit,
)
from overthink.runs import Run, load_curves

BUDGET = 1024
MIN_WORTH = 1.25  # question 1: a weak bot must gain at least this much training
MIN_HARM = 1.10  # question 3: a strong bot must lose at least 10% more
MAX_SAFE = 1.05  # question 5: a safer kind may cost a strong bot at most 5%
CLOSE = 1.25  # question 6: a prediction must be within this factor
SIZES_FOR_A_TREND = 3
SAFER = ("resolving", "max_margin")
TIMINGS = ("once", "every_move")
TARGET, LONG_JUMP_FROM = ("leduc", 20), ("leduc", 8)

YES, NO, NOT_REACHED = "yes", "no", "not reached"

# family, size, kind of thinking, timing -> one Curves per seed
Source = Callable[[str, int, str, str], list[Curves]]


class Verdict(NamedTuple):
    """The answer to one question, with the numbers behind it."""

    answer: str
    evidence: dict


class Question(NamedTuple):
    """One of the questions about the open games."""

    words: str
    judge: Callable[[Mapping, Source, str], Verdict]


def combine(answers: Iterable[str]) -> str:
    """Yes only if everything is yes. One clear no settles it."""
    found = set(answers)
    if NO in found:
        return NO
    return YES if found == {YES} else NOT_REACHED


def _judge(found: Interval | None, passes: Callable[[Interval], bool]) -> str:
    if found is None:
        return NOT_REACHED
    return YES if passes(found) else NO


def _every_size(plan, source, timing, thinking, read, passes) -> tuple[list[str], dict]:
    """Judge one measure in every scored game."""
    answers, evidence = [], {}
    for family, setup in plan["games"].items():
        for size in setup["scored"]:
            found = measured(source(family, size, thinking, timing), read)
            answers.append(_judge(found, passes))
            evidence[f"{family}-{size}"] = found
    return answers, evidence


def _every_trend(
    plan: Mapping,
    source: Source,
    timing: str,
    read: Read,
    describe: Callable[[list[Curves]], object],
) -> Verdict:
    """Yes if a measure falls with size, in every family with enough sizes to tell."""
    answers: list[str] = []
    evidence: dict[str, object] = {}
    for family, setup in plan["games"].items():
        if len(setup["scored"]) < SIZES_FOR_A_TREND:
            continue
        sizes = [source(family, size, "simple", timing) for size in setup["scored"]]
        found = growth(sizes, [seeds[0].positions_per_level for seeds in sizes], read)
        answers.append(_judge(found, lambda trend: trend.high < 1))
        evidence[f"{family}, change per tenfold bigger game"] = found
        for size, seeds in zip(setup["scored"], sizes, strict=True):
            evidence[f"{family}-{size}"] = describe(seeds)
    return Verdict(combine(answers), evidence)


def is_thinking_worth_it(plan: Mapping, source: Source, timing: str) -> Verdict:
    """Question 1: worth for a weak bot is above 1.25 in every scored game."""
    read = weak_worth_or_limit(BUDGET)
    answers, evidence = _every_size(
        plan, source, timing, "simple", read, lambda found: found.low > MIN_WORTH
    )
    return Verdict(combine(answers), evidence)


def does_worth_shrink(plan: Mapping, source: Source, timing: str) -> Verdict:
    """Question 2: worth falls as the game grows."""
    read = weak_worth(BUDGET)
    return _every_trend(plan, source, timing, read, lambda seeds: measured(seeds, read))


def does_thinking_backfire(plan: Mapping, source: Source, timing: str) -> Verdict:
    """Question 3: strong bots lose over 10% more, after normal and after long thinking."""
    answers, evidence = [], {}
    for budget in (BUDGET, LONG_BUDGET):
        some, numbers = _every_size(
            plan, source, timing, "simple", strong_ratio(budget), lambda found: found.low > MIN_HARM
        )
        answers += some
        evidence[f"{budget} steps"] = numbers
    return Verdict(combine(answers), evidence)


def does_the_backfire_point_move(plan: Mapping, source: Source, timing: str) -> Verdict:
    """Question 4: in bigger games a bot can get stronger before thinking starts to hurt."""

    def describe(seeds: list[Curves]) -> dict:
        return {
            "stopping loss": measured(seeds, stopping_loss(BUDGET)),
            "stopping point": measured(seeds, stopping_level(BUDGET)),
            "crossings": crossings_of(average(seeds), BUDGET),
        }

    return _every_trend(plan, source, timing, stopping_loss(BUDGET), describe)


def do_safer_kinds_fix_it(plan: Mapping, source: Source, timing: str) -> Verdict:
    """Question 5: resolving and max-margin cost the same strong bots at most 5%."""
    answers, evidence = [], {}
    for kind in SAFER:
        some, numbers = _every_size(
            plan, source, timing, kind, strong_ratio(BUDGET), lambda found: found.high < MAX_SAFE
        )
        answers += some
        evidence[kind] = {"answer": combine(some), **numbers}
    return Verdict(combine(answers), evidence)


QUESTIONS = {
    "1": Question("Is thinking worth extra training for weak bots?", is_thinking_worth_it),
    "2": Question("Does that worth shrink as the game grows?", does_worth_shrink),
    "3": Question("Does simple thinking backfire for strong bots?", does_thinking_backfire),
    "4": Question("Does the backfire point move as the game grows?", does_the_backfire_point_move),
    "5": Question("Do the safer kinds fix it?", do_safer_kinds_fix_it),
}
RULE_QUESTION = "Does a simple rule predict the locked game?"


def three_numbers(seeds: list[Curves]) -> dict[str, float | None]:
    """What the rule must predict for one game, read off the typical curve.

    None means the number does not exist there, for example because thinking never pays.
    """
    typical = average(seeds)
    return {
        "stopping_point": stopping_level(BUDGET)(typical),
        "worth": weak_worth(BUDGET)(typical),
        "break_even_hands": weak_hands(typical) or None,
    }


def _check_guess(guess: Mapping) -> None:
    """A prediction names each number, or says with null that it does not exist."""
    for numbers in (guess["all_sizes"], guess["small_sizes"]):
        for name, value in numbers.items():
            if value is not None and not value > 0:
                raise ValueError(f"the prediction for {name} must be above zero or null")


def _off(guess: float, truth: float) -> float:
    """How many times too high or too low a guess is. 1 is perfect."""
    return max(guess / truth, truth / guess)


def _is_right(
    real: float | None, copied: float | None, rule: float | None, long_jump: float | None
) -> bool:
    """Whether the rule got one number right, and could have learned it from small decks.

    A number that hardly changes from 8 to 20 ranks cannot be beaten by much, so there the
    long-jump prediction only has to be close. If a number does not exist, for example
    because thinking never pays for itself, the rule must have said so.
    """
    if real is None or rule is None or long_jump is None:
        return real is None and rule is None and long_jump is None
    copy_off = _off(copied, real) if copied is not None else 1.0
    jump_off = _off(long_jump, real)
    learned = jump_off < copy_off if copy_off > CLOSE else jump_off <= CLOSE
    return _off(rule, real) <= CLOSE and learned


def rule_predicts(source: Source, timing: str, prediction: Mapping) -> Verdict:
    """Question 6: the rule is close, and beats copying over the long jump from 8 ranks."""
    truth = three_numbers(source(*TARGET, "simple", timing))
    copied = three_numbers(source(*LONG_JUMP_FROM, "simple", timing))
    guess = prediction["{}-{}".format(*TARGET)][timing]
    _check_guess(guess)
    right = [
        _is_right(real, copied[name], guess["all_sizes"][name], guess["small_sizes"][name])
        for name, real in truth.items()
    ]
    evidence = {"truth": truth, "predicted": guess, "copied from 8 ranks": copied}
    return Verdict(YES if all(right) else NO, evidence)


def read_prediction(text: str) -> dict:
    """The numbers in PREDICTION.md, which holds them in one block of JSON."""
    block = re.search(r"```json\n(.*?)\n```", text, re.DOTALL)
    if not block:
        raise ValueError("PREDICTION.md has no block of numbers")
    return json.loads(block.group(1))


def all_answers(plan: Mapping, runs: Path, prediction: str) -> dict[str, dict[str, Verdict]]:
    """Every question, answered for thinking once and for thinking before every move."""

    @cache
    def source(family: str, size: int, thinking: str, timing: str) -> list[Curves]:
        return load_curves(runs, Run(f"{family}-{size}", "full", thinking), timing)

    numbers = read_prediction(prediction)
    found = {
        key: {timing: question.judge(plan, source, timing) for timing in TIMINGS}
        for key, question in QUESTIONS.items()
    }
    return {**found, "6": {timing: rule_predicts(source, timing, numbers) for timing in TIMINGS}}
