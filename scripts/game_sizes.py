"""Count positions in every planned game. Counting only: nothing is trained or scored.

Usage: ./run python scripts/game_sizes.py
Writes results/game_sizes.json and results/game_sizes.md. Safe for locked games,
because the size of a game says nothing about how well thinking works in it.
"""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pyspiel

from overthink.cost import positions_in_game
from overthink.leduc import OUTCOMES, make_leduc

ROOT = Path(__file__).resolve().parent.parent
MAX_CORES = 4


def spiel_name(family: str, size: int) -> str:
    """The OpenSpiel game we will match."""
    if family == "liars_dice":
        return f"liars_dice(numdice=1,dice_sides={size})"
    return f"goofspiel(imp_info=True,points_order=descending,num_cards={size})"


def is_private_deal(state) -> bool:
    """Chance before anyone has acted. Leduc counts leave this out, so every game does."""
    return state.is_chance_node() and all(move.player < 0 for move in state.full_history())


def walk(name: str) -> int:
    """Count every position by visiting each one."""
    count, stack = 0, [pyspiel.load_game(name).new_initial_state()]
    while stack:
        state = stack.pop()
        count += not is_private_deal(state)
        if state.is_simultaneous_node():
            for first in state.legal_actions(0):
                for second in state.legal_actions(1):
                    after = state.clone()
                    after.apply_actions([first, second])
                    stack.append(after)
        elif not state.is_terminal():
            stack.extend(state.child(action) for action in state.legal_actions())
    return count


def thinking_spots(family: str, size: int) -> int:
    """Public situations after the opening where thinking can start, not counting turns that
    leave only one legal move."""
    if family == "leduc":
        return OUTCOMES * size  # round-one betting that reaches round two, times public card
    if family == "liars_dice":
        return 2 ** (2 * size - 1) - 1  # all rows of rising bids without the highest one
    return sum(3**rounds for rounds in range(1, size - 1))  # win, tie or lose each past round


def measure(task: tuple[str, int, bool]) -> dict:
    family, size, locked = task
    if family == "leduc":
        positions = positions_in_game(make_leduc(size))
    else:
        positions = walk(spiel_name(family, size))
    return {
        "family": family,
        "size": size,
        "locked": locked,
        "positions": positions,
        "thinking_spots": thinking_spots(family, size),
    }


def markdown(rows: list[dict]) -> str:
    names = {
        "leduc": "Leduc, ranks",
        "liars_dice": "Liar's Dice, sides",
        "goofspiel": "Goofspiel, cards",
    }
    lines = [
        "# How big is each game?",
        "",
        "Made by `scripts/game_sizes.py`. Leduc counts treat the two suits as one. The private "
        "deal at the start is not counted.",
        "",
        "| Game | Size | Positions | Places to think | Status |",
        "|---|---|---|---|---|",
    ]
    lines += [
        f"| {names[r['family']]} | {r['size']} | {r['positions']:,} | {r['thinking_spots']:,} "
        f"| {'**locked**' if r['locked'] else 'open'} |"
        for r in rows
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    games = json.loads((ROOT / "plan.json").read_text())["games"]
    tasks = [
        (family, size, status == "locked")
        for family, sizes in games.items()
        for status in ("open", "locked")
        for size in sizes[status]
    ]
    with ProcessPoolExecutor(MAX_CORES) as pool:
        rows = list(pool.map(measure, tasks))
    (ROOT / "results/game_sizes.json").write_text(json.dumps(rows, indent=1))
    report = markdown(rows)
    (ROOT / "results/game_sizes.md").write_text(report)
    print(report)


if __name__ == "__main__":
    main()
