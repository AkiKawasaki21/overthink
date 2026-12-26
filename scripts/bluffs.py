"""Why does simple thinking stop helping so early with 16 ranks? A side question.

Looked at after the scored results were in, because 16 ranks breaks the pattern of the smaller
decks. 20 ranks was added once the locked games were open. In every Leduc deck the bot thinks once
with the simple kind. Two things are measured:
- Where the harm is. The bot keeps its old plan in one part of round two and uses the new plan
  everywhere else.
- Whether a perfect opponent lies. The thinking bot believes that a player who raises is strong
  and that one who checks is weak. So how often do the weakest hands raise (a bluff), and how often
  do the strongest check (a trap), compared with what the trained bot itself does? And does the
  thinking bot fold too often to a bluff?

Usage: ./run python scripts/bluffs.py           computes everything (a minute or two)
       ./run python scripts/bluffs.py report    only rewrites the report
Writes results/bluffs.json and results/bluffs.md.
"""

import json
import os
import sys
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from overthink.betting import walk_down
from overthink.intervals import Interval, interval, typical
from overthink.leduc import OUTCOMES, Leduc, Strategy, make_leduc
from overthink.leduc_layout import from_fast, to_fast
from overthink.measures import STRONG_SHARE
from overthink.opponent import SECOND, habit, perfect_lies
from overthink.runs import EVEN_START
from overthink.sweep import Group, levels_of, open_game, seeds_of, train
from overthink.tables import BUDGET, RESULTS, number, save, show, table

ROOT = Path(__file__).resolve().parent.parent
CORES = min(4, int(os.environ.get("CORES", 4)))
ODD = 16  # ranks: the deck that breaks the pattern
PASSES = 96  # chosen after seeing the results: between the stopping points of 16 and 13 ranks
FEW = 4  # the weakest and the strongest quarter of the hands
NEXT_TO_IT = 10  # ranks: the other decks from here up are compared with the odd one
FAR_LESS = 4  # one spot matters this many times less in those decks, at least
CHECKED, RERAISED = 0, 3  # ways to end round one: two checks; a raise, a re-raise and a call
AFTER_RAISE, FOLD = 2, 0  # a place in either round, and a move there, see ROUND_TREE
BOTS = {"same": f"Bots with {PASSES} passes of training", "strong": "Strong bots"}
RATIOS = {
    "thinks": "Loss with thinking ÷ loss without",
    "old_after_reraise": "The same, but keeps its old plan after a raise and a re-raise",
    "old_after_checks": "The same, but keeps its old plan after two checks",
}
SHARES = {
    "folds_without": "Folds to a bluff after a raise and a re-raise, %: without thinking",
    "folds_thinking": "Folds to a bluff after a raise and a re-raise, %: with thinking",
    "bluffs_itself": "Bluff, trained bot itself: weakest hands that raise and call a re-raise, %",
    "bluffed": "Bluff, perfect opponent of the thinking bot, %",
    "traps_itself": "Trap, trained bot itself: strongest hands that check back, %",
    "trapped": "Trap, perfect opponent of the thinking bot, %",
}


def keep_old(old: Strategy, new: Strategy, ending: int) -> Strategy:
    """The new plan, but the old one in every hand where round one ended in this way."""
    here = (np.arange(OUTCOMES) == ending)[None, :, None, None]
    pairs = zip(old.round2, new.round2, strict=True)
    return old._replace(round2=tuple(np.where(here, a, b) for a, b in pairs))


