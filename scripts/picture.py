"""Draws the one picture of README.md: a little thinking helps a weak poker bot, a lot hurts it.

The picture is plain SVG with its own light and dark colors, so that it looks right on any page. All
numbers come from the results files. It stops if they no longer say what the picture and the first
two sentences of README.md (FINDING) say.

Usage: ./run python scripts/picture.py    (after scripts/last_call.py all)
Writes results/finding.svg.
"""

import math
from collections.abc import Mapping, Sequence
from html import escape
from typing import NamedTuple

from overthink.last_call import FEW, LAST_CALL
from overthink.patterns import MANY_STEPS, MORE_HURTS_KIND, MORE_HURTS_TIMING, weak_ratio
from overthink.tables import RESULTS
from scripts.figures import games, load
from scripts.last_call import SEEDS
from scripts.paper_facts import read, true

PICTURE = RESULTS / "finding.svg"
TITLE = f"{FEW} steps of thinking help a weak poker bot, {MANY_STEPS:,} hurt it"
FINDING = (
    "In small poker games, a bot with little training loses less to a perfect opponent if it "
    f"thinks a little before each move ({FEW} steps), and more if it thinks a lot "
    f"({MANY_STEPS:,} steps). One decision turns that around: if the bot keeps its trained answer "
    "at its last fold or call, long thinking helps too."
)
STEPS = (4, 8, 16, 32, 64, 128, 256, 512, 1024)  # with fewer the plan is far too rough
NOWHERE = "nowhere"  # the runs in which the bot uses the new plan everywhere
WIDTH, HEIGHT = 760, 428
LEFT, RIGHT, TOP, BOTTOM = 112, 548, 74, 344  # the frame of the chart
HIGHEST, LOWEST = 1.36, 0.50  # loss with thinking, divided by the loss without
LINES = {1.2: "20% more", 1.0: "no thinking", 0.8: "20% less", 0.6: "40% less"}
STYLE = """
  .card { fill: #ffffff; stroke: #dcdcdc; }
  text { font: 400 13px system-ui, -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; }
  text { fill: #666666; }
  .title { font-size: 17px; font-weight: 650; fill: #191919; }
  .says { fill: #191919; } .strong { fill: #191919; font-weight: 650; }
  .over { stroke: #ffffff; stroke-width: 6px; stroke-linejoin: round; paint-order: stroke; }
  .line { stroke: #e6e6e6; } .zero { stroke: #8a8a8a; }
  .bot { stroke: #257de0; } .bot-fill { fill: #257de0; }
  .kept { stroke: #f47230; } .kept-fill { fill: #f47230; }
  .ring { stroke: #ffffff; } .way { stroke: #8a8a8a; } .way-fill { fill: #8a8a8a; }
  @media (prefers-color-scheme: dark) {
    .card { fill: #191919; stroke: #3a3a3a; }
    text { fill: #9c9c9c; }
    .title, .says, .strong { fill: #efefef; }
    .line { stroke: #333333; } .zero { stroke: #8a8a8a; }
    .bot { stroke: #338ced; } .bot-fill { fill: #338ced; }
    .kept { stroke: #e76624; } .kept-fill { fill: #e76624; }
    .ring, .over { stroke: #191919; }
  }
"""


class Span(NamedTuple):
    """Loss with thinking divided by the loss without, over all decks."""

    low: float
    middle: float
    high: float


class Found(NamedTuple):
    everywhere: dict[int, Span]  # [steps] the bot thinks before every move
    repaired: Span  # MANY_STEPS, but its last fold or call is the trained one
    decks: int
    clearly: dict[int, int]  # [steps] decks where the whole 95% interval shows the help or harm


def span(values: Sequence[float]) -> Span:
    return Span(min(values), math.exp(sum(map(math.log, values)) / len(values)), max(values))


