"""Many more random starts, for the one number that twenty starts cannot pin down.

That number is the training level where simple thinking once, with 1,024 steps, stops helping. The
solver, the training levels and the measure are those of the planned runs. Only the random starts
are new: the planned runs use seeds 1 to 20, these use 1001 to 1200.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

from overthink.answers import BUDGET
from overthink.fast import built_version
from overthink.guesses import require_pushed
from overthink.measures import Curves
from overthink.sweep import first_regrets, open_game, tidy

FOLDER = Path("results/more_starts")
SEEDS = range(1001, 1201)
KIND, TIMING = "simple", "once"


class Start(NamedTuple):
    """One random start's loss at every training level, before and after thinking."""

    seed: int
    trained: list[float]
    thinking: list[float]


def run_start(ranks: int, seed: int, levels: Sequence[int]) -> Start:
    """Train one bot from this start, and let it think once at every training level."""
    require_pushed(ranks)
    game = open_game("leduc", ranks)
    bots = game.train(levels, first_regrets(game, seed))
    trained = [float(game.loss(bot)) for bot in bots]
    after = [float(game.think(bot, KIND, TIMING, [BUDGET]).losses[0]) for bot in bots]
    return Start(seed, trained, after)


def deck_path(folder: Path, ranks: int) -> Path:
    return folder / f"leduc-{ranks}.json"


def save_deck(folder: Path, ranks: int, starts: Sequence[Start], levels: Sequence[int]) -> Path:
    """Put all starts of one deck into one file."""
    if len({start.seed for start in starts}) != len(starts):
        raise ValueError(f"leduc-{ranks} has a random start twice")
    if len({tuple(start.trained) for start in starts}) != len(starts):
        raise ValueError(f"leduc-{ranks} has the same curve for two random starts")
    game = open_game("leduc", ranks)
    content = {
        "game": f"leduc-{ranks}",
        "training": "full",
        "thinking": KIND,
        "timing": TIMING,
        "budget": BUDGET,
        "solver": built_version(),
        "seeds": [start.seed for start in starts],
        "levels": list(levels),
        "random_play_loss": float(game.loss(game.random_play())),
        "loss_trained": [start.trained for start in starts],
        "loss_thinking": [start.thinking for start in starts],
    }
    path = deck_path(folder, ranks)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(tidy(content), allow_nan=False, separators=(",", ":")))
    return path


def load_deck(folder: Path, ranks: int) -> list[Curves]:
    """One `Curves` for each random start, so that the plan's own measures can read them."""
    content = json.loads(deck_path(folder, ranks).read_text())
    rows = zip(content["loss_trained"], content["loss_thinking"], strict=True)
    return [
        Curves(
            levels=tuple(content["levels"]),
            budgets=(content["budget"],),
            random_play_loss=content["random_play_loss"],
            trained=tuple(trained),
            thinking=tuple((loss,) for loss in after),
            positions_per_level=2.0 * open_game("leduc", ranks).positions,
            positions_per_hand=tuple((None,) for _ in after),
        )
        for trained, after in rows
    ]


def run_and_keep(pieces: Path, ranks: int, seed: int, levels: Sequence[int]) -> Start:
    """The same as `run_start`, but a start that was already run is read from its piece."""
    path = pieces / f"leduc-{ranks}" / f"{KIND}-{seed}.json"
    if path.exists():
        return Start(**json.loads(path.read_text()))
    start = run_start(ranks, seed, levels)
    path.parent.mkdir(parents=True, exist_ok=True)
    draft = path.with_suffix(".draft")  # a half-written file must never count as done
    draft.write_text(json.dumps(start._asdict(), allow_nan=False))
    draft.replace(path)
    return start
