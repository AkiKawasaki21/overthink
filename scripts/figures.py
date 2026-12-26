"""Draws the figures of the paper from the results files.

Usage: ./run python scripts/figures.py    (after scripts/new_decks.py and scripts/last_call.py all)
Reads results/runs, results/new_decks and results/last_call.json. Writes paper/figures/*.svg.
"""

import json
import logging
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

import matplotlib
import numpy as np

matplotlib.use("svg")
import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.collections import QuadMesh
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

from overthink.guesses import NEW_DECKS, curves_in
from overthink.last_call import LAST_CALL
from overthink.locks import PREDICTION
from overthink.new_decks import RUNS as NEW_RUNS
from overthink.patterns import MANY_STEPS, RATE, RATE_KIND, RATE_STEPS, RATE_WITHIN, rate_of, worths
from overthink.runs import RUNS, Run
from overthink.tables import RESULTS, Group, every_game, load_group

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "paper" / "figures"

WIDTH = 6.5  # inches, the width of the text
PANELS = 2.25  # inches, the height of the two figures with four panels
FONT = "Libertinus Serif"  # comes with Typst, which draws the words
INK, SOFT_INK, HAIRLINE, WASH = "#191919", "#666666", "#d9d9d9", "#f1f1f1"
# The map: blue where solving helps, red where it hurts, nearly white where it changes nothing.
GAIN_TO_LOSS = ("#0f4a96", "#84b9f3", "#f4f4f2", "#e79a8f", "#b3372c")
SOME_GAIN = "#9dc6f3"  # the blue around the words "solving helps"
MAP_DECK = "leduc-20"  # the largest deck
MOST_CHANGE = 2  # the map's colours end at twice and at half the exploitability
FEW_NAMES = 3  # more lines than this may share one name
SHORT = {"leduc": "", "liars_dice": "LD", "goofspiel": "GS"}
KEEPS = "keeps the blueprint's last fold or call"
FIRST_STEPS = 4  # shorter solves are far worse than none, and would squeeze the rest
FAR_WORSE = 0.7  # worth less than this share of the training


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
    """What thinking before every move is worth to a weak bot, for each number of steps shown.
    Stops if a number of steps that is not shown does better than the caption says."""
    found = {
        steps: value
        for steps, value in worths(load(game, kind, "every_move").typical).items()
        if value is not None
    }
    if any(value > FAR_WORSE for steps, value in found.items() if steps < FIRST_STEPS):
        raise ValueError(f"{game}, {kind}: short solves are not far worse than none")
    return {steps: value for steps, value in found.items() if steps >= FIRST_STEPS}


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


def name_ends(axes: Axes, lines: Mapping[str, Line], gap: float = 0.055) -> None:
    """Writes the names of the games beside the ends of their lines, never on top of each other."""
    to_axes = axes.transAxes.inverted()
    ends = sorted((line[max(line)], game) for game, line in lines.items())
    places = [to_axes.transform(axes.transData.transform((1, value)))[1] for value, _ in ends]
    if len(ends) > FEW_NAMES and places[-1] - places[0] < gap * 1.5:  # one name for the bundle
        middle = (places[0] + places[-1]) / 2
        axes.text(1.03, middle, "all", transform=axes.transAxes, fontsize=6.5, va="center")
        return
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


def four_panels(height: float, words: str) -> tuple[Figure, Sequence[Axes]]:
    """Four small charts side by side that share their height, which measures `words`."""
    figure, panels = plt.subplots(
        1, 4, figsize=(WIDTH, height), sharey=True, width_ratios=[1, 1, 1, 1]
    )
    figure.subplots_adjust(left=0.08, right=0.955, top=0.845, bottom=0.185, wspace=0.16)
    panels[0].set_ylabel(words, fontsize=7.5, color=INK, labelpad=3)
    # The games of the last two panels have their names beside the lines, so they need more room.
    for panel, shift in zip(panels, (0, -0.012, -0.012, 0.012), strict=True):
        box = panel.get_position()
        panel.set_position([box.x0 + shift, box.y0, box.width, box.height])
    return figure, panels


def heading(axes: Axes, first: str, second: str) -> None:
    axes.text(0, 1.105, first, transform=axes.transAxes, fontsize=8, color=INK, weight="bold")
    axes.text(0, 1.03, second, transform=axes.transAxes, fontsize=7, color=SOFT_INK)


def key(axes: Axes, place: tuple[float, float]) -> None:
    """Which lines are the known decks and which the new ones."""
    for row, (look, words) in enumerate(((KNOWN, "known decks"), (NEW, "new decks"))):
        height = place[1] - 0.07 * row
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


def edges(places: Sequence[float]) -> np.ndarray:
    """Where the cells of a map begin and end, so that each place is inside its own cell."""
    middles = (np.asarray(places[1:]) + np.asarray(places[:-1])) / 2
    first, last = 2 * places[0] - middles[0], 2 * places[-1] - middles[-1]
    return np.concatenate([[first], middles, [last]])