def collect() -> Found:
    decks = [game for game in games() if game.startswith("leduc")]
    curves = [load(deck, MORE_HURTS_KIND, MORE_HURTS_TIMING).typical for deck in decks]

    def ratios(steps: int) -> list[float]:
        found = [weak_ratio(steps)(one) for one in curves]
        real = [one for one in found if one is not None]
        if len(real) < len(decks):
            raise ValueError(f"some deck has no weak bot with {steps} steps")
        return real

    kept: Mapping = read("last_call")["ratios"]
    if set(kept) != set(decks):
        raise ValueError("the runs with the trained answer are about other decks")
    repaired = [row[LAST_CALL][str(MANY_STEPS)] for row in kept.values()]
    if not all(one["high"] < 1 for one in repaired):
        raise ValueError("in some deck it is not clear that the trained answer helps")
    few, many = ([row[NOWHERE][str(steps)] for row in kept.values()] for steps in (FEW, MANY_STEPS))
    clearly = {
        FEW: sum(one["high"] < 1 for one in few),
        MANY_STEPS: sum(one["low"] > 1 for one in many),
    }
    everywhere = {steps: span(ratios(steps)) for steps in STEPS}
    return Found(everywhere, span([one["centre"] for one in repaired]), len(decks), clearly)


def check(found: Found) -> None:
    few, many = found.everywhere[FEW], found.everywhere[MANY_STEPS]
    true(
        {
            "a few steps help in every deck": few.high < 1,
            "many steps hurt in every deck": many.low > 1,
            "a few steps clearly help in every deck": found.clearly[FEW] == found.decks,
            "many steps clearly hurt in most decks": 2 * found.clearly[MANY_STEPS] > found.decks,
            "one answer turns that around in every deck": found.repaired.high < 1,
            "no other number of steps is better": min(
                found.everywhere, key=lambda steps: found.everywhere[steps].middle
            )
            == FEW,
        }
    )


def less(one: Span) -> str:
    """`18% to 33%`: how much less the bot loses."""
    return f"{100 * (1 - one.high):.0f}% to {100 * (1 - one.low):.0f}%"


def more(one: Span) -> str:
    return f"{100 * (one.low - 1):.0f}% to {100 * (one.high - 1):.0f}%"


def description(found: Found) -> str:
    """The picture in words."""
    few, many = found.everywhere[FEW], found.everywhere[MANY_STEPS]
    return (
        f"Line chart for {found.decks} deck sizes. With {FEW} steps of thinking before each move, "
        f"a weak poker bot loses {less(few)} fewer chips than without thinking. With "
        f"{MANY_STEPS:,} steps it loses {more(many)} more. If it keeps its trained answer at the "
        f"last fold or call, {MANY_STEPS:,} steps make it lose {less(found.repaired)} fewer."
    )


def noise(found: Found) -> str:
    """What the ranges over the decks do not show: how much of it could be luck."""
    return (
        f"By the 95% intervals of {len(SEEDS)} random starts, {FEW} steps clearly help in all "
        f"{found.decks} decks, and {MANY_STEPS:,} clearly hurt in {found.clearly[MANY_STEPS]}."
    )


def across(steps: int) -> float:
    first, last = math.log2(STEPS[0]), math.log2(STEPS[-1])
    return LEFT + (RIGHT - LEFT) * (math.log2(steps) - first) / (last - first)


def down(ratio: float) -> float:
    return TOP + (BOTTOM - TOP) * (HIGHEST - ratio) / (HIGHEST - LOWEST)


def points(some: Sequence[tuple[int, float]]) -> str:
    return " ".join(f"{across(steps):.1f},{down(ratio):.1f}" for steps, ratio in some)


def text(x: float, y: float, words: str, kind: str = "", anchor: str = "start") -> str:
    look = f' class="{kind}"' if kind else ""
    return f'<text x="{x:.1f}" y="{y:.1f}"{look} text-anchor="{anchor}">{escape(words)}</text>'


def dot(steps: int, ratio: float, kind: str) -> str:
    place = f'cx="{across(steps):.1f}" cy="{down(ratio):.1f}"'
    return f'<circle {place} r="6" class="{kind} ring" stroke-width="2"/>'


