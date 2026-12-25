"""How long should the locked games take? Worked out from the open ones, without running them.

The solver's work is counted in positions: every plan the bot could need, for every step. Counting
is allowed on locked games. The speed comes from the biggest open size of each game, with every core
busy, as in the real runs. A single job on an idle Mac runs about twice as fast.

Usage: ./run python scripts/locked_time.py    (about a minute)
Writes results/locked_time.json and results/locked_time.md.
"""

import json
import time
from collections.abc import Callable, Mapping
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from overthink.fast import NETWORK, ONE_STEP, SAMPLED, FastGame
from overthink.remember import cost_of_all_plans
from overthink.runs import ONE_STEP as ONE_STEP_KIND
from overthink.sweep import (
    WALKS_PER_PASS,
    Group,
    first_regrets,
    groups,
    levels_of,
    open_game,
    positions_per_level,
    seeds_of,
)
from overthink.tables import game_words, number, save, table

ROOT = Path(__file__).resolve().parent.parent
CORES = 4
LONG_LEVELS = 3  # training levels that also get the long budget, at most
TIMED_PASSES, TIMED_STEPS = 32, 256  # the shorter budgets are timed with it, as in the real runs
TIMED_POSITIONS = {"sampled": 2e7, "network": 2e6}
SECONDS_PER_HOUR = 3600
# core minutes for every full-training run on the open games: from the sweep's own log (3 cores for
# 2,507 seconds), and by this method
REALLY_TOOK, METHOD_SAYS = 125, 71
SLOWDOWN = REALLY_TOOK / METHOD_SAYS


def seconds(work: Callable[[], object]) -> float:
    """Processor time of this program alone."""
    begin = time.process_time()
    work()
    return time.process_time() - begin


def speeds(plan: Mapping, family: str, size: int) -> dict[str, float]:
    """Seconds per position, for training and for each kind of thinking."""
    game = open_game(family, size)
    start = first_regrets(game, 1)
    bot = game.train([TIMED_PASSES], start)[0]
    many, few = TIMED_POSITIONS["sampled"], TIMED_POSITIONS["network"]
    found = {
        "full": seconds(lambda: game.train([TIMED_PASSES], start))
        / (TIMED_PASSES * WALKS_PER_PASS * game.positions),
        "sampled": seconds(lambda: game.train_sampled(1, [many], SAMPLED)) / many,
        "network": seconds(lambda: game.train_network(1, [few], NETWORK)) / few,
    }
    budgets = [budget for budget in plan["budgets"] if budget <= TIMED_STEPS]
    for kind, timings in plan["thinking"].items():
        if kind == ONE_STEP_KIND:
            took = seconds(lambda: game.one_step(bot, plan["budgets"], ONE_STEP))
            found[kind] = took / game.positions
            continue
        took = work = 0.0
        for timing in timings:
            took += seconds(lambda k=kind, t=timing: game.think(bot, k, t, budgets))  # type: ignore[misc]
            work += cost_of_all_plans(family, size, kind, timing, TIMED_STEPS)
        found[kind] = took / work
    return found


def busy_speeds(plan: Mapping) -> dict[str, dict[str, float]]:
    """The average speeds of each game when all cores do the same work at once."""
    found = {}
    with ProcessPoolExecutor(CORES) as pool:
        for family, setup in plan["games"].items():
            size = max(setup["open"])
            jobs = [pool.submit(speeds, plan, family, size) for _ in range(CORES)]
            copies = [job.result() for job in jobs]
            found[family] = {name: sum(copy[name] for copy in copies) / CORES for name in copies[0]}
    return found


def hours(plan: Mapping, group: Group, speed: Mapping[str, float]) -> dict[str, float]:
    """Processor hours for training and thinking in one group."""
    game = FastGame(group.family, group.size)
    seeds, levels = len(seeds_of(plan, group.training)), levels_of(plan, group.training)
    training = seeds * levels[-1] * positions_per_level(game, group.training)
    long = LONG_LEVELS * plan["long_budget"] if group.training == "full" else 0
    steps = len(levels) * plan["budgets"][-1] + long  # for each seed
    thinking = seeds * len(levels) * game.positions * speed[ONE_STEP_KIND]
    for kind, timings in plan["thinking"].items():
        if kind != ONE_STEP_KIND:
            work = sum(cost_of_all_plans(*group[:2], kind, t, steps) for t in timings)
            thinking += seeds * work * speed[kind]
    return {
        "training": training * speed[group.training] / SECONDS_PER_HOUR,
        "thinking": thinking / SECONDS_PER_HOUR,
    }


def report(rows: Mapping[str, Mapping[str, float]]) -> list[str]:
    total = sum(sum(row.values()) for row in rows.values())
    cells = [
        [name, number(row["training"]), number(row["thinking"]), number(sum(row.values()))]
        for name, row in rows.items()
    ]
    return [
        "# How long should the locked games take?",
        "Made by `scripts/locked_time.py`, which counts the work of the locked games but does "
        "not run them. Speeds were measured on the biggest open size of each game, with all "
        f"{CORES} cores busy.",
        table(["Runs", "Training, core hours", "Thinking, core hours", "Together"], cells),
        f"**Between {total / CORES:.1f} and {total * SLOWDOWN / CORES:.1f} hours on {CORES} "
        f"cores.** The first number is for a cool Mac with nothing else to do. The full-training "
        f"runs on the open games took {REALLY_TOOK} core minutes, and this method says "
        f"{METHOD_SAYS}, because the Mac was warm and busy with other work. The second number "
        "supposes the same again.",
    ]


def main() -> None:
    plan = json.loads((ROOT / "plan.json").read_text())
    speed = busy_speeds(plan)
    rows = {
        f"{game_words(group.game)}, {group.training}": hours(plan, group, speed[group.family])
        for group in groups(plan, "locked")
    }
    content = {"seconds_per_position": speed, "core_hours": rows}
    print(save("locked_time", content, report(rows)))


if __name__ == "__main__":
    main()
