"""Collects every number of the paper from the results files, and remembers where each comes from.

The text of the paper holds no result typed by hand. It asks for a number by its name, for example
#n("few-worth"), and Typst reads it from paper/numbers.json. This script also checks the sentences
of the paper that a changed number could make false, and stops if one is.

Usage: ./run python scripts/paper_numbers.py    (after all other reports)
Writes paper/numbers.json.
"""

import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any, NamedTuple

from overthink.answers import (
    CLOSE,
    MAX_AGAIN,
    MAX_SAFE,
    MIN_HARM,
    MIN_WORTH,
    SAFE_BOTS,
    SAFE_CLOSE,
    YES,
)
from overthink.guesses import NEW_DECKS
from overthink.intervals import Interval
from overthink.last_call import FEW, KEPT, LAST_CALL
from overthink.measures import LONG_BUDGET, STRONG_SHARE, WEAK_SHARE
from overthink.patterns import FEW_STEPS, MANY_STEPS, RATE, RATE_WITHIN, near_the_rate
from overthink.tables import RESULTS, WAYS, number, show
from scripts.strengths import SHARES
from scripts.strong_last_call import ANSWERS
from scripts.summary import says_yes

ROOT = Path(__file__).resolve().parent.parent
NUMBERS = ROOT / "paper" / "numbers.json"
EVERYWHERE, FIRST_ANSWER, OPENING = "nowhere", "first answer to a raise", "check or raise"
SOLVING = {"once": "once", "every_move": "nested"}  # timings, as the paper calls them
ENDS = ("once", "every move")  # timings, as results/summary.json calls them
DOUBT = "†"  # marks the yes that is close to a coin toss
KINDS = {  # kinds of thinking, as the reports and as the paper call them
    "Simple": "Unsafe",
    "Resolving": "Resolving",
    "Max-margin": "Max-margin",
    "Resolving with prior": "Resolving from the blueprint",
    "One-step": "One update",
}
NOT_COMPARED = "refuses while locked"  # a check of the solver that compares no numbers
MEASURES = {  # predicted numbers, as the paper calls them
    "stopping_point": "Break-even training, unsafe",
    "worth": "Worth, unsafe",
    "break_even_hands": "Break-even hands, unsafe",
    "safe_worth": "Worth, resolving",
}


ODD_NEIGHBOURS = (13, 15, 17, 20)  # decks around 16 ranks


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


def centres(rows: Iterable[Mapping]) -> list[float]:
    return [row["centre"] for row in rows]


def true(claims: Mapping[str, bool]) -> None:
    """Stops if a sentence of the paper is not supported by the results."""
    false = [sentence for sentence, holds in claims.items() if not holds]
    if false:
        raise ValueError(f"the results do not support: {'; '.join(false)}")


def from_file(name: str, facts: Mapping[str, str]) -> Facts:
    return {key: Fact(text, name) for key, text in facts.items()}


