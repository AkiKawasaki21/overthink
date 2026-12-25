"""Chooses the settings PLAN.md leaves open. Only 3-rank Leduc is used.

The rules, set before the runs:
- Sampled and network training: the lowest loss WITHOUT thinking at the largest level.
- One-step update: the lowest loss after one exact update, divided by the loss before it,
  averaged on logs over all 20 training levels and 10 random starts.
Seeds start at 101, so no other run shares them. No thinking result for sampled or network
bots is looked at here.

Usage: ./run python scripts/choose_recipes.py            runs everything (2 to 5 minutes)
       ./run python scripts/choose_recipes.py report     only rewrites the report
Writes results/recipes.json and results/recipes.md.
"""

import json
import sys
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from overthink.fast import (
    FastGame,
    NetworkRecipe,
    OneStepSettings,
    SampledRecipe,
)
from overthink.solver import TINY

RESULTS = Path(__file__).resolve().parent.parent / "results"
MAX_CORES = 4
GAME = ("leduc", 3)
FIRST_SEED = 101
SAMPLED_SEEDS = NETWORK_SEEDS = 4
STARTS = 10
PASSES = [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512, 768, 1024]
SAMPLED_LEVELS = [2**k for k in range(13)]  # in full passes
NETWORK_LEVELS = [2**k for k in range(17, 25)]  # in positions
SAMPLED = [SampledRecipe(cut, later) for cut in (False, True) for later in (False, True)]
NETWORKS = [
    NetworkRecipe(),
    NetworkRecipe(learning_rate=3e-3),
    NetworkRecipe(hands_per_round=64, batches=8, batch_size=64),
    NetworkRecipe(hands_per_round=64, batches=8, batch_size=64, learning_rate=3e-3),
]
STEP_SIZES = [0.1, 0.2, 0.3, 0.5, 0.7, 1, 2, 5, 10, 20, 50, 100]
PULLS = [0.0, 0.01, 0.05, 0.2]


def average_on_logs(rows: Sequence[Sequence[float]]) -> list[float]:
    return [float(x) for x in np.exp(np.log(np.array(rows)).mean(axis=0))]


def sampled_losses(job: tuple[SampledRecipe, int]) -> list[float]:
    recipe, seed = job
    game = FastGame(*GAME)
    levels = [2 * game.positions * level for level in SAMPLED_LEVELS]
    return [game.loss(bot) for bot in game.train_sampled(seed, levels, recipe).strategies]


def network_losses(job: tuple[NetworkRecipe, int]) -> list[float]:
    recipe, seed = job
    game = FastGame(*GAME)
    return [game.loss(bot) for bot in game.train_network(seed, NETWORK_LEVELS, recipe).strategies]


def compare(pool, work, recipes: list, seeds: int) -> list[dict]:
    """The average loss of each recipe at each level."""
    jobs = [(recipe, FIRST_SEED + i) for recipe in recipes for i in range(seeds)]
    rows = list(pool.map(work, jobs))
    return [
        {
            "recipe": recipe._asdict(),
            "losses": average_on_logs(rows[i * seeds : (i + 1) * seeds]),
        }
        for i, recipe in enumerate(recipes)
    ]


def full_bots(game: FastGame, seed: int) -> np.ndarray:
    start = TINY * np.random.default_rng(seed).exponential(size=game.strategy_size)
    return game.train(PASSES, start)


def one_step_ratios(seed: int) -> list[list[float]]:
    """[step size and pull][training level]: loss after one exact update over loss before."""
    game = FastGame(*GAME)
    bots = full_bots(game, seed)
    before = [game.loss(bot) for bot in bots]
    return [
        [
            game.one_step(bot, [], OneStepSettings(size, pull)).losses[-1] / loss
            for bot, loss in zip(bots, before, strict=True)
        ]
        for pull in PULLS
        for size in STEP_SIZES
    ]


