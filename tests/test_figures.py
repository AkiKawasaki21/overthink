"""Checks of the paper's figures: they show the results files, and nothing is cut off."""

import json

import pytest

from overthink.last_call import LAST_CALL
from overthink.patterns import worths
from overthink.tables import RESULTS
from scripts import figures


def test_names_are_moved_apart_as_little_as_possible():
    assert figures.spread([0.1, 0.5, 0.9], 0.1) == pytest.approx([0.1, 0.5, 0.9])
    assert figures.spread([0.5, 0.5, 0.5], 0.1) == pytest.approx([0.4, 0.5, 0.6])
    moved = figures.spread([0.1, 0.11, 0.2, 0.8], 0.1)
    assert all(b - a >= 0.1 - 1e-12 for a, b in zip(moved, moved[1:], strict=False))
    assert moved[-1] == pytest.approx(0.8)


def test_the_lines_are_the_numbers_of_the_report():
    saved = json.loads((RESULTS / "patterns.json").read_text())
    line = figures.rate_line(figures.load, "leduc-6", "once")
    told = saved["passes_per_step"]["leduc-6 once"]
    assert line == pytest.approx({int(steps): rate["middle"] for steps, rate in told.items()})
    worth = figures.worth_line(figures.load, "leduc-6", "simple")
    told = saved["worth_every_move"]["leduc-6"]
    shown = {steps: one["centre"] for steps, one in told.items() if int(steps) in worth}
    assert set(told) - set(shown) == {"1"}
    assert {steps: worth[int(steps)] for steps in shown} == pytest.approx(shown)


def test_the_steps_left_out_are_far_worse_than_none():
    for game in figures.games([]):
        for kind in ("simple", "resolving"):
            found = worths(figures.load(game, kind, "every_move").typical)
            short = [value for steps, value in found.items() if steps < figures.FIRST_STEPS]
            assert max(value for value in short if value is not None) < 0.7


def test_a_rate_that_does_not_exist_leaves_a_gap():
    line = figures.rate_line(figures.load, "goofspiel-4", "once")
    assert 1024 not in line and 512 in line


def test_new_decks_look_different_from_known_ones():
    assert figures.look_of("leduc-14") is figures.NEW
    assert figures.look_of("leduc-16") is figures.KNOWN
    assert figures.look_of("liars_dice-4") is figures.LOOKS["liars_dice"]
    assert figures.games([14])[-1] == "leduc-14" and len(figures.games([14])) == 16


def test_every_figure_fits_its_numbers(tmp_path):
    figures.set_style()
    names = figures.games([])
    ratios = json.loads((RESULTS / "last_call.json").read_text())["ratios"]
    drawn = {
        "map": figures.map_figure(figures.load),
        "rate": figures.rate_figure(figures.load, names),
        "worth": figures.worth_figure(figures.load, names),
        "last_call": figures.last_call_figure(ratios),
    }
    for name, figure in drawn.items():
        assert not figures.cut_off(figure), name
        text = figures.save(figure, name, "what it shows", tmp_path).read_text()
        assert "what it shows" in text and figures.FONT in text


def test_a_line_that_leaves_its_panel_is_noticed():
    figure = figures.last_call_figure(
        json.loads((RESULTS / "last_call.json").read_text())["ratios"]
    )
    figure.axes[0].set_ylim(0.9, 1.5)
    assert figures.cut_off(figure)


def test_the_fifth_figure_shows_the_usual_start_too():
    starts, kinds, usual = (
        json.loads((figures.ROOT / f"results/{name}.json").read_text())
        for name in ("more_starts", "thinking_kinds", "usual_start")
    )
    figure = figures.stops_figure(starts, kinds, usual, lambda ranks: 100.0)
    crosses = [line for line in figure.axes[0].lines if line.get_marker() == "x"]
    shown = {line.get_xdata()[0]: line.get_ydata()[0] for line in crosses}
    assert shown == {int(k.split("-")[1]): one["usual"] for k, one in usual["stops"].items()}
    assert not figures.cut_off(figure)


def test_the_map_shows_the_numbers_of_the_raw_results():
    levels, budgets, found = figures.change(figures.load, "leduc-6", "simple")
    curves = figures.load("leduc-6", "simple", "every_move").typical
    row, column = budgets.index(10), levels.index(3)  # 1,024 steps after 8 passes
    place = curves.budgets.index(1024)
    level = curves.levels.index(8)
    assert found.shape == (len(budgets), len(levels)) == (11, 20)
    assert 2 ** found[row, column] == pytest.approx(
        curves.thinking[level][place] / curves.trained[level]
    )


def test_every_cell_of_the_map_holds_its_own_place():
    places = [0.0, 1.0, 1.6, 2.0, 3.0]
    ends = figures.edges(places)
    assert len(ends) == len(places) + 1
    assert all(low < place < high for low, place, high in zip(ends, places, ends[1:], strict=False))


def test_the_third_figure_shows_both_ways():
    ratios = json.loads((RESULTS / "last_call.json").read_text())["ratios"]
    assert all({"nowhere", LAST_CALL} <= set(row) for row in ratios.values())