def setup() -> Facts:
    """What was measured, and in which games."""
    plan = json.loads((ROOT / "plan.json").read_text())
    sizes, checks = read("game_sizes"), read("solver_checks")
    levels, starts = plan["training"]["full"]["levels"], plan["training"]["full"]["seeds"]
    positions = [game["positions"] for game in sizes]
    known = [game for game in sizes if game["family"] == "leduc"]
    ends = {
        f"{short}-{end}": str(pick(game["size"] for game in sizes if game["family"] == family))
        for family, short in (("leduc",) * 2, ("liars_dice", "liars"), ("goofspiel",) * 2)
        for end, pick in (("low", min), ("high", max))
    }
    names = [str(ranks) for ranks in NEW_DECKS]
    true(
        {
            "every solver check passed": f"{len(checks)} comparisons, all within their limits"
            in (RESULTS / "solver_checks.md").read_text(),
            "the largest game is the 20-rank deck": max(sizes, key=lambda g: g["positions"])["size"]
            == 20,
        }
    )
    return {
        **from_file(
            "plan.json",
            {
                "levels": str(len(levels)),
                "least-training": str(levels[0]),
                "most-training": f"{levels[-1]:,}",
                "least-steps": str(min(plan["budgets"])),
                "most-steps": f"{MANY_STEPS:,}",
                "long-steps": f"{LONG_BUDGET:,}",
                "starts": str(starts),
                "weak": percent(WEAK_SHARE),
                "strong": percent(STRONG_SHARE, 1),
                "fit-high": str(max(plan["games"]["leduc"]["open"])),
                "copy-from": str(max(plan["games"]["leduc"]["open"])),
            },
        ),
        **from_file(
            "PLAN.md, overthink/answers.py",
            {
                "confidence": "95%",
            },
        ),
        **from_file(
            "GUESSES.md",
            {
                "new-list": f"{', '.join(names[:-1])} and {names[-1]}",
                "few-low": str(FEW_STEPS[0]),
                "few-high": str(FEW_STEPS[-1]),
            },
        ),
        **from_file(
            "results/game_sizes.json",
            {
                "games": str(len(sizes) + len(NEW_DECKS)),
                "known-games": str(len(sizes)),
                "known-decks": str(len(known)),
                "all-decks": str(len(known) + len(NEW_DECKS)),
                "other-games": str(len(sizes) - len(known)),
                "smallest": f"{min(positions):,}",
                "largest": f"{max(positions):,}",
                **ends,
            },
        ),
        **from_file(
            "results/solver_checks.json",
            {"checks": str(sum(row["method"] != NOT_COMPARED for row in checks))},
        ),
    }


def rates(old: Mapping, new: Mapping) -> Facts:
    """Section 4.1: where resolving stops helping, for each step."""
    by_game = old["passes_per_step"].items()
    poker = [rate for name, row in by_game for rate in row.values() if name.startswith("leduc")]
    others = [
        rate for name, row in by_game for rate in row.values() if not name.startswith("leduc")
    ]
    near = [near_the_rate(rate["middle"]) for rate in poker]
    far = [near_the_rate(rate["middle"]) for rate in others]
    counted, wholly = new["counts"]["b"]["right"], new["counts"]["b"]["wholly"]
    goofspiel = old["passes_per_step"]["goofspiel-5 once"]
    true(
        {
            "most known poker rates are close": sum(near) > 0.9 * len(near),
            "fewer than half of the others are": sum(far) < 0.5 * len(far),
            "guess (b) holds": new["counts"]["b"]["holds"],
            "in Goofspiel longer solves help far less": 5 * goofspiel[str(MANY_STEPS)]["middle"]
            < goofspiel[str(FEW)]["middle"],
        }
    )
    return {
        **from_file(
            "results/patterns.json",
            {
                "rate": str(RATE),
                "rate-within": str(RATE_WITHIN),
                "steps-per-training": number(1 / RATE),
                "known-rates-near": str(sum(near)),
                "known-rates": str(len(near)),
                "other-rates-near": str(sum(far)),
                "other-rates": str(len(far)),
                "goofspiel-rate-few": number(goofspiel[str(FEW)]["middle"]),
                "goofspiel-rate-many": number(goofspiel[str(MANY_STEPS)]["middle"]),
            },
        ),
        **from_file(
            "results/new_decks.json",
            {
                "new-decks": str(len(new["c"])),
                "new-rates-near": str(counted["right"]),
                "new-rates": str(counted["asked"]),
                "new-rates-wholly": str(wholly["right"]),
            },
        ),
    }


def measured(new: Mapping, name: str, timing: str) -> list[float]:
    """One of the numbers of guess (a), as it was measured in every new deck."""
    found = [one["real"] for one in new["a"] if (one["name"], one["timing"]) == (name, timing)]
    if len(found) != len(NEW_DECKS):
        raise ValueError(f"{name} was not measured in every new deck")
    return found


