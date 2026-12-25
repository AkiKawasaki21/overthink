"""Fits the rule on the open games and writes PREDICTION.md (PLAN.md, section 7).

Every number is read with the frozen code of tests 6 and 9, so the prediction and the later test
mean the same thing. Refuses to write once the locked games are open.

Usage: ./run python scripts/predict.py
"""

import json
import subprocess
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import NamedTuple

from overthink.answers import (
    BUDGET,
    CLOSE,
    LONG_JUMP_FROM,
    RULE_NUMBERS,
    SAFE_CLOSE,
    TARGET,
    check_prediction,
    read_prediction,
    safe_rate,
    three_numbers,
)
from overthink.locks import PREDICTION, UNLOCK_TAG
from overthink.measures import stopping_level, weak_hands
from overthink.rule import MOST_WEIGHTS, SHAPES, Fit, Guess, Shape, guess, usual_miss
from overthink.runs import RUNS, Run
from overthink.tables import (
    SHAKY,
    UNSURE,
    WAYS,
    Group,
    game_words,
    load_group,
    number,
    show_hands,
    show_stop,
    show_worth,
    table,
)

ROOT = Path(__file__).resolve().parent.parent
SAFE = "safe_worth"
DIGITS = 4  # that the prediction keeps
NAMES = {
    "stopping_point": "Passes after which simple thinking stops helping",
    "worth": "Worth of simple thinking for a weak bot",
    "break_even_hands": "Break-even hands for a weak bot, simple thinking",
    SAFE: "Worth of resolving for a weak bot",
}


def with_the_value_used(words: str, value: float | None) -> str:
    """The rule reads the typical curve, so it also uses a value that has no interval."""
    return f"{number(value)} (no interval)" if words == UNSURE and value is not None else words


def show_stop_used(group: Group) -> str:
    return with_the_value_used(show_stop(group), stopping_level(BUDGET)(group.typical))


def show_hands_used(group: Group) -> str:
    return with_the_value_used(show_hands(group), weak_hands(group.typical))


SHOWN: dict[str, Callable[[Group], str]] = {
    "stopping_point": show_stop_used,
    "worth": show_worth,
    "break_even_hands": show_hands_used,
    SAFE: show_worth,
}
KNOWN_RISK = (
    "**A known risk.** With 16 ranks, thinking once stops helping much earlier than with 10 or 13. "
    "Against bots with 96 passes of training, a perfect opponent there bluffs with nearly all of "
    "its weakest hands ([results/bluffs.md](results/bluffs.md)). None of the three shapes knows "
    "about that. I found it after the rule was fixed, so the rule stays as planned."
)
Values = dict[str, dict[int, float | None]]  # number -> size -> value
Load = Callable[[str, int, str, str], Group]  # family, size, kind of thinking, timing


def values_of(load: Load, family: str, sizes: list[int], timing: str) -> Values:
    """What the rule may learn from: each number in every open size."""
    found: Values = {name: {} for name in NAMES}
    for size in sizes:
        simple = three_numbers(list(load(family, size, "simple", timing).seeds))
        safe = safe_rate(list(load(family, size, "resolving", timing).seeds))
        for name, value in {**simple, SAFE: safe}.items():
            found[name][size] = value
    return found


class Learned(NamedTuple):
    """What one game's open sizes say, for both ways of thinking: [timing][number]."""

    values: dict[str, Values]
    guesses: dict[str, dict[str, Guess]]


def learn(load: Load, family: str, sizes: list[int]) -> Learned:
    """Fit the rule on one game's open sizes."""
    values = {way: values_of(load, family, sizes, way) for way in WAYS}
    guesses = {way: {name: guess(seen) for name, seen in values[way].items()} for way in WAYS}
    return Learned(values, guesses)


def rounded(value: float | None) -> float | None:
    return None if value is None else float(f"{value:.{DIGITS}g}")


def numbers_for(guesses: Mapping[str, Guess], family: str, size: int) -> dict:
    """One way of thinking about one locked game. For the main test, the block that tests 6 and 9
    read."""
    both = {name: found.at(size) for name, found in guesses.items()}
    if (family, size) != TARGET:
        return {name: rounded(whole) for name, (whole, _) in both.items()}
    return {
        "all_sizes": {name: rounded(both[name][0]) for name in RULE_NUMBERS},
        "small_sizes": {name: rounded(both[name][1]) for name in RULE_NUMBERS},
        SAFE: rounded(both[SAFE][0]),
    }