def change(load: Load, game: str, kind: str) -> tuple[list[float], list[float], np.ndarray]:
    """Levels, budgets, and exploitability with nested solving divided by that without, all in
    powers of two. A row for each budget."""
    curves = load(game, kind, "every_move").typical
    shown = [place for place, budget in enumerate(curves.budgets) if budget <= MANY_STEPS]
    ratio = np.array([[row[place] for place in shown] for row in curves.thinking])
    ratio = ratio / np.array(curves.trained)[:, None]
    budgets = [curves.budgets[place] for place in shown]
    return list(np.log2(curves.levels)), list(np.log2(budgets)), np.log2(ratio).T


def one_map(axes: Axes, load: Load, game: str, kind: str) -> QuadMesh:
    levels, budgets, found = change(load, game, kind)
    most = np.log2(MOST_CHANGE)
    shades = axes.pcolormesh(
        edges(levels),
        edges(budgets),
        np.clip(found, -most, most),
        cmap=LinearSegmentedColormap.from_list("gain to loss", GAIN_TO_LOSS),
        vmin=-most,
        vmax=most,
        edgecolors="white",
        linewidth=0.4,
    )
    axes.contour(levels, budgets, found, levels=[0], colors=[INK], linewidths=1.3)
    ticks = (1, 4, 16, 64, 256, 1024)
    axes.set_xticks(np.log2(ticks), [plain(tick) for tick in ticks])
    axes.set_yticks(np.log2(ticks), [plain(tick) for tick in ticks])
    axes.tick_params(colors=SOFT_INK, labelsize=7, length=0, pad=3)
    for side in axes.spines.values():
        side.set_visible(False)
    return shades


def write_on(axes: Axes, place: tuple[float, float], words: str, ink: str, paper: str) -> None:
    """Writes into the map, on a plain ground so that the lines between cells do not cross it."""
    axes.text(
        *place,
        words,
        transform=axes.transAxes,
        fontsize=8.5,
        color=ink,
        ha="center",
        va="center",
        bbox={"facecolor": paper, "edgecolor": "none", "pad": 2.5},
    )


def map_figure(load: Load, game: str = MAP_DECK) -> Figure:
    """Figure 1: where nested solving helps and where it hurts, for one deck."""
    figure, panels = plt.subplots(1, 2, figsize=(WIDTH, 2.2), sharey=True)
    figure.subplots_adjust(left=0.085, right=0.875, top=0.89, bottom=0.19, wspace=0.07)
    words = {"simple": ("Unsafe", (0.68, 0.5)), "resolving": ("Resolving", (0.7, 0.23))}
    for axes, (kind, (name, place)) in zip(panels, words.items(), strict=True):
        shades = one_map(axes, load, game, kind)
        axes.text(0, 1.035, name, transform=axes.transAxes, fontsize=8, weight="bold")
        write_on(axes, place, "solving hurts", "white", GAIN_TO_LOSS[-1])
    write_on(panels[1], (0.33, 0.77), "solving helps", INK, SOME_GAIN)
    panels[0].set_ylabel("Iterations per solve", fontsize=7.5, color=INK, labelpad=3)
    figure.supxlabel("Training iterations of the blueprint", fontsize=7.5, color=INK, y=0.01)
    bar = figure.colorbar(shades, cax=figure.add_axes((0.892, 0.175, 0.013, 0.725)))
    most = np.log2(MOST_CHANGE)
    bar.set_ticks([-most, 0, most], labels=["half or less", "the same", "double or more"])
    bar.ax.tick_params(labelsize=6.5, length=0, pad=3)
    bar.outline.set_visible(False)
    return figure


def rate_figure(load: Load, names: Sequence[str]) -> Figure:
    """Figure 2: training after which resolving stops helping, for each step of thinking."""
    figure, panels = four_panels(PANELS, "Break-even training, per solve iteration")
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
    figure.supxlabel("Iterations per solve", fontsize=7.5, color=INK, y=0.015)
    return figure


