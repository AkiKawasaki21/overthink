"""How much training is a given amount of thinking worth?"""

from collections.abc import Mapping, Sequence


def training_needed(losses: Sequence[float], target: float) -> float | None:
    """The least training that, on its own, brings the loss down to `target`.

    `losses[i]` is the loss after `i + 1` passes. The curve can wobble, so this is the
    first time it gets there. Between whole passes the loss is read off a straight line.
    Returns None if the curve never gets there: the true answer is then "more than
    `len(losses)` passes", and must be reported that way.
    """
    if not losses:
        raise ValueError("need the loss after at least one pass")
    if losses[0] <= target:
        return 1.0
    for index in range(1, len(losses)):
        before, after = losses[index - 1], losses[index]
        if after <= target:
            return index + (before - target) / (before - after)
    return None


def crossings(ratios: Mapping[int, float]) -> list[tuple[int, int]]:
    """Every pair of neighbouring training levels where thinking flips sides.

    A ratio is loss with thinking divided by loss without it, so 1 is the line between
    helping and hurting. There can be more than one flip.
    """
    levels = sorted(ratios)
    pairs = zip(levels, levels[1:], strict=False)
    return [(a, b) for a, b in pairs if (ratios[a] < 1.0) != (ratios[b] < 1.0)]


def break_even_hands(extra_passes: float, pass_cost: float, thinking_cost_per_hand: float) -> float:
    """Hands you can play before the same result would be cheaper to train for.

    Below this many hands, thinking is the cheaper way to reach that loss. Zero means
    thinking gave nothing that training had not already given.
    """
    if extra_passes <= 0:
        return 0.0
    return extra_passes * pass_cost / thinking_cost_per_hand
