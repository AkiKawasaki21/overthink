"""The nine tests in PLAN.md, as code.

Answers are always worked out afresh from the results files, never typed in. All nine use
full training passes. Tests 1 to 4 and 6 are about simple thinking, tests 5 and 7 to 9 about
the safer kinds. The budget is a fixed 1,024 steps, unless a test says otherwise.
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
    STRONG_SHARE,
    WEAK_SHARE,
    Curves,
    Read,
    average,
    crossings_of,
    growth,
    measured,
    only_a_lower_limit,
    planning_again,
    stopping_level,
    stopping_loss,
    strong_ratio,
    weak_hands,
    weak_worth,
    worth_or_limit_at,
)
from overthink.runs import Run, load_curves

BUDGET = 1024
MIN_WORTH = 1.25  # question 1: a weak bot must gain at least this much training
MIN_HARM = 1.10  # question 3: a strong bot must lose at least 10% more
MAX_SAFE = 1.05  # question 5: a safer kind may cost a strong bot at most 5%
CLOSE = 1.25  # question 6: a prediction must be within this factor
MAX_AGAIN = 1.10  # question 8: planning again may cost at most 10%
SAFE_CLOSE = 1.10  # question 9: the safe rate must be predicted within this factor
RESOLVING = "resolving"  # the safe kind that questions 7 to 9 are about
# questions 7 and 8 look at these bots: strength, steps per plan, and the least worth
SAFE_BOTS = {"weak": (WEAK_SHARE, BUDGET, 1.10), "strong": (STRONG_SHARE, LONG_BUDGET, 1.0)}
SIZES_FOR_A_TREND = 3
SAFER = ("resolving", "max_margin")
TIMINGS = ("once", "every_move")
TARGET, LONG_JUMP_FROM = ("leduc", 20), ("leduc", 8)
RULE_NUMBERS = ("stopping_point", "worth", "break_even_hands")
FITS = ("all_sizes", "small_sizes")  # fitted on all open decks, or on 3 to 8 ranks only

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
    timings: tuple[str, ...] = TIMINGS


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


def _worth_in_every_game(
    plan: Mapping, source: Source, timing: str, thinking: str, bot: tuple[float, int, float]
) -> tuple[list[str], dict]:
    """Whether worth is above a mark in every scored game, for a bot of one strength.

    If thinking beats all our training, its worth is only known to be above a limit. That can
    prove a yes. If the limit is too low for that, nobody can tell.
    """
    strength, budget, least = bot
    answers: list[str] = []
    evidence: dict[str, object] = {}
    limits = []
    for family, setup in plan["games"].items():
        for size in setup["scored"]:
            seeds = source(family, size, thinking, timing)
            found = measured(seeds, worth_or_limit_at(strength, budget))
            answer = _judge(found, lambda worth: worth.low > least)
            if only_a_lower_limit(average(seeds), strength, budget):
                limits.append(f"{family}-{size}")
                answer = NOT_REACHED if answer == NO else answer
            answers.append(answer)
            evidence[f"{family}-{size}"] = found
    return answers, {**evidence, "only a lower limit": limits}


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
    bot = (WEAK_SHARE, BUDGET, MIN_WORTH)
    answers, evidence = _worth_in_every_game(plan, source, timing, "simple", bot)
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


def is_safe_thinking_worth_it(plan: Mapping, source: Source, timing: str) -> Verdict:
    """Question 7: resolving is worth over 1.10 for weak bots and over 1 for strong ones."""
    answers, evidence = [], {}
    for name, bot in SAFE_BOTS.items():
        some, numbers = _worth_in_every_game(plan, source, timing, RESOLVING, bot)
        answers += some
        evidence[f"{name} bots, {bot[1]} steps"] = numbers
    return Verdict(combine(answers), evidence)


def is_planning_again_harmless(plan: Mapping, source: Source, timing: str) -> Verdict:
    """Question 8: with resolving, planning before every move costs at most 10% more loss
    than planning once, for the bots of question 7."""
    answers, evidence = [], {}
    for name, (strength, budget, _least) in SAFE_BOTS.items():
        for family, setup in plan["games"].items():
            for size in setup["scored"]:
                once = source(family, size, RESOLVING, "once")
                again = source(family, size, RESOLVING, timing)
                found = planning_again(once, again, strength, budget)
                answers.append(_judge(found, lambda cost: cost.high <= MAX_AGAIN))
                evidence[f"{family}-{size}, {name} bots"] = found
    return Verdict(combine(answers), evidence)


QUESTIONS = {
    "1": Question("Is thinking worth extra training for weak bots?", is_thinking_worth_it),
    "2": Question("Does that worth shrink as the game grows?", does_worth_shrink),
    "3": Question("Does simple thinking backfire for strong bots?", does_thinking_backfire),
    "4": Question("Does the backfire point move as the game grows?", does_the_backfire_point_move),
    "5": Question("Do the safer kinds fix it?", do_safer_kinds_fix_it),
    "7": Question("Is safe thinking worth extra training?", is_safe_thinking_worth_it),
    "8": Question(
        "Is planning again harmless once it is safe?", is_planning_again_harmless, ("every_move",)
    ),
}
LOCKED_QUESTIONS = {
    "6": "Does a simple rule predict the locked game?",
    "9": "Does the safe rate hold in a bigger game?",
}


def three_numbers(seeds: list[Curves]) -> dict[str, float | None]:
    """What the rule must predict for one game, read off the typical curve.

    None means the number does not exist there, for example because thinking never pays.
    """
    typical = average(seeds)
    found = (stopping_level(BUDGET)(typical), weak_worth(BUDGET)(typical), weak_hands(typical))
    return {name: value or None for name, value in zip(RULE_NUMBERS, found, strict=True)}


def safe_rate(seeds: list[Curves]) -> float | None:
    """Worth of resolving for the weak bot, read off the typical curve."""
    return weak_worth(BUDGET)(average(seeds))


def _check_number(name: str, value: float | None) -> None:
    if value is not None and not value > 0:
        raise ValueError(f"the prediction for {name} must be above zero or null")


def _check_guess(guess: Mapping) -> None:
    """A prediction names each number, or says with null that it does not exist."""
    for fit in FITS:
        for name, value in guess[fit].items():
            _check_number(name, value)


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


def safe_rate_holds(source: Source, timing: str, prediction: Mapping) -> Verdict:
    """Question 9: resolving's worth for a weak bot with 20 ranks is as predicted, within 10%."""
    real = safe_rate(source(*TARGET, RESOLVING, timing))
    guess = prediction["{}-{}".format(*TARGET)][timing]["safe_worth"]
    _check_number("safe_worth", guess)
    if real is None or guess is None:
        right = real is None and guess is None
    else:
        right = _off(guess, real) <= SAFE_CLOSE
    return Verdict(YES if right else NO, {"truth": real, "predicted": guess})