def folds_to_a_bluff(game: Leduc, bot: Strategy, plan: Strategy) -> float:
    """Round one was a raise, a re-raise by the bot, and a call by one of the weakest hands. Now
    that hand raises again. How often does the bot fold if it follows `plan`?"""
    weak = (np.arange(game.ranks) < max(1, game.ranks // FEW)).astype(float)
    own = walk_down(SECOND, bot.round1, np.ones(game.ranks))
    chance = np.einsum("kij,j->ki", game.deal_with_public, weak) * own.ends[RERAISED]
    folds = plan.round2[AFTER_RAISE][FOLD, RERAISED]  # [public card, hand]
    return float((chance * folds).sum() / chance.sum())


def look_at(game: Leduc, flat: np.ndarray) -> dict[str, float]:
    """One bot: losses, and how often its perfect opponent lies."""
    fast, bot = open_game("leduc", game.ranks), from_fast(game, flat)
    new = from_fast(game, fast.think(flat, "simple", "once", [BUDGET]).strategies[0])
    own, perfect, few = habit(bot), perfect_lies(game, new), max(1, game.ranks // FEW)
    trained = fast.loss(flat)
    plans = {
        "thinks": new,
        "old_after_reraise": keep_old(bot, new, RERAISED),
        "old_after_checks": keep_old(bot, new, CHECKED),
    }
    ratios = {name: fast.loss(to_fast(game, plan)) / trained for name, plan in plans.items()}
    shares = {
        "bluffs_itself": own.raises_and_calls[:few],
        "bluffed": perfect.raises_and_calls[:few],
        "traps_itself": own.checks_back[-few:],
        "trapped": perfect.checks_back[-few:],
    }
    return {
        **ratios,
        **{name: float(hands.mean()) for name, hands in shares.items()},
        "folds_without": folds_to_a_bluff(game, bot, bot),
        "folds_thinking": folds_to_a_bluff(game, bot, new),
    }


def run_deck(plan: Mapping, ranks: int) -> dict:
    """Both bots of one deck, for every random start."""
    game, group, fast = make_leduc(ranks), Group("leduc", ranks, "full"), open_game("leduc", ranks)
    seeds = [seed for seed in seeds_of(plan, "full") if seed != EVEN_START]
    trained = [train(plan, group, seed) for seed in seeds]
    losses = np.exp(np.log([bots.losses for bots in trained]).mean(axis=0))
    levels = levels_of(plan, "full")
    strong = int(np.argmax(losses <= STRONG_SHARE * fast.loss(fast.random_play())))
    places = {"same": levels.index(PASSES), "strong": strong}
    return {
        "ranks": ranks,
        "passes": {name: levels[place] for name, place in places.items()},
        "bots": {
            name: [look_at(game, bots.strategies[place]) for bots in trained]
            for name, place in places.items()
        },
    }


def read(deck: Mapping, bot: str, name: str) -> Interval:
    """A ratio, averaged on logs, or a share of hands in percent."""
    values = [seed[name] for seed in deck["bots"][bot]]
    if name in RATIOS:
        return typical(values)
    found = interval([100 * value for value in values], lambda some: sum(some) / len(some))
    return Interval(found.centre, max(found.low, 0.0), min(found.high, 100.0))


def deck_table(decks: Sequence[Mapping], bot: str) -> str:
    rows: dict[str, Callable] = {
        words: lambda deck, name=name: show(read(deck, bot, name))
        for name, words in (RATIOS | SHARES).items()
    }
    cells = [[words, *(cell(deck) for deck in decks)] for words, cell in rows.items()]
    passes = ["Passes of training", *(f"{deck['passes'][bot]:,}" for deck in decks)]
    return table(["", *(f"{deck['ranks']} ranks" for deck in decks)], [passes, *cells])


def split(decks: Sequence[Mapping]) -> tuple[list, list, Mapping]:
    """The small decks, the big ones that follow the pattern, and the odd one."""
    small = [deck for deck in decks if deck["ranks"] < NEXT_TO_IT]
    near = [deck for deck in decks if deck["ranks"] >= NEXT_TO_IT and deck["ranks"] != ODD]
    return small, near, next(deck for deck in decks if deck["ranks"] == ODD)


def in_a_row(words: Sequence[str]) -> str:
    """`10, 13 and 20`"""
    return " and ".join([", ".join(words[:-1]), words[-1]] if len(words) > 1 else words)


def check_words(decks: Sequence[Mapping]) -> None:
    """Stop if the numbers no longer fit what the report says in words."""
    small, near, odd = split(decks)

    def change(deck: Mapping) -> float:
        with_all, without = (read(deck, "same", n).centre for n in ("thinks", "old_after_reraise"))
        return abs(with_all - without)

    bluffed = {deck["ranks"]: read(deck, "same", "bluffed") for deck in (*near, odd)}
    trap = read(odd, "strong", "trapped")
    claims = {
        "a bigger deck was run too": near[-1]["ranks"] > ODD,
        "thinking hurts these bots in the odd deck": read(odd, "same", "thinks").low > 1,
        "it still helps in the decks next to it": all(
            read(deck, "same", "thinks").centre < 1 for deck in near
        ),
        "one spot decides that": read(odd, "same", "old_after_reraise").high < 1,
        "that spot matters far less in the decks next to it": max(map(change, near))
        < change(odd) / FAR_LESS,
        "bluffing pays most in the odd deck": bluffed.pop(ODD).low
        > max(found.high for found in bluffed.values()),
        "the thinking bot folds more often": read(odd, "same", "folds_thinking").low
        > read(odd, "same", "folds_without").high,
        "it hardly ever pays in small decks": all(
            read(deck, "same", "bluffed").centre < read(near[0], "same", "bluffed").centre
            for deck in small
        ),
        "strong bots are hurt after two checks": read(odd, "strong", "old_after_checks").low
        <= 1
        < read(odd, "strong", "thinks").low,
        "a perfect opponent sets traps there": trap.low
        > max(read(deck, "strong", "trapped").centre for deck in (*small, *near)),
    }
    wrong = [words for words, holds in claims.items() if not holds]
    if wrong:
        raise ValueError(f"the numbers no longer say that {'; that '.join(wrong)}")


def report(decks: Sequence[Mapping]) -> list[str]:
    check_words(decks)
    small, near, odd = split(decks)
    ranks, others = ODD, in_a_row([str(deck["ranks"]) for deck in near])
    before = [deck for deck in (*small, *near) if deck["ranks"] < ODD]
    after = [deck for deck in near if deck["ranks"] > ODD]

    def here(bot: str, name: str, unit: str = "") -> str:
        found = read(odd, bot, name)
        return f"{number(found.centre)}{unit} ({number(found.low)} to {number(found.high)})"

    def most(some: Sequence[Mapping], bot: str, name: str) -> str:
        return f"{number(max(read(deck, bot, name).centre for deck in some))}%"

    steps = ", ".join(
        f"{number(read(deck, 'same', 'bluffed').centre)}% with {deck['ranks']} ranks"
        for deck in near
    )
    later = ", ".join(
        f"with {deck['ranks']} ranks {number(read(deck, 'strong', 'trapped').centre)}%"
        for deck in after
    )
    parts = [
        f"# Why does {ranks} ranks break the pattern?",
        "Made by `scripts/bluffs.py`. Leduc, simple thinking, once per hand, "
        f"{BUDGET:,} steps, 20 random starts, 95% intervals in brackets. A side question: "
        "reported, not scored, and looked at only after the scored results were in. "
        f"{PASSES} passes were also chosen afterwards, because they lie between the stopping "
        f"points of {ranks} and {before[-1]['ranks']} ranks. "
        + "".join(f"{deck['ranks']} ranks was a locked game and came last. " for deck in after)
        + "Weakest and strongest mean a quarter of the hands, at least one.",
        f"**The puzzle.** In bigger decks, thinking once keeps helping for longer. Not with "
        f"{ranks} ranks: there it stops much earlier than with {others}. After {PASSES} passes of "
        f"training, thinking multiplies the loss by {here('same', 'thinks')}. With {others} ranks "
        "the middle value is still below 1.",
        f"**After {PASSES} passes, bluffing pays most with {ranks} ranks.** "
        "The thinking bot trusts what the opponent's moves say about its cards. It believes that a "
        "player who raises and then calls "
        f"a re-raise is strong. With {ranks} ranks the trained bot does that with its weakest "
        f"hands only {here('same', 'bluffs_itself', '%')} of the time. A perfect opponent of the "
        f"thinking bot does it {here('same', 'bluffed', '%')} of the time. That is {steps}, and "
        f"{most(small, 'same', 'bluffed')} at most in smaller decks. It pays because the bot folds "
        f"too often: when such a hand raises again, it folds {here('same', 'folds_thinking', '%')} "
        f"of the time with thinking and {here('same', 'folds_without', '%')} without.",
        f"**With {ranks} ranks that one spot decides the answer.** If the bot keeps its old plan "
        "after a raise and a re-raise, thinking multiplies the loss by "
        f"{here('same', 'old_after_reraise')}, so it would still help. With {others} ranks this "
        "makes far less difference.",
        f"**Strong bots with {ranks} ranks are hurt somewhere else: after two checks.** There the "
        "bot believes that the opponent is weak. A perfect opponent sets a trap: it checks its "
        f"strongest hands {here('strong', 'trapped', '%')} of the time, against "
        f"{here('strong', 'traps_itself', '%')} for the trained bot. In smaller decks that is "
        f"{most(before, 'strong', 'trapped')} at most, {later}. Keeping the old plan there takes "
        f"the loss from {here('strong', 'thinks')} times to "
        f"{here('strong', 'old_after_checks')} times what it is without thinking.",
        f"**What we do not know:** why such lies pay most with {ranks} ranks. Before "
        f"{in_a_row([str(deck['ranks']) for deck in after])} ranks was run, this report said that "
        f"bluffing pays more and more in bigger decks. That was wrong: against bots with {PASSES} "
        "passes it pays less again there. A smooth rule cannot tell which deck is the odd one.",
        f"**Added at STOP 3: {ranks} ranks is not alone.** Some of the five new decks stop early "
        "too. [why_early.md](why_early.md) makes the same check on them.",
    ]
    for name, words in BOTS.items():
        parts += [f"## {words}", deck_table(decks, name)]
    return parts


def main() -> None:
    saved = RESULTS / "bluffs.json"
    if sys.argv[1:] == ["report"]:
        decks = json.loads(saved.read_text())["decks"]
    else:
        plan = json.loads((ROOT / "plan.json").read_text())
        sizes = [*plan["games"]["leduc"]["open"], *plan["games"]["leduc"]["locked"]]
        with ProcessPoolExecutor(CORES) as pool:  # the slowest deck first
            found = pool.map(run_deck, [plan] * len(sizes), sorted(sizes, reverse=True))
            decks = sorted(found, key=lambda deck: deck["ranks"])
    print(save("bluffs", {"decks": decks}, report(decks)))


if __name__ == "__main__":
    main()
