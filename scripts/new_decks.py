"""Runs five new Leduc decks: 14, 15, 17, 18 and 19 ranks, on at most 4 cores.

It refuses until GUESSES.md is on GitHub. First the runs of the plan (full training, 20 random
starts, simple thinking and resolving), then 200 more starts for the training after which simple
thinking once stops helping.

Usage: ./run python scripts/new_decks.py
Stopping it is safe: it carries on where it was. Writes results/new_decks/runs and
results/more_starts.
"""

import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from overthink.guesses import NEW_DECKS
from overthink.new_decks import sweep_of, write_down_the_start
from overthink.sweep import check_settings, groups
from scripts.more_starts import run_decks
from scripts.sweep import CORES, say, think_all, train_all

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    if sys.argv[1:]:
        print(__doc__)
        return 2
    began = time.perf_counter()
    start = write_down_the_start()
    say(f"the guesses are on GitHub in {start['guesses_on_github_in'][:7]}", began)
    sweep = sweep_of(json.loads((ROOT / "plan.json").read_text()))
    check_settings(sweep)
    wanted = groups(sweep.plan, "open")
    with ProcessPoolExecutor(CORES) as pool:
        train_all(pool, sweep, wanted, began)
        think_all(pool, sweep, wanted, began)
    run_decks(list(NEW_DECKS))
    say("done", began)
    return 0


if __name__ == "__main__":
    sys.exit(main())
