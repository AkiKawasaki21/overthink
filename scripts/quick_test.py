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
from overthink.worth import crossings, training_needed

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
    helps = by_budget[best] < trained
    needed = training_needed(curve, by_budget[best]) if helps else None
    return {
        "passes": passes,
        "trained": trained,
        "best_budget": best,
        "best_thinking": by_budget[best],
        "longest_thinking": by_budget[max(BUDGETS)],
        "helps": helps,
        "worth_times_training": needed / passes if needed is not None else None,
        "worth_is_beyond_the_curve": helps and needed is None,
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
    """Check where thinking stops helping against the brief.

    The curves can cross more than once, so the brief's range should start at the first
    level that does not help and reach at least the last level that does.
    """
    checks = []
    for deck in decks:
        best = {r["passes"]: r["best_thinking"] / r["trained"] for r in deck["levels"]}
        longest = {r["passes"]: r["longest_thinking"] / r["trained"] for r in deck["levels"]}
        first_not_helping = next((p for p in LEVELS if best[p] >= 1.0), None)
        last_helping = max((p for p in LEVELS if best[p] < 1.0), default=None)
        low, high = BRIEF_STOPS[deck["ranks"]]
        match = first_not_helping == low and (last_helping or 0) <= high
        checks.append(
            {
                "ranks": deck["ranks"],
                "brief": [low, high],
                "first_not_helping": first_not_helping,
                "last_helping": last_helping,
                "ratio_best_budget": best,
                "ratio_longest_budget": longest,
                "crossings_best_budget": crossings(best),
                "crossings_longest_budget": crossings(longest),
                "match": match,
            }
        )
    return checks


def loss_table(losses: list[dict]) -> list[str]:
    """Rows comparing three-rank losses with the brief."""
    lines = [
        "| Passes | Trained: brief | ours | With thinking: brief | ours "
        "| Worth x training: brief | ours | Match |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for c in losses:
        b, o = c["brief"], c["ours"]
        worth = "none" if o[2] is None else f"{o[2]:.1f}"
        lines.append(
            f"| {c['passes']} | {b[0]:.3f} | {o[0]:.3f} | {b[1]:.3f} | {o[1]:.3f} "
            f"| {b[2] or 'none'} | {worth} | {'yes' if c['match'] else 'NO'} |"
        )
    return lines


def ratio_table(stops: list[dict], ratio: str, flips: str) -> list[str]:
    """Rows of loss with thinking divided by loss without it."""
    lines = [
        "| Ranks | " + " | ".join(str(p) for p in LEVELS) + " | Flips between |",
        "|---" * (len(LEVELS) + 2) + "|",
    ]
    for s in stops:
        cells = " | ".join(f"{s[ratio][p]:.2f}" for p in LEVELS)
        between = ", ".join(f"{a} and {b}" for a, b in s[flips]) or "never"
        lines.append(f"| {s['ranks']} | {cells} | {between} |")
    return lines


def markdown(decks: list[dict], losses: list[dict], stops: list[dict]) -> str:
    """The report, in plain words."""
    said = ", ".join(
        f"{s['ranks']} ranks: {s['brief'][0]}"
        + (f" to {s['brief'][1]}" if s["brief"][0] != s["brief"][1] else "")
        + (" (match)" if s["match"] else " (NO MATCH)")
        for s in stops
    )
    parts = [
        "# Quick test: brief versus our reproduction",
        "Made by `scripts/quick_test.py`. One run per deck, from the even start the brief used, so "
        "no intervals. `pilot.md` shows how much another start moves these numbers.",
        f"Random play, 3 ranks: brief {BRIEF_RANDOM_PLAY}, ours {decks[0]['random_play']:.4f}.",
        "## Loss per hand, 3 ranks",
        "\n".join(loss_table(losses)),
        "After 1 pass the trained bot still plays at random, because its average has only "
        "seen the starting strategy. So the 1-pass row compares thinking with no training.",
        "## Where thinking stops helping",
        "Each cell is loss with thinking divided by loss without it, by passes of training. "
        "Above 1 means thinking hurts.",
        "**Best budget, chosen in hindsight** (what the brief used). "
        f"The brief says it stops helping at: {said}.",
        "\n".join(ratio_table(stops, "ratio_best_budget", "crossings_best_budget")),
        f"**Always {max(BUDGETS):,} steps** (no hindsight, so a fairer test).",
        "\n".join(ratio_table(stops, "ratio_longest_budget", "crossings_longest_budget")),
    ]
    return "\n\n".join(parts) + "\n"


def main() -> None:
    with ProcessPoolExecutor(MAX_CORES) as pool:
        decks = list(pool.map(run_deck, DECKS))
    losses, stops = compare_losses(decks[0]), compare_stops(decks)
    RESULTS.mkdir(exist_ok=True)
    payload = {"decks": decks, "loss_checks": losses, "stop_checks": stops}
    (RESULTS / "quick_test.json").write_text(json.dumps(payload, indent=1, allow_nan=False))
    report = markdown(decks, losses, stops)
    (RESULTS / "quick_test.md").write_text(report)
    print(report)
    matched = sum(c["match"] for c in losses)
    stops_matched = sum(c["match"] for c in stops)
    print(f"LOSS ROWS MATCHED: {matched} of {len(losses)}")
    print(f"STOPPING POINTS MATCHED: {stops_matched} of {len(stops)}")


if __name__ == "__main__":
    main()