def worths(old: Mapping, new: Mapping, side: Mapping) -> Facts:
    """Section 4.2: what nested solving is worth to a weak blueprint."""
    decks = [name for name in old["best_steps"] if name.startswith("leduc")]
    others = [name for name in old["best_steps"] if name not in decks]
    known = {deck: old["worth_every_move"][deck] for deck in decks}
    poker = {**known, **new["worth_every_move"]}
    few = centres(row[str(FEW)] for row in poker.values())
    many = centres(row[str(MANY_STEPS)] for row in poker.values())
    surely = [row[str(MANY_STEPS)]["high"] < 1 for row in poker.values()]
    best = [*(old["best_steps"][d] for d in decks), *(deck["best"] for deck in new["c"])]
    safe = [
        *(side["safety"]["every_move"][d]["worth"]["resolving"][0] for d in decks),
        *measured(new, "safe_worth", "every_move"),
    ]
    once = [
        *(side["safety"]["once"][d]["worth"]["simple"][0] for d in decks),
        *measured(new, "worth", "once"),
    ]
    turning = sum(old["more_steps_hurt"][name] for name in others)
    true(
        {
            "guess (c) holds": new["counts"]["c"]["holds"],
            "a few steps help every weak bot": min(few) > 1,
            "many steps hurt every weak bot": max(many) < 1,
            "resolving helps every weak bot": min(safe) > 1,
            "solving once with many steps helps more than nested solving ever does": min(once)
            > max(few),
            "the turn does not reach every other game": turning < len(others),
        }
    )
    return {
        **from_file(
            "results/patterns.json, results/new_decks.json",
            {
                "few": str(FEW),
                "few-worth": span(few),
                "many-worth": span(many),
                "best-at-few": str(sum(steps == FEW for steps in best)),
                "surely-worse": str(sum(surely)),
            },
        ),
        **from_file(
            "results/patterns.json",
            {"others-turn": str(turning)},
        ),
        **from_file(
            "results/side_questions.json, results/new_decks.json",
            {"safe-worth": span(safe), "once-worth": span(once)},
        ),
        **from_file(
            "results/new_decks.json",
            {
                "new-turns": str(new["counts"]["c"]["right"]["right"]),
                "new-turns-wholly": str(new["counts"]["c"]["wholly"]["right"]),
            },
        ),
    }


def strengths(found: Mapping) -> Facts:
    """Section 4.2: which blueprints gain from a few steps and lose from many."""
    counts, decks = found["counts"], len(found["ratios"])

    def shares(few_help: int, many_hurt: int) -> list[float]:
        """Strengths at which a few steps help in so many decks, and many hurt in so many."""
        wanted = few_help, many_hurt
        found = {s: (counts[str(s)]["few_help"], counts[str(s)]["many_hurt"]) for s in SHARES}
        return [share for share in SHARES if found[share] == wanted]

    whole, always, never = shares(decks, decks), shares(decks, 0), shares(0, decks)
    true(
        {
            "every deck was looked at": decks == 9 + len(NEW_DECKS),
            "weak blueprints turn in every deck": WEAK_SHARE in whole,
            "weaker ones gain from many steps": min(always) > max(whole),
            "stronger ones lose with a few": max(never) < min(whole),
            "strengths go from weak to strong": list(SHARES) == sorted(SHARES, reverse=True),
        }
    )
    return from_file(
        "results/strengths.json",
        {
            "turn-from": percent(min(whole)),
            "turn-to": percent(max(whole)),
            "always-gains": percent(min(always)),
            "never-gains": percent(max(never)),
        },
    )


