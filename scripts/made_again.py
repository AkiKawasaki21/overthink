"""Works results out again without saving them, and names every file that would come out different.

The paper and the page read the results files. Those are only as good as the runs below them, and
anyone could edit one by hand. So the proof of STOP 3 makes every report again from the raw runs,
compares sets of runs that share some bots, and lets the solver repeat some random starts. That no
raw value was edited after its run is checked with git, see `raw_never_edited` in stop_3.py.

Usage: ./run python scripts/made_again.py    (a few minutes)
"""

import contextlib
import io
import json
import math
import sys
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from pathlib import Path

from overthink import last_call, more_starts
from overthink.guesses import NEW_DECKS
from overthink.last_call import Losses
from overthink.leduc import make_leduc
from overthink.measures import Curves
from overthink.new_decks import RUNS as NEW_RUNS
from overthink.patterns import MANY_STEPS
from overthink.runs import EVEN_START, RUNS, Run, load_curves
from overthink.sweep import Group, levels_of, train
from overthink.tables import RESULTS
from scripts import in_step
from scripts import last_call_control as control
from scripts import last_call_strengths as by_strength
from scripts.bluffs import look_at

ROOT = Path(__file__).resolve().parent.parent
CORES = 4
CLOSE = 1e-7  # files keep ten digits
STARTS = 20  # random starts of the plan
SHIFT = 5  # how far the first repeated start moves from one set of runs to the next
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
    ("speeds", ()),
    ("two_sliders", ()),
    ("training_kinds", ()),
    ("thinking_kinds", ()),
    ("last_call", ("report",)),
    ("last_call_control", ("report",)),
    ("last_call_strengths", ("report",)),
    ("bluffs", ("report",)),
    ("why_early", ("report",)),
    ("other_training", ()),
    ("usual_start", ()),
    ("in_step", ("report",)),
    ("second_solver", ()),
    ("price", ()),
    ("one_hand", ()),
    ("summary", ()),
)

LOOKS = ("bluffs", "why_early")  # reports that look at single bots of the main runs

Task = tuple[str, int, int]  # which runs, which deck and which random start
Pairs = list[tuple[Iterable[float], Iterable[float | None]]]  # numbers found now, numbers saved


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


def differ(found: Iterable[float], saved: Iterable[float | None]) -> bool:
    """Whether a number is missing or not the same. Lists of different length are an error."""
    return any(
        other is None or not math.isclose(one, other, rel_tol=CLOSE)
        for one, other in zip(found, saved, strict=True)
    )


def saved_calls() -> dict[int, list[Losses]]:
    content = json.loads((RESULTS / "last_call.json").read_text())
    return {
        int(ranks): [Losses(*start) for start in runs] for ranks, runs in content["runs"].items()
    }


def main_curves(ranks: int, timing: str) -> list[Curves]:
    """Simple thinking in the main runs of one deck, for every random start."""
    runs = ROOT / (NEW_RUNS if ranks in NEW_DECKS else RUNS)
    return load_curves(runs, Run(f"leduc-{ranks}", "full", "simple"), timing)


def losses(
    curves: Iterable[Curves], levels: Sequence[int], budgets: Sequence[int]
) -> list[list[float | None]]:
    """For every start: the losses with thinking, level after level."""
    return [
        [
            one.thinking[one.levels.index(level)][one.budgets.index(steps)]
            for level in levels
            for steps in budgets
        ]
        for one in curves
    ]


def runs_that_disagree() -> list[str]:
    """Decks where the runs behind guess (d) and the runs behind guesses (a) to (c) differ. A bot
    that keeps no trained answer is in both."""
    wrong = []
    for ranks, starts in saved_calls().items():
        curves = main_curves(ranks, "every_move")
        thinking = losses(curves, last_call.LEVELS, last_call.STEPS)
        for start, one, main_run in zip(starts, curves, thinking, strict=True):
            trained = [one.trained[one.levels.index(level)] for level in last_call.LEVELS]
            if differ(sum(start.thinking["nowhere"], []), main_run) or differ(
                start.trained, trained
            ):
                wrong.append(f"last_call leduc-{ranks}")
                break
    return wrong


