"""Why do many steps of simple thinking make weak bots worse? Where does the harm sit?

In round two of Leduc a bot can raise and be raised again. Then it can only fold or call. Here the
bot thinks before every move as usual, but at some of its decisions it keeps the answer it had
from training. If the harm sits at those decisions, it must then disappear.

The extra guess (d) is about this: see GUESS_D.md. It was pushed before the new decks were run.
"""

from collections.abc import Mapping, Sequence
from typing import NamedTuple

from overthink.guesses import NEW_DECKS, TooEarlyError, changed_since, require_pushed
from overthink.intervals import Interval
from overthink.leduc import Strategy, make_leduc
from overthink.leduc_layout import from_fast, to_fast
from overthink.locks import ROOT
from overthink.measures import Curves
from overthink.patterns import MANY_STEPS, weak_ratio
from overthink.sweep import first_regrets, open_game
from overthink.tables import Group, measure

GUESS = "GUESS_D.md"
RULES = (GUESS, "overthink/last_call.py")
FEW = 16  # the best number of steps for a weak bot in every known deck
STEPS = (FEW, MANY_STEPS)
LEVELS = (1, 2, 3, 4, 6, 8, 12, 16)  # passes of training. The weak bot is among these in every deck
LAST_CALL = "last fold or call"
KEPT = {  # where the bot keeps its trained answer: places in round two, see ROUND_TREE
    "nowhere": (),
    LAST_CALL: (4, 5),  # it raised and was raised again
    "first answer to a raise": (2, 3),
    "check or raise": (0, 1),
}


class Losses(NamedTuple):
    """One random start: losses without thinking, and with it for every way of keeping answers."""

    trained: list[float]  # [level]
    thinking: dict[str, list[list[float]]]  # [where the old answer is kept][level][steps]


def require_guess(ranks: int) -> None:
    """Stop unless this deck may be run: a new deck needs all guesses on GitHub first."""
    require_pushed(ranks)
    if ranks in NEW_DECKS and (missing := changed_since("@{upstream}", ROOT, RULES)):
        raise TooEarlyError(f"leduc-{ranks} stays closed until GitHub has {', '.join(missing)}")


def keep_old(trained: Strategy, thinking: Strategy, places: Sequence[int]) -> Strategy:
    """The bot that thinks, but with its trained answers at these places in round two."""
    pairs = enumerate(zip(trained.round2, thinking.round2, strict=True))
    return thinking._replace(
        round2=tuple(old if place in places else new for place, (old, new) in pairs)
    )


def run_start(ranks: int, seed: int) -> Losses:
    """Train one bot, let it think before every move, and score it with some old answers kept."""
    require_guess(ranks)
    game, leduc = open_game("leduc", ranks), make_leduc(ranks)
    trained, thinking = [], {where: [] for where in KEPT}  # type: ignore[var-annotated]
    for flat in game.train(list(LEVELS), first_regrets(game, seed)):
        old = from_fast(leduc, flat)
        plans = game.think(flat, "simple", "every_move", list(STEPS)).strategies
        trained.append(float(game.loss(flat)))
        for where, places in KEPT.items():
            bots = [keep_old(old, from_fast(leduc, plan), places) for plan in plans]
            thinking[where].append([float(game.loss(to_fast(leduc, bot))) for bot in bots])
    return Losses(trained, thinking)


def groups(ranks: int, starts: Sequence[Losses]) -> dict[str, Group]:
    """The results in the form that the plan's measures read, for each way of keeping answers."""
    game = open_game("leduc", ranks)
    random_play = float(game.loss(game.random_play()))
    return {
        where: Group(
            [
                Curves(
                    levels=LEVELS,
                    budgets=STEPS,
                    random_play_loss=random_play,
                    trained=tuple(start.trained),
                    thinking=tuple(map(tuple, start.thinking[where])),
                    positions_per_level=2.0 * game.positions,
                    positions_per_hand=tuple((None,) * len(STEPS) for _ in LEVELS),
                )
                for start in starts
            ]
        )
        for where in KEPT
    }


def weak_bot(found: Mapping[str, Group]) -> dict[str, dict[int, Interval | None]]:
    """A weak bot's loss with thinking, divided by its loss without: [where][steps]."""
    return {
        where: {steps: measure(group, weak_ratio(steps)) for steps in STEPS}
        for where, group in found.items()
    }


def harm_is_gone(found: Mapping[str, Mapping[int, Interval | None]]) -> bool:
    """Guess (d) for one deck: with its trained answer at the last fold or call, a weak bot that
    thinks for many steps loses less than without thinking."""
    ratio = found[LAST_CALL][MANY_STEPS]
    return ratio is not None and ratio.centre < 1