def last_calls(calls: Mapping, strong: Mapping) -> Facts:
    """Section 4.3: the decision that carries the harm."""
    rows = list(calls["ratios"].values())
    many = {kept: centres(row[kept][str(MANY_STEPS)] for row in rows) for kept in KEPT}
    surely = [row[LAST_CALL][str(MANY_STEPS)]["high"] < 1 for row in rows]
    right = calls["guess_d_right"]
    better = {
        kept: centres(row[kept] for row in strong["ratios"].values())
        for kept in (EVERYWHERE, LAST_CALL, ANSWERS)
    }
    others = [*zip(many[FIRST_ANSWER], many[EVERYWHERE], strict=True)]
    others += zip(many[OPENING], many[EVERYWHERE], strict=True)
    true(
        {
            "all decks were tried": len(rows) == len(strong["ratios"]) == 9 + len(NEW_DECKS),
            "long solves hurt in every deck": min(many[EVERYWHERE]) > 1,
            "keeping the last answer undoes it": max(many[LAST_CALL]) < 1,
            "keeping another answer makes it worse": all(kept > none for kept, none in others),
            "guess (d) holds": sum(right.values()) == len(right) == len(NEW_DECKS),
            "strong blueprints stay far worse": min(better[LAST_CALL]) > 20,
        }
    )
    return {
        **from_file(
            "results/last_call.json",
            {
                "harm": span(many[EVERYWHERE]),
                "harm-kept-last": span(many[LAST_CALL]),
                "harm-kept-others": span([*many[FIRST_ANSWER], *many[OPENING]]),
                "surely-undone": str(sum(surely)),
                "new-last-calls": str(sum(right.values())),
            },
        ),
        **from_file(
            "results/strong_last_call.json",
            {
                "strong-harm": span(better[EVERYWHERE]),
                "strong-kept-last": span(better[LAST_CALL]),
                "strong-kept-answers": span(better[ANSWERS]),
            },
        ),
    }


def hand(found: Mapping) -> Facts:
    """The one real hand of Table 1."""
    cards, spot, views = found["cards"], found["spot"], found["views"]
    before, few, many = (views[key] for key in ("0", str(FEW), str(MANY_STEPS)))
    bots, called = found["bots"], found["bots_that_fold_there_and_called_before"]
    true(
        {
            "the bot folds a hand that it called": many["calls"] < 0.05 < 0.5 < before["calls"],
            "folding and calling nearly tie": abs(many["calling_is_worth"] + found["fold_costs"])
            < 0.1,
            "the same happens in every bot": called == bots,
            "the bot holds a king and an ace is on the table": (
                cards[spot["hand"]],
                cards[spot["table"]],
            )
            == ("K", "A"),
            "the opponent checked, and called a raise in round one": spot["ending"] == 2,
        }
    )
    facts = {
        "hand-ranks": str(found["ranks"]),
        "hand-training": str(found["passes"]),
        "hand-fold": str(found["fold_costs"]),
        "hand-bots": str(bots),
    }
    for name, view in (("before", before), ("few", few), ("many", many)):
        ace = view["believes"][spot["table"]]
        raises = [
            c for c, does in zip(cards, view["perfect_opponent_raises_with"], strict=True) if does
        ]
        facts |= {
            f"hand-{name}-calls": percent(view["calls"]),
            f"hand-{name}-ace": percent(ace),
            f"hand-{name}-worth": f"{view['calling_is_worth']:.2f}".replace("-", "−"),
            f"hand-{name}-cards": f"all {len(cards)}" if raises == cards else ", ".join(raises),
            f"hand-{name}-loss": f"{view['loss']:.3f}",
        }
    return from_file("results/one_hand.json", facts)


def questions(answers: Mapping, locked: Mapping) -> Facts:
    """Table 2: the answer to each question, and how many games say yes on their own."""
    facts = {}
    for key, by_timing in answers["answers"].items():
        for timing in WAYS:
            if timing in by_timing:
                alone = says_yes(answers, locked, key, timing)
                answer = by_timing[timing]["answer"]
                facts[f"q{key}-{timing}"] = f"{answer} ({sum(alone)} of {len(alone)})"
    clear = [
        key
        for key, by_timing in answers["answers"].items()
        if all(found["answer"] == YES for found in by_timing.values())
    ]
    verdicts = {
        (key, timing): found["answer"]
        for key, by_timing in answers["answers"].items()
        for timing, found in by_timing.items()
    }
    open_ones = [place for place, answer in verdicts.items() if answer != YES]
    poker_alone = [
        all(
            answer == YES
            for name, answer in answers["game_by_game"][key][timing].items()
            if name.startswith("Leduc")
        )
        for key, timing in open_ones
    ]
    true(
        {
            "questions 6, 8 and 9 are the only yeses": clear == ["6", "8", "9"],
            "poker alone would mostly say yes": sum(poker_alone) > len(poker_alone) / 2,
        }
    )
    return from_file(
        "results/answers.json, results/locked_games.json",
        {
            **facts,
            "questions": str(len(answers["answers"])),
            "yeses": str(len(clear)),
            "answers": str(len(verdicts)),
            "not-yes": str(len(open_ones)),
            "poker-alone": str(sum(poker_alone)),
        },
    )


