"""Works results out again without saving them, and names every file that would come out different.

The paper and the page read the results files. Those are only as good as the runs below them, and
anyone could edit one by hand. So the proof of STOP 3 makes every report again from the raw runs,
compares two sets of runs that share some bots, and lets the solver repeat a few random starts.

Usage: ./run python scripts/made_again.py    (about two minutes)
"""

import contextlib
import io
import json
import math
import sys
from collections.abc import Iterable, Sequence
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from pathlib import Path

from overthink import last_call, more_starts
from overthink.guesses import NEW_DECKS
from overthink.last_call import Losses
from overthink.new_decks import RUNS as NEW_RUNS
from overthink.runs import RUNS, Run, load_curves
from overthink.tables import RESULTS

ROOT = Path(__file__).resolve().parent.parent
CORES = 4
CLOSE = 1e-7  # files keep ten digits
# Every report that the paper, the page, README.md or EXPLAIN.md takes a number from. With the
# words for the command line that make a script read its saved runs instead of running anything.
REPORTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("locked_games", ()),
    ("side_questions", ()),
    ("answers", ()),
    ("more_starts_report", ()),
    ("score_guesses", ()),
    ("strengths", ()),
    ("patterns", ()),
    ("two_sliders", ()),
    ("training_kinds", ()),
    ("thinking_kinds", ()),
    ("last_call", ("report",)),
    ("strong_last_call", ("report",)),
    ("one_hand", ()),
    ("summary", ()),
)

Task = tuple[str, int, int]  # which runs, which deck and which random start


def same(one: object, other: object) -> bool:
    """Whether two contents are equal, but for the last digits of their numbers."""
    if isinstance(one, float) and isinstance(other, float):
        return math.isclose(one, other, rel_tol=CLOSE)
    if isinstance(one, dict) and isinstance(other, dict):
        return one.keys() == other.keys() and all(same(one[key], other[key]) for key in one)
    if isinstance(one, list) and isinstance(other, list):
        return len(one) == len(other) and all(map(same, one, other))
    return type(one) is type(other) and one == other


def differences(task: tuple[str, tuple[str, ...]]) -> list[str]:
    """Runs one report script without saving, and names the files that are not what it gives."""
    script, words = task
    module, wrong, made = import_module(f"scripts.{script}"), [], []

    def compare(name: str, content: object, parts: Sequence[str]) -> str:
        made.append(name)
        saved = json.loads((RESULTS / f"{name}.json").read_text())
        if not same(json.loads(json.dumps(content, allow_nan=False)), saved):
            wrong.append(f"{name}.json")
        if "\n\n".join(parts) + "\n" != (RESULTS / f"{name}.md").read_text():
            wrong.append(f"{name}.md")
        return ""

    module.save = compare  # type: ignore[attr-defined]
    sys.argv = [script, *words]
    with contextlib.redirect_stdout(io.StringIO()):
        module.main()
    return wrong if made else [f"{script} made no report"]


def differ(found: Iterable[float], saved: Iterable[float]) -> bool:
    pairs = zip(found, saved, strict=True)
    return any(not math.isclose(one, other, rel_tol=CLOSE) for one, other in pairs)


def saved_calls() -> dict[int, list[Losses]]:
    content = json.loads((RESULTS / "last_call.json").read_text())
    return {
        int(ranks): [Losses(*start) for start in runs] for ranks, runs in content["runs"].items()
    }


def runs_that_disagree() -> list[str]:
    """Decks where the runs behind guess (d) and the runs behind guesses (a) to (c) differ. A bot
    that keeps no trained answer is in both."""
    wrong = []
    for ranks, starts in saved_calls().items():
        runs = ROOT / (NEW_RUNS if ranks in NEW_DECKS else RUNS)
        curves = load_curves(runs, Run(f"leduc-{ranks}", "full", "simple"), "every_move")
        for start, one in zip(starts, curves, strict=True):
            levels = [one.levels.index(level) for level in last_call.LEVELS]
            budgets = [one.budgets.index(steps) for steps in last_call.STEPS]
            thinking = [one.thinking[level][steps] for level in levels for steps in budgets]
            if differ(sum(start.thinking["nowhere"], []), thinking) or differ(  # type: ignore[arg-type]
                start.trained, [one.trained[level] for level in levels]
            ):
                wrong.append(f"leduc-{ranks}")
                break
    return wrong


def start_differs(task: Task) -> str | None:
    """Lets the solver repeat one random start. The deck's name if the saved losses are others."""
    which, ranks, seed = task
    if which == "last_call":
        found, saved = last_call.run_start(ranks, seed), saved_calls()[ranks][seed - 1]
        pairs = [(found.trained, saved.trained)]
        pairs += [(sum(found.thinking[k], []), sum(saved.thinking[k], [])) for k in last_call.KEPT]
    else:
        path = more_starts.deck_path(ROOT / more_starts.FOLDER, ranks)
        content, place = json.loads(path.read_text()), seed - more_starts.SEEDS[0]
        start = more_starts.run_start(ranks, seed, content["levels"])
        pairs = [
            (start.trained, content["loss_trained"][place]),
            (start.thinking, content["loss_thinking"][place]),
        ]
    return f"{which} leduc-{ranks}" if any(differ(*pair) for pair in pairs) else None


def repeats() -> list[Task]:
    """One random start of every new deck for each of the two sets of runs, another one each."""
    first = more_starts.SEEDS[0]
    return [
        *(("last_call", ranks, 1 + place) for place, ranks in enumerate(NEW_DECKS)),
        *(("more_starts", ranks, first + place) for place, ranks in enumerate(NEW_DECKS)),
    ]


def all_reports() -> list[str]:
    with ProcessPoolExecutor(CORES) as pool:
        return sum(pool.map(differences, REPORTS), [])


def all_repeats() -> list[str]:
    with ProcessPoolExecutor(CORES) as pool:
        return [found for found in pool.map(start_differs, repeats()) if found]


def main() -> int:
    wrong = [*all_reports(), *runs_that_disagree(), *all_repeats()]
    print(f"different: {', '.join(wrong)}" if wrong else "everything comes out as it was saved")
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