def frame() -> list[str]:
    """Lines and words that do not depend on the results."""
    lines = [
        f'<line x1="{LEFT}" x2="{RIGHT}" y1="{down(ratio):.1f}" y2="{down(ratio):.1f}" '
        f'class="{"zero" if ratio == 1 else "line"}"/>'
        for ratio in LINES
    ]
    names = [
        text(LEFT - 12, down(ratio) + 4.5, words, "says" if ratio == 1 else "", "end")
        for ratio, words in LINES.items()
    ]
    steps = [text(across(n), BOTTOM + 20, f"{n:,}", anchor="middle") for n in STEPS[::2]]
    middle = (LEFT + RIGHT) / 2
    return [
        *lines,
        *names,
        *steps,
        text(middle, BOTTOM + 42, "Steps of thinking before each move", anchor="middle"),
    ]


def turn(found: Found) -> list[str]:
    """The way from the harm of long thinking down to the gain with one trained answer."""
    x, repaired = across(MANY_STEPS), found.repaired
    begin, end = down(found.everywhere[MANY_STEPS].low) + 5, down(repaired.high) - 5
    return [
        f'<line x1="{x}" x2="{x}" y1="{begin:.1f}" y2="{end - 7:.1f}" class="way" '
        'stroke-width="1.5" stroke-dasharray="3 4"/>',
        f'<path d="M{x - 4.5} {end - 8:.1f}h9l-4.5 8z" class="way-fill"/>',
        f'<line x1="{x}" x2="{x}" y1="{down(repaired.high):.1f}" y2="{down(repaired.low):.1f}" '
        'class="kept" stroke-width="5" stroke-linecap="round" opacity=".45"/>',
        dot(MANY_STEPS, repaired.middle, "kept-fill"),
    ]


def draw(found: Found) -> str:
    check(found)
    few, many = found.everywhere[FEW], found.everywhere[MANY_STEPS]
    band = [(n, one.high) for n, one in found.everywhere.items()]
    band += [(n, one.low) for n, one in reversed(found.everywhere.items())]
    line = [(n, one.middle) for n, one in found.everywhere.items()]
    side = RIGHT + 18
    parts = [
        f'<rect x=".5" y=".5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="10" class="card"/>',
        text(24, 32, TITLE, "title"),
        text(
            24,
            53,
            "Chips lost to a perfect opponent, compared with the same bot without thinking. "
            f"Average and range of {found.decks} deck sizes.",
        ),
        *frame(),
        text(24, HEIGHT - 18, noise(found)),
        f'<polygon points="{points(band)}" class="bot-fill" opacity=".16"/>',
        f'<polyline points="{points(line)}" class="bot" fill="none" stroke-width="2.5" '
        'stroke-linejoin="round" stroke-linecap="round"/>',
        *turn(found),
        dot(FEW, few.middle, "bot-fill"),
        dot(MANY_STEPS, many.middle, "bot-fill"),
        text(across(FEW), down(few.low) + 20, f"{FEW} steps", "strong over", "middle"),
        text(across(FEW), down(few.low) + 37, f"{less(few)} less", "says over", "middle"),
        text(side, down(many.middle) - 3, f"{MANY_STEPS:,} steps", "strong"),
        text(side, down(many.middle) + 14, f"{more(many)} more", "says"),
        text(side, down(found.repaired.middle) - 28, f"{MANY_STEPS:,} steps, but it", "strong"),
        text(side, down(found.repaired.middle) - 11, "keeps its trained answer", "strong"),
        text(side, down(found.repaired.middle) + 6, "at the last fold or call", "strong"),
        text(side, down(found.repaired.middle) + 23, f"{less(found.repaired)} less", "says"),
    ]
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
            f'width="{WIDTH}" height="{HEIGHT}" role="img" aria-labelledby="name words">',
            '<title id="name">' + TITLE + "</title>",
            f'<desc id="words">{escape(description(found))} {escape(noise(found))}</desc>',
            f"<style>{STYLE}</style>",
            *parts,
            "</svg>\n",
        ]
    )


def main() -> int:
    PICTURE.write_text(draw(collect()))
    print(f"results/{PICTURE.name}: {PICTURE.stat().st_size / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