def measured_stop(starts: Mapping, ranks: int) -> float:
    """Training after which unsafe solving once stops helping, from the 200 new starts."""
    return starts["stops"][f"leduc-{ranks}"]["new"]["centre"]


def costs_and_kinds(kinds: Mapping, summary: Mapping) -> Facts:
    """Section 5: what solving costs, and which kinds are reliable."""
    hands: dict[str, list[float]] = {}
    for by_kind in kinds.values():
        for kind, games in by_kind.items():
            found = [row["break_even_hands"] for row in games.values()]
            hands.setdefault(kind, []).extend(one[0] for one in found if isinstance(one, list))
    dear = max(most for kind, some in hands.items() if kind != "one_step" for most in some)
    failed = {
        game
        for by_kind in kinds.values()
        for game, row in by_kind["resolving"].items()
        if row["strong_worth"] is None or row["strong_worth"][1] <= 1
    }
    helps = {(kind, timing): right for kind, timing, *_, right in summary["spans"]}
    all_games = f"{len(kinds['once']['simple'])} of {len(kinds['once']['simple'])}"
    reliable = [helps[kind, way] for kind in ("Max-margin", "Resolving with prior") for way in ENDS]
    weak = [
        row["weak_worth"][1]
        for by_kind in kinds.values()
        for kind in ("max_margin", "resolving_with_prior")
        for row in by_kind[kind].values()
    ]
    true(
        {
            "two safe kinds help strong blueprints everywhere": set(reliable) == {all_games},
            "and weak ones": min(weak) > 1,
            "resolving fails only in Goofspiel with 5 cards": failed == {"goofspiel-5"},
            "the single update pays for longer than all others": min(hands["one_step"]) > dear,
            "training is cheaper if every solve is stored": summary["stored"] < 1,
        }
    )
    return from_file(
        "results/thinking_kinds.json",
        {"most-hands": number(dear), "update-hands": span(hands["one_step"])},
    )


def other_training(found: Mapping) -> Facts:
    """Section 7: what changes for question 8 with neural networks instead of full training."""
    networks = "neural networks, these games"
    ratios = found["evidence"][networks]["8"]["every_move"]
    over = [name for name, one in ratios.items() if one and one[2] >= MAX_AGAIN]
    true(
        {
            "question 8 is a yes after full training": found["answers"]["full passes, these games"][
                "8"
            ]["every_move"]
            == YES,
            "and a no after networks": found["answers"][networks]["8"]["every_move"] == "no",
            "because of the smallest deck alone": over == ["leduc-3, weak bots"],
        }
    )
    return from_file(
        "results/training_kinds.json", {"network-nested": show(Interval(*ratios[over[0]]))}
    )


