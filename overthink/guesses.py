"""Three guesses for five decks that nobody has run yet: Leduc with 14, 15, 17, 18 and 19 ranks.

(a) The curves in PREDICTION.md also hold there.
(b) Resolving stops helping after about 0.8 passes of training for each step of thinking.
(c) With simple thinking before every move, weak bots do best with a few steps, and many steps are
    worse than none.
(b) and (c) are defined in patterns.py, and judge.py counts what is right. This file holds the
guesses and keeps the decks closed until they, and the rules that judge them, are on GitHub.
"""

import json
import math
import re
import subprocess
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from overthink.locks import ROOT
from overthink.patterns import (
    FEW_STEPS,
    MANY_STEPS,
    MORE_HURTS_KIND,
    MORE_HURTS_TIMING,
    RATE,
    RATE_KIND,
    RATE_STEPS,
    RATE_WITHIN,
)

GUESSES = "GUESSES.md"
# what is guessed, and the code that judges it. None of these may change once the decks are run
RULES = (
    GUESSES,
    "overthink/guesses.py",
    "overthink/judge.py",
    "overthink/more_starts.py",
    "overthink/patterns.py",
)
NEW_DECKS = (14, 15, 17, 18, 19)
RIVALS = {14: 13, 15: 13, 17: 16, 18: 16, 19: 16}  # the nearest smaller deck that the plan ran
TIMINGS = ("once", "every_move")
HOLDS = 0.9  # the share of its parts that must be right
DIGITS = 4
SAFE = "safe_worth"
NAMES = {  # as PREDICTION.md writes them
    "stopping_point": "Passes after which simple thinking stops helping",
    "worth": "Worth of simple thinking for a weak bot",
    "break_even_hands": "Break-even hands for a weak bot, simple thinking",
    SAFE: "Worth of resolving for a weak bot",
}
_NUMBER = r"(-?\d+(?:\.\d+)?)"
_MAIN_TABLE = re.compile(r"^## Leduc, 20 ranks: the main test$(.*?)^\*\*", re.DOTALL | re.MULTILINE)

Curve = Callable[[float], float]


class TooEarlyError(RuntimeError):
    """The guesses are not on GitHub yet, so the new decks must stay closed."""


def curve(words: str) -> Curve:
    """A curve as PREDICTION.md writes it: `a`, `a * e^(b/n)` or `a * n^b`."""
    if found := re.fullmatch(_NUMBER, words):
        height = float(found[1])
        return lambda ranks: height
    if found := re.fullmatch(rf"{_NUMBER} \* e\^\({_NUMBER}/n\)", words):
        limit, bend = float(found[1]), float(found[2])
        return lambda ranks: limit * math.exp(bend / ranks)
    if found := re.fullmatch(rf"{_NUMBER} \* n\^{_NUMBER}", words):
        scale, power = float(found[1]), float(found[2])
        return lambda ranks: scale * ranks**power
    raise ValueError(f"cannot read the curve {words!r}")


def curve_words(prediction: str) -> dict[tuple[str, str], str]:
    """The eight curves of the main test, by number and timing, as they are written."""
    section = _MAIN_TABLE.search(prediction)
    if not section:
        raise ValueError("PREDICTION.md has no main table")
    names = {words: name for name, words in NAMES.items()}
    rows = [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in section[1].splitlines()
        if line.startswith("|")
    ]
    return {(names[row[0]], row[1].replace(" ", "_")): row[3] for row in rows if row[0] in names}


def curves_in(prediction: str) -> dict[tuple[str, str], Curve]:
    return {key: curve(words) for key, words in curve_words(prediction).items()}


def numbers_from(prediction: str) -> dict:
    """Everything that is guessed, ready to be written down."""
    curves = curves_in(prediction)
    return {
        "a": {
            f"leduc-{ranks}": {
                way: {name: float(f"{curves[name, way](ranks):.{DIGITS}g}") for name in NAMES}
                for way in TIMINGS
            }
            for ranks in NEW_DECKS
        },
        "b": {
            "thinking": RATE_KIND,
            "timings": list(TIMINGS),
            "steps": list(RATE_STEPS),
            "passes_per_step": RATE,
            "within_a_factor_of": RATE_WITHIN,
        },
        "c": {
            "thinking": MORE_HURTS_KIND,
            "timing": MORE_HURTS_TIMING,
            "best_steps": list(FEW_STEPS),
            "worse_than_no_thinking": MANY_STEPS,
        },
    }


def block(numbers: Mapping) -> str:
    return json.dumps(numbers, indent=2)


def read(text: str) -> dict:
    """The numbers in GUESSES.md, which holds them in one block of JSON."""
    found = re.search(r"```json\n(.*?)\n```", text, re.DOTALL)
    if not found:
        raise ValueError(f"{GUESSES} has no block of numbers")
    return json.loads(found[1])


def _git(repo: Path, *words: str) -> bytes:
    return subprocess.run(["git", *words], cwd=repo, capture_output=True, check=False).stdout


def changed_since(commit: str, repo: Path = ROOT, files: Sequence[str] = RULES) -> list[str]:
    """The rules that are not exactly the same here as in that commit."""
    return [
        name
        for name in files
        if not (repo / name).exists()
        or not (repo / name).read_bytes().strip()
        or (repo / name).read_bytes() != _git(repo, "show", f"{commit}:{name}")
    ]


def not_public(repo: Path = ROOT) -> list[str]:
    """The rules that GitHub does not have exactly as they are here."""
    follows = _git(repo, "rev-parse", "--symbolic-full-name", "@{upstream}")
    if not follows.startswith(b"refs/remotes/origin/"):
        return list(RULES)
    return changed_since("@{upstream}", repo)


def require_pushed(ranks: int, repo: Path = ROOT) -> None:
    """Stop unless this deck may be run now. Decks without a guess always may."""
    if ranks in NEW_DECKS and (missing := not_public(repo)):
        raise TooEarlyError(f"leduc-{ranks} stays closed until GitHub has {', '.join(missing)}")
