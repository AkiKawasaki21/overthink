"""Builds the demo page: one HTML file with two sliders that loads nothing from the internet.

The words are in page/template.html, the look in page/page.css, the behaviour in page/page.js.
This script puts them into page/index.html together with the saved results. The page's own security
policy forbids every connection, and allows only this one script and this one style by checksum.

scripts/site.py builds the same page for a website. There the paper lies next to it, and two
addresses become links that a reader can follow.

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
from overthink.leduc import SUITS
from overthink.patterns import MANY_STEPS
from overthink.tables import RESULTS
from scripts.paper_facts import Fact, from_file, true
from scripts.paper_release import LICENSE_NAME, REPOSITORY

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "page"
# results files, in the order that `build` wants them
READS = ("two_sliders", "one_hand", "last_call", "other_training", "patterns", "price")
HANDS = 100  # losses are shown for this many hands
STRONG = 64  # rounds of practice in the second thing to try
CARD_NAMES = {"J": "jack", "Q": "queen", "K": "king", "A": "ace"}
LICENSE, CODE_LICENSE = "page/LICENSE.md", "LICENSE"
OWNER = re.compile(r"Copyright \(c\) (.+)")
PAPER, PAPER_ONLINE = "../paper/paper.pdf", "paper.pdf"  # where the page finds the paper
LINKS = {  # what a reader can follow on a website, by the name of the words that carry the link
    "code": f"https://{REPOSITORY}",
    "license": "https://creativecommons.org/licenses/by/4.0/",
}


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


def winners(sliders: Mapping, training: int, kind: str) -> list[str]:
    """Who wins after this much practice, from the fewest steps of thinking to the most."""
    found: list[str] = sliders["kinds"][kind]["winner"][sliders["training"].index(training)]
    return found


def helping_steps(sliders: Mapping, training: int, kind: str) -> list[int]:
    """The numbers of steps with which this kind of thinking helps, after this much practice."""
    row = winners(sliders, training, kind)
    return [steps for steps, who in zip(sliders["steps"], row, strict=True) if who == "thinker"]


def least_safe_steps(sliders: Mapping) -> list[float]:
    """For each amount of practice, the fewest steps of safe thinking that help. Endless if none."""
    return [
        min(helping_steps(sliders, training, "resolving"), default=math.inf)
        for training in sliders["training"]
    ]


def check_sliders(sliders: Mapping) -> None:
    """Stops if a sentence about the two sliders is no longer true."""
    steps, begin = sliders["steps"], sliders["begin"]["training"]
    helping = helping_steps(sliders, begin, "simple")
    first, last = steps.index(helping[0]), steps.index(helping[-1])
    row = winners(sliders, begin, "simple")

    def cost(training: int) -> float:
        """What long simple thinking adds to the loss."""
        plain = sliders["trained"][sliders["training"].index(training)]
        return loss_at(sliders, training, MANY_STEPS, "simple")[0] - plain

    needed = least_safe_steps(sliders)
    true(
        {
            "long thinking hurts at the start": row[-1] == "player",
            "short thinking helps there": FEW in helping,
            "a few numbers of steps in a row help": steps[first : last + 1] == helping,
            "fewer hurt": first > 0 and set(row[:first]) == {"player"},
            "after more practice long thinking costs more": cost(STRONG) > cost(begin),
            "simple thinking always hurts a strong bot": all(
                set(winners(sliders, training, "simple")) == {"player"}
                for training in sliders["training"]
                if training >= STRONG
            ),
            "a better bot needs more safe steps": needed == sorted(needed),
            "with that many or more, safe thinking helps, with fewer it hurts": all(
                set(winners(sliders, training, "resolving")[:place]) == {"player"}
                and set(winners(sliders, training, "resolving")[place:]) == {"thinker"}
                for training in (begin, STRONG)
                for place in [steps.index(helping_steps(sliders, training, "resolving")[0])]
            ),
        }
    )


def check_the_rest(hand: Mapping, calls: Mapping, other: Mapping, old: Mapping) -> None:
    """Stops if a sentence about the hand, other decks, games or practice is no longer true."""
    long = [row["nowhere"][str(MANY_STEPS)]["centre"] for row in calls["ratios"].values()]
    sampled = [one["many"]["centre"] for one in other["other_turns"]["sampled"].values()]
    games = {
        family: [
            row[str(MANY_STEPS)]["centre"]
            for game, row in old["worth_every_move"].items()
            if game.startswith(family)
        ]
        for family in ("liars_dice", "goofspiel")
    }
    dice, bids = games.values()
    true(
        {
            "long thinking hurt weak bots in every deck": min(long) > 1,
            "after practice with random hands the picture is mixed": min(sampled)
            < 1
            < max(sampled),
            "in the two other games too": min(dice + bids) < 1 < max(dice + bids),
            "all bots fold there": hand["bots_that_fold_there_and_called_before"] == hand["bots"],
        }
    )


def rights() -> dict[str, Fact]:
    """Whose page this is, what others may do with it, and where the code is."""
    owner = OWNER.search((ROOT / CODE_LICENSE).read_text())
    name = LICENSE_NAME.search((ROOT / LICENSE).read_text())
    if not owner or not name:
        raise ValueError("a license file does not name the owner or the license")
    return {
        **from_file(CODE_LICENSE, {"owner": owner[1]}),
        **from_file(LICENSE, {"license": name[0]}),
        **from_file("scripts/paper_release.py", {"code": REPOSITORY}),
    }


def facts(sliders: Mapping, hand: Mapping, *rest: Mapping) -> dict[str, Fact]:
    """Every number in the words of the page. Stops if a sentence is no longer true."""
    check_sliders(sliders)
    *some, price = rest
    check_the_rest(hand, *some)
    calls = some[0]
    begin = sliders["begin"]["training"]
    helping = helping_steps(sliders, begin, "simple")
    sizes = [int(deck.removeprefix("leduc-")) for deck in calls["ratios"]]
    names = [CARD_NAMES.get(card, card) for card in hand["cards"]]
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
                "plain-loss": chips(sliders["trained"][sliders["training"].index(begin)]),
                "few-loss": chips(loss_at(sliders, begin, FEW, "simple")[0]),
                "many-loss": chips(loss_at(sliders, begin, MANY_STEPS, "simple")[0]),
                "helps-from": str(helping[0]),
                "helps-to": str(helping[-1]),
                "safe-begin": str(helping_steps(sliders, begin, "resolving")[0]),
                "safe-strong": str(helping_steps(sliders, STRONG, "resolving")[0]),
            },
        ),
        **from_file(
            "results/one_hand.json",
            {
                "fold": str(hand["fold_costs"]),
                "call": str(hand["call_wins_or_loses"]),
                "more": str(hand["call_wins_or_loses"] - hand["fold_costs"]),
                "left": str(SUITS * len(hand["cards"]) - 2),  # without the king and the table card
                "cards": f"{', '.join(names[:-1])} and {names[-1]}",
                "bots": str(hand["bots"]),
            },
        ),
        **from_file("results/price.json", {"price": str(math.ceil(price["on_the_page"]))}),
        **from_file(
            "results/last_call.json",
            {"decks": str(len(sizes)), "low": str(min(sizes)), "high": str(max(sizes))},
        ),
        **rights(),
    }


def check_minds(hand: Mapping) -> None:
    """Stops if a sentence under the three pictures of the hand is no longer true."""
    fold, cards = hand["fold_costs"], hand["cards"]
    before, few, many = (hand["views"][key] for key in ("0", str(FEW), str(MANY_STEPS)))
    ace, king = cards.index("A"), cards.index("K")
    worse = sum(share for card, share in enumerate(before["believes"]) if card not in (ace, king))
    only_ace = [card == "A" for card in cards]
    true(
        {
            "it expects a bluff before thinking": worse > 0.5 > 0.1 > before["believes"][ace],
            "a bluff would nearly always be called": before["calls"] > 0.9,
            "bluffs do not pay before thinking": before["perfect_opponent_raises_with"] == only_ace,
            "nor after a little": few["perfect_opponent_raises_with"] == only_ace,
            "but always after a lot": all(many["perfect_opponent_raises_with"]),
            "a little makes the ace more likely": few["believes"][ace] > before["believes"][ace],
            "calling looks right after a little": few["calling_is_worth"] > -fold,
            "and then it always calls": few["calls"] > 0.995,
            "after a lot it folds every time": many["calls"] < 0.005,
            "folding and calling look the same after a lot": abs(many["calling_is_worth"] + fold)
            < 0.1,
        }
    )


def minds(hand: Mapping) -> list[dict]:
    """The three pictures of the hand: before thinking, after a little, after a lot."""
    check_minds(hand)
    before, few, many = (hand["views"][key] for key in ("0", str(FEW), str(MANY_STEPS)))
    left = SUITS * len(hand["cards"]) - 2
    told = (
        (
            "Without thinking",
            before,
            "It plays what it learned. During practice the opponent bluffed a lot, so the bot "
            "nearly always calls. A perfect opponent knows that. A bluff would lose, so it raises "
            f"back only with the ace. Then the bot loses {hand['call_wins_or_loses']} chips, but "
            f"that is rare: the ace is one card of {left}.",
        ),
        (
            f"After {FEW} steps",
            few,
            "It fears the ace more now, but calling still looks better than giving up. So it "
            "always calls. That is good: a bluff would still lose.",
        ),
        (
            f"After {MANY_STEPS:,} steps",
            many,
            "Now it imagines an opponent who plays almost perfectly. That one bluffs just so often "
            f"that calling and folding cost the same, about {hand['fold_costs']} chips. So the bot "
            "sees no difference, and always folds. But the real opponent knows that too. Every "
            "bluff works now, so it raises back with every card.",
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


def link(address: str, words: str) -> str:
    return f'<a href="{address}">{words}</a>'


def build(sliders: Mapping, hand: Mapping, *rest: Mapping, online: bool = False) -> str:
    """The whole page. The rest are the other results files of READS, in their order. `online` is
    the page for a website, see scripts/site.py."""
    css, js = ((PAGE / name).read_text() for name in ("page.css", "page.js"))
    # "<" could end the block early, so it is written as an escape
    block = json.dumps(data(sliders, hand), separators=(",", ":")).replace("<", "\\u003c")
    words = {key: fact.text for key, fact in facts(sliders, hand, *rest).items()}
    if online:
        words |= {key: link(address, words[key]) for key, address in LINKS.items()}
    words["paper"] = PAPER_ONLINE if online else PAPER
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
