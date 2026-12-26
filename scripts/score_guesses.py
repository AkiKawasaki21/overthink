"""Which of the three guesses in GUESSES.md were right? Counts them on the five new decks.

What counts as right (overthink/judge.py) was pushed together with the guesses, before any of the
decks was run. This script only shows it, and stops if the rules changed since.

Usage: ./run python scripts/score_guesses.py    (after scripts/new_decks.py)
Reads GUESSES.md, results/new_decks, results/more_starts and results/runs.
Writes results/new_decks.json and results/new_decks.md.
"""

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

from overthink import judge, more_starts, patterns
from overthink.guesses import GUESSES, HOLDS, NAMES, RIVALS, TIMINGS, numbers_from, read
from overthink.judge import Count, Deck, Load, Many, Number, Speed
from overthink.locks import PREDICTION
from overthink.new_decks import RUNS as NEW_RUNS
from overthink.new_decks import STARTED, require_same_rules
from overthink.patterns import FEW_STEPS, MANY_STEPS
from overthink.runs import RUNS, Run
from overthink.tables import WAYS, Group, load_group, number, save, show, table
from scripts.locked_games import off
from scripts.patterns import Rates, rates_table, worth_by_steps, worth_table

ROOT = Path(__file__).resolve().parent.parent
IN_SHORT = {
    "a": f"The curves in {PREDICTION} also hold here",
    "b": f"Resolving stops helping after about {patterns.RATE} passes of training per step",
    "c": "With simple thinking before every move, a few steps are best, many are worse than none",
}


def truth_words(one: Number) -> str:
    """The real number. Bold, with how far the guess is off, if the guess was wrong."""
    if one.real is None:
        return "**does not exist**"
    words = show(one.interval or one.real)
    return words if one.right else f"**{words}**, off by {off(one.guess, one.real)}"


def numbers_table(found: Sequence[Number]) -> str:
    games = list(dict.fromkeys(one.game for one in found))
    rows = []
    for name in NAMES:
        for timing in TIMINGS:
            row = [one for one in found if (one.name, one.timing) == (name, timing)]
            cells = [f"{number(one.guess)} → {truth_words(one)}" for one in row]
            right = judge.count(row)
            rows.append([NAMES[name], WAYS[timing], *cells, f"{right.right} of {right.asked}"])
    heads = [f"{game.removeprefix('leduc-')} ranks" for game in games]
    return table(["Number", "Thinking", *heads, "Right"], rows)


def by_game(speeds: Sequence[Speed]) -> dict[tuple[str, str], Rates]:
    """The rates as the table wants them: a row for each deck and timing."""
    rows: dict[tuple[str, str], Rates] = {}
    for one in speeds:
        rows.setdefault((one.game, one.timing), {})[one.steps] = one.rate
    return rows


def summary_table(parts: Mapping[str, Sequence[judge.Part]]) -> str:
    rows = []
    for letter, some in parts.items():
        right, wholly = judge.count(some), judge.count_wholly(some)
        rows.append(
            [
                f"({letter})",
                IN_SHORT[letter],
                f"{right.right} of {right.asked}",
                f"{wholly.right} of {wholly.asked}",
                f"**{'yes' if right.holds else 'no'}**",
            ]
        )
    head = ["Guess", "In short", "Parts right", "Right with the whole 95% interval", "Holds?"]
    return table(head, rows)


def rival_words(found: Sequence[Number]) -> str:
    copies = Count(sum(one.copy_right for one in found), len(found))
    return (
        f"**The rival.** Copying the nearest smaller deck of the plan gets {copies.right} of "
        f"{copies.asked} right, and the curves {judge.count(found).right}."
    )


class Copied(NamedTuple):
    """Guess (b) against its rival: the same rate in the nearest smaller deck of the plan."""

    near: int  # copies within the same factor of the truth
    closer: int  # copies that are closer to the truth than the guess is
    asked: int


def copied_rates(speeds: Sequence[Speed], old: Load) -> Copied:
    pairs = []
    for one in speeds:
        rival = f"leduc-{RIVALS[int(one.game.removeprefix('leduc-'))]}"
        copy = patterns.rate_of(old(rival, patterns.RATE_KIND, one.timing), one.steps).middle
        if copy is not None and one.rate.middle is not None:
            pairs.append((off_by(copy, one.rate.middle), off_by(patterns.RATE, one.rate.middle)))
    return Copied(
        near=sum(copy <= patterns.RATE_WITHIN for copy, _ in pairs),
        closer=sum(copy < guess for copy, guess in pairs),
        asked=len(speeds),
    )


def off_by(guess: float, truth: float) -> float:
    return max(guess / truth, truth / guess)


def whole_decks(speeds: Sequence[Speed]) -> Count:
    """Decks in which every rate is right. The rates of one deck are not independent."""
    games = {one.game for one in speeds}
    right = [game for game in games if all(one.right for one in speeds if one.game == game)]
    return Count(len(right), len(games))


