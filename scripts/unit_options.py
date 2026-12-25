"""Compare ways to put training and thinking on one scale. Feeds PLAN.md.

Usage: ./run python scripts/unit_options.py
Writes results/unit_options.json and results/unit_options.md. Takes a few seconds.
Uses only the four deck sizes from the quick test, so no new game is looked at.
"""

import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from overthink.cost import (
    positions_per_pass,
    positions_per_thinking_step,
    thinking_positions_per_hand,
)
from overthink.leduc import OUTCOMES, make_leduc
from overthink.score import loss_per_hand
from overthink.solver import average_strategy, start_training, train
from overthink.thinking import think_simple
from overthink.worth import break_even_hands, training_needed

RESULTS = Path(__file__).resolve().parent.parent / "results"
MAX_CORES = 4
DECKS = [3, 5, 8, 13]
LEVELS = [2, 4, 8, 16, 24, 32, 64, 96]
BUDGETS = [2**k for k in range(11)]
LONGEST = max(BUDGETS)
CURVE_PASSES = 256
TIMED_PASSES = 40
TIMING_REPEATS = 5


def compare(game, trained, curve: list, passes: int, budget: int, thinking_loss: float) -> dict:
    """One training level and one budget, on every scale."""
    needed = training_needed(curve, thinking_loss)
    extra = None if needed is None else max(needed - passes, 0.0)
    per_hand = thinking_positions_per_hand(game, trained, budget)
    spots = OUTCOMES * game.ranks
    store_everything = spots * budget * positions_per_thinking_step(game)
    pass_cost = positions_per_pass(game)
    return {
        "passes": passes,
        "budget": budget,
        "loss_trained": curve[passes - 1],
        "loss_thinking": thinking_loss,
        "worth_times_training": None if needed is None else needed / passes,
        "positions_per_hand": per_hand,
        "break_even_hands": None if extra is None else break_even_hands(extra, pass_cost, per_hand),
        "extra_training_over_stored_thinking": None
        if extra is None
        else extra * pass_cost / store_everything,
    }


def run_deck(ranks: int) -> dict:
    """Every level and budget for one deck size."""
    game = make_leduc(ranks)
    state = start_training(game)
    curve, bots = [], {}
    for passes in range(1, CURVE_PASSES + 1):
        state = train(game, state, 1)
        trained = average_strategy(state)
        curve.append(loss_per_hand(game, trained))
        if passes in LEVELS:
            bots[passes] = trained
    rows = []
    for passes, trained in bots.items():
        thought = think_simple(game, trained, BUDGETS)
        rows += [
            compare(game, trained, curve, passes, b, loss_per_hand(game, thought[b]))
            for b in BUDGETS
        ]
    return {
        "ranks": ranks,
        "thinking_spots": OUTCOMES * ranks,
        "positions_per_pass": positions_per_pass(game),
        "positions_per_thinking_step": positions_per_thinking_step(game),
        "rows": rows,
    }


def milliseconds_per_pass(ranks: int) -> float:
    """Best of several timings, alone on one core."""
    game = make_leduc(ranks)
    state = train(game, start_training(game), 1)
    times = []
    for _ in range(TIMING_REPEATS):
        begin = time.perf_counter()
        train(game, state, TIMED_PASSES)
        times.append((time.perf_counter() - begin) / TIMED_PASSES)
    return 1000 * min(times)


def pick(deck: dict, passes: int, budget: int) -> dict:
    return next(r for r in deck["rows"] if r["passes"] == passes and r["budget"] == budget)


def best_value(deck: dict, passes: int) -> dict:
    """The budget that pays for itself over the most hands."""
    rows = [r for r in deck["rows"] if r["passes"] == passes]
    return max(rows, key=lambda r: r["break_even_hands"] or 0.0)


def show(value: float | None, digits: int) -> str:
    """A number, or a plain note if more training than we ran would be needed."""
    return f"over {CURVE_PASSES} passes" if value is None else f"{value:.{digits}f}"


def markdown(decks: list[dict], timings: dict[int, float]) -> str:
    """The report, in plain words."""
    first, last = decks[0], decks[-1]
    more = last["positions_per_pass"] / first["positions_per_pass"]
    slower = timings[last["ranks"]] / timings[first["ranks"]]
    lines = [
        "# Putting training and thinking on one scale",
        "",
        "Made by `scripts/unit_options.py` from the four deck sizes in the quick test.",
        "Simple thinking, once per hand. One run per deck, from the even start the brief used, so "
        "no intervals. `pilot.md` shows how much another start moves these numbers. Timings vary.",
        "",
        "## What one pass and one thinking step cost",
        "",
        "| Ranks | Thinking spots | Positions per pass | Positions per thinking step "
        "| Steps for the price of a pass | Time per pass (ms) |",
        "|---|---|---|---|---|---|",
    ]
    for d in decks:
        ratio = d["positions_per_pass"] / d["positions_per_thinking_step"]
        lines.append(
            f"| {d['ranks']} | {d['thinking_spots']} | {d['positions_per_pass']:,} "
            f"| {d['positions_per_thinking_step']:,} | {ratio:.0f} | {timings[d['ranks']]:.2f} |"
        )
    lines += [
        "",
        f"From {first['ranks']} to {last['ranks']} ranks a pass visits {more:.0f} times more "
        f"positions but takes only {slower:.1f} times longer in this code, because the computer "
        "handles many hands at once. Time measures the code, not the game.",
    ]
    for passes in (4, 16, 64):
        lines += [
            "",
            f"## After {passes} passes of training",
            "",
            "| Ranks | Loss trained | Loss, 1,024 steps | Worth x training "
            "| Break-even hands, 1,024 steps | Best-value steps | Loss there "
            "| Break-even hands there | If all thinking is stored |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for d in decks:
            long, best = pick(d, passes, LONGEST), best_value(d, passes)
            hands = best["break_even_hands"]
            lines.append(
                f"| {d['ranks']} | {long['loss_trained']:.3f} | {long['loss_thinking']:.3f} "
                f"| {show(long['worth_times_training'], 2)} | {show(long['break_even_hands'], 1)} "
                f"| {best['budget'] if hands else 'none'} "
                f"| {show(best['loss_thinking'], 3) if hands else 'none'} | {show(hands, 0)} "
                f"| {show(best['extra_training_over_stored_thinking'], 2)} |"
            )
    top = max(r["extra_training_over_stored_thinking"] or 0 for d in decks for r in d["rows"])
    lines += [
        "",
        "The last column supposes the bot remembers every position it has thought about, so it "
        "pays once. It is the matching extra training divided by that total. Below 1 means "
        f"training is cheaper. The highest value anywhere in this test is {top:.2f}.",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    with ProcessPoolExecutor(MAX_CORES) as pool:
        decks = list(pool.map(run_deck, DECKS))
    timings = {ranks: milliseconds_per_pass(ranks) for ranks in DECKS}
    payload = {"decks": decks, "milliseconds_per_pass": timings}
    (RESULTS / "unit_options.json").write_text(json.dumps(payload, indent=1, allow_nan=False))
    report = markdown(decks, timings)
    (RESULTS / "unit_options.md").write_text(report)
    print(report)


if __name__ == "__main__":
    main()
