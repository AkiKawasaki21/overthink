"""Reproduce the quick test from the project brief and compare every number.

Usage: ./run python scripts/quick_test.py
Writes results/quick_test.json and results/quick_test.md. Takes a few seconds.
"""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from overthink.leduc import make_leduc
from overthink.score import loss_per_hand
from overthink.solver import average_strategy, start_training, train, uniform_strategy
from overthink.thinking import think_simple
from overthink.worth import training_needed

RESULTS = Path(__file__).resolve().parent.parent / "results"
MAX_CORES = 4
BUDGETS = [2**k for k in range(11)]  # 1 to 1,024 thinking steps
LEVELS = [1, 2, 4, 8, 16, 24, 32, 48, 64, 96, 128, 192, 256]
DECKS = [3, 5, 8, 13]
MATCH_TOLERANCE = 0.0006  # the brief gives three decimals
TIMES_TOLERANCE = 0.06  # the brief gives one decimal

# From the brief: passes -> (loss trained, loss with best thinking, worth in training)
BRIEF_LOSSES = {
    1: (2.374, 0.852, 8.1),
    4: (1.610, 0.326, 3.7),
    16: (0.276, 0.070, 2.0),
    24: (0.131, 0.139, None),
    64: (0.023, 0.118, None),
}
BRIEF_RANDOM_PLAY = 2.3736
# From the brief: ranks -> training levels between which thinking stopped helping
BRIEF_STOPS = {3: (24, 24), 5: (96, 96), 8: (128, 192), 13: (192, 192)}


def run_deck(ranks: int) -> dict:
    """Train one deck size, thinking at each training level."""
    game = make_leduc(ranks)
    state = start_training(game)
    curve, levels = [], {}
    for passes in range(1, max(LEVELS) + 1):
        state = train(game, state, 1)
        trained = average_strategy(state)
        curve.append(loss_per_hand(game, trained))
        if passes in LEVELS:
            bots = think_simple(game, trained, BUDGETS)
            levels[passes] = {b: loss_per_hand(game, bots[b]) for b in BUDGETS}
    return {
        "ranks": ranks,
        "random_play": loss_per_hand(game, uniform_strategy(game)),
        "curve": curve,
        "levels": [summarise(p, curve, levels[p]) for p in LEVELS],
    }


def summarise(passes: int, curve: list, by_budget: dict) -> dict:
    """Put one training level next to its best thinking budget."""
    best = min(by_budget, key=lambda budget: by_budget[budget])
    trained = curve[passes - 1]
    needed = training_needed(curve, by_budget[best])
    return {
        "passes": passes,
        "trained": trained,
        "best_budget": best,
        "best_thinking": by_budget[best],
        "longest_thinking": by_budget[max(BUDGETS)],
        "helps": by_budget[best] < trained,
        "worth_times_training": needed / passes if by_budget[best] < trained else None,
        "by_budget": by_budget,
    }


def compare_losses(deck: dict) -> list[dict]:
    """Check the three-rank losses against the brief."""
    rows = {row["passes"]: row for row in deck["levels"]}
    checks = []
    for passes, (trained, thinking, times) in BRIEF_LOSSES.items():
        row = rows[passes]
        worth = row["worth_times_training"]
        same_losses = (
            abs(row["trained"] - trained) <= MATCH_TOLERANCE
            and abs(row["best_thinking"] - thinking) <= MATCH_TOLERANCE
        )
        same_worth = (
            (worth is None)
            if times is None
            else (worth is not None and abs(worth - times) <= TIMES_TOLERANCE)
        )
        checks.append(
            {
                "passes": passes,
                "brief": [trained, thinking, times],
                "ours": [row["trained"], row["best_thinking"], worth],
                "match": same_losses and same_worth,
            }
        )
    return checks


def compare_stops(decks: list[dict]) -> list[dict]:
    """List how thinking compares with training around each stopping point."""
    checks = []
    for deck in decks:
        ratio = {r["passes"]: r["best_thinking"] / r["trained"] for r in deck["levels"]}
        first_not_helping = next((p for p in LEVELS if ratio[p] >= 1.0), None)
        last_helping = max(p for p in LEVELS if ratio[p] < 1.0)
        checks.append(
            {
                "ranks": deck["ranks"],
                "brief": BRIEF_STOPS[deck["ranks"]],
                "first_not_helping": first_not_helping,
                "last_helping": last_helping,
                "ratio": ratio,
            }
        )
    return checks


def markdown(decks, losses, stops) -> str:
    """The report, in plain words."""
    lines = [
        "# Quick test: brief versus our reproduction",
        "",
        "Made by `scripts/quick_test.py`. No randomness, so no intervals.",
        "",
        f"Random play, 3 ranks: brief {BRIEF_RANDOM_PLAY}, ours {decks[0]['random_play']:.4f}.",
        "",
        "## Loss per hand, 3 ranks",
        "",
        "| Passes | Trained: brief | ours | With thinking: brief | ours "
        "| Worth x training: brief | ours | Match |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for c in losses:
        b, o = c["brief"], c["ours"]
        lines.append(
            f"| {c['passes']} | {b[0]:.3f} | {o[0]:.3f} | {b[1]:.3f} | "
            f"{o[1]:.3f} | {b[2] or 'none'} | "
            f"{'none' if o[2] is None else format(o[2], '.1f')} | "
            f"{'yes' if c['match'] else 'NO'} |"
        )
    lines += [
        "",
        "## Where thinking stops helping",
        "",
        "Each cell is loss with the best thinking budget divided by loss without "
        "thinking. Above 1 means thinking hurts.",
        "",
        "| Ranks | Brief says | " + " | ".join(str(p) for p in LEVELS) + " |",
        "|---" * (len(LEVELS) + 2) + "|",
    ]
    for s in stops:
        low, high = s["brief"]
        said = str(low) if low == high else f"{low} to {high}"
        cells = " | ".join(f"{s['ratio'][p]:.2f}" for p in LEVELS)
        lines.append(f"| {s['ranks']} | {said} | {cells} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    with ProcessPoolExecutor(MAX_CORES) as pool:
        decks = list(pool.map(run_deck, DECKS))
    losses, stops = compare_losses(decks[0]), compare_stops(decks)
    RESULTS.mkdir(exist_ok=True)
    payload = {"decks": decks, "loss_checks": losses, "stop_checks": stops}
    (RESULTS / "quick_test.json").write_text(json.dumps(payload, indent=1))
    report = markdown(decks, losses, stops)
    (RESULTS / "quick_test.md").write_text(report)
    print(report)
    matched = sum(c["match"] for c in losses)
    print(f"LOSS ROWS MATCHED: {matched} of {len(losses)}")


if __name__ == "__main__":
    main()
