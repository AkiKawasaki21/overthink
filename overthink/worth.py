"""How much training is a given amount of thinking worth?"""

import math
from collections.abc import Sequence


def training_needed(losses: Sequence[float], target: float) -> float:
    """Passes of training alone that first bring the loss down to `target`.

    `losses[i]` is the loss after `i + 1` passes. Between whole passes the loss is
    read off a straight line. Returns infinity if the curve never gets there.
    """
    if losses[0] <= target:
        return 1.0
    for index in range(1, len(losses)):
        before, after = losses[index - 1], losses[index]
        if after <= target:
            return index + (before - target) / (before - after)
    return math.inf


def break_even_hands(extra_passes: float, pass_cost: float, thinking_cost_per_hand: float) -> float:
    """Hands you can play before the same result would be cheaper to train for.

    Below this many hands, thinking is the cheaper way to reach that loss. Zero means
    thinking gave nothing that training had not already given.
    """
    if extra_passes <= 0:
        return 0.0
    return extra_passes * pass_cost / thinking_cost_per_hand