def controls_that_disagree() -> list[str]:
    """Decks where the control runs around the last fold or call differ from the main runs, or from
    the runs behind guess (d), where weak bots keep the same trained answer."""
    wrong, calls = [], saved_calls()
    place = last_call.STEPS.index(MANY_STEPS)
    for ranks, by_kind in control.read_saved().items():
        pairs: Pairs = []
        for kind, starts in by_kind.items():
            for way, timing in ((control.NESTED, "every_move"), (control.ONCE, "once")):
                known = losses(main_curves(ranks, timing), control.KINDS[kind].levels, [MANY_STEPS])
                pairs += zip([start[way] for start in starts], known, strict=True)
        for start, call in zip(by_kind["weak"], calls[ranks], strict=True):
            kept = [by_steps[place] for by_steps in call.thinking[last_call.LAST_CALL]]
            pairs.append((start[control.TRAINED_LAST], kept))
        if any(differ(*pair) for pair in pairs):
            wrong.append(f"{control.NAME} leduc-{ranks}")
    return wrong


def strengths_that_disagree() -> list[str]:
    """Decks where the runs with better bots differ from the main runs, for a bot that keeps no
    trained answer, or from the control runs with strong bots, for one that keeps its last fold or
    call. The control runs share only the levels with much training."""
    wrong, levels, controls = [], by_strength.MORE_LEVELS, control.read_saved()
    known = control.KINDS["strong"].levels
    shared = [level for level in levels if level in known]
    for ranks, starts in by_strength.read_saved().items():
        curves = main_curves(ranks, "every_move")
        pairs: Pairs = list(
            zip(
                [start[by_strength.EVERYWHERE] for start in starts],
                losses(curves, levels, [MANY_STEPS]),
                strict=True,
            )
        )
        for start, one, other in zip(starts, curves, controls[ranks]["strong"], strict=True):
            pairs.append((start["trained"], [one.trained[one.levels.index(n)] for n in levels]))
            kept, again = start[by_strength.LAST_CALL], other[control.TRAINED_LAST]
            pairs.append(
                (
                    [kept[levels.index(level)] for level in shared],
                    [again[known.index(level)] for level in shared],
                )
            )
        if any(differ(*pair) for pair in pairs):
            wrong.append(f"{by_strength.NAME} leduc-{ranks}")
    return wrong


def saved_looks(name: str) -> list[dict]:
    """The bots that results/bluffs.md or results/why_early.md looked at."""
    decks: list[dict] = json.loads((RESULTS / f"{name}.json").read_text())["decks"]
    return decks


def looks_that_disagree() -> list[str]:
    """Decks where those reports looked at other bots than the main runs."""
    wrong = []
    for name in LOOKS:
        for deck in saved_looks(name):
            curves = main_curves(deck["ranks"], "once")
            for bot, level in deck["passes"].items():
                found = [one["thinks"] for one in deck["bots"][bot]]
                trained = [one.trained[one.levels.index(level)] for one in curves]
                after = [row[0] for row in losses(curves, [level], [MANY_STEPS])]
                known = [a / b for a, b in zip(after, trained, strict=True) if a is not None]
                if differ(found, known):
                    wrong.append(f"{name} leduc-{deck['ranks']}")
                    break
    return wrong


def last_call_again(ranks: int, seed: int) -> Pairs:
    found, saved = last_call.run_start(ranks, seed), saved_calls()[ranks][seed - 1]
    thinking = [(sum(found.thinking[k], []), sum(saved.thinking[k], [])) for k in last_call.KEPT]
    return [(found.trained, saved.trained), *thinking]


def control_again(ranks: int, seed: int) -> Pairs:
    kind = sorted(control.KINDS)[seed % 2]
    again = control.run_start(ranks, seed, control.KINDS[kind].levels)
    kept = control.read_saved()[ranks][kind][seed - 1]
    return [(again[way], kept[way]) for way in again]


def strength_again(ranks: int, seed: int) -> Pairs:
    again, kept = by_strength.run_start(ranks, seed), by_strength.read_saved()[ranks][seed - 1]
    return [(again[name], kept[name]) for name in again]


