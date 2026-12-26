"""Draws the three figures of the paper from the results files.

Usage: ./run python scripts/figures.py    (after scripts/new_decks.py and scripts/last_call.py all)
Reads results/runs, results/new_decks and results/last_call.json. Writes paper/figures/*.svg.
"""

import json
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

from overthink.guesses import NEW_DECKS
from overthink.last_call import LAST_CALL
from overthink.new_decks import RUNS as NEW_RUNS
from overthink.patterns import MANY_STEPS, RATE, RATE_KIND, RATE_STEPS, RATE_WITHIN, rate_of, worths
from overthink.runs import RUNS, Run
from overthink.tables import RESULTS, Group, every_game, load_group

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "paper" / "figures"

WIDTH = 6.5  # inches, the width of the text
FONT = "Libertinus Serif"  # comes with Typst, which draws the words
INK, SOFT_INK, HAIRLINE, WASH = "#191919", "#666666", "#d9d9d9", "#f1f1f1"
SHORT = {"leduc": "", "liars_dice": "LD", "goofspiel": "GS"}
KEEPS = "keeps the blueprint's last fold or call"
FIRST_STEPS = 4  # shorter solves are far worse than none, and would squeeze the rest


class Look(NamedTuple):
    """How one line looks: a colour for each family of games, darker for the new decks."""

    colour: str
    width: float
    layer: int


KNOWN = Look("#84b9f3", 0.9, 2)
NEW = Look("#0f4a96", 1.3, 3)
LOOKS = {"liars_dice": Look("#f47230", 1.2, 2), "goofspiel": Look("#00a383", 1.2, 2)}

Line = Mapping[int, float]  # a value for each number of steps
Load = Callable[[str, str, str], Group]  # game, kind and timing


def family_of(game: str) -> str:
    return game.rsplit("-", 1)[0]


def is_new(game: str) -> bool:
    return family_of(game) == "leduc" and int(game.rsplit("-", 1)[1]) in NEW_DECKS


def look_of(game: str) -> Look:
    if family_of(game) != "leduc":
        return LOOKS[family_of(game)]
    return NEW if is_new(game) else KNOWN


def load(game: str, kind: str, timing: str) -> Group:
    runs = ROOT / (NEW_RUNS if is_new(game) else RUNS)
    return load_group(runs, Run(game, "full", kind), timing)


def games(new: Sequence[int] = NEW_DECKS) -> list[str]:
    """Every game, the new decks last so that they are drawn on top."""
    plan = json.loads((ROOT / "plan.json").read_text())
    return [*every_game(plan), *(f"leduc-{ranks}" for ranks in new)]


def rate_line(load: Load, game: str, timing: str) -> Line:
    """Passes of training for each step, where resolving stops helping. Without missing ones."""
    group = load(game, RATE_KIND, timing)
    rates = {steps: rate_of(group, steps).middle for steps in RATE_STEPS}
    return {steps: rate for steps, rate in rates.items() if rate is not None}


def worth_line(load: Load, game: str, kind: str) -> Line:
    """What thinking before every move is worth to a weak bot, for each number of steps shown."""
    found = worths(load(game, kind, "every_move").typical)
    return {
        steps: value for steps, value in found.items() if value is not None and steps >= FIRST_STEPS
    }


def plain(value: float, _place: int = 0) -> str:
    return f"{value:g}" if value < 1000 else f"{value:,.0f}"


def tidy(axes: Axes) -> None:
    """Hairline grid, no box, quiet words."""
    axes.set_axisbelow(True)
    axes.grid(True, axis="y", color=HAIRLINE, linewidth=0.5)
    for side in ("top", "right", "left"):
        axes.spines[side].set_visible(False)
    axes.spines["bottom"].set(color=HAIRLINE, linewidth=0.7)
    axes.tick_params(colors=SOFT_INK, labelsize=7, length=0, pad=3)


def scale(axes: Axes, steps: Sequence[int], values: Sequence[float]) -> None:
    axes.set_xscale("log", base=2)
    axes.set_yscale("log")
    axes.xaxis.set_major_locator(FixedLocator(steps))
    axes.yaxis.set_major_locator(FixedLocator(values))
    for axis in (axes.xaxis, axes.yaxis):
        axis.set_major_formatter(FuncFormatter(plain))
        axis.set_minor_locator(NullLocator())


def draw(axes: Axes, line: Line, look: Look) -> None:
    axes.plot(
        list(line),
        list(line.values()),
        color=look.colour,
        linewidth=look.width,
        marker="o",
        markersize=2.6 if look is NEW else 2.0,
        zorder=look.layer,
        solid_capstyle="round",
    )