def read_prediction(text: str) -> dict:
    """The numbers in PREDICTION.md, which holds them in one block of JSON."""
    block = re.search(r"```json\n(.*?)\n```", text, re.DOTALL)
    if not block:
        raise ValueError("PREDICTION.md has no block of numbers")
    return json.loads(block.group(1))


def check_prediction(numbers: Mapping, plan: Mapping) -> None:
    """Stop unless the prediction covers every locked game and every number the tests need."""
    for family, setup in plan["games"].items():
        for size in setup["locked"]:
            if not numbers.get(f"{family}-{size}"):
                raise ValueError(f"the prediction says nothing about {family}-{size}")
    for timing in TIMINGS:
        guess = numbers["{}-{}".format(*TARGET)][timing]
        for fit in FITS:
            if set(guess[fit]) != set(RULE_NUMBERS):
                raise ValueError(f"the prediction ({timing}, {fit}) needs {sorted(RULE_NUMBERS)}")
        _check_guess(guess)
        _check_number("safe_worth", guess["safe_worth"])


def _source(runs: Path) -> Source:
    """Reads results files, each only once."""

    @cache
    def source(family: str, size: int, thinking: str, timing: str) -> list[Curves]:
        return load_curves(runs, Run(f"{family}-{size}", "full", thinking), timing)

    return source


def open_answers(plan: Mapping, runs: Path) -> dict[str, dict[str, Verdict]]:
    """The questions that open games can answer, for both ways of thinking."""
    source = _source(runs)
    return {
        key: {timing: question.judge(plan, source, timing) for timing in question.timings}
        for key, question in QUESTIONS.items()
    }


def all_answers(plan: Mapping, runs: Path, prediction: str) -> dict[str, dict[str, Verdict]]:
    """Every question, once the locked games have been run."""
    source, numbers = _source(runs), read_prediction(prediction)
    check_prediction(numbers, plan)
    found = {
        **open_answers(plan, runs),
        "6": {timing: rule_predicts(source, timing, numbers) for timing in TIMINGS},
        "9": {timing: safe_rate_holds(source, timing, numbers) for timing in TIMINGS},
    }
    return dict(sorted(found.items()))
