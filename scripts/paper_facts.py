"""The small tools that collect the numbers of the paper. See scripts/paper_numbers.py."""

import json
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any, NamedTuple

from overthink.tables import RESULTS, number

ROOT = Path(__file__).resolve().parent.parent


class Fact(NamedTuple):
    """One number as the paper prints it, and the file it was read from."""

    text: str
    source: str


class Table(NamedTuple):
    """The rows of one table of the paper, and the file they were read from."""

    rows: list[list[str]]
    source: str


Facts = dict[str, Fact]


def read(name: str) -> Any:
    return json.loads((RESULTS / f"{name}.json").read_text())


def span(values: Iterable[float]) -> str:
    """From the lowest to the highest value."""
    found = sorted(values)
    return f"{number(found[0])} to {number(found[-1])}"


def percent(share: float, digits: int = 0) -> str:
    return f"{100 * share:.{digits}f}%"


def listed(words: Sequence[object]) -> str:
    """`3, 5 and 8`"""
    some = [str(word) for word in words]
    return " and ".join([", ".join(some[:-1]), some[-1]] if len(some) > 1 else some)


def centres(rows: Iterable[Mapping]) -> list[float]:
    return [row["centre"] for row in rows]


def true(claims: Mapping[str, bool]) -> None:
    """Stops if a sentence of the paper is not supported by the results."""
    false = [sentence for sentence, holds in claims.items() if not holds]
    if false:
        raise ValueError(f"the results do not support: {'; '.join(false)}")


def from_file(name: str, facts: Mapping[str, str]) -> Facts:
    return {key: Fact(text, name) for key, text in facts.items()}
