"""Checks the fast solver against every second opinion that PLAN.md lists (section 8).

- OpenSpiel scores the same strategies. In locked games that is random play only.
- Linear programming finds perfect play in Leduc, which must lose nothing.
- Two slower solvers in Python give the same training, thinking and costs on short runs. The
  package's own code covers Leduc. For the other games a plain solver walks OpenSpiel's games.
- The safe kinds, solved for many steps, must never raise the loss.
- The fast solver must refuse to train or think on the locked games.

Usage: ./run python scripts/check_solver.py    (5 to 10 minutes, less once linear programming
                                                has saved its answers)
Writes results/solver_checks.json (read by the proof) and results/solver_checks.md.
"""

import hashlib
import json
import os
import time
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import NamedTuple

import numpy as np

from overthink import cost, leduc, linear, proof, resolving, thinking
from overthink.fast import (
    KINDS,
    LOCKED,
    NETWORK,
    ONE_STEP,
    SAMPLED,
    TIMINGS,
    FastGame,
    built_version,
)
from overthink.fast import _call as call_solver
from overthink.leduc import Leduc, Strategy, make_leduc
from overthink.leduc_layout import from_fast, to_fast
from overthink.matching import Matching
from overthink.plain_games import first_spot, load_game, opening_is_over, openspiel_loss
from overthink.plain_thinking import Thinking
from overthink.plain_thinking import train as plain_train
from overthink.score import loss_per_hand
from overthink.solver import SolverState, average_strategy, start_training, train

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
MAX_CORES = 4
CORES = min(MAX_CORES, int(os.environ.get("CORES", MAX_CORES)))
PLAN = json.loads((ROOT / "plan.json").read_text())
PASSES = STEPS = 32  # rounding errors grow in longer runs (results/rounding.md)
SHORT_RUNS = ((3, 8), (12, 32), (32, 16))  # passes of the bot, steps per plan
# Random starts and nudges of this size, not tiny ones, so that rounding cannot decide exact ties
# (solver/think.hpp).
NUDGE = 0.01
BOT_PASSES = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024]  # that safe thinking must not harm
LONG = [1024, 4096, 16384, 65536, 262144]  # steps, until a safe plan is solved
SAFE_KINDS = {"safe resolving": "resolving", "safe max-margin": "max_margin"}
LEDUC_KINDS = ("simple", "resolving")  # that the package's own Python has


class Found(NamedTuple):
    """How far the fast solver is from one second opinion, and what was compared."""

    family: str
    size: int
    method: str
    difference: float
    details: str


def random_start(game: FastGame, seed: int) -> np.ndarray:
    return NUDGE * np.random.default_rng(seed).exponential(size=game.strategy_size)


def largest(*values: float) -> float:
    """The largest number. Unlike `max`, it never hides a value that is not a number."""
    return float(np.max(values))


def is_locked(family: str, size: int) -> bool:
    return size in PLAN["games"][family]["locked"]


def with_openspiel(family: str, size: int) -> list[Found]:
    """The loss of random play and, in open games, of random and trained strategies."""
    game = load_game(family, size)
    root, fast = first_spot(game, family), FastGame(family, size)
    matching = Matching(fast, root)
    strategies = [fast.random_play()]
    if not is_locked(family, size):
        strategies += list(fast.train([1, 10, 100], random_start(fast, 1)))
    gaps = [
        abs(fast.loss(x) - openspiel_loss(game, root, matching.to_openspiel(x))) for x in strategies
    ]
    words = "random play" if len(gaps) == 1 else f"random play and {len(gaps) - 1} other bots"
    return [Found(family, size, proof.OPENSPIEL, largest(*gaps), f"losses of {words}")]