def formula(fit: Fit | None) -> str:
    """The fitted curve, with its numbers filled in."""
    if fit is None:
        return "does not exist"
    first, *rest = fit.weights
    words = fit.shape.formula.replace("a", number(Fit(SHAPES[0], (first,)).at(1)), 1)
    return words.replace("b", f"{rest[0]:.3g}") if rest else words


def said(value: float | None) -> str:
    return "does not exist" if value is None else number(value)


def prediction_table(learned: Learned, size: int) -> str:
    """The predictions for the main test, with the fitted curves."""
    rows = []
    for name, words in NAMES.items():
        for timing, way in WAYS.items():
            found = learned.guesses[timing][name]
            whole, small = found.at(size)
            rows.append(
                [
                    words,
                    way,
                    f"**{said(whole)}**",
                    formula(found.all_decks),
                    said(small) if name != SAFE else "",
                    found.shape.name if found.shape else "",
                ]
            )
    head = ["Number", "Thinking", f"{size} ranks", "Curve (n ranks)", "From small decks only"]
    return table([*head, "Shape"], rows)


def miss_cell(found: Guess, shape: Shape) -> str:
    """How far one shape usually misses, in bold if it was chosen."""
    if not found.misses:
        return ""
    miss = f"{found.misses[shape.name]:.3f}"
    return f"**{miss}**" if shape is found.shape else miss


def copies_table(learned: Learned) -> str:
    """What simply copying a smaller deck would say."""
    sizes = (LONG_JUMP_FROM[1], max(learned.values["once"]["worth"]))
    rows = [
        [words, way, *(said(learned.values[timing][name][size]) for size in sizes)]
        for name, words in NAMES.items()
        for timing, way in WAYS.items()
    ]
    return table(["Number", "Thinking", *(f"From {size} ranks" for size in sizes)], rows)


def shapes_table(learned: Learned) -> str:
    """How far each shape misses a small deck that it was not fitted on."""
    rows = []
    for name, words in NAMES.items():
        for timing, way in WAYS.items():
            found = learned.guesses[timing][name]
            there = {n: x for n, x in learned.values[timing][name].items() if x is not None}
            misses = [miss_cell(found, shape) for shape in SHAPES]
            enough = found.shape and len(there) > MOST_WEIGHTS
            whole = f"{usual_miss(found.shape, there):.3f}" if found.shape and enough else ""
            rows.append([words, way, *misses, whole])
    names = [f"{shape.name} ({shape.formula})" for shape in SHAPES]
    return table(["Number", "Thinking", *names, "The chosen one, all open decks"], rows)


def fitted_on(load: Load, family: str, sizes: list[int]) -> str:
    """The open sizes, with intervals."""
    rows = []
    for name, words in NAMES.items():
        kind = "resolving" if name == SAFE else "simple"
        for timing, way in WAYS.items():
            cells = [SHOWN[name](load(family, n, kind, timing)) for n in sizes]
            rows.append([words, way, *cells])
    return table(["Number", "Thinking", *(str(size) for size in sizes)], rows)


class Miss(NamedTuple):
    """How far a fitted curve is from the open deck that it fits worst."""

    factor: float
    name: str
    ranks: int
    truth: float
    curve: float


def worst_miss(learned: Learned, timing: str) -> Miss | None:
    """The number of test 6 and the open deck where the curves fit worst."""
    misses = []
    for name in RULE_NUMBERS:
        found = learned.guesses[timing][name].all_decks
        for ranks, truth in learned.values[timing][name].items():
            if found and truth is not None:
                curve = found.at(ranks)
                misses.append(Miss(max(curve / truth, truth / curve), name, ranks, truth, curve))
    return max(misses, default=None)


def doubt(learned: Learned) -> str:
    """Where test 6 is most likely to fail, said before anyone can know."""
    lines = [
        "**Where I trust it least.** These are the open decks that the curves fit worst, although "
        f"they were fitted on them. Test 6 allows a factor of {CLOSE}."
    ]
    for timing, way in WAYS.items():
        worst = worst_miss(learned, timing)
        if worst is None:
            continue
        risk = " So test 6 may well be a no here." if worst.factor > CLOSE else ""
        lines.append(
            f"- Thinking {way}: {NAMES[worst.name][0].lower()}{NAMES[worst.name][1:]}. With "
            f"{worst.ranks} ranks the curve says {number(worst.curve)}, but the truth is "
            f"{number(worst.truth)}, a factor of {worst.factor:.2f}.{risk}"
        )
    return f"{lines[0]}\n\n" + "\n".join(lines[1:])


