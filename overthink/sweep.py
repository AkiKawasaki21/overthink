"""Runs the experiments that plan.json promises.

A group is one game and one kind of training. First every bot of a group is trained, then each
kind of thinking is tried on the same bots. Every piece is saved as soon as it is done, so a
stopped run carries on where it was. Finished pieces are joined into one results file per group
and kind of thinking, in the layout described in runs.py.
"""

import json
import os
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import NamedTuple

import numpy as np
from numpy.typing import ArrayLike

from overthink.fast import NETWORK, ONE_STEP, SAMPLED, FastGame, built_version
from overthink.leduc import make_leduc
from overthink.leduc_layout import to_fast
from overthink.measures import SMALLEST_LOSS, STRONG_SHARE
from overthink.runs import EVEN_START, Run, run_problem
from overthink.runs import ONE_STEP as ONE_STEP_KIND
from overthink.solver import TINY, start_training

WALKS_PER_PASS = 2  # one for each player
# in full passes, so they compare with full training. In big decks one pass is already enough to be
# better than a weak bot, so the first levels are an eighth, a quarter and half a pass
SAMPLED_LEVELS = [2.0**k for k in range(-3, 13)]
NETWORK_LEVELS = [2**k for k in range(18, 26)]  # in positions
DIGITS = 10  # that results files keep


class Group(NamedTuple):
    """One game and one kind of training."""

    family: str
    size: int
    training: str

    @property
    def game(self) -> str:
        return f"{self.family}-{self.size}"


@dataclass(frozen=True)
class Sweep:
    """What to run, where pieces are kept, and where results go."""

    plan: Mapping
    pieces: Path
    runs: Path


class Bots(NamedTuple):
    """One seed's bots, at every training level."""

    strategies: np.ndarray  # [level, number]
    losses: np.ndarray  # [level]
    visited: np.ndarray  # positions really visited in training, [level]
    arithmetic: np.ndarray  # only for networks, [level]


@cache
def open_game(family: str, size: int) -> FastGame:
    """Each process builds a game once."""
    return FastGame(family, size)


def groups(plan: Mapping, status: str) -> list[Group]:
    """Every group of `open` or `locked` games, full training first."""
    return [
        Group(family, size, training)
        for training, setup in plan["training"].items()
        for family, sizes in setup["sizes"].items()
        for size in sizes
        if size in plan["games"][family][status]
    ]


def levels_of(plan: Mapping, training: str) -> Sequence[float]:
    setup = plan["training"][training]
    if "levels" in setup:
        return list(setup["levels"])
    return SAMPLED_LEVELS if training == "sampled" else NETWORK_LEVELS


def seeds_of(plan: Mapping, training: str) -> list[int]:
    """Random seeds from 1 up. Full training also gets the quick test's even start."""
    random_seeds = list(range(1, plan["training"][training]["seeds"] + 1))
    return [EVEN_START, *random_seeds] if training == "full" else random_seeds


def check_settings(sweep: Sweep) -> None:
    """Stop if the saved pieces were made with other settings than the ones in use now.

    The folder of the pieces is named after the solver, but these settings live in Python.
    """
    settings = {
        "sampled": [SAMPLED._asdict(), SAMPLED_LEVELS],
        "network": [NETWORK._asdict(), NETWORK_LEVELS],
        "one_step": ONE_STEP._asdict(),
        "full": [sweep.plan["training"]["full"]["levels"], TINY],
        "budgets": [sweep.plan["budgets"], sweep.plan["long_budget"]],
    }
    path = sweep.pieces / "settings.json"
    if not path.exists():
        _write_json(path, settings)
    elif json.loads(path.read_text()) != settings:
        raise ValueError(f"other settings made the pieces in {sweep.pieces}: move them away first")


def positions_per_level(game: FastGame, training: str) -> float:
    return 1.0 if training == "network" else WALKS_PER_PASS * game.positions


