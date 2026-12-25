"""The rule of PLAN.md, section 7: how a number changes with the number of card ranks.

Everything is fitted by least squares on logs. The shape is chosen on small decks only, by
leaving out each deck in turn and seeing how well the others predict it.

Some numbers may not exist in some decks. Break-even hands, for example, do not exist if thinking
never pays. The rule then goes by the biggest deck it may see: a number exists in a bigger deck if
it exists there. It is fitted on the decks that have it. This was fixed before any scored deck had
been looked at.
"""

import math
from collections.abc import Callable, Mapping
from typing import NamedTuple

import numpy as np

Points = Mapping[int, float]  # ranks -> a number above zero
MOST_WEIGHTS = 2  # that any shape has
SMALL_DECKS = (3, 4, 5, 6, 8)  # the shape is chosen on these alone


class Shape(NamedTuple):
    """One way a number can change with the number of ranks. Simpler shapes come first."""

    name: str
    formula: str
    terms: Callable[[float], tuple[float, ...]]  # what log(number) is a sum of


SHAPES = (
    Shape("no change", "a", lambda n: (1.0,)),
    Shape("power law", "a * n^b", lambda n: (1.0, math.log(n))),
    Shape("levels off", "a * e^(b/n)", lambda n: (1.0, 1.0 / n)),
)


class Fit(NamedTuple):
    """A shape with its numbers filled in."""

    shape: Shape
    weights: tuple[float, ...]  # log(a), then b if the shape has one

    def at(self, ranks: float) -> float:
        """What the fit says for this many ranks."""
        parts = zip(self.weights, self.shape.terms(ranks), strict=True)
        return math.exp(sum(weight * term for weight, term in parts))


def fit(shape: Shape, points: Points) -> Fit:
    """The closest curve of this shape."""
    if len(points) < len(shape.terms(1.0)):
        raise ValueError(f"{shape.name} needs more decks than {sorted(points)}")
    rows = np.array([shape.terms(ranks) for ranks in points])
    logs = np.log(np.array(list(points.values())))
    weights, *_ = np.linalg.lstsq(rows, logs, rcond=None)
    return Fit(shape, tuple(float(weight) for weight in weights))


def usual_miss(shape: Shape, points: Points) -> float:
    """The factor by which this shape typically misses a deck it was not fitted on."""
    errors = []
    for left_out, truth in points.items():
        others = {ranks: value for ranks, value in points.items() if ranks != left_out}
        errors.append(math.log(fit(shape, others).at(left_out) / truth))
    return math.exp(math.sqrt(sum(error**2 for error in errors) / len(errors)))


def choose(points: Points) -> Shape:
    """The shape that misses the least. In a tie the simpler one wins."""
    return min(SHAPES, key=lambda shape: usual_miss(shape, points))  # keeps the first of equals


class Guess(NamedTuple):
    """What the rule says about one number in a bigger deck."""

    shape: Shape | None  # None if the number should not exist
    all_decks: Fit | None
    small_decks: Fit | None
    misses: Mapping[str, float]  # the usual miss of every shape on small decks

    def at(self, ranks: int) -> tuple[float | None, float | None]:
        """The two predictions: fitted on all open decks, and on small decks only."""
        return tuple(  # type: ignore[return-value]
            None if found is None else found.at(ranks)
            for found in (self.all_decks, self.small_decks)
        )


def guess(values: Mapping[int, float | None]) -> Guess:
    """Choose a shape on small decks and fit it twice. None means the number does not exist."""
    small = {ranks: value for ranks, value in values.items() if ranks in SMALL_DECKS}
    there = {ranks: value for ranks, value in small.items() if value is not None}
    if len(there) > MOST_WEIGHTS:  # so that every shape still fits with one deck left out
        misses = {shape.name: usual_miss(shape, there) for shape in SHAPES}
        shape = choose(there)
    else:
        misses, shape = {}, SHAPES[0]

    def fitted(decks: Mapping[int, float | None]) -> Fit | None:
        if not decks or decks[max(decks)] is None:
            return None
        return fit(shape, {ranks: value for ranks, value in decks.items() if value is not None})

    fits = fitted(values), fitted(small)
    return Guess(shape if any(fits) else None, *fits, misses)