def report(numbers: Mapping, learned: Learned, fitted: Mapping[str, str]) -> str:
    """PREDICTION.md. `learned` is about the main test, `fitted` has a table for each game."""
    target = "{}-{}".format(*TARGET)
    parts = [
        "# Prediction for the locked games",
        "Made by `scripts/predict.py` from the open games only, and pushed before anyone trained "
        "or thought on a locked game. It is never edited after they open.",
        "The tests read this block. `null` means the number should not exist.",
        f"```json\n{json.dumps(numbers, indent=2)}\n```",
        f"## {game_words(target)}: the main test",
        prediction_table(learned, TARGET[1]),
        f"**What counts as right** (PLAN.md, section 7). Test 6: each of the first three numbers "
        f"is within a factor of {CLOSE} of the truth, and the prediction from small decks beats "
        f"copying the {LONG_JUMP_FROM[1]}-rank value, or is within {CLOSE} if copying is too. "
        f"Test 9: the worth of resolving is within a factor of {SAFE_CLOSE}.",
        doubt(learned),
        KNOWN_RISK,
        "## How the rule was made",
        "The shape was chosen on 3 to 8 ranks only: leave out each deck in turn, and see by what "
        "factor the others usually miss it. 1 would be perfect. The lowest wins, and ties go to "
        "the simpler shape. No shape was added to the three in the plan. The last column repeats "
        "this with all open decks, as a hint of how far off the prediction may be.",
        shapes_table(learned),
        "A number can fail to exist, for example break-even hands when thinking never pays. The "
        "rule then goes by the biggest deck it may see. That was fixed before any scored deck had "
        "been looked at.",
        "**Simply copying** gives these values:",
        copies_table(learned),
        "**What it was fitted on**, by number of ranks, with 95% intervals. "
        f"{SHAKY.strip()} means that the ratio crosses 1 more than once, so the interval is too "
        'narrow. "No interval" means that the number exists for all 20 starts together, but not '
        "with every single one left out. The rule uses it all the same.",
        fitted[target],
        "## The other two locked games",
        "Reported, not scored, and only guesses. They have too few open sizes for a rule that "
        "deserves trust. For Liar's Dice the numbers in the block above come from the same steps "
        "on its three sizes, and the stopping points lean on 3 sides, where they are very "
        "uncertain. For Goofspiel they copy the 4-card value.",
    ]
    for game in numbers:
        if game != target:
            parts += [f"**{game_words(game)}**, from these open sizes:", fitted[game]]
    return "\n\n".join(parts) + "\n"


def make(plan: Mapping, load: Load) -> str:
    """PREDICTION.md, for every locked game."""
    learned = {f: learn(load, f, setup["open"]) for f, setup in plan["games"].items()}
    locked = [(f, size) for f, setup in plan["games"].items() for size in setup["locked"]]
    numbers = {
        f"{family}-{size}": {
            way: numbers_for(learned[family].guesses[way], family, size) for way in WAYS
        }
        for family, size in locked
    }
    fitted = {
        f"{family}-{size}": fitted_on(load, family, plan["games"][family]["open"])
        for family, size in locked
    }
    text = report(numbers, learned[TARGET[0]], fitted)
    check_prediction(read_prediction(text), plan)
    return text


def games_were_opened(repository: Path) -> bool:
    """Whether the approval tag exists, even if the prediction was changed after it."""
    words = ["git", "tag", "--list", UNLOCK_TAG]
    listed = subprocess.run(words, cwd=repository, capture_output=True, text=True, check=True)
    return bool(listed.stdout.strip())


def main() -> int:
    if games_were_opened(ROOT):
        print("The locked games are open, so the prediction can no longer change.")
        return 1
    plan = json.loads((ROOT / "plan.json").read_text())

    def load(family: str, size: int, kind: str, timing: str) -> Group:
        return load_group(ROOT / RUNS, Run(f"{family}-{size}", "full", kind), timing)

    text = make(plan, load)
    (ROOT / PREDICTION).write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