def first_regrets(game: FastGame, seed: int) -> np.ndarray | None:
    """Where full training begins. Leduc has the very same starts as the pilots."""
    if seed == EVEN_START:
        return None
    if game.family == "leduc":
        leduc = make_leduc(game.size)
        return to_fast(leduc, start_training(leduc, seed).regrets)
    return TINY * np.random.default_rng(seed).exponential(size=game.strategy_size)


def train(plan: Mapping, group: Group, seed: int) -> Bots:
    """One seed's bots."""
    game, levels = open_game(group.family, group.size), levels_of(plan, group.training)
    unit = positions_per_level(game, group.training)
    positions = np.array(levels, dtype=float) * unit
    arithmetic = np.zeros(len(levels))
    if group.training == "full":
        passes = [int(level) for level in levels]
        strategies, visited = game.train(passes, first_regrets(game, seed)), positions
    elif group.training == "sampled":
        strategies, visited, _ = game.train_sampled(seed, positions, SAMPLED)
    else:
        strategies, visited, arithmetic = game.train_network(seed, positions, NETWORK)
    losses = np.array([game.loss(strategy) for strategy in strategies])
    return Bots(strategies, losses, visited, arithmetic)


def _write(path: Path, save) -> None:
    """Write next to the target first, so that a half-written file never counts as done."""
    path.parent.mkdir(parents=True, exist_ok=True)
    draft = path.with_name(f".{os.getpid()}-{path.name}")
    with draft.open("wb") as file:
        save(file)
    os.replace(draft, path)


def _write_json(path: Path, content: Mapping) -> None:
    text = json.dumps(content, allow_nan=False, separators=(",", ":"))
    _write(path, lambda file: file.write(text.encode()))


def bots_path(sweep: Sweep, group: Group, seed: int) -> Path:
    return sweep.pieces / group.game / f"{group.training}-{seed}.npz"


def thoughts_path(sweep: Sweep, group: Group, kind: str, seed: int) -> Path:
    return sweep.pieces / group.game / f"{group.training}-{kind}-{seed}.json"


def train_and_save(sweep: Sweep, group: Group, seed: int) -> None:
    """Train one seed's bots, unless that is already done."""
    path = bots_path(sweep, group, seed)
    if not path.exists():
        bots = train(sweep.plan, group, seed)
        _write(path, lambda file: np.savez(file, **bots._asdict()))


def load_bots(sweep: Sweep, group: Group, seed: int) -> Bots:
    with np.load(bots_path(sweep, group, seed)) as saved:
        return Bots(**{field: saved[field] for field in Bots._fields})


def levels_near(losses: ArrayLike, target: float) -> list[int]:
    """Places of the two training levels between which the typical loss falls to `target`.

    `losses` is [seed][level]. Intervals leave out one seed at a time, which can move that
    point, so every such choice counts.
    """
    logs = np.log(np.maximum(np.array(losses), SMALLEST_LOSS))
    choices = [logs.mean(axis=0)]
    choices += [np.delete(logs, seed, axis=0).mean(axis=0) for seed in range(len(logs))]
    found: set[int] = set()
    for typical in choices:
        reached = np.flatnonzero(np.exp(typical) <= target)
        if len(reached):
            found |= {int(reached[0]) - 1, int(reached[0])}
    return sorted(place for place in found if place >= 0)


def long_places(sweep: Sweep, group: Group) -> list[int]:
    """The training levels that also get the long budget: those around the strong bot."""
    seeds = [seed for seed in seeds_of(sweep.plan, group.training) if seed != EVEN_START]
    losses = [load_bots(sweep, group, seed).losses for seed in seeds]
    game = open_game(group.family, group.size)
    return levels_near(losses, STRONG_SHARE * game.loss(game.random_play()))


