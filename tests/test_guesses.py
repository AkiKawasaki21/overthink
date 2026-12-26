"""Checks of the three guesses for the five new decks, and of how they are counted."""

import math

import pytest

from overthink import guesses
from overthink.locks import ROOT
from tests.repos import commit, git

PREDICTION = (ROOT / "PREDICTION.md").read_text()


def test_the_curves_give_the_very_prediction_for_20_ranks():
    curves = guesses.curves_in(PREDICTION)
    assert len(curves) == 8
    pushed = {
        ("stopping_point", "once"): 124.0,
        ("stopping_point", "every_move"): 4.973,
        ("worth", "once"): 1.439,
        ("worth", "every_move"): 0.9276,
        ("break_even_hands", "once"): 19.98,
        ("break_even_hands", "every_move"): 29.28,
        ("safe_worth", "once"): 1.199,
        ("safe_worth", "every_move"): 1.185,
    }
    for key, value in pushed.items():
        assert curves[key](20) == pytest.approx(value, rel=0.005), key  # curves are rounded


@pytest.mark.parametrize(
    ("words", "at_10"),
    [
        ("0.928", 0.928),
        ("158 * e^(-4.81/n)", 158 * math.exp(-0.481)),
        ("1.32 * n^-0.0368", 1.32 * 10**-0.0368),
    ],
)
def test_every_shape_of_curve_can_be_read(words, at_10):
    assert guesses.curve(words)(10) == pytest.approx(at_10)


def test_an_unknown_curve_is_refused():
    with pytest.raises(ValueError, match="cannot read"):
        guesses.curve("3 * log(n)")


def write_rules(repo, text):
    """All files that must be on GitHub first, in one commit."""
    for name in guesses.RULES[1:]:
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    commit(repo, guesses.GUESSES, text)


def test_the_new_decks_stay_closed_until_everything_is_on_github(pushed_repo):
    with pytest.raises(guesses.TooEarlyError):
        guesses.require_pushed(14, pushed_repo)
    write_rules(pushed_repo, "guesses and rules")
    with pytest.raises(guesses.TooEarlyError):
        guesses.require_pushed(14, pushed_repo)
    git(pushed_repo, "push", "-u", "origin", "main")
    guesses.require_pushed(14, pushed_repo)


@pytest.mark.parametrize("name", guesses.RULES)
def test_one_changed_or_missing_file_closes_them_again(pushed_repo, name):
    write_rules(pushed_repo, "guesses and rules")
    git(pushed_repo, "push", "-u", "origin", "main")
    (pushed_repo / name).write_text("something else")
    with pytest.raises(guesses.TooEarlyError, match=name):
        guesses.require_pushed(14, pushed_repo)
    (pushed_repo / name).unlink()
    with pytest.raises(guesses.TooEarlyError, match=name):
        guesses.require_pushed(14, pushed_repo)


def test_a_branch_that_follows_another_local_branch_is_not_public(pushed_repo):
    write_rules(pushed_repo, "guesses and rules")
    git(pushed_repo, "push", "-u", "origin", "main")
    git(pushed_repo, "checkout", "-b", "side", "--track", "main")
    with pytest.raises(guesses.TooEarlyError):
        guesses.require_pushed(14, pushed_repo)


def test_all_rules_exist_here():
    assert all((ROOT / name).exists() for name in guesses.RULES)


def test_known_decks_need_no_guesses(repo):
    guesses.require_pushed(16, repo)


def test_the_guesses_survive_being_written_and_read():
    numbers = guesses.numbers_from(PREDICTION)
    text = f"words\n\n```json\n{guesses.block(numbers)}\n```\n"
    assert guesses.read(text) == numbers
    assert set(numbers["a"]) == {f"leduc-{ranks}" for ranks in guesses.NEW_DECKS}
    assert numbers["a"]["leduc-14"]["once"]["stopping_point"] == pytest.approx(112, abs=0.5)