def spread(places: Sequence[float], gap: float) -> list[float]:
    """Moves rising places apart until neighbours are `gap` away, as little as possible."""
    groups: list[list[float]] = []  # each group: the middle of its names, and how many
    for place in places:
        groups.append([place, 1])
        while len(groups) > 1:
            (low, few), (high, more) = groups[-2:]
            if high - low >= gap * (few + more) / 2:
                break
            groups[-2:] = [[(low * few + high * more) / (few + more), few + more]]
    return [
        middle + gap * (place - (count - 1) / 2)
        for middle, count in groups
        for place in range(int(count))
    ]


def name_ends(axes: Axes, lines: Mapping[str, Line], gap: float = 0.066) -> None:
    """Writes the names of the games beside the ends of their lines, never on top of each other."""
    to_axes = axes.transAxes.inverted()
    ends = sorted((line[max(line)], game) for game, line in lines.items())
    places = [to_axes.transform(axes.transData.transform((1, value)))[1] for value, _ in ends]
    for (value, game), place in zip(ends, spread(places, gap), strict=True):
        family, size = game.rsplit("-", 1)
        axes.annotate(
            f"{SHORT[family]} {size}",
            xy=(max(lines[game]), value),
            xycoords="data",
            xytext=(1.03, place),
            textcoords="axes fraction",
            fontsize=6.5,
            color=INK,
            va="center",
            arrowprops={"arrowstyle": "-", "color": HAIRLINE, "linewidth": 0.5, "shrinkB": 1},
        )


def four_panels(height: float) -> tuple[Figure, Sequence[Axes]]:
    figure, panels = plt.subplots(
        1, 4, figsize=(WIDTH, height), sharey=True, width_ratios=[1, 1, 1, 1]
    )
    figure.subplots_adjust(left=0.065, right=0.955, top=0.83, bottom=0.2, wspace=0.16)
    # The games of the last two panels have their names beside the lines, so they need more room.
    for panel, shift in zip(panels, (0, -0.012, -0.012, 0.012), strict=True):
        box = panel.get_position()
        panel.set_position([box.x0 + shift, box.y0, box.width, box.height])
    return figure, panels


def heading(axes: Axes, first: str, second: str) -> None:
    axes.text(0, 1.13, first, transform=axes.transAxes, fontsize=8, color=INK, weight="bold")
    axes.text(0, 1.04, second, transform=axes.transAxes, fontsize=7, color=SOFT_INK)


def key(axes: Axes, place: tuple[float, float]) -> None:
    """Which lines are the known decks and which the new ones."""
    for row, (look, words) in enumerate(((KNOWN, "known decks"), (NEW, "new decks"))):
        height = place[1] - 0.085 * row
        axes.plot(
            [place[0], place[0] + 0.1],
            [height, height],
            transform=axes.transAxes,
            color=look.colour,
            linewidth=look.width + 0.3,
        )
        axes.text(
            place[0] + 0.13, height, words, transform=axes.transAxes, fontsize=6.5, va="center"
        )


def rate_figure(load: Load, names: Sequence[str]) -> Figure:
    """Figure 1: training after which resolving stops helping, for each step of thinking."""
    figure, panels = four_panels(2.0)
    leduc = [game for game in names if family_of(game) == "leduc"]
    others = [game for game in names if family_of(game) != "leduc"]
    parts = [
        (leduc, "once", "Leduc", "solving once"),
        (leduc, "every_move", "Leduc", "nested solving"),
        (others, "once", "Other games", "solving once"),
        (others, "every_move", "Other games", "nested solving"),
    ]
    for axes, (some, timing, first, second) in zip(panels, parts, strict=True):
        tidy(axes)
        scale(axes, (16, 64, 256, 1024), (0.03, 0.1, 0.3, 0.8, 2))
        axes.set(ylim=(0.022, 2.6), xlim=(13, 1300))
        axes.axhspan(RATE / RATE_WITHIN, RATE * RATE_WITHIN, color=WASH, zorder=0)
        axes.axhline(RATE, color=SOFT_INK, linewidth=0.8, dashes=(5, 3), zorder=1)
        lines = {game: rate_line(load, game, timing) for game in some}
        for game, line in lines.items():
            draw(axes, line, look_of(game))
        heading(axes, first, second)
        if some is others:
            name_ends(axes, lines)
    key(panels[0], (0.05, 0.2))
    figure.supxlabel("Iterations per solve", fontsize=7.5, color=INK, y=0.02)
    return figure


