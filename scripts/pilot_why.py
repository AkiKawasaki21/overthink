"""Why does simple thinking go so wrong when the bot thinks again before every move?

Starts from the bot that thinks once, and swaps in its re-thought play at one decision at a
time. Also counts how often the last decision (fold or call) is a mix rather than a fixed
choice, weighted by how often the bot gets there.

Usage: ./run python scripts/pilot_why.py
Writes results/pilot_why.json and results/pilot_why.md. Takes under a minute.
"""

import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from overthink.betting import walk_down
from overthink.leduc import ROUND_TREE, Leduc, Strategy, make_leduc
from overthink.score import loss_per_hand
from overthink.solver import average_strategy, start_training, train
from overthink.thinking import think_every_move, think_simple
from overthink.values import round_two_start_reach

RESULTS = Path(__file__).resolve().parent.parent / "results"
MAX_CORES = 4
DECKS = [13, 8, 5, 3]  # slowest first
SEEDS = [1, 2, 3]
PASSES = 256  # a strong bot in every deck
STEPS = 512
LAST_DECISIONS = (4, 5)  # the only decisions where nothing can follow but fold or call
CALL = 1
SWAPS = {
    "the first reply": (1, 2),
    "the reply to a check-raise": (3,),
    "the last decision (fold or call)": LAST_DECISIONS,
    "every decision": (1, 2, 3, 4, 5),
}
SURE = 0.02  # a choice made less often than this counts as never


def swapped(once: Strategy, every: Strategy, nodes: tuple[int, ...]) -> Strategy:
    """The bot that thinks once, but re-thinks these decisions."""
    pairs = enumerate(zip(once.round2, every.round2, strict=True))
    return once._replace(round2=tuple(b if i in nodes else a for i, (a, b) in pairs))


def share_mixed(game: Leduc, bot: Strategy) -> float:
    """How much of the bot's last-decision play is a real mix of folding and calling."""
    mixed = total = 0.0
    for node in LAST_DECISIONS:
        player = ROUND_TREE[node].player
        start = round_two_start_reach(game, walk_down(player, bot.round1, np.ones(game.ranks)))
        reach = walk_down(player, bot.round2, start).nodes[node]
        call = bot.round2[node][CALL]
        mixed += float((reach * ((call > SURE) & (call < 1 - SURE))).sum())
        total += float(reach.sum())
    return mixed / total


def run_deck(ranks: int) -> dict:
    """Average ratios (on logs) and shares over a few random starts."""
    game = make_leduc(ranks)
    ratios: dict[str, list[float]] = {name: [] for name in ("nothing", *SWAPS)}
    mixed: dict[str, list[float]] = {"trained": [], "once": [], "every move": []}
    for seed in SEEDS:
        trained = average_strategy(train(game, start_training(game, seed), PASSES))
        once = think_simple(game, trained, [STEPS])[STEPS]
        every = think_every_move(game, [trained], STEPS)[0]
        loss = loss_per_hand(game, trained)
        ratios["nothing"].append(loss_per_hand(game, once) / loss)
        for name, nodes in SWAPS.items():
            ratios[name].append(loss_per_hand(game, swapped(once, every, nodes)) / loss)
        for name, bot in zip(mixed, (trained, once, every), strict=True):
            mixed[name].append(share_mixed(game, bot))
    return {
        "ranks": ranks,
        "ratios": {k: math.exp(sum(map(math.log, v)) / len(v)) for k, v in ratios.items()},
        "mixed": {k: sum(v) / len(v) for k, v in mixed.items()},
    }


def report(decks: list[dict]) -> str:
    """The findings, in plain words."""
    ranks = " | ".join(f"{deck['ranks']} ranks" for deck in decks)
    rule = "|---" * (len(decks) + 1) + "|"

    def row(title: str, table: str, key: str, form: str) -> str:
        return f"| {title} | " + " | ".join(form.format(d[table][key]) for d in decks) + " |"

    return "\n".join(
        [
            "# Why re-thinking every move goes wrong",
            "",
            f"Made by `scripts/pilot_why.py`. Leduc, simple thinking, bots with {PASSES} passes of "
            f"training, {STEPS} steps per solve, average of {len(SEEDS)} random starts. Too few "
            "starts for an interval: this only looks for the cause.",
            "",
            "**Loss with thinking divided by loss without it**, when the bot thinks once and then "
            "re-thinks only...",
            "",
            f"| Re-thought | {ranks} |",
            rule,
            *(row(name, "ratios", name, "{:.0f}") for name in ("nothing", *SWAPS)),
            "",
            "**How much of its last fold-or-call play is a real mix**, not always the same choice",
            "",
            f"| Bot | {ranks} |",
            rule,
            *(row(name, "mixed", name, "{:.0%}") for name in ("trained", "once", "every move")),
            "",
            "At the last decision there is nothing left to plan. A fresh solve only asks which "
            "choice is better against the hands it expects, and then always makes that choice. "
            "Good play there is often a mix, and a perfect opponent punishes a bot that never "
            "mixes.",
            "",
        ]
    )


def main() -> None:
    with ProcessPoolExecutor(MAX_CORES) as pool:
        decks = sorted(pool.map(run_deck, DECKS), key=lambda deck: deck["ranks"])
    (RESULTS / "pilot_why.json").write_text(json.dumps(decks, indent=1, allow_nan=False))
    text = report(decks)
    (RESULTS / "pilot_why.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
