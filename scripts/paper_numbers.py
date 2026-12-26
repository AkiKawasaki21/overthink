"""Collects every number of the paper from the results files, and remembers where each comes from.

The text of the paper holds no result typed by hand. It asks for a number by its name, for example
#n("few-worth"), and Typst reads it from paper/numbers.json. The functions that collect the numbers
also check the sentences of the paper that a changed number could make false, and stop if one is.
They are in scripts/paper_patterns.py (Section 4), scripts/paper_advance.py (the other sections) and
scripts/paper_release.py (the second solver, and where things are).

Usage: ./run python scripts/paper_numbers.py    (after all other reports)
Writes paper/numbers.json.
"""

import json
from collections.abc import Mapping

from overthink.answers import (
    CLOSE,
    MAX_AGAIN,
    MAX_SAFE,
    MIN_HARM,
    MIN_WORTH,
    SAFE_BOTS,
    SAFE_CLOSE,
)
from overthink.guesses import NEW_DECKS
from overthink.last_call import FEW
from overthink.patterns import MANY_STEPS
from overthink.tables import number
from scripts import paper_advance as advance
from scripts import paper_patterns as patterns
from scripts import paper_release as release
from scripts import why_early
from scripts.bluffs import ODD
from scripts.paper_facts import ROOT, Fact, Facts, Table, percent, read
from scripts.strengths import SHARES

NUMBERS = ROOT / "paper" / "numbers.json"
SOLVING = {"once": "once", "every_move": "nested"}  # timings, as the paper calls them
DOUBT = "†"  # marks the yes that is close to a coin toss
KINDS = {  # kinds of thinking, as the reports and as the paper call them
    "Simple": "Unsafe",
    "Resolving": "Resolving",
    "Max-margin": "Max-margin",
    "Resolving with prior": "Resolving with a prior",
    "One-step": "One update",
}
MEASURES = {  # predicted numbers, as the paper calls them
    "stopping_point": "Break-even training, unsafe",
    "worth": "Worth, unsafe",
    "break_even_hands": "Break-even hands, unsafe",
    "safe_worth": "Worth, resolving",
}


def question_rows(facts: Mapping[str, Fact]) -> list[list[str]]:
    """Table 3: every question in the words of the field, what a yes needs, and both answers."""
    largest = facts["leduc-high"].text
    weak, strong = SAFE_BOTS["weak"][2], SAFE_BOTS["strong"][2]
    asked = {
        "1": (
            "Is unsafe solving worth extra training for weak blueprints?",
            f"worth above {MIN_WORTH:.2f}",
        ),
        "2": ("Does that worth shrink as the game grows?", "falling trend, two families"),
        "3": ("Does unsafe solving hurt strong blueprints?", f"ratio above {MIN_HARM:.2f}, long"),
        "4": (
            "Can blueprints get stronger in larger games before it hurts?",
            "falling trend, two families",
        ),
        "5": (
            "Do resolving and max-margin avoid that harm?",
            f"both ratios below {MAX_SAFE:.2f}",
        ),
        "6": (
            f"Do curves from smaller decks predict {largest} ranks?",
            f"three numbers within {CLOSE:.2f}",
        ),
        "7": (
            "Is resolving worth extra training?",
            f"weak: worth above {weak:.2f}; strong: {strong:.0f}, long",
        ),
        "8": (
            "Is nested resolving as good as resolving once?",
            f"weak and strong: ratio below {MAX_AGAIN:.2f}",
        ),
        "9": (
            f"Does the worth of resolving carry over to {largest} ranks?",
            f"within {SAFE_CLOSE:.2f}",
        ),
    }
    if len(asked) != int(facts["questions"].text):
        raise ValueError("the table does not hold every question")
    rows = []
    for key, (question, needs) in asked.items():
        once, nested = facts.get(f"q{key}-once"), facts[f"q{key}-every_move"]
        mark = f" {DOUBT}" if key == "6" else ""
        rows.append([key, question, needs, once.text + mark if once else "", nested.text])
    return rows


