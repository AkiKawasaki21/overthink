"""Why does the backfire fade in bigger decks when the bot thinks once? A side question.

Looks at two bots in every open Leduc deck: the strong one, and the one with the most training.
Both think once with the simple kind, for so long that too little thinking cannot be the cause.
Then two possible causes are switched off, one at a time:
- Ties. Where the trained bot really mixes its moves, it keeps that mix. The new plan is used
  everywhere else.
- Hands the bot rules out. Its belief gets a little of even play, so that no hand of the opponent
  is impossible.

Usage: ./run python scripts/why_fade.py           computes everything (a few minutes)
       ./run python scripts/why_fade.py report    only rewrites the report
Writes results/why_fade.json and results/why_fade.md.
"""

import json
import os
import sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from overthink.intervals import Interval, typical
from overthink.leduc import Leduc, Strategy, make_leduc
from overthink.leduc_layout import from_fast, to_fast
from overthink.measures import LONG_BUDGET, STRONG_SHARE
from overthink.mixing import is_mixed, share_mixed
from overthink.runs import EVEN_START
from overthink.solver import uniform_strategy
from overthink.sweep import Group, levels_of, open_game, seeds_of, train
from overthink.tables import BUDGET, RESULTS, number, save, show, table

ROOT = Path(__file__).resolve().parent.parent
CORES = min(4, int(os.environ.get("CORES", 4)))
BLUR = 0.001  # the share of even play in the blurred belief
BOTS = {"strong": "strong bots", "most": "bots with the most training"}
SPLIT = 8  # ranks. Chosen after seeing the numbers, only to describe them.
LOSSES = {
    "trained": "Without thinking",
    "short": f"Thinks once, {BUDGET:,} steps",
    "long": f"Thinks once, {LONG_BUDGET:,} steps",
    "keeps_mixes": "The same, but keeps its old mixes",
    "blurred": "The same, but rules out no hand",
}
CAUSES = {"keeps_mixes": "Keeps its old mixes", "blurred": "Rules out no hand"}


def keep_mixes(old: Strategy, new: Strategy) -> Strategy:
    """The new plan, except where the old one really mixed."""
    pairs = zip(old.round2, new.round2, strict=True)
    return old._replace(round2=tuple(np.where(is_mixed(a), a, b) for a, b in pairs))


def blurred(game: Leduc, bot: Strategy) -> Strategy:
    """The same bot, but with a little even play in round one, so every hand can be there."""
    pairs = zip(bot.round1, uniform_strategy(game).round1, strict=True)
    return bot._replace(round1=tuple((1 - BLUR) * a + BLUR * b for a, b in pairs))


def look_at(game: Leduc, flat: np.ndarray) -> dict[str, float]:
    """One bot: its losses as shares of random play's loss, and its share of mixed play."""
    fast = open_game("leduc", game.ranks)
    bot = from_fast(game, flat)
    thought = fast.think(flat, "simple", "once", [BUDGET, LONG_BUDGET])
    new = from_fast(game, thought.strategies[-1])
    careful = fast.think(to_fast(game, blurred(game, bot)), "simple", "once", [LONG_BUDGET])
    unsure = bot._replace(round2=from_fast(game, careful.strategies[-1]).round2)
    losses = {
        "trained": fast.loss(flat),
        "short": float(thought.losses[0]),
        "long": float(thought.losses[1]),
        "keeps_mixes": fast.loss(to_fast(game, keep_mixes(bot, new))),
        "blurred": fast.loss(to_fast(game, unsure)),
    }
    random_play = fast.loss(fast.random_play())
    shares = {name: loss / random_play for name, loss in losses.items()}
    return {**shares, "mixed": share_mixed(game, bot)}


def run_deck(plan: Mapping, ranks: int) -> dict:
    """Both bots of one deck, for every random start."""
    game, group = make_leduc(ranks), Group("leduc", ranks, "full")
    seeds = [seed for seed in seeds_of(plan, "full") if seed != EVEN_START]
    trained = [train(plan, group, seed) for seed in seeds]
    fast = open_game("leduc", ranks)
    logs = np.log([bots.losses for bots in trained]).mean(axis=0)
    strong = int(np.argmax(np.exp(logs) <= STRONG_SHARE * fast.loss(fast.random_play())))
    levels = levels_of(plan, "full")
    return {
        "ranks": ranks,
        "passes": {"strong": levels[strong], "most": levels[-1]},
        "bots": {
            name: [look_at(game, bots.strategies[place]) for bots in trained]
            for name, place in (("strong", strong), ("most", -1))
        },
    }


def typical_of(deck: Mapping, bot: str, name: str) -> Interval:
    """One loss, or the share of mixed play, in percent."""
    return typical([100 * seed[name] for seed in deck["bots"][bot]])


def goes_away(deck: Mapping, bot: str, name: str) -> Interval:
    """The share of the loss after long thinking that is gone once a cause is switched off, in
    percent. Below zero, switching it off made things worse."""
    left = typical([seed[name] / seed["long"] for seed in deck["bots"][bot]])
    return Interval(*(100 * (1 - value) for value in (left.centre, left.high, left.low)))


def span(values: Iterable[float], unit: str = "%") -> str:
    """The lowest and the highest of some numbers, in words."""
    found = sorted(values)
    return f"{number(found[0])}{unit} to {number(found[-1])}{unit}"


def by_deck(decks: Sequence[Mapping], corner: str, rows: Mapping[str, Callable]) -> str:
    """One column for each deck."""
    cells = [[words, *(cell(deck) for deck in decks)] for words, cell in rows.items()]
    return table([corner, *(f"{deck['ranks']} ranks" for deck in decks)], cells)