def one_step_grid(pool) -> list[dict]:
    seeds = [FIRST_SEED + i for i in range(STARTS)]
    logs = np.log(np.array(list(pool.map(one_step_ratios, seeds))))  # [seed, setting, level]
    settings = [(size, pull) for pull in PULLS for size in STEP_SIZES]
    return [
        {
            "step_size": size,
            "pull_to_even": pull,
            "average": float(np.exp(logs[:, i].mean())),
            "by_level": [float(x) for x in np.exp(logs[:, i].mean(axis=0))],
        }
        for i, (size, pull) in enumerate(settings)
    ]


def best(rows: list[dict], key) -> dict:
    return min(rows, key=key)


def run() -> dict:
    with ProcessPoolExecutor(MAX_CORES) as pool:
        return {
            "sampled": compare(pool, sampled_losses, SAMPLED, SAMPLED_SEEDS),
            "network": compare(pool, network_losses, NETWORKS, NETWORK_SEEDS),
            "one_step": one_step_grid(pool),
        }


def choices(content: dict) -> dict:
    """What the rules pick."""
    step = best(content["one_step"], lambda row: row["average"])
    return {
        "sampled": best(content["sampled"], lambda row: row["losses"][-1])["recipe"],
        "network": best(content["network"], lambda row: row["losses"][-1])["recipe"],
        "one_step": {key: step[key] for key in ("step_size", "pull_to_even")},
    }


def words(recipe: dict) -> str:
    return ", ".join(f"{key.replace('_', ' ')} {value}" for key, value in recipe.items())


def training_table(rows: list[dict], picked: dict, levels: list[int], unit: str) -> str:
    shown = range(len(levels) % 2, len(levels), 2) if len(levels) > 8 else range(len(levels))
    head = " | ".join(f"{levels[i]:,}" for i in shown)
    lines = [f"| Recipe, loss after this many {unit} | {head} |", "|---" * (len(shown) + 1) + "|"]
    for row in rows:
        mark = " **(chosen)**" if row["recipe"] == picked else ""
        cells = " | ".join(f"{row['losses'][i]:.3f}" for i in shown)
        lines.append(f"| {words(row['recipe'])}{mark} | {cells} |")
    return "\n".join(lines)


def one_step_table(rows: list[dict], picked: dict) -> str:
    lines = ["| Pull | " + " | ".join(f"{s:g}" for s in STEP_SIZES) + " |"]
    lines.append("|---" * (len(STEP_SIZES) + 1) + "|")
    for pull in PULLS:
        cells = []
        for row in rows:
            if row["pull_to_even"] != pull:
                continue
            text = f"{row['average']:.3f}"
            here = {key: row[key] for key in picked}
            cells.append(f"**{text}**" if here == picked else text)
        lines.append(f"| {pull:g} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def report(content: dict) -> str:
    picked = choices(content)
    parts = [
        "# The settings PLAN.md left open",
        "Made by `scripts/choose_recipes.py` on 3-rank Leduc only, with seeds no other run uses.",
        "## Sampled training",
        "Rule: the lowest loss without thinking at the largest level.",
        training_table(content["sampled"], picked["sampled"], SAMPLED_LEVELS, "full passes"),
        "## Small neural networks",
        "The same rule. These four are the best of about 25 recipes tried by hand before "
        "(see LOG.md).",
        training_table(content["network"], picked["network"], NETWORK_LEVELS, "positions"),
        "## The one-step update",
        "Loss after one exact update divided by the loss before, averaged on logs over "
        f"{len(PASSES)} training levels and {STARTS} random starts. Columns are step sizes, in "
        "shares of the largest payoff. The rule picks the lowest number.",
        one_step_table(content["one_step"], picked["one_step"]),
    ]
    return "\n\n".join(parts) + "\n"


def main() -> None:
    saved = RESULTS / "recipes.json"
    if sys.argv[1:] != ["report"]:
        content = run()
        saved.write_text(json.dumps({**content, "chosen": choices(content)}, allow_nan=False))
    text = report(json.loads(saved.read_text()))
    (RESULTS / "recipes.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