def strength_rows(found: Mapping, kept: Mapping) -> list[list[str]]:
    """Table 1: one column for each strength of the blueprint."""
    counts = [found["counts"][str(share)] for share in SHARES]
    passes = [found["training"][str(share)] for share in SHARES]
    return [
        ["Training iterations", *(f"{min(some):.0f} to {max(some):.0f}" for some in passes)],
        [f"Decks where {FEW} iterations help", *(str(one["few_help"]) for one in counts)],
        [f"Decks where {MANY_STEPS:,} hurt", *(str(one["many_hurt"]) for one in counts)],
        [
            "The same, if the last fold or call is the blueprint's",
            *map(str, patterns.still_hurt(kept)),
        ],
    ]


def tables(
    facts: Mapping[str, Fact],
    locked: Mapping,
    summary: Mapping,
    strong: Mapping,
    kept: Mapping,
) -> dict[str, Table]:
    """The rows of the tables that are too long to name every number."""
    truth = [
        [
            MEASURES[one["name"]],
            SOLVING[one["timing"]],
            number(one["rule"]),
            one["shown"],
            number(one["copies"]["16"]),
        ]
        for name in MEASURES
        for one in locked["numbers"]
        if one["name"] == name
    ]
    kinds = [
        [KINDS[kind], "nested" if timing == "every move" else timing, worth, hands, ratio, helps]
        for kind, timing, worth, hands, ratio, helps in summary["spans"]
    ]
    return {
        "questions": Table(question_rows(facts), "results/answers.json, results/locked_games.json"),
        "truth": Table(truth, "results/locked_games.json"),
        "kinds": Table(kinds, "results/summary.json"),
        "strengths": Table(
            strength_rows(strong, kept), "results/strengths.json, results/last_call_strengths.json"
        ),
        "shares": Table([[percent(share) for share in SHARES]], "scripts/strengths.py"),
    }


def collect() -> Facts:
    """Every number of the paper."""
    old, new, side = read("patterns"), read("new_decks"), read("side_questions")
    locked, starts, other = read("locked_games"), read("more_starts"), read("other_training")
    kinds, usual = read("thinking_kinds"), read("usual_start")
    strong, kept = read("strengths"), read("last_call_strengths")
    runs = [*read("bluffs")["decks"], *read(why_early.NAME)["decks"]]
    decks = why_early.collect(runs, starts["stops"])
    if len(new["c"]) != len(NEW_DECKS):
        raise ValueError("the new decks are not complete")
    rates = patterns.rates(old, new)
    facts = {
        **advance.setup(),
        **advance.worth_of_solving_once(kinds, usual),
        **rates,
        **patterns.usual_rates(other, new, int(rates["known-decks-near"].text)),
        **patterns.starts(usual),
        **patterns.powers(read("speeds"), read("locked_checks")["longer"]),
        **patterns.worths(old, new, side),
        **patterns.strengths(strong),
        **patterns.kept_by_strength(kept, strong),
        **patterns.other_blueprints(other),
        **patterns.last_calls(read("last_call"), read("last_call_control")),
        **patterns.hand(read("one_hand")),
        **advance.questions(read("answers"), locked, side),
        **advance.costs_and_kinds(kinds, read("summary")),
        **advance.long_price(read("price")),
        **advance.unsafe_once(kinds),
        **advance.usual_stops(new, usual["stops"]),
        **advance.networks(read("training_kinds")),
        **advance.predictions(locked, starts, new),
        **advance.other_guesses(locked),
        **advance.early_decks(decks, new, copy_from=ODD),
        **release.collect(),
    }
    release.words_of_the_abstract(facts)
    return facts


def content() -> dict[str, dict]:
    """Every number and table of the paper, as paper/numbers.json holds them."""
    facts = collect()
    names = ("locked_games", "summary", "strengths", "last_call_strengths")
    rows = tables(facts, *map(read, names))
    return {
        "facts": {key: fact._asdict() for key, fact in facts.items()},
        "tables": {key: found._asdict() for key, found in rows.items()},
    }


def main() -> int:
    found = content()
    NUMBERS.write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n")
    counts = f"{len(found['facts'])} numbers and {len(found['tables'])} tables"
    print(f"{counts}, all read from the results files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
