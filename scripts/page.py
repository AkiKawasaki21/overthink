"""Builds the demo page: one HTML file with two sliders that loads nothing from the internet.

The words are in page/template.html, the look in page/page.css, the behaviour in page/page.js.
This script puts them into page/index.html together with the saved results. The page's own security
policy forbids every connection, and allows only this one script and this one style by checksum.

Usage: ./run python scripts/page.py    (after two_sliders.py, one_hand.py and last_call.py all)
"""

import base64
import hashlib
import json
import math
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from overthink.last_call import FEW
from overthink.patterns import MANY_STEPS
from overthink.tables import RESULTS
from scripts.paper_numbers import Fact, from_file, true

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "page"
READS = ("two_sliders", "one_hand", "last_call")  # results files, in the order `build` wants them
HANDS = 100  # losses are shown for this many hands
STRONG = 64  # rounds of practice in the second thing to try


def read(name: str) -> Any:
    return json.loads((RESULTS / f"{name}.json").read_text())


def chips(loss: float) -> str:
    """Chips lost in 100 hands, as the page's script writes them."""
    lost = HANDS * loss
    return f"{lost:,.0f}" if lost >= 9.95 else f"{lost:.2g}"


def loss_at(sliders: Mapping, training: int, steps: int, kind: str) -> tuple[float, str]:
    """The thinker's loss at one position of the sliders, and who wins there."""
    row, column = sliders["training"].index(training), sliders["steps"].index(steps)
    found = sliders["kinds"][kind]
    return found["loss"][row][column], found["winner"][row][column]


def least_safe_steps(sliders: Mapping) -> list[float]:
    """For each amount of practice, the fewest steps of safe thinking that help. Endless if none."""
    return [
        next(
            (s for s, who in zip(sliders["steps"], row, strict=True) if who == "thinker"), math.inf
        )
        for row in sliders["kinds"]["resolving"]["winner"]
    ]


def facts(sliders: Mapping, hand: Mapping, calls: Mapping) -> dict[str, Fact]:
    """Every number in the words of the page. Stops if a sentence is no longer true."""
    begin = sliders["begin"]["training"]
    plain = sliders["trained"][sliders["training"].index(begin)]
    few, few_wins = loss_at(sliders, begin, FEW, "simple")
    many, many_wins = loss_at(sliders, begin, MANY_STEPS, "simple")
    _, strong_wins = loss_at(sliders, STRONG, MANY_STEPS, "simple")
    _, safe_wins = loss_at(sliders, begin, MANY_STEPS, "resolving")
    _, strong_safe = loss_at(sliders, STRONG, MANY_STEPS, "resolving")
    _, strong_short = loss_at(sliders, STRONG, FEW, "resolving")
    needed = least_safe_steps(sliders)
    long = [row["nowhere"][str(MANY_STEPS)]["centre"] for row in calls["ratios"].values()]
    strong_rows = [
        row
        for level, row in zip(
            sliders["training"], sliders["kinds"]["simple"]["winner"], strict=True
        )
        if level >= STRONG
    ]
    true(
        {
            "long thinking hurts at the start": many_wins == "player",
            "short thinking helps there": few_wins == "thinker",
            "long thinking ruins a strong bot": strong_wins == "player",
            "long safe thinking helps": safe_wins == "thinker",
            "a strong bot too": strong_safe == "thinker",
            "but a little hurts it": strong_short == "player",
            "a better bot needs more safe steps": needed == sorted(needed),
            "simple thinking always hurts a strong bot": all(
                who == "player" for row in strong_rows for who in row
            ),
            "long thinking hurt weak bots in every deck": min(long) > 1,
            "all bots fold there": hand["bots_that_fold_there_and_called_before"] == hand["bots"],
        }
    )
    return {
        **from_file(
            "results/two_sliders.json",
            {
                "hundred": str(HANDS),
                "begin": str(begin),
                "strong": str(STRONG),
                "few": str(FEW),
                "many": f"{MANY_STEPS:,}",
                "many-plain": str(MANY_STEPS),  # for the page's script, never shown
                "ranks": str(sliders["ranks"]),
                "starts": str(sliders["starts"]),
                "plain-loss": chips(plain),
                "few-loss": chips(few),
                "many-loss": chips(many),
            },
        ),
        **from_file(
            "results/one_hand.json",
            {
                "fold": str(hand["fold_costs"]),
                "call": str(hand["call_wins_or_loses"]),
                "bots": str(hand["bots"]),
            },
        ),
        **from_file("results/last_call.json", {"decks": str(len(long))}),
    }