def worth_figure(load: Load, names: Sequence[str]) -> Figure:
    """Figure 2: what nested solving is worth to a weak bot, by the number of steps."""
    figure, panels = four_panels(2.0)
    leduc = [game for game in names if family_of(game) == "leduc"]
    others = [game for game in names if family_of(game) != "leduc"]
    parts = [
        (leduc, "simple", "Leduc", "unsafe"),
        (others, "simple", "Other games", "unsafe"),
        (leduc, "resolving", "Leduc", "resolving"),
        (others, "resolving", "Other games", "resolving"),
    ]
    for axes, (some, kind, first, second) in zip(panels, parts, strict=True):
        tidy(axes)
        scale(axes, (4, 16, 64, 256, 1024), (0.4, 0.6, 0.8, 1, 1.4))
        axes.set(ylim=(0.35, 1.75), xlim=(3.2, 1300))
        axes.axhline(1, color=SOFT_INK, linewidth=0.8, dashes=(5, 3), zorder=1)
        lines = {game: worth_line(load, game, kind) for game in some}
        for game, line in lines.items():
            draw(axes, line, look_of(game))
        heading(axes, first, second)
        if some is others:
            name_ends(axes, lines)
    key(panels[0], (0.42, 0.2))
    figure.supxlabel("Iterations per solve", fontsize=7.5, color=INK, y=0.02)
    return figure


def last_call_figure(ratios: Mapping[str, Mapping]) -> Figure:
    """Figure 3: long nested solving, everywhere and everywhere but at the last fold or call."""
    figure, axes = plt.subplots(figsize=(WIDTH * 0.5, 2.1))
    figure.subplots_adjust(left=0.1, right=0.98, top=0.86, bottom=0.18)
    for left, words, filled in ((0, "solves everywhere", False), (0.4, KEEPS, True)):
        axes.plot(
            left + 0.015,
            1.09,
            marker="o",
            markersize=4.5,
            markerfacecolor=NEW.colour if filled else "white",
            markeredgecolor=NEW.colour,
            markeredgewidth=1.1,
            transform=axes.transAxes,
            clip_on=False,
        )
        axes.text(left + 0.045, 1.09, words, transform=axes.transAxes, fontsize=7, va="center")
    tidy(axes)
    ranks = sorted(int(game.removeprefix("leduc-")) for game in ratios)
    axes.axhline(1, color=SOFT_INK, linewidth=0.8, dashes=(5, 3), zorder=1)
    for place, n in enumerate(ranks):
        look = look_of(f"leduc-{n}")
        for kept, filled in (("nowhere", False), (LAST_CALL, True)):
            one = ratios[f"leduc-{n}"][kept][str(MANY_STEPS)]
            axes.plot([place] * 2, [one["low"], one["high"]], color=look.colour, linewidth=1)
            axes.plot(
                place,
                one["centre"],
                marker="o",
                markersize=4.5,
                markerfacecolor=look.colour if filled else "white",
                markeredgecolor=look.colour,
                markeredgewidth=1.1,
                zorder=3,
            )
    axes.set_yscale("log")
    axes.set(ylim=(0.55, 1.5), xticks=range(len(ranks)), xticklabels=[str(n) for n in ranks])
    axes.yaxis.set_major_locator(FixedLocator((0.6, 0.8, 1, 1.2, 1.4)))
    axes.yaxis.set_major_formatter(FuncFormatter(plain))
    axes.yaxis.set_minor_locator(NullLocator())
    axes.set_xlabel("Ranks in the deck", fontsize=7.5, color=INK)
    return figure


def save(figure: Figure, name: str, words: str) -> Path:
    FOLDER.mkdir(parents=True, exist_ok=True)
    path = FOLDER / f"{name}.svg"
    figure.savefig(path, metadata={"Date": None, "Title": words})
    plt.close(figure)
    return path


def set_style() -> None:
    """Words stay words, so that Typst writes them in the paper's own font."""
    plt.rcParams.update(
        {
            "svg.fonttype": "none",
            "svg.hashsalt": "overthink",
            "font.family": [FONT, "DejaVu Serif"],
            "text.color": INK,
        }
    )


def main() -> int:
    set_style()
    names = games()
    ratios = json.loads((RESULTS / "last_call.json").read_text())["ratios"]
    print(save(rate_figure(load, names), "rate", "Where safe solving stops helping"))
    print(save(worth_figure(load, names), "worth", "What nested solving is worth"))
    print(save(last_call_figure(ratios), "last_call", "Where the harm of long solves sits"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
