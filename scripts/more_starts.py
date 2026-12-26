"""Where does thinking once stop helping? Measured again with 200 new random starts.

Twenty starts are too few for this number. These runs change none of the nine answers, which stay
as the plan scored them. They show how sure one of them is.

Usage: ./run python scripts/more_starts.py 10 13 16 20    runs these Leduc decks, on 4 cores
Stopping it is safe: it carries on where it was. Writes results/more_starts/leduc-<ranks>.json.
"""

import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from overthink.fast import built_version
from overthink.more_starts import FOLDER, SEEDS, run_and_keep, save_deck

ROOT = Path(__file__).resolve().parent.parent
MAX_CORES = 4
CORES = min(MAX_CORES, int(os.environ.get("CORES", MAX_CORES)))


def run_decks(decks: list[int]) -> None:
    levels = json.loads((ROOT / "plan.json").read_text())["training"]["full"]["levels"]
    pieces, began = ROOT / ".cache" / "more_starts" / built_version(), time.perf_counter()
    with ProcessPoolExecutor(CORES) as pool:
        for ranks in decks:
            jobs = [pool.submit(run_and_keep, pieces, ranks, seed, levels) for seed in SEEDS]
            starts = sorted(job.result() for job in as_completed(jobs))
            path = save_deck(ROOT / FOLDER, ranks, starts, levels)
            took = time.perf_counter() - began
            print(f"[{took:6.0f}s] saved {path.relative_to(ROOT)}", flush=True)


def main() -> int:
    words = sys.argv[1:]
    if not words or not all(word.isdigit() for word in words):
        print(__doc__)
        return 2
    run_decks([int(word) for word in words])
    return 0


if __name__ == "__main__":
    sys.exit(main())
