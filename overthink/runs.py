"""The results files the plan promises: what must exist, what must be inside, how to read it.

One file per game, kind of training and kind of thinking. Losses are nested lists,
[seed][level] without thinking and [seed][level][budget] with it, once per timing.
Seed 0 is the even start of the quick test. It is kept, but never averaged. The one-step
update also has an exact version, without a budget: [seed][level] under "exact".
"""

import json
import math
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

from overthink.measures import STRONG_SHARE, Curves, average, bot_at

RUNS = Path("results/runs")
EVEN_START = 0
BELOW_ZERO = -1e-9  # a loss can only be negative by rounding
FULL, ONE_STEP = "full", "one_step"


class Run(NamedTuple):
    """One results file the plan promises."""

    folder: str
    training: str
    thinking: str

    @property
    def path(self) -> Path:
        return Path(self.folder) / f"{self.training}-{self.thinking}.json"


def expected_runs(plan: Mapping, status: str) -> list[Run]:
    """Every results file promised for `open` or `locked` games."""
    return [
        Run(f"{family}-{size}", training, thinking)
        for training, setup in plan["training"].items()
        for family, sizes in setup["sizes"].items()
        for size in sizes
        if size in plan["games"][family][status]
        for thinking in plan["thinking"]
    ]


def read_curves(content: Mapping, timing: str) -> list[Curves]:
    """One `Curves` per seed that counts, for `once` or `every_move`."""
    table = content["timings"][timing]
    rows = zip(content["seeds"], content["loss_trained"], table["loss"], strict=True)
    costs = table["positions_per_hand"]
    return [
        Curves(
            levels=tuple(content["levels"]),
            budgets=tuple(content["budgets"]),
            random_play_loss=content["random_play_loss"],
            trained=tuple(trained),
            thinking=tuple(tuple(row) for row in thinking),
            positions_per_level=content["positions_per_level"],
            positions_per_hand=tuple(tuple(row) for row in cost),
        )
        for (seed, trained, thinking), cost in zip(rows, costs, strict=True)
        if seed != EVEN_START
    ]


def load_curves(runs: Path, run: Run, timing: str) -> list[Curves]:
    """Read one results file."""
    return read_curves(json.loads((runs / run.path).read_text()), timing)


def _numbers(value) -> Iterable:
    if isinstance(value, list):
        for item in value:
            yield from _numbers(item)
    else:
        yield value


def _has_shape(value, shape: Sequence[int]) -> bool:
    """Whether nested lists have exactly these lengths."""
    if not shape:
        return not isinstance(value, list)
    if not isinstance(value, list) or len(value) != shape[0]:
        return False
    return all(_has_shape(item, shape[1:]) for item in value)


def _rising(values: Sequence[float]) -> bool:
    return bool(values) and all(b > a for a, b in zip(values, values[1:], strict=False))


def _setup_problem(content: Mapping, run: Run, plan: Mapping) -> str | None:
    """Whether the file is about the right run and covers what the plan promised."""
    setup = plan["training"][run.training]
    named = Run(content["game"], content["training"], content["thinking"])
    if named != run:
        return f"holds results for {named.path}"
    seeds, levels = content["seeds"], content["levels"]
    if len(set(seeds)) != len(seeds) or len(set(seeds) - {EVEN_START}) < setup["seeds"]:
        return f"needs {setup['seeds']} different seeds besides {EVEN_START}"
    if run.training == FULL and EVEN_START not in seeds:
        return "misses the even start of the quick test"
    if content["budgets"] != [*plan["budgets"], plan["long_budget"]]:
        return "does not use the planned budgets"
    if not _rising(levels) or len(levels) < setup.get("min_levels", 1):
        return "has too few training levels, or they do not rise"
    if "levels" in setup and levels != setup["levels"]:
        return "does not use the planned training levels"
    if setup.get("levels_double") and any(
        b != 2 * a for a, b in zip(levels, levels[1:], strict=False)
    ):
        return "has training levels that do not double"
    if set(content["timings"]) != set(plan["thinking"][run.thinking]):
        return "does not cover the planned timings"
    if not content["solver"]:
        return "does not say which solver made it"
    return None


def _is_number(value, above: float) -> bool:
    return isinstance(value, (int, float)) and math.isfinite(value) and value > above


def _table_problem(table, shape: Sequence[int], above: float) -> str | None:
    """Whether every number is there. Only the long budget, which comes last, may have gaps."""
    if not _has_shape(table, shape):
        return "has rows or columns missing"
    rows = [row for seed in table for row in seed]
    if not all(_is_number(value, above) for row in rows for value in row[:-1]):
        return "has a gap or an impossible number"
    if not all(row[-1] is None or _is_number(row[-1], above) for row in rows):
        return "has an impossible number for the long budget"
    return None


def _training_problem(content: Mapping) -> str | None:
    """Whether the losses without thinking are complete, possible and from different seeds."""
    rows = content["loss_trained"]
    if not _has_shape(rows, (len(content["seeds"]), len(content["levels"]))):
        return "has rows or columns missing without thinking"
    if not all(_is_number(value, above=BELOW_ZERO) for value in _numbers(rows)):
        return "has an impossible loss without thinking"
    if len({tuple(row) for row in rows}) != len(rows):
        return "has the same training curve for two seeds"
    return None


def _exact_problem(content: Mapping) -> str | None:
    """Whether the exact version of the one-step update is complete."""
    exact, shape = content.get("exact", {}), (len(content["seeds"]), len(content["levels"]))
    for field, above in (("loss", BELOW_ZERO), ("positions_per_hand", 0.0)):
        table = exact.get(field)
        if not _has_shape(table, shape):
            return f"misses its exact version ({field})"
        if not all(_is_number(value, above) for value in _numbers(table)):
            return f"has an impossible number in its exact version ({field})"
    return None


def run_problem(content: Mapping, run: Run, plan: Mapping) -> str | None:
    """What is wrong with one results file, or None."""
    problem = _setup_problem(content, run, plan) or _training_problem(content)
    if not problem and run.thinking == ONE_STEP:
        problem = _exact_problem(content)
    if problem:
        return problem
    shape = (len(content["seeds"]), len(content["levels"]), len(content["budgets"]))
    for timing, table in content["timings"].items():
        problem = _table_problem(table["loss"], shape, above=BELOW_ZERO)
        problem = problem or _table_problem(table["positions_per_hand"], shape, above=0.0)
        if problem:
            return f"{problem} ({timing})"
        if _misses_long_budget(read_curves(content, timing), plan["long_budget"]):
            return f"misses the long budget for the strong bot ({timing})"
    return None


def _misses_long_budget(seeds: Sequence[Curves], budget: int) -> bool:
    """Whether a strong bot lacks its long run. Intervals leave out one seed at a time, and
    that can shift which training levels the strong bot sits between."""
    choices = [seeds, *([*seeds[:i], *seeds[i + 1 :]] for i in range(len(seeds)))]
    bots = [bot_at(average(chosen), STRONG_SHARE) for chosen in choices]
    return any(bot is not None and budget not in bot.thinking for bot in bots)