def losses_table(decks: Sequence[Mapping], bot: str) -> str:
    rows: dict[str, Callable] = {
        words: lambda deck, name=name: show(typical_of(deck, bot, name))
        for name, words in LOSSES.items()
    }
    rows["Passes of training"] = lambda deck: f"{deck['passes'][bot]:,}"
    rows["Share of play that is a real mix, %"] = lambda deck: show(typical_of(deck, bot, "mixed"))
    return by_deck(decks, "Loss, % of random play's", rows)


def causes_table(decks: Sequence[Mapping], bot: str) -> str:
    rows: dict[str, Callable] = {
        words: lambda deck, name=name: show(goes_away(deck, bot, name))
        for name, words in CAUSES.items()
    }
    return by_deck(decks, "Share of the loss that goes away, %", rows)


def check_words(decks: Sequence[Mapping]) -> None:
    """Stop if the numbers no longer fit what the report says in words."""
    small = [deck for deck in decks if deck["ranks"] < SPLIT]
    big = [deck for deck in decks if deck["ranks"] >= SPLIT]
    harm = [typical_of(deck, "strong", "long").centre for deck in decks]
    late = harm[len(small) - 1 :]
    mixed = [typical_of(deck, "strong", "mixed").centre for deck in decks]

    def gone(some: Sequence[Mapping], name: str) -> list[float]:
        return [goes_away(deck, bot, name).centre for deck in some for bot in BOTS]

    claims = {
        "the harm falls quickly in small decks": late[0] < harm[0] / 5,
        "then it stays about the same": max(late) < 3 * min(late),
        "strong bots lose under 0.1% without thinking": all(
            typical_of(deck, "strong", "trained").centre < 100 * STRONG_SHARE for deck in decks
        ),
        "ties cause most of the harm in small decks": min(gone(small, "keeps_mixes")) > 50,
        "but not in big ones": max(gone(big, "keeps_mixes")) < 50,
        "hands ruled out are never the main cause": max(gone(decks, "blurred")) < 50,
        "ties get rarer, but much less than the harm": 1 < mixed[0] / mixed[-1] < 2,
    }
    wrong = [words for words, holds in claims.items() if not holds]
    if wrong:
        raise ValueError(f"the numbers no longer say that {'; that '.join(wrong)}")


def report(decks: Sequence[Mapping]) -> list[str]:
    check_words(decks)
    small = [deck for deck in decks if deck["ranks"] < SPLIT]
    big = [deck for deck in decks if deck["ranks"] >= SPLIT]
    first, last = decks[0], decks[-1]

    def strong(deck: Mapping, name: str) -> str:
        return f"{number(typical_of(deck, 'strong', name).centre)}%"

    def gone(some: Sequence[Mapping], name: str) -> str:
        return span(goes_away(deck, bot, name).centre for deck in some for bot in BOTS)

    late = span(typical_of(deck, "strong", "long").centre for deck in [small[-1], *big])
    parts = [
        "# Why the backfire fades in bigger decks",
        "Made by `scripts/why_fade.py`. Leduc, simple thinking, once per hand, 20 random "
        "starts, 95% intervals in brackets. A side question: reported, not scored. Where the "
        f"text splits the decks at {SPLIT} ranks, that was decided after seeing the numbers.",
        f"**It fades, and then it stops fading.** After {LONG_BUDGET:,} steps the strong bot "
        f"loses {strong(first, 'long')} of what random play loses with {first['ranks']} ranks "
        f"and {strong(small[-1], 'long')} with {small[-1]['ranks']}. From there to "
        f"{last['ranks']} ranks it stays between {late.replace(' to ', ' and ')}. Without "
        "thinking the same bots lose under 0.1% in every deck.",
        f"**Ties explain the small decks only.** With fewer than {SPLIT} ranks, most of the harm "
        "is in hands where the trained bot really mixes its moves. A fresh plan finds those moves "
        "equally good and picks its own mix. Keeping the old mix there takes away "
        f"{gone(small, 'keeps_mixes')} of the loss. With {SPLIT} ranks or more it takes away "
        f"{gone(big, 'keeps_mixes')}, where a number below zero means more harm.",
        "Bigger decks also have fewer ties, but the difference is too small to explain the fade: "
        f"a real mix is {strong(first, 'mixed')} of the strong bot's play with {first['ranks']} "
        f"ranks and {strong(last, 'mixed')} with {last['ranks']}.",
        "**Hands the bot rules out are not the main cause.** Making every hand possible takes "
        f"away {gone(decks, 'blurred')} of the loss, with no clear pattern.",
        "So the harm shrinks quickly at first, and ties cause most of it in small decks. We did "
        "not find one reason that covers every deck.",
    ]
    for name, words in BOTS.items():
        parts += [
            f"## {words.capitalize()}",
            losses_table(decks, name),
            causes_table(decks, name),
        ]
    return parts


def main() -> None:
    saved = RESULTS / "why_fade.json"
    if sys.argv[1:] == ["report"]:
        decks = json.loads(saved.read_text())["decks"]
    else:
        plan = json.loads((ROOT / "plan.json").read_text())
        sizes = plan["games"]["leduc"]["open"]
        with ProcessPoolExecutor(CORES) as pool:  # the slowest deck first
            found = pool.map(run_deck, [plan] * len(sizes), sorted(sizes, reverse=True))
            decks = sorted(found, key=lambda deck: deck["ranks"])
    print(save("why_fade", {"decks": decks}, report(decks)))


if __name__ == "__main__":
    main()