def more_starts_again(ranks: int, seed: int) -> Pairs:
    path = more_starts.deck_path(ROOT / more_starts.FOLDER, ranks)
    content, place = json.loads(path.read_text()), seed - more_starts.SEEDS[0]
    start = more_starts.run_start(ranks, seed, content["levels"])
    return [
        (start.trained, content["loss_trained"][place]),
        (start.thinking, content["loss_thinking"][place]),
    ]


def look_again(ranks: int, seed: int) -> Pairs:
    """Both bots of one start, as results/bluffs.md and results/why_early.md looked at them."""
    name = "why_early" if ranks in NEW_DECKS else "bluffs"
    deck = next(deck for deck in saved_looks(name) if deck["ranks"] == ranks)
    plan = json.loads((ROOT / "plan.json").read_text())
    bots, levels = train(plan, Group("leduc", ranks, "full"), seed), levels_of(plan, "full")
    pairs: Pairs = []
    for bot, level in deck["passes"].items():
        found = look_at(make_leduc(ranks), bots.strategies[levels.index(level)])
        kept = deck["bots"][bot][seed - 1]
        pairs.append((found.values(), [kept[name] for name in found]))
    return pairs


def in_step_again(ranks: int, seed: int) -> Pairs:
    kept = in_step.read_saved()[ranks]
    again = in_step.run_start(ranks, seed)
    place = max(seed, 1) - 1  # the start without luck is the only one of its kind
    return [([loss], [kept[kind][place]]) for kind, loss in again.items()]


AGAIN: dict[str, Callable[[int, int], Pairs]] = {
    "last_call": last_call_again,
    control.NAME: control_again,
    by_strength.NAME: strength_again,
    "more_starts": more_starts_again,
    "bluffs or why_early": look_again,
    in_step.NAME: in_step_again,
}


def start_differs(task: Task) -> str | None:
    """Lets the solver repeat one random start. The deck's name if the saved losses are others."""
    which, ranks, seed = task
    return (
        f"{which} leduc-{ranks}" if any(differ(*pair) for pair in AGAIN[which](*task[1:])) else None
    )


def repeats() -> list[Task]:
    """One random start of every deck in each of six sets of runs. The start is another one for
    each deck, and for each set. And the usual start of every deck where it was run on its own."""
    decks = {
        "last_call": sorted(saved_calls()),
        control.NAME: sorted(control.read_saved()),
        by_strength.NAME: sorted(by_strength.read_saved()),
        "bluffs or why_early": [deck["ranks"] for name in LOOKS for deck in saved_looks(name)],
        in_step.NAME: sorted(in_step.read_saved()),
    }
    tasks = [
        (which, ranks, 1 + (SHIFT * set_place + place) % STARTS)
        for set_place, (which, sizes) in enumerate(decks.items())
        for place, ranks in enumerate(sizes)
    ]
    tasks += [(in_step.NAME, ranks, EVEN_START) for ranks in decks[in_step.NAME]]
    folder = ROOT / more_starts.FOLDER
    sizes = sorted(int(path.stem.removeprefix("leduc-")) for path in folder.glob("leduc-*.json"))
    first = more_starts.SEEDS[0]
    return [*tasks, *(("more_starts", ranks, first + place) for place, ranks in enumerate(sizes))]


def all_reports() -> list[str]:
    with ProcessPoolExecutor(CORES) as pool:
        return sum(pool.map(differences, REPORTS), [])


def all_repeats() -> list[str]:
    with ProcessPoolExecutor(CORES) as pool:
        return [found for found in pool.map(start_differs, repeats()) if found]


def all_that_disagree() -> list[str]:
    """Sets of runs that share some bots must give the same numbers for them."""
    return [
        *runs_that_disagree(),
        *controls_that_disagree(),
        *strengths_that_disagree(),
        *looks_that_disagree(),
    ]


def main() -> int:
    wrong = [*all_reports(), *all_that_disagree(), *all_repeats()]
    print(f"different: {', '.join(wrong)}" if wrong else "everything comes out as it was saved")
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