def minds(hand: Mapping) -> list[dict]:
    """The three pictures of the hand: before thinking, after a little, after a lot."""
    fold = hand["fold_costs"]
    before, few, many = (hand["views"][key] for key in ("0", str(FEW), str(MANY_STEPS)))
    ace = hand["cards"].index("A")
    only_ace = [card == "A" for card in hand["cards"]]
    true(
        {
            "a bluff would nearly always be called": before["calls"] > 0.9,
            "bluffs do not pay before thinking": before["perfect_opponent_raises_with"] == only_ace,
            "nor after a little": few["perfect_opponent_raises_with"] == only_ace,
            "but always after a lot": all(many["perfect_opponent_raises_with"]),
            "a little makes the ace more likely": few["believes"][ace] > before["believes"][ace],
            "calling looks right after a little": few["calling_is_worth"] > -fold,
            "after a lot it folds every time": many["calls"] < 0.005,
            "folding and calling look the same after a lot": abs(many["calling_is_worth"] + fold)
            < 0.1,
        }
    )
    told = (
        (
            "Without thinking",
            before,
            "It plays what it learned. A bluff would nearly always be called, so bluffing does "
            "not pay.",
        ),
        (
            f"After {FEW} steps",
            few,
            "It now takes the ace more seriously, but calling still looks better than giving up.",
        ),
        (
            f"After {MANY_STEPS:,} steps",
            many,
            "In its head, the opponent has become almost perfect and bluffs just often enough. So "
            f"folding and calling both look like losing {fold} chips, and the bot picks folding "
            "every time. That is a gift: now every bluff works.",
        ),
    )
    return [
        {
            "title": title,
            "story": story,
            "view": {
                "believes": view["believes"],
                "calls": view["calls"],
                "raises": view["perfect_opponent_raises_with"],
            },
        }
        for title, view, story in told
    ]


def data(sliders: Mapping, hand: Mapping) -> dict:
    """What the page's script needs, straight from the results files."""
    return {
        "sliders": {
            **{key: sliders[key] for key in ("training", "steps", "trained", "begin")},
            "kinds": {
                kind: {
                    "loss": found["loss"],
                    "ratio": [[one["centre"] for one in row] for row in found["ratio"]],
                    "winner": found["winner"],
                }
                for kind, found in sliders["kinds"].items()
            },
        },
        "hand": {
            "cards": hand["cards"],
            "table": hand["cards"][hand["spot"]["table"]],
            "minds": minds(hand),
        },
    }


def checksum(text: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode()).digest()).decode() + "'"


def policy(css: str, js: str) -> str:
    """No connection to anywhere. Only this style and this script may run."""
    return "; ".join(
        [
            "default-src 'none'",
            f"style-src {checksum(css)}",
            f"script-src {checksum(js)}",
            "base-uri 'none'",
            "form-action 'none'",
        ]
    )


def fill(template: str, parts: Mapping[str, str]) -> str:
    """Puts every part in its place. Stops if one is missing or never used."""
    asked = set(re.findall(r"\[\[([a-z-]+)\]\]", template))
    if asked != set(parts):
        raise ValueError(f"missing or never used: {sorted(asked ^ set(parts))}")
    return re.sub(r"\[\[([a-z-]+)\]\]", lambda found: parts[found[1]], template)


def build(sliders: Mapping, hand: Mapping, calls: Mapping) -> str:
    css, js = ((PAGE / name).read_text() for name in ("page.css", "page.js"))
    # "<" could end the block early, so it is written as an escape
    block = json.dumps(data(sliders, hand), separators=(",", ":")).replace("<", "\\u003c")
    words = {key: fact.text for key, fact in facts(sliders, hand, calls).items()}
    return fill(
        (PAGE / "template.html").read_text(),
        {**words, "css": css, "js": js, "csp": policy(css, js), "data": block},
    )


def main() -> int:
    path = PAGE / "index.html"
    path.write_text(build(*(read(name) for name in READS)))
    print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
