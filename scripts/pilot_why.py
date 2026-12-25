"""Which re-planned decisions do the harm when simple thinking plans before every move?

Starts from the bot that thinks once, and swaps in its re-planned play at some decisions
only. Also counts how often the last decision (fold or call) is a mix rather than a fixed
choice, weighted by how often the bot gets there.

Usage: ./run python scripts/pilot_why.py            computes everything (under a minute)
       ./run python scripts/pilot_why.py report     only rewrites the report
Writes results/pilot_why.json and results/pilot_why.md.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from overthink.betting import walk_down
from overthink.intervals import typical
from overthink.leduc import ROUND_TREE, Leduc, Strategy, make_leduc
from overthink.score import loss_per_hand
from overthink.solver import average_strategy, start_training, train
from overthink.thinking import think_every_move, think_simple_many
from overthink.values import round_two_start_reach

RESULTS = Path(__file__).resolve().parent.parent / "results"
MAX_CORES = 4
DECKS = [13, 8, 5, 3]  # slowest first
SEEDS = range(1, 11)
PASSES = 256  # a strong bot in every deck
STEPS = 512
LAST_DECISIONS = (4, 5)  # the only decisions where nothing can follow but fold or call
CALL = 1
SWAPS: dict[str, tuple[int, ...]] = {
    "nothing (thinks once)": (),
    "the first reply": (1, 2),
    "the reply to a check-raise": (3,),
    "the last decision (fold or call)": LAST_DECISIONS,
    "all but the last decision": (1, 2, 3),
    "every decision": (1, 2, 3, 4, 5),
}
SURE = 0.02  # a choice made less often than this counts as never


def swapped(once: Strategy, every: Strategy, nodes: tuple[int, ...]) -> Strategy:
    """The bot that thinks once, but plans again at these decisions."""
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
    """Loss ratios and shares of mixed play, one number per random start."""
    game = make_leduc(ranks)
    bots = [average_strategy(train(game, start_training(game, s), PASSES)) for s in SEEDS]
    once = think_simple_many(game, bots, [STEPS])[STEPS]
    every = think_every_move(game, bots, STEPS)
    losses = [loss_per_hand(game, bot) for bot in bots]
    pairs = list(zip(once, every, losses, strict=True))
    kinds = {"trained": bots, "thinks once": once, "plans before every move": every}
    return {
        "ranks": ranks,
        "ratios": {
            name: [loss_per_hand(game, swapped(a, b, nodes)) / loss for a, b, loss in pairs]
            for name, nodes in SWAPS.items()
        },
        "mixed": {name: [share_mixed(game, bot) for bot in made] for name, made in kinds.items()},
    }


def ratio_cell(values: list[float]) -> str:
    middle, low, high = typical(values)
    digits = 0 if middle >= 10 else 1
    return f"{middle:.{digits}f} ({low:.{digits}f} to {high:.{digits}f})"


def report(decks: list[dict]) -> str:
    """The findings, in plain words."""
    head = [
        "| Plans again at | " + " | ".join(f"{deck['ranks']} ranks" for deck in decks) + " |",
        "|---" * (len(decks) + 1) + "|",
    ]
    ratios = [
        f"| {name} | " + " | ".join(ratio_cell(deck["ratios"][name]) for deck in decks) + " |"
        for name in SWAPS
    ]
    mixed = [
        f"| {name} | "
        + " | ".join(f"{sum(d['mixed'][name]) / len(d['mixed'][name]):.0%}" for d in decks)
        + " |"
        for name in decks[0]["mixed"]
    ]
    parts = [
        "# Why planning again goes wrong with simple thinking",
        f"Made by `scripts/pilot_why.py`. Leduc, simple thinking, bots with {PASSES} passes of "
        f"training, {STEPS} steps per plan, {len(SEEDS)} random starts, 95% intervals.",
        "**Loss with thinking divided by loss without it**, when the bot thinks once and then "
        "plans again only at some decisions:",
        "\n".join([*head, *ratios]),
        "No single decision is to blame. Planning again at any of them does great harm, even "
        "when the last fold-or-call decision keeps its old plan.",
        "Once the opponent has acted, many plans tie for best against the hands the bot expects. "
        "Only some of them hold up against a perfect opponent. The opponent's move is already in "
        "the past, so a fresh simple plan cannot see the difference and picks any of them.",
        "**The last decision shows it most plainly.** How much of the fold-or-call play is a "
        "real mix, not always the same choice:",
        "\n".join([head[0].replace("Plans again at", "Bot"), head[1], *mixed]),
        "Folding and calling often tie there, and good play mixes them. A fresh plan just picks "
        "one side.",
    ]
    return "\n\n".join(parts) + "\n"


def main() -> None:
    saved = RESULTS / "pilot_why.json"
    if sys.argv[1:] != ["report"]:
        with ProcessPoolExecutor(MAX_CORES) as pool:
            decks = sorted(pool.map(run_deck, DECKS), key=lambda deck: deck["ranks"])
        saved.write_text(json.dumps(decks, allow_nan=False))
    text = report(json.loads(saved.read_text()))
    (RESULTS / "pilot_why.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
