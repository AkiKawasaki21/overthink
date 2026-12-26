"""Measures and tables for the reports that are not scored.

Averaging the seeds is the slow part, and every interval needs it again for each seed left out.
A `Group` does each average once and shares it between all its measures.
"""

import json
import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from functools import cache
from pathlib import Path

from overthink.intervals import Interval, interval, on_log_scale
from overthink.locks import ROOT
from overthink.measures import (
    LONG_BUDGET,
    STRONG_SHARE,
    WEAK_SHARE,
    Curves,
    NotReachedError,
    Read,
    average,
    bot_at,
    crossings_of,
    only_a_lower_limit,
    stop,
    stopping_level,
    strong_ratio,
    weak_hands,
    worth,
    worth_at,
    worth_or_limit_at,
)
from overthink.runs import Run, load_curves

RESULTS = ROOT / "results"
BUDGET = 1024
WAYS = {"once": "once", "every_move": "every move"}  # timings, as reports write them
KINDS = {  # kinds of thinking, as reports write them
    "simple": "simple",
    "resolving": "resolving",
    "max_margin": "max-margin",
    "resolving_with_prior": "resolving with prior",
    "one_step": "one-step",
}
GAMES = {
    "leduc": ("Leduc", "ranks"),
    "liars_dice": ("Liar's Dice", "sides"),
    "goofspiel": ("Goofspiel", "cards"),
}
SHOWN_DIGITS, MOST_DECIMALS = 3, 6
NOT_REACHED = "not reached"
NEVER_THIS_STRONG = "never this strong"
STRONGER_FROM_THE_START = "stronger from the start"
NEVER_PAYS = "never pays"
ALWAYS_HELPED = "always helped"
HURT_FROM_THE_START = "hurt from the start"
UNSURE = "not in every sample"  # exists, but not with every single seed left out
SHAKY = " †"  # marks a stopping point where the raw ratio crosses 1 more than once


class Group:
    """One results file and timing: every seed, and their averages."""

    def __init__(self, seeds: Sequence[Curves]) -> None:
        self.seeds = seeds
        self._averages: dict[tuple[int, ...], Curves] = {}

    def average_of(self, chosen: Iterable[int]) -> Curves:
        """The typical curve of some seeds."""
        key = tuple(chosen)
        if key not in self._averages:
            self._averages[key] = average([self.seeds[seed] for seed in key])
        return self._averages[key]

    @property
    def typical(self) -> Curves:
        return self.average_of(range(len(self.seeds)))


@cache
def load_group(runs: Path, run: Run, timing: str) -> Group:
    """Read one results file, once."""
    return Group(load_curves(runs, run, timing))


def compared(
    groups: Sequence[Group],
    read: Callable[[Sequence[Curves]], float | None],
    above_zero: bool = True,
) -> Interval | None:
    """A number read off the typical curves of groups with the very same bots.

    The 95% interval leaves out one seed at a time, in every group at once. Numbers above zero
    get theirs on a log scale. None if the number does not exist, or exists only thanks to a
    single seed.
    """
    bots = [[curves.trained for curves in group.seeds] for group in groups]
    if any(others != bots[0] for others in bots):
        raise ValueError("only groups with the very same trained bots can be compared")

    def of(chosen: Sequence[int]) -> float:
        value = read([group.average_of(chosen) for group in groups])
        if value is None or (above_zero and value <= 0):
            raise NotReachedError
        return math.log(value) if above_zero else value

    try:
        found = interval(range(len(bots[0])), of)
    except NotReachedError:
        return None
    return on_log_scale(found) if above_zero else found


def measure(group: Group, read: Read) -> Interval | None:
    """One of the plan's measures for one group. The same as `measured`, but faster."""
    return compared([group], lambda curves: read(curves[0]))


def loss_with_thinking(strength: float, budget: int) -> Read:
    """The loss of a thinking bot of one strength."""

    def read(curves: Curves) -> float | None:
        bot = bot_at(curves, strength)
        return bot.thinking.get(budget) if bot else None

    return read


def share_kept(simple: Group, safe: Group, budget: int = BUDGET) -> Interval | None:
    """How much of the extra training that simple thinking is worth a safe kind keeps.

    For weak bots. Zero or less if the safe kind is worth no extra training. None if simple
    thinking is not worth any.
    """
    read = worth_at(WEAK_SHARE, budget)

    def kept(curves: Sequence[Curves]) -> float | None:
        whole, part = (read(one) for one in curves)
        if whole is None or part is None or whole <= 1:
            return None
        return (part - 1) / (whole - 1)

    return compared([simple, safe], kept, above_zero=False)