def perfect_play(ranks: int) -> tuple[float, np.ndarray]:
    """What linear programming finds. Saved, because 20 ranks take minutes."""
    sources = [Path(str(module.__file__)).read_bytes() for module in (linear, leduc)]
    name = hashlib.sha256(b"".join(sources)).hexdigest()[:12]
    path = ROOT / ".cache" / "linear" / f"{name}-{ranks}.npz"
    if not path.exists():
        game = make_leduc(ranks)
        perfect = linear.solve(game)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, value=perfect.value, strategy=to_fast(game, perfect.strategy))
    with np.load(path) as saved:
        return float(saved["value"]), saved["strategy"]


def with_linear_programming(ranks: int) -> list[Found]:
    value, strategy = perfect_play(ranks)
    details = f"perfect play wins {value:.7f} for the first player"
    loss = FastGame("leduc", ranks).loss(strategy)
    return [Found("leduc", ranks, proof.LINEAR, loss, details)]


def leduc_thinking(game: Leduc, bot: Strategy, kind: str, timing: str, steps: int) -> Strategy:
    """The package's own Python solver."""
    if timing == "once":
        if kind == "simple":
            return thinking.think_simple(game, bot, [steps])[steps]
        return resolving.think_resolving(game, [bot], [steps])[steps][0]
    if kind == "simple":
        return thinking.think_every_move(game, [bot], steps)[0]
    return resolving.think_resolving_every_move(game, [bot], steps)[0]


def leduc_cost(game: Leduc, bot: Strategy, played: Strategy, kind: str, timing: str, steps: int):
    safe = kind != "simple"
    if timing == "once":
        return cost.thinking_positions_per_hand(game, bot, steps, safe)
    return cost.thinking_positions_every_move(game, played, steps, safe)


class Gaps:
    """The largest difference seen for each method, and between any two chances."""

    def __init__(self) -> None:
        self.worst: dict[str, float] = {}
        self.chances: dict[str, float] = {}

    def add(self, method: str, gap: float, chances: float = 0.0) -> None:
        self.worst[method] = largest(self.worst.get(method, 0.0), abs(gap))
        self.chances[method] = largest(self.chances.get(method, 0.0), chances)

    def found(self, family: str, size: int, kinds: Iterable[str], bots: int) -> list[Found]:
        names = ", ".join(kind.replace("_", " ") for kind in kinds)
        words = {
            method: "cost per hand" if method == proof.COST else f"loss, chances to {most:.0e}"
            for method, most in self.chances.items()
        }
        return [
            Found(
                family,
                size,
                method,
                gap,
                f"{bots} bot{'s' * (bots > 1)}, {words[method]}"
                + ("" if method == "python training" else f" ({names})"),
            )
            for method, gap in self.worst.items()
        ]


def python_method(timing: str) -> str:
    return "python thinking once" if timing == "once" else "python thinking every move"


def with_python_leduc(ranks: int) -> list[Found]:
    game, fast, gaps = make_leduc(ranks), FastGame("leduc", ranks), Gaps()
    for seed, (passes, steps) in enumerate(SHORT_RUNS, start=1):
        begin = random_start(fast, seed)
        nothing = start_training(game).totals
        state = SolverState(0, from_fast(game, begin), nothing)
        bot = average_strategy(train(game, state, passes))
        ours = fast.train([passes], begin)[0]
        apart = np.abs(ours - to_fast(game, bot)).max()
        gaps.add("python training", fast.loss(ours) - loss_per_hand(game, bot), apart)
        for kind in LEDUC_KINDS:
            for timing in TIMINGS:
                played = leduc_thinking(game, bot, kind, timing, steps)
                found = fast.think(ours, kind, timing, [steps])
                apart = np.abs(found.strategies[0] - to_fast(game, played)).max()
                gap = found.losses[0] - loss_per_hand(game, played)
                gaps.add(python_method(timing), gap, apart)
                charged = leduc_cost(game, bot, played, kind, timing, steps)
                gaps.add(proof.COST, found.positions_per_hand[0] / charged - 1)
    return gaps.found("leduc", ranks, LEDUC_KINDS, len(SHORT_RUNS))