def rate_words(speeds: Sequence[Speed], copies: Copied) -> str:
    decks = whole_decks(speeds)
    return (
        "**Two warnings.** The rates of one deck go up and down together, so they are not "
        f"{copies.asked} separate tests. Counted by decks, all rates are right in {decks.right} of "
        f"{decks.asked}. And the new decks lie between known ones: copying the nearest smaller "
        f"deck of the plan gets {copies.near} of {copies.asked} right, and it is closer to the "
        f"truth than {patterns.RATE} in {copies.closer}."
    )


def report(
    found: Sequence[Number],
    speeds: Sequence[Speed],
    decks: Sequence[Deck],
    load: Load,
    copies: Copied,
) -> list[str]:
    few = f"{FEW_STEPS[0]} to {FEW_STEPS[-1]}"
    return [
        "# Five new decks: which guesses were right?",
        f"Made by `scripts/score_guesses.py`. [{GUESSES}](../{GUESSES}) and the rules that judge "
        "it were on GitHub before anyone trained or thought on these decks. Full training passes, "
        "20 random starts, 95% intervals in brackets. None of the nine answers depends on this.",
        summary_table({"a": found, "b": speeds, "c": decks}),
        f"A guess holds if at least {HOLDS:.0%} of its parts are right.",
        f"## (a) The curves in {PREDICTION}",
        "The guess, then the truth. Bold: the guess was wrong. Passes after which simple thinking "
        f"once stops helping: from {len(more_starts.SEEDS)} new random starts.",
        numbers_table(found),
        rival_words(found),
        "## (b) Passes of training per step at which resolving stops helping",
        rates_table(by_game(speeds)),
        f"Bold: more than a factor of {patterns.RATE_WITHIN} away from {patterns.RATE}.",
        rate_words(speeds, copies),
        "## (c) Worth of simple thinking before every move for a weak bot, by number of steps",
        f"(c) holds if the best number of steps is {few} and the bot loses more with "
        f"{MANY_STEPS:,} steps than without thinking, so that they are worth less than 1.",
        worth_table(load, [deck.game for deck in decks]),
    ]


def content_of(
    found: Sequence[Number],
    speeds: Sequence[Speed],
    decks: Sequence[Deck],
    load: Load,
    copies: Copied,
) -> dict[str, object]:
    """Every number, for other scripts."""
    parts: dict[str, Sequence[judge.Part]] = {"a": found, "b": speeds, "c": decks}
    return {
        "counts": {
            letter: {
                "right": judge.count(some)._asdict(),
                "wholly": judge.count_wholly(some)._asdict(),
                "holds": judge.count(some).holds,
            }
            for letter, some in parts.items()
        },
        "copies_right": sum(one.copy_right for one in found),
        "copied_rates": copies._asdict(),
        "whole_decks": whole_decks(speeds)._asdict(),
        "rivals": {f"leduc-{new}": f"leduc-{old}" for new, old in RIVALS.items()},
        "a": [
            {**one._asdict(), "interval": one.interval and one.interval._asdict()} for one in found
        ],
        "b": [
            {
                "game": one.game,
                "timing": one.timing,
                "steps": one.steps,
                "middle": one.rate.middle,
                "interval": one.rate.interval and one.rate.interval._asdict(),
            }
            for one in speeds
        ],
        "c": [{**one._asdict(), "many": one.many and one.many._asdict()} for one in decks],
        "worth_every_move": {
            one.game: {
                str(steps): cell and cell._asdict()
                for steps, cell in worth_by_steps(load, one.game).items()
            }
            for one in decks
        },
    }


def loader(runs: Path) -> Load:
    return lambda game, kind, timing: load_group(runs, Run(game, "full", kind), timing)


def many_starts(game: str) -> Group:
    ranks = int(game.removeprefix("leduc-"))
    return Group(more_starts.load_deck(ROOT / more_starts.FOLDER, ranks))


def judged(
    numbers: Mapping, new: Load, many: Many, old: Load
) -> tuple[list[Number], list[Speed], list[Deck]]:
    """All three guesses, for the decks that `numbers` names."""
    games = list(numbers["a"])
    return (
        judge.first_guess(numbers, new, many, old),
        judge.second_guess(new, games),
        judge.third_guess(new, games),
    )


def main() -> int:
    if not (ROOT / STARTED).exists():
        print("Run scripts/new_decks.py first.")
        return 1
    started = json.loads((ROOT / STARTED).read_text())
    require_same_rules(started)
    numbers = read((ROOT / GUESSES).read_text())
    if numbers != numbers_from((ROOT / PREDICTION).read_text()):
        raise ValueError(f"{GUESSES} does not say what the rules judge")
    new, old = loader(ROOT / NEW_RUNS), loader(ROOT / RUNS)
    parts = judged(numbers, new, many_starts, old)
    copies = copied_rates(parts[1], old)
    content = {**content_of(*parts, new, copies), "started": started}
    print(save("new_decks", content, report(*parts, new, copies)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
