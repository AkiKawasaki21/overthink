"""Checks of how the five new decks are run. The runs themselves reuse the planned sweep."""

import json

import pytest

from overthink import new_decks
from overthink.guesses import NEW_DECKS, RULES, TooEarlyError
from overthink.locks import ROOT
from overthink.sweep import groups, seeds_of
from tests.repos import commit, git
from tests.test_guesses import write_rules

PLAN = json.loads((ROOT / "plan.json").read_text())


def test_only_the_decks_and_the_kinds_of_thinking_change():
    small = new_decks.small_plan(PLAN)
    assert [group.size for group in groups(small, "open")] == list(NEW_DECKS)
    assert groups(small, "locked") == []
    assert set(small["thinking"]) == {"simple", "resolving"}
    assert small["budgets"] == PLAN["budgets"] and small["long_budget"] == PLAN["long_budget"]
    full = PLAN["training"]["full"]
    assert small["training"]["full"]["levels"] == full["levels"]
    assert len(seeds_of(small, "full")) == full["seeds"] + 1  # and the even start


def test_the_new_decks_are_not_in_the_plan():
    assert not set(NEW_DECKS) & {*PLAN["games"]["leduc"]["open"], *PLAN["games"]["leduc"]["locked"]}


def test_no_start_before_the_guesses_are_on_github(pushed_repo):
    write_rules(pushed_repo, "three guesses")
    with pytest.raises(TooEarlyError):
        new_decks.write_down_the_start(pushed_repo)
    assert not (pushed_repo / new_decks.STARTED).exists()


def test_the_start_names_the_commit_that_github_has(pushed_repo):
    write_rules(pushed_repo, "three guesses")
    git(pushed_repo, "push", "-u", "origin", "main")
    start = new_decks.write_down_the_start(pushed_repo)
    assert start["guesses_on_github_in"] == new_decks.commit_on_github(pushed_repo)
    again = new_decks.write_down_the_start(pushed_repo)
    assert again == start  # only the first start counts


def test_a_start_needs_github_itself(pushed_repo):
    write_rules(pushed_repo, "three guesses")
    git(pushed_repo, "push", "-u", "origin", "main")
    git(pushed_repo, "remote", "set-url", "origin", str(pushed_repo / "nowhere"))
    with pytest.raises(TooEarlyError, match="does not answer"):
        new_decks.write_down_the_start(pushed_repo)


@pytest.mark.parametrize("name", RULES)
def test_no_rule_may_change_after_the_start(pushed_repo, name):
    write_rules(pushed_repo, "three guesses")
    git(pushed_repo, "push", "-u", "origin", "main")
    new_decks.write_down_the_start(pushed_repo)
    commit(pushed_repo, name, "kinder rules")
    git(pushed_repo, "push")
    with pytest.raises(ValueError, match=f"changed after the new decks were run: {name}"):
        new_decks.write_down_the_start(pushed_repo)