def worth_figure(load: Load, names: Sequence[str]) -> Figure:
    """Figure 3: what nested solving is worth to a weak bot, by the number of steps."""
    figure, panels = four_panels(PANELS, "Worth, times the training")
    leduc = [game for game in names if family_of(game) == "leduc"]
    others = [game for game in names if family_of(game) != "leduc"]
    parts = [
        (leduc, "simple", "Leduc", "unsafe"),
        (leduc, "resolving", "Leduc", "resolving"),
        (others, "simple", "Other games", "unsafe"),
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
    figure.supxlabel("Iterations per solve", fontsize=7.5, color=INK, y=0.015)
    return figure


def last_call_figure(ratios: Mapping[str, Mapping]) -> Figure:
    """Figure 4: long nested solving, everywhere and everywhere but at the last fold or call."""
    figure, axes = plt.subplots(figsize=(WIDTH * 0.5, 2.2))
    figure.subplots_adjust(left=0.14, right=0.985, top=0.88, bottom=0.145)
    axes.set_ylabel("Ratio of exploitability", fontsize=7.5, color=INK, labelpad=2)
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


def stops_found(starts: Mapping, kinds: Mapping) -> dict[int, tuple[float, float, float]]:
    """Training after which unsafe solving once stops helping: middle, low and high for each deck.
    From the 200 new starts where there are any, and from the 20 of the plan elsewhere."""
    few = {
        int(game.removeprefix("leduc-")): tuple(row["stopping_point"])
        for game, row in kinds["once"]["simple"].items()
        if game.startswith("leduc")
    }
    many = {
        int(game.removeprefix("leduc-")): (
            one["new"]["centre"],
            one["new"]["low"],
            one["new"]["high"],
        )
        for game, one in starts["stops"].items()
    }
    return dict(sorted({**few, **many}.items()))


def stops_figure(
    starts: Mapping, kinds: Mapping, usual: Mapping, curve: Callable[[float], float]
) -> Figure:
    """Figure 5: the curve that was fitted on small decks, and what was measured. The usual start
    of CFR+ is one run for each deck, so it is only a cross."""
    figure, axes = plt.subplots(figsize=(WIDTH * 0.5, 2.2))
    figure.subplots_adjust(left=0.14, right=0.985, top=0.95, bottom=0.145)
    tidy(axes)
    found = stops_found(starts, kinds)
    places = np.linspace(min(found), max(found), 100)
    axes.plot(places, [curve(n) for n in places], color=SOFT_INK, linewidth=0.9, dashes=(5, 3))
    for ranks, (middle, low, high) in found.items():
        look = look_of(f"leduc-{ranks}")
        axes.plot([ranks] * 2, [low, high], color=look.colour, linewidth=1)
        axes.plot(ranks, middle, marker="o", markersize=4.5, color=look.colour, zorder=3)
        cross = usual["stops"][f"leduc-{ranks}"]["usual"]
        axes.plot(ranks, cross, marker="x", markersize=4, color=SOFT_INK, zorder=2)
    axes.text(11.6, 101, "predicted", fontsize=7, color=SOFT_INK, ha="center", va="top")
    axes.set_yscale("log")
    axes.set(ylim=(20, 225), xlim=(2.4, 20.6), xticks=list(found))
    axes.yaxis.set_major_locator(FixedLocator((30, 50, 80, 120, 200)))
    axes.yaxis.set_major_formatter(FuncFormatter(plain))
    axes.yaxis.set_minor_locator(NullLocator())
    axes.set_xlabel("Ranks in the deck", fontsize=7.5, color=INK)
    axes.set_ylabel("Break-even training", fontsize=7.5, color=INK, labelpad=2)
    return figure


def save(figure: Figure, name: str, words: str, folder: Path = FOLDER) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.svg"
    figure.savefig(path, metadata={"Date": None, "Title": words})
    plt.close(figure)
    return path


def set_style() -> None:
    """Words stay words, so that Typst writes them in the paper's own font. Nothing here needs that
    font, so matplotlib does not have to complain that it is missing."""
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    plt.rcParams.update(
        {
            "svg.fonttype": "none",
            "svg.hashsalt": "overthink",
            "font.family": [FONT, "DejaVu Serif"],
            "text.color": INK,
        }
    )


def cut_off(figure: Figure) -> bool:
    """Whether a line of a chart leaves its panel."""
    for axes in figure.axes:
        low, high = axes.get_ylim()
        lines = [line for line in axes.lines if line.get_transform() == axes.transData]
        if any(not low <= place <= high for line in lines for place in np.array(line.get_ydata())):
            return True
    return False


def draw_all(folder: Path = FOLDER) -> list[Path]:
    set_style()
    names = games()
    ratios = json.loads((RESULTS / "last_call.json").read_text())["ratios"]
    starts, kinds, usual = (
        json.loads((RESULTS / f"{name}.json").read_text())
        for name in ("more_starts", "thinking_kinds", "usual_start")
    )
    curve = curves_in((ROOT / PREDICTION).read_text())["stopping_point", "once"]
    drawn = {
        "map": (map_figure(load), "Where nested solving helps and where it hurts"),
        "rate": (rate_figure(load, names), "Where safe solving stops helping"),
        "worth": (worth_figure(load, names), "What nested solving is worth"),
        "last_call": (last_call_figure(ratios), "One decision turns the loss into a gain"),
        "stops": (stops_figure(starts, kinds, usual, curve), "Where a predicted curve fails"),
    }
    if wrong := [name for name, (figure, _) in drawn.items() if cut_off(figure)]:
        raise ValueError(f"numbers lie outside the figure: {', '.join(wrong)}")
    return [save(figure, name, words, folder) for name, (figure, words) in drawn.items()]


def main() -> int:
    for path in draw_all():
        print(path.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