def best_stored_value(cost_of_all_plans: Callable[[int], float]) -> Read:
    """For a weak bot that remembers every plan it ever makes and so pays only once: the extra
    training that thinking is worth, divided by the cost of all plans. Above 1, thinking is the
    cheaper choice. At the budget that looks best."""

    def read(curves: Curves) -> float | None:
        bot = bot_at(curves, WEAK_SHARE)
        if bot is None:
            return None
        values = [0.0]
        for budget in bot.thinking:
            times = worth(curves, bot, budget)
            if times is not None and budget < LONG_BUDGET:
                extra = (times - 1) * bot.training * curves.positions_per_level
                values.append(extra / cost_of_all_plans(budget))
        return max(values)

    return read


def why_missing(group: Group, strength: float) -> str:
    """Why there is no number for the bot of one strength."""
    curves = group.typical
    if bot_at(curves, strength):
        return UNSURE
    early = curves.trained[0] < strength * curves.random_play_loss
    return STRONGER_FROM_THE_START if early else NEVER_THIS_STRONG


def show_worth(group: Group, strength: float = WEAK_SHARE, budget: int = BUDGET) -> str:
    """Worth, or the limit we can prove if it is off the training curve."""
    found, curves = measure(group, worth_at(strength, budget)), group.typical
    if found:
        return show(found)
    limit = worth_or_limit_at(strength, budget)(curves)
    if limit is None or worth_at(strength, budget)(curves) is not None:
        return why_missing(group, strength)
    side = "over" if only_a_lower_limit(curves, strength, budget) else "under"
    return f"{side} {number(limit)}"


def show_ratio(group: Group, budget: int = BUDGET) -> str:
    """Loss with thinking divided by loss without it, for the strong bot."""
    found = measure(group, strong_ratio(budget))
    return show(found) if found else why_missing(group, STRONG_SHARE)


def show_hands(group: Group) -> str:
    """Break-even hands for the weak bot, or why there are none."""
    found, bot = measure(group, weak_hands), bot_at(group.typical, WEAK_SHARE)
    if found or bot is None:
        return show(found)
    return UNSURE if weak_hands(group.typical) else NEVER_PAYS


def show_stop(group: Group, budget: int = BUDGET) -> str:
    """The training after which thinking stops helping, or what happened instead."""
    found, seen = measure(group, stopping_level(budget)), stop(group.typical, budget)
    if found:
        return show(found) + (SHAKY if crossings_of(group.typical, budget) > 1 else "")
    if seen is None:
        return ALWAYS_HELPED
    return HURT_FROM_THE_START if seen.hurt_from_the_start else UNSURE


def open_games(plan: Mapping, scored: bool = False) -> list[str]:
    """The open games, or only those that the tests are scored on."""
    which = "scored" if scored else "open"
    return [f"{family}-{size}" for family, sizes in plan["games"].items() for size in sizes[which]]


def every_game(plan: Mapping) -> list[str]:
    """Every game in the plan. In each family the locked one comes after the open ones."""
    return [
        f"{family}-{size}"
        for family, sizes in plan["games"].items()
        for size in (*sizes["open"], *sizes["locked"])
    ]


def game_words(folder: str, plan: Mapping | None = None) -> str:
    """`leduc-4` as "Leduc, 4 ranks". Given the plan, it also marks scored and locked games."""
    family, size = folder.rsplit("-", 1)
    name, unit = GAMES[family]
    mark = ""
    if plan and folder in open_games(plan, scored=True):
        mark = " *"
    elif plan and folder not in open_games(plan):
        mark = " (locked)"
    return f"{name}, {size} {unit}{mark}"


def number(value: float) -> str:
    """Three digits that matter, never as a power of ten."""
    if value == 0:
        return "0"
    decimals = SHOWN_DIGITS - 1 - math.floor(math.log10(abs(value)))
    return f"{value:,.{min(max(decimals, 0), MOST_DECIMALS)}f}"


def show(value: Interval | float | None) -> str:
    """A number, with its 95% interval if it has one."""
    if value is None:
        return NOT_REACHED
    if isinstance(value, Interval):
        return f"{number(value.centre)} ({number(value.low)} to {number(value.high)})"
    return number(value)


def table(head: Sequence[str], rows: Iterable[Sequence[str]]) -> str:
    """A Markdown table."""
    lines = ["| " + " | ".join(head) + " |", "|---" * len(head) + "|"]
    return "\n".join(lines + ["| " + " | ".join(row) + " |" for row in rows])


def save(name: str, content: Mapping, parts: Sequence[str]) -> str:
    """Write one report as results/<name>.json (every number) and .md (in words). Returns the
    words."""
    text = "\n\n".join(parts) + "\n"
    (RESULTS / f"{name}.json").write_text(json.dumps(content, indent=1, allow_nan=False))
    (RESULTS / f"{name}.md").write_text(text)
    return text
