"""Checks that the solver uses the settings that the rules picked."""

import json

import pytest

from overthink.fast import NETWORK, ONE_STEP, SAMPLED
from overthink.locks import ROOT

CHOSEN = json.loads((ROOT / "results" / "recipes.json").read_text())["chosen"]


@pytest.mark.parametrize(
    ("name", "used"), [("sampled", SAMPLED), ("network", NETWORK), ("one_step", ONE_STEP)]
)
def test_the_chosen_settings_are_the_ones_in_use(name, used):
    assert used._asdict() == CHOSEN[name]