def with_plain_python(
    family: str,
    size: int,
    runs: Sequence[tuple[int, int]] = SHORT_RUNS,
    kinds: Sequence[str] = KINDS,
) -> list[Found]:
    """The plain solver, which knows the rules only from OpenSpiel.

    OpenSpiel tells the two suits in Leduc apart, so random starts, nudges and positions would not
    mean the same there. The package's own Python checks those. Here both solvers get the same
    trained bot, and only their thinking is compared.
    """
    suits = family == "leduc"
    nudge = 0.0 if suits else NUDGE
    game = load_game(family, size)
    root, fast, gaps = first_spot(game, family), FastGame(family, size), Gaps()
    matching, over = Matching(fast, root), opening_is_over(family)
    for seed, (passes, steps) in enumerate(runs, start=1):
        start = random_start(fast, seed)
        ours = fast.train([passes], start)[0]
        bot = matching.to_openspiel(ours)
        if not suits:
            bot = plain_train(root, passes, matching.to_openspiel(start))
            apart = np.abs(matching.to_flat(bot) - _seen(matching, ours)).max()
            gaps.add("python training", fast.loss(ours) - openspiel_loss(game, root, bot), apart)
        for kind in kinds:
            for timing in TIMINGS:
                every_move = timing == "every_move"
                plain = Thinking(root, bot, kind, every_move, steps, over, nudge)
                found = fast.think(ours, kind, timing, [steps], nudge)
                loss = openspiel_loss(game, root, plain.played)
                played = matching.to_flat(plain.played)
                apart = np.abs(played - _seen(matching, found.strategies[0])).max()
                gaps.add(python_method(timing), found.losses[0] - loss, apart)
                if not suits:
                    cost = plain.positions_per_hand()
                    gaps.add(proof.COST, found.positions_per_hand[0] / cost - 1)
    return gaps.found(family, size, kinds, len(runs))


def _seen(matching: Matching, flat: np.ndarray) -> np.ndarray:
    """A strategy without the hands that what everyone saw rules out."""
    return matching.to_flat(matching.to_openspiel(flat))


def most_it_rises(fast: FastGame, bots: np.ndarray, kind: str, steps: int) -> float:
    """The most that thinking for this many steps raises the loss of any bot."""
    return largest(
        *(
            fast.think(bot, kind, timing, [steps]).losses[0] - fast.loss(bot)
            for bot in bots
            for timing in TIMINGS
        )
    )


def safe_when_solved(family: str, size: int) -> list[Found]:
    """The most that a safe kind raises any bot's loss, with as many steps as it takes."""
    fast = FastGame(family, size)
    bots = fast.train(BOT_PASSES, random_start(fast, 1))
    found = []
    for method, kind in SAFE_KINDS.items():
        rises = {}
        for steps in LONG:
            rises[steps] = most_it_rises(fast, bots, kind, steps)
            if rises[steps] <= proof.LIMITS[method]:
                break
        details = f"{len(bots)} bots, both timings, {steps:,} steps"
        if steps != LONG[0]:
            details += f" ({rises[LONG[0]]:+.1e} after {LONG[0]:,})"
        found.append(Found(family, size, method, rises[steps], details))
    return found


def refuses(family: str, size: int) -> list[Found]:
    """Asks the C++ directly, without Python's own lock. Asks nothing if it would not refuse."""
    game = FastGame(family, size)
    attempts = 1
    refused = game.refuses
    if refused:
        answers = list(_ask_to_run(game))
        attempts += len(answers)
        refused = all(answer == LOCKED for answer in answers)
    details = f"{attempts} attempts to train or think, all refused" if refused else "it would run"
    return [Found(family, size, proof.REFUSES, 0.0 if refused else 1.0, details)]