def predictions(locked: Mapping, starts: Mapping, new: Mapping) -> Facts:
    """Section 5: the curves against the largest deck and the five new ones."""
    right = sum(one["right"] for one in locked["numbers"])
    stops, low = starts["stops"]["leduc-20"], starts["yes_range"][0]
    other = starts["question_6_once"][-1]
    odd = starts["stops"]["leduc-16"]
    count = new["counts"]["a"]["right"]
    near = [measured_stop(starts, ranks) for ranks in ODD_NEIGHBOURS]
    missed = [one["name"] for one in new["a"] if not one["right"]]
    luck = starts["share_of_yes"]["new_drawn_again"]
    true(
        {
            "all eight predicted numbers count as right": right == len(locked["numbers"]) == 8,
            "the second solver's starts would say no": other["answer"] != YES,
            "the new starts lie just above the limit": 1 < stops["new"]["centre"] / low < 1.05,
            "the yes is close to a coin toss": 0.3 < luck < 0.7,
            "copying does almost as well": locked["copies_right"] >= right - 2,
            "16 ranks lie far below their neighbours": odd["new"]["centre"] < 0.75 * min(near),
            "the curves miss most often there": missed.count("stopping_point") > len(missed) / 2,
        }
    )
    return {
        **from_file(
            "results/locked_games.json",
            {
                "predicted": str(len(locked["numbers"])),
                "copies-right": str(locked["copies_right"]),
            },
        ),
        **from_file(
            "results/more_starts.json",
            {
                "new-starts": "200",
                "stop-again": show(Interval(**stops["new"])),
                "stop-limit": number(low),
                "stop-luck": percent(starts["share_of_yes"]["new_drawn_again"]),
                "stop-second-solver": show(Interval(**other["found"])),
                "odd-stop": show(Interval(**odd["new"])),
            },
        ),
        **from_file(
            "results/new_decks.json",
            {
                "curves-right": str(count["right"]),
                "curves-asked": str(count["asked"]),
                "neighbours-right": str(new["copies_right"]),
            },
        ),
    }


def question_rows(facts: Mapping[str, Fact]) -> list[list[str]]:
    """Table 2: every question in the words of the field, what a yes needs, and both answers."""
    largest = facts["leduc-high"].text
    asked = {
        "1": (
            "Is unsafe solving worth extra training for weak blueprints?",
            f"worth above {MIN_WORTH:.2f}",
        ),
        "2": ("Does that worth shrink as the game grows?", "falling trend, two families"),
        "3": ("Does unsafe solving hurt strong blueprints?", f"ratio above {MIN_HARM:.2f}"),
        "4": (
            "Can blueprints get stronger in larger games before it hurts?",
            "falling trend, two families",
        ),
        "5": ("Do safe kinds avoid that harm?", f"ratio below {MAX_SAFE:.2f}"),
        "6": (
            f"Do curves from smaller decks predict {largest} ranks?",
            f"three numbers within {CLOSE:.2f}",
        ),
        "7": ("Is resolving worth extra training?", f"worth above {SAFE_BOTS['weak'][2]:.2f}"),
        "8": ("Is nested resolving as good as resolving once?", f"ratio below {MAX_AGAIN:.2f}"),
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


def strength_rows(found: Mapping) -> list[list[str]]:
    """Table 1: one column for each strength of the blueprint."""
    counts = [found["counts"][str(share)] for share in SHARES]
    passes = [found["training"][str(share)] for share in SHARES]
    return [
        ["Training iterations", *(f"{min(some):.0f} to {max(some):.0f}" for some in passes)],
        [f"Decks where {FEW} iterations help", *(str(one["few_help"]) for one in counts)],
        [f"Decks where {MANY_STEPS:,} hurt", *(str(one["many_hurt"]) for one in counts)],
    ]


def tables(
    facts: Mapping[str, Fact], locked: Mapping, summary: Mapping, strong: Mapping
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
        "strengths": Table(strength_rows(strong), "results/strengths.json"),
        "shares": Table([[percent(share) for share in SHARES]], "scripts/strengths.py"),
    }


def collect() -> Facts:
    """Every number of the paper."""
    old, new, side = read("patterns"), read("new_decks"), read("side_questions")
    calls, locked = read("last_call"), read("locked_games")
    return {
        **setup(),
        **rates(old, new),
        **worths(old, new, side),
        **strengths(read("strengths")),
        **last_calls(calls, read("strong_last_call")),
        **hand(read("one_hand")),
        **questions(read("answers"), locked),
        **costs_and_kinds(read("thinking_kinds"), read("summary")),
        **other_training(read("training_kinds")),
        **predictions(locked, read("more_starts"), new),
    }


def content() -> dict[str, dict]:
    """Every number and table of the paper, as paper/numbers.json holds them."""
    facts = collect()
    rows = tables(facts, read("locked_games"), read("summary"), read("strengths"))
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
