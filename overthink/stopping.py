"""Where thinking stops helping, as one number per game.

The ratio of loss with thinking to loss without it wobbles as training grows, so it can
cross 1 more than once. We fit the closest curve that never falls (isotonic regression) to
the log of the ratio, which leaves a single crossing.
"""

import math
from collections.abc import Sequence
from typing import NamedTuple


class Stop(NamedTuple):
    """The training level where thinking stops helping, and the trained loss there."""

    level: float
    trained_loss: float
    hurt_from_the_start: bool = False  # the real point is then at or before `level`


def rising_fit(values: Sequence[float]) -> list[float]:
    """The closest never-falling curve, by averaging neighbours that are out of order."""
    blocks: list[tuple[float, int]] = []
    for value in values:
        mean, size = value, 1
        while blocks and blocks[-1][0] > mean:
            left_mean, left_size = blocks.pop()
            mean = (left_mean * left_size + mean * size) / (left_size + size)
            size += left_size
        blocks.append((mean, size))
    return [mean for mean, size in blocks for _ in range(size)]


def stopping_point(
    levels: Sequence[float], trained: Sequence[float], thinking: Sequence[float]
) -> Stop | None:
    """Where the fitted ratio reaches 1, or None if thinking still helps at the last level."""
    if not levels or any(b <= a for a, b in zip(levels, levels[1:], strict=False)):
        raise ValueError("training levels must be rising and not empty")
    logs = [math.log(b / a) for a, b in zip(trained, thinking, strict=True)]
    fit = rising_fit(logs)
    after = next((i for i, value in enumerate(fit) if value >= 0.0), None)
    if after is None:
        return None
    if after == 0:
        return Stop(levels[0], trained[0], hurt_from_the_start=True)
    before = after - 1
    share = -fit[before] / (fit[after] - fit[before])
    return Stop(
        _between(levels[before], levels[after], share),
        _between(trained[before], trained[after], share),
    )


def _between(first: float, second: float, share: float) -> float:
    """A point part of the way from `first` to `second` on a log scale."""
    return math.exp((1 - share) * math.log(first) + share * math.log(second))