def think(
    plan: Mapping, group: Group, strategies: np.ndarray, kind: str, long: Iterable[int]
) -> dict:
    """What one kind of thinking makes of every bot: [level][budget] for each timing."""
    game, budgets, longest = open_game(group.family, group.size), plan["budgets"], set(long)
    found: dict = {
        timing: {"loss": [], "positions_per_hand": []} for timing in plan["thinking"][kind]
    }
    if kind == ONE_STEP_KIND:
        return _one_step(plan, game, strategies, found)
    for place, strategy in enumerate(strategies):
        with_long = place in longest
        wanted = [*budgets, plan["long_budget"]] if with_long else budgets
        for timing, tables in found.items():
            thoughts = game.think(strategy, kind, timing, wanted)
            gap = [] if with_long else [None]
            tables["loss"].append([*thoughts.losses.tolist(), *gap])
            tables["positions_per_hand"].append([*thoughts.positions_per_hand.tolist(), *gap])
    return found


def _one_step(plan: Mapping, game: FastGame, strategies: np.ndarray, found: dict) -> dict:
    """The one-step update is cheap, so every bot gets the long budget too."""
    exact: dict = {"loss": [], "positions_per_hand": []}
    ((_, tables),) = found.items()
    for strategy in strategies:
        thoughts = game.one_step(strategy, [*plan["budgets"], plan["long_budget"]], ONE_STEP)
        for key, values in (
            ("loss", thoughts.losses.tolist()),
            ("positions_per_hand", thoughts.positions_per_hand.tolist()),
        ):
            tables[key].append(values[:-1])
            exact[key].append(values[-1])
    return {**found, "exact": exact}


def think_and_save(sweep: Sweep, group: Group, seed: int, kind: str, long: Iterable[int]) -> None:
    """Try one kind of thinking on one seed's bots, unless that is already done."""
    path = thoughts_path(sweep, group, kind, seed)
    if not path.exists():
        bots = load_bots(sweep, group, seed)
        _write_json(path, think(sweep.plan, group, bots.strategies, kind, long))


def tidy(value):
    """The same nested lists with numbers rounded, to keep files small."""
    if isinstance(value, dict):
        return {key: tidy(item) for key, item in value.items()}
    if isinstance(value, list):
        return [tidy(item) for item in value]
    return float(f"{value:.{DIGITS}g}") if isinstance(value, float) else value


def join(sweep: Sweep, group: Group, kind: str) -> Path:
    """Put all seeds of one group and kind of thinking into its results file."""
    plan, game = sweep.plan, open_game(group.family, group.size)
    seeds = seeds_of(plan, group.training)
    bots = [load_bots(sweep, group, seed) for seed in seeds]
    parts = [json.loads(thoughts_path(sweep, group, kind, seed).read_text()) for seed in seeds]
    timings = {
        timing: {key: [part[timing][key] for part in parts] for key in parts[0][timing]}
        for timing in plan["thinking"][kind]
    }
    content = {
        "game": group.game,
        "training": group.training,
        "thinking": kind,
        "solver": built_version(),
        "seeds": seeds,
        "levels": list(levels_of(plan, group.training)),
        "budgets": [*plan["budgets"], plan["long_budget"]],
        "random_play_loss": game.loss(game.random_play()),
        "positions_per_level": positions_per_level(game, group.training),
        "loss_trained": [bot.losses.tolist() for bot in bots],
        "positions_visited": [bot.visited.tolist() for bot in bots],
        "timings": timings,
    }
    if group.training == "network":
        content["arithmetic"] = [bot.arithmetic.tolist() for bot in bots]
    if kind == ONE_STEP_KIND:
        content["exact"] = {
            key: [part["exact"][key] for part in parts] for key in ("loss", "positions_per_hand")
        }
    run = Run(group.game, group.training, kind)
    rounded = tidy(content)
    problem = run_problem(rounded, run, plan)
    if problem:
        raise ValueError(f"{run.path} {problem}")
    _write_json(sweep.runs / run.path, rounded)
    return sweep.runs / run.path
