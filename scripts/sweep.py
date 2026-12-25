"""Runs every experiment that plan.json promises, on at most 4 cores.

Usage: ./run python scripts/sweep.py open               every open game, all kinds of training
       ./run python scripts/sweep.py open full          only one kind of training
       ./run python scripts/sweep.py open full leduc-3  only one game
       ./run python scripts/sweep.py locked             the locked games, once they may open
       CORES=3 ./run python scripts/sweep.py open       leaves a core for other work
Stopping it is safe: it carries on where it was. Writes results/runs/<game>/<training>-<kind>.json.
"""

import json
import os
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from overthink.fast import built_version
from overthink.runs import RUNS
from overthink.sweep import (
    Group,
    Sweep,
    check_settings,
    groups,
    join,
    long_places,
    seeds_of,
    think_and_save,
    train_and_save,
)

ROOT = Path(__file__).resolve().parent.parent
MAX_CORES = 4
CORES = min(MAX_CORES, int(os.environ.get("CORES", MAX_CORES)))


def say(words: str, began: float) -> None:
    print(f"[{time.perf_counter() - began:6.0f}s] {words}", flush=True)


def train_all(pool: ProcessPoolExecutor, sweep: Sweep, wanted: list[Group], began: float) -> None:
    jobs = {
        pool.submit(train_and_save, sweep, group, seed): group
        for group in wanted
        for seed in seeds_of(sweep.plan, group.training)
    }
    left = Counter(jobs.values())
    for job in as_completed(jobs):
        job.result()
        group = jobs[job]
        left[group] -= 1
        if not left[group]:
            say(f"trained {group.game} ({group.training})", began)


def think_all(pool: ProcessPoolExecutor, sweep: Sweep, wanted: list[Group], began: float) -> None:
    version = built_version()
    jobs = {}
    for group in wanted:
        long = long_places(sweep, group)
        for kind in sweep.plan["thinking"]:
            path = sweep.runs / group.game / f"{group.training}-{kind}.json"
            if path.exists() and json.loads(path.read_text())["solver"] == version:
                continue
            for seed in seeds_of(sweep.plan, group.training):
                jobs[pool.submit(think_and_save, sweep, group, seed, kind, long)] = (group, kind)
    left = Counter(jobs.values())
    for job in as_completed(jobs):
        job.result()
        group, kind = jobs[job]
        left[group, kind] -= 1
        if not left[group, kind]:
            say(f"saved {join(sweep, group, kind).relative_to(ROOT)}", began)


def main() -> int:
    words = sys.argv[1:]
    if not words or words[0] not in ("open", "locked"):
        print(__doc__)
        return 2
    plan = json.loads((ROOT / "plan.json").read_text())
    sweep = Sweep(plan, ROOT / ".cache" / "sweep" / built_version(), ROOT / RUNS)
    chosen = [
        group
        for group in groups(plan, words[0])
        if (len(words) < 2 or group.training == words[1])
        and (len(words) < 3 or group.game in words[2:])
    ]
    began = time.perf_counter()
    check_settings(sweep)
    say(f"solver {built_version()}, {len(chosen)} groups", began)
    with ProcessPoolExecutor(CORES) as pool:
        for training in plan["training"]:
            wanted = [group for group in chosen if group.training == training]
            train_all(pool, sweep, wanted, began)
            think_all(pool, sweep, wanted, began)
    say("done", began)
    return 0


if __name__ == "__main__":
    sys.exit(main())