def _ask_to_run(game: FastGame) -> Iterable[int]:
    one, level = np.array([1], dtype=np.int32), np.array([1.0])
    play, room = game.random_play(), game.random_play()
    numbers = [np.zeros(2) for _ in range(3)]
    both = np.zeros(2 * game.strategy_size)
    solver = game._solver
    yield call_solver("train_full", solver, None, one, 1, room)
    yield call_solver("train_sampled", solver, 1, *SAMPLED, level, 1, room, numbers[0])
    yield call_solver("train_network", solver, 1, *NETWORK, level, 1, room, *numbers[:2])
    yield call_solver("one_step", solver, play, *ONE_STEP, one, 1, *numbers[:2], both)
    for kind in range(len(KINDS)):
        for timing in range(len(TIMINGS)):
            yield call_solver("think", solver, play, kind, timing, one, 1, 0.0, *numbers[:2], room)


Job = tuple[Callable[..., list[Found]], tuple]


def jobs() -> list[Job]:
    """Everything the proof requires, slowest first."""
    wanted: dict[str, list[tuple[str, int]]] = {}
    for game, method in proof.REQUIRED_SOLVER_CHECKS:
        family, number = game.rsplit("-", 1)
        wanted.setdefault(method, []).append((family, int(number)))
    leduc = [(with_linear_programming, (size,)) for _, size in wanted[proof.LINEAR][::-1]]
    others: list[Job] = [(safe_when_solved, game) for game in wanted["safe resolving"]]
    others += [(with_openspiel, game) for game in wanted[proof.OPENSPIEL][::-1]]
    for family, size in wanted["python training"][::-1]:
        others.append(
            (with_python_leduc, (size,))
            if family == "leduc"
            else (with_plain_python, (family, size))
        )
    others.append((with_plain_python, ("leduc", 3)))  # not required, but it covers every kind
    return [*leduc, *others, *((refuses, game) for game in wanted[proof.REFUSES])]


def work(job: Job) -> tuple[list[Found], float]:
    function, arguments = job
    began = time.perf_counter()
    return function(*arguments), time.perf_counter() - began


def table(rows: list[dict]) -> str:
    lines = [
        "| Second opinion | Game | Largest difference | Allowed | What was compared |",
        "|---|---|---|---|---|",
    ]
    order = list(proof.LIMITS)
    for row in sorted(rows, key=lambda row: order.index(row["method"])):
        lines.append(
            f"| {row['method']} | {row['game']} | {row['difference']:.1e} | "
            f"{proof.LIMITS[row['method']]:g} | {row['details']} |"
        )
    return "\n".join(lines)


def report(rows: list[dict], version: str) -> str:
    verdict = proof.check_solver(rows)
    parts = [
        "# Is the fast solver right?",
        f"Made by `scripts/check_solver.py` for solver version `{version}`. Differences are in "
        "chips per hand, for costs a share of the cost. Python and the fast solver are compared "
        f"on runs of up to {PASSES} passes and {STEPS} steps, because rounding errors grow in "
        "longer ones. There the last column also says how far any two chances are apart. For the "
        "safe kinds the number is the most they raise any bot's loss: below zero means they "
        "always lower it.",
        f"**{verdict.detail[0].upper()}{verdict.detail[1:]}.**",
        table(rows),
    ]
    return "\n\n".join(parts) + "\n"


def main() -> None:
    version, rows = built_version(), []
    with ProcessPoolExecutor(CORES) as pool:
        for found, seconds in pool.map(work, jobs()):
            for one in found:
                print(
                    f"{one.method:28s} {one.family}-{one.size}: {one.difference:.1e} {seconds:.0f}s"
                )
                rows.append(
                    {
                        "game": f"{one.family}-{one.size}",
                        "method": one.method,
                        "difference": one.difference,
                        "solver": version,
                        "details": one.details,
                    }
                )
    text = report(rows, version)
    (RESULTS / "solver_checks.json").write_text(json.dumps(rows, indent=1, allow_nan=False))
    (RESULTS / "solver_checks.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
