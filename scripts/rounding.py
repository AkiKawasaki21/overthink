"""How far does a tiny rounding error travel?

Nudges the inputs by about one part in 10^15, the size of an ordinary rounding error, and
sees how much the losses change. This decides how closely two solvers can be compared.

Usage: ./run python scripts/rounding.py
Writes results/rounding.json and results/rounding.md. Takes under a minute.
"""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from overthink.leduc import Leduc, Strategy, make_leduc
from overthink.score import loss_per_hand
from overthink.solver import average_strategy, start_training, train
from overthink.thinking import think_every_move, think_simple

RESULTS = Path(__file__).resolve().parent.parent / "results"
MAX_CORES = 4
DECKS = [13, 8, 5, 3]  # slowest first
LENGTHS = [16, 32, 64, 128, 256, 512]  # passes or steps
PASSES = 64  # training of the bot that thinks
NUDGE = 1e-15
REPEATS = 3


def nudged(strategy: Strategy, rng: np.random.Generator) -> Strategy:
    def shake(nodes):
        return tuple(node * (1 + NUDGE * rng.standard_normal(node.shape)) for node in nodes)

    return Strategy(shake(strategy.round1), shake(strategy.round2))


def training_losses(game: Leduc, state) -> list[float]:
    losses = []
    for passes in LENGTHS:
        state = train(game, state, passes - state.passes)
        losses.append(loss_per_hand(game, average_strategy(state)))
    return losses


def thinking_losses(game: Leduc, bot: Strategy) -> dict[str, list[float]]:
    once = think_simple(game, bot, LENGTHS)
    every = [think_every_move(game, [bot], steps)[0] for steps in LENGTHS]
    return {
        "thinking once": [loss_per_hand(game, once[steps]) for steps in LENGTHS],
        "thinking every move": [loss_per_hand(game, made) for made in every],
    }


def largest_change(plain: list[float], shaken: list[list[float]]) -> list[float]:
    changes = np.abs(np.array(shaken) / np.array(plain) - 1)
    return [float(x) for x in changes.max(axis=0)]


def run_deck(ranks: int) -> dict:
    game, rng = make_leduc(ranks), np.random.default_rng(0)
    first = train(game, start_training(game), 1)
    bot = average_strategy(train(game, first, PASSES - 1))
    plain = {"training": training_losses(game, first), **thinking_losses(game, bot)}
    shaken: dict[str, list[list[float]]] = {name: [] for name in plain}
    for _ in range(REPEATS):
        start = first._replace(regrets=nudged(first.regrets, rng))
        again = {"training": training_losses(game, start)}
        again.update(thinking_losses(game, nudged(bot, rng)))
        for name, losses in again.items():
            shaken[name].append(losses)
    return {"ranks": ranks, **{name: largest_change(plain[name], shaken[name]) for name in plain}}


def report(decks: list[dict]) -> str:
    lines = [
        "# How far a rounding error travels",
        "",
        f"Made by `scripts/rounding.py`. Inputs nudged by about one part in 10^15. Each cell is "
        f"the largest change in the loss over {REPEATS} nudges, as a share of the loss. The bot "
        f"that thinks had {PASSES} passes of training.",
        "",
        "| Ranks | Passes or steps | " + " | ".join(map(str, LENGTHS)) + " |",
        "|---" * (len(LENGTHS) + 2) + "|",
    ]
    for deck in decks:
        for name in ("training", "thinking once", "thinking every move"):
            cells = " | ".join(f"{change:.0e}" for change in deck[name])
            lines.append(f"| {deck['ranks']} | {name} | {cells} |")
    lines += [
        "",
        "Up to 32 passes or steps the error stays far below one part in a billion. After that "
        "it can grow quickly, because CFR+ cuts negative numbers to zero and a hair's breadth "
        "decides which side a number falls. So two correct solvers can be compared to nine "
        "decimals only on short runs.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    with ProcessPoolExecutor(MAX_CORES) as pool:
        decks = sorted(pool.map(run_deck, DECKS), key=lambda deck: deck["ranks"])
    (RESULTS / "rounding.json").write_text(json.dumps(decks, indent=1, allow_nan=False))
    text = report(decks)
    (RESULTS / "rounding.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
