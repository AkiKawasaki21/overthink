"""The numbers of Sections 3 and 5 of the paper: the setup, and what was asked in advance.

Each function reads some results files, checks the sentences of the paper that rest on them, and
gives back the numbers. See scripts/paper_numbers.py.
"""

import json
import subprocess
from collections.abc import Mapping, Sequence

from overthink.answers import CLOSE, LONG_JUMP_FROM, MAX_AGAIN, YES
from overthink.guesses import NEW_DECKS
from overthink.intervals import Interval
from overthink.judge import number_is_right
from overthink.leduc import RAISE_SIZES
from overthink.locks import PREDICTION
from overthink.measures import LONG_BUDGET, STRONG_SHARE, WEAK_SHARE, bot_at
from overthink.more_starts import SEEDS as NEW_SEEDS
from overthink.patterns import FEW_STEPS, MANY_STEPS
from overthink.tables import WAYS, number, show
from scripts.bluffs import PASSES
from scripts.figures import games, load
from scripts.locked_games import is_close
from scripts.paper_facts import ROOT, Facts, from_file, listed, percent, read, span, true
from scripts.summary import says_yes
from scripts.why_early import Deck

ENDS = ("once", "every move")  # timings, as results/summary.json calls them
GUARANTEE = ("safe resolving", "safe max-margin")  # checks of the promise that safe solving makes
REFUSES = "refuses while locked"  # a check of the solver that compares no numbers
GUESS_D = "GUESS_D.md"  # the last file that was pushed before the new decks were run
MILLION = 1_000_000


def added_in(name: str) -> str:
    """The commit that added a file, as short as GitHub shows it."""
    command = ["git", "log", "--diff-filter=A", "--format=%H", "--", name]
    done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=True)
    return done.stdout.split()[-1][:7]


def cost_of_a_pass() -> list[float]:
    """For each deck: how many steps of resolving once cost as much as one pass of training."""
    found = []
    for game in games():
        if game.startswith("leduc"):
            curves = load(game, "resolving", "once").typical
            bot = bot_at(curves, WEAK_SHARE)
            if bot is None:
                raise ValueError(f"{game} has no weak bot")
            found.append(curves.positions_per_level / (bot.cost[MANY_STEPS] / MANY_STEPS))
    return found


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
    poker, dice = plan["games"]["leduc"], plan["games"]["liars_dice"]["scored"]
    promises = [row for row in checks if row["method"] in GUARANTEE]
    refusals = [row for row in checks if row["method"] == REFUSES]
    costs = cost_of_a_pass()
    true(
        {
            "every solver check passed": f"{len(checks)} comparisons, all within their limits"
            in (ROOT / "results" / "solver_checks.md").read_text(),
            "the largest game is the 20-rank deck": max(sizes, key=lambda g: g["positions"])["size"]
            == 20,
            "one size of Goofspiel is scored": plan["games"]["goofspiel"]["scored"] == [4],
            "three sizes of Liar's Dice are scored": dice == list(range(dice[0], dice[-1] + 1)),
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
                "fit-high": str(max(poker["open"])),
                "copy-from": str(max(poker["open"])),
                "scored-decks": listed(poker["scored"]),
                "pilot-decks": listed([n for n in poker["open"] if n not in poker["scored"]]),
                "scored-liars": f"{dice[0]} to {dice[-1]}",
            },
        ),
        **from_file(
            "PLAN.md, overthink/answers.py, overthink/leduc.py",
            {
                "confidence": "95%",
                "close": f"{CLOSE:.2f}",
                "bet-one": str(RAISE_SIZES[0]),
                "bet-two": str(RAISE_SIZES[1]),
            },
        ),
        **from_file(
            "GUESSES.md",
            {
                "new-list": listed(NEW_DECKS),
                "few-low": str(FEW_STEPS[0]),
                "few-high": str(FEW_STEPS[-1]),
            },
        ),
        **from_file(
            "the history of this repository",
            {"commit-prediction": added_in(PREDICTION), "commit-guesses": added_in(GUESS_D)},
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
            {
                "checks": str(len(checks) - len(promises) - len(refusals)),
                "guarantees": str(len(promises)),
            },
        ),
        **from_file(
            "results/runs, results/new_decks/runs",
            {"pass-cost": f"{min(costs):.0f} to {max(costs):.0f}"},
        ),
    }


def questions(answers: Mapping, locked: Mapping, side: Mapping) -> Facts:
    """Table 3: the answer to each question, and how many games say yes on their own."""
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
    again = [Interval(*one) for one in answers["answers"]["8"]["every_move"]["evidence"].values()]
    not_scored = [
        Interval(*found)
        for name in ("leduc-3", "leduc-5", "leduc-8", "leduc-13", "goofspiel-5")
        for found in side["again"][name].values()
    ]
    worst = Interval(*side["again"]["goofspiel-5"]["Strong bots, 1,024 steps"])
    true(
        {
            "questions 6, 8 and 9 are the only yeses": clear == ["6", "8", "9"],
            "poker alone would mostly say yes": sum(poker_alone) > len(poker_alone) / 2,
            "nested resolving stays below the mark": max(one.high for one in again) < MAX_AGAIN,
            "of the other games, only strong blueprints in one do worse": worst.low > 1.05
            and all(one.centre < 1.05 for one in not_scored if one != worst),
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
            "again-most": show(max(again, key=lambda one: one.centre)),
        },
    ) | from_file("results/side_questions.json", {"again-worst": show(worst)})


def worth_of_solving_once(kinds: Mapping, usual: Mapping) -> Facts:
    """The abstract: what solving once is worth to a weak blueprint, in all games. And Section 5:
    the same from the usual start of CFR+."""

    def worths(kind: str) -> list[float]:
        return [row["weak_worth"][0] for row in kinds["once"][kind].values()]

    unsafe, safe = worths("simple"), worths("resolving")
    from_usual = {game: row["simple"]["once"]["usual"] for game, row in usual["worths"].items()}
    new = {
        kind: [usual["worths"][f"leduc-{ranks}"][kind]["once"]["ours"] for ranks in NEW_DECKS]
        for kind in ("simple", "resolving")
    }
    true(
        {
            "both help in every game": min(*unsafe, *safe) > 1,
            "every game was run from the usual start": len(from_usual) == len(games()),
            "the new decks lie inside this span": all(
                min(known) < min(new[kind]) and max(new[kind]) < max(known)
                for kind, known in (("simple", unsafe), ("resolving", safe))
            ),
            "from the usual start it hurts in two sizes of Liar's Dice": [
                game for game, worth in from_usual.items() if worth < 1
            ]
            == ["liars_dice-3", "liars_dice-4"],
        }
    )
    return {
        **from_file(
            "results/thinking_kinds.json",
            {"unsafe-once": span(unsafe), "resolving-once": span(safe)},
        ),
        **from_file("results/usual_start.json", {"usual-unsafe-once": span(from_usual.values())}),
    }


def long_price(found: Mapping) -> Facts:
    """Section 5 and the abstract: solves as long as in the tables of worth cost more than they
    save. And how little training makes a weak blueprint."""
    price, training = found["prices"], sorted(found["training_of_weak_bots"].values())
    solving = [
        one
        for kind, by_timing in price.items()
        if kind != "one_step"
        for by_game in by_timing.values()
        for one in by_game.values()
    ]
    dear, most = (max(one[key] for one in solving) for key in ("long", "best"))
    planned = max(
        one["best"]
        for kind, by_timing in price.items()
        if kind != "one_step"
        for by_game in by_timing.values()
        for game, one in by_game.items()
        if game not in {f"leduc-{ranks}" for ranks in NEW_DECKS}
    )
    strong = max(
        hands["centre"]
        for by_timing in found["strong"].values()
        for by_game in by_timing.values()
        for hands in by_game.values()
        if hands
    )
    best = sorted(one["best_steps"] for one in solving if one["best_steps"])
    single = {one["best_steps"] for one in price["one_step"]["every_move"].values()}
    largest = {price["simple"][timing]["leduc-20"]["best_steps"] for timing in WAYS}
    true(
        {
            "long solves do not pay for one hand": dear < 0.5,
            "for a strong blueprint they can pay for some": strong > 1,
            "the most hands are those of the plan's games": most == planned,
            "one case needs far longer solves than all others": best[-1] > 2 * best[-2],
            "the update pays best with one playout": single == {1},
            "in the largest deck both timings pay best at one length": len(largest) == 1,
            "a weak blueprint has had little training, in every game": len(training) == len(games())
            and training[-1] < 20,
        }
    )
    return from_file(
        "results/price.json",
        {
            "long-hands": number(dear),
            "long-hands-strong": number(strong),
            "hands-lengths": f"{best[0]} to {best[-2]}",
            "hands-odd-length": str(best[-1]),
            "hands-length-largest": str(largest.pop()),
            "weak-anywhere": f"{training[0]:.0f} to {training[-1]:.0f}",
        },
    )


def unsafe_once(kinds: Mapping) -> Facts:
    """Section 5: the one game in which the interval leaves open whether unsafe solving once
    helps weak blueprints."""
    unsure = {
        game: row["weak_worth"]
        for game, row in kinds["once"]["simple"].items()
        if row["weak_worth"][1] <= 1
    }
    true({"one game leaves unsafe solving once open": list(unsure) == ["liars_dice-4"]})
    (middle, low, high), step = unsure["liars_dice-4"], read("recipes")["chosen"]["one_step"]
    true({"the update runs without regularization": step["pull_to_even"] == 0})
    return {
        **from_file(
            "results/thinking_kinds.json",
            {"unsure-worth": show(Interval(middle, low, high)), "unsure-sides": "4"},
        ),
        **from_file("results/recipes.json", {"update-step": str(step["step_size"])}),
    }


def costs_and_kinds(kinds: Mapping, summary: Mapping) -> Facts:
    """Section 5: what solving costs, and which kinds are reliable."""
    hands: dict[str, list[float]] = {}
    for by_kind in kinds.values():
        for kind, found in by_kind.items():
            rows = [row["break_even_hands"] for row in found.values()]
            hands.setdefault(kind, []).extend(one[0] for one in rows if isinstance(one, list))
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


def networks(found: Mapping) -> Facts:
    """Sections 5 and 7: what changes with small neural networks instead of CFR+."""
    here = "neural networks, these games"
    ratios = found["evidence"][here]["8"]["every_move"]
    over = [name for name, one in ratios.items() if one and one[2] >= MAX_AGAIN]
    rows = [row for row in found["arithmetic"].values() if row.get("hands")]
    hands = max(row["hands"][0] for row in rows)
    arithmetic = max(row["hands_by_arithmetic"][0] for row in rows)
    true(
        {
            "question 8 is a yes after full training": found["answers"]["full passes, these games"][
                "8"
            ]["every_move"]
            == YES,
            "and a no after networks": found["answers"][here]["8"]["every_move"] == "no",
            "because of the smallest deck alone": over == ["leduc-3, weak bots"],
            "counted in arithmetic it is millions of hands": arithmetic > MILLION,
        }
    )
    return from_file(
        "results/training_kinds.json",
        {
            "network-nested": show(Interval(*ratios[over[0]])),
            "network-hands": number(hands),
            "network-arithmetic": f"{arithmetic / MILLION:.0f} million",
        },
    )


def other_guesses(locked: Mapping) -> Facts:
    """Section 5: what was guessed, without a curve, for the other two locked games."""
    guesses = locked["guesses"]
    by_game = {
        game: [one for one in guesses if one["game"] == game]
        for game in ("liars_dice-6", "goofspiel-5")
    }
    each = {len(some) for some in by_game.values()}
    off = [
        max(one["guess"] / one["real"], one["real"] / one["guess"])
        for one in guesses
        if one["guess"] and one["real"]
    ]
    report = (ROOT / "results" / "locked_games.md").read_text()
    right = {
        game: sum(is_close(one["guess"], one["real"], CLOSE) for one in some)
        for game, some in by_game.items()
    }
    true(
        {
            "each game has as many guesses": len(each) == 1,
            "the report says the same": all(
                f"{count} of {len(by_game[game])} guesses are within" in report
                for game, count in right.items()
            ),
        }
    )
    return from_file(
        "results/locked_games.json",
        {
            "guesses-each": str(each.pop()),
            "liars-right": str(right["liars_dice-6"]),
            "goofspiel-right": str(right["goofspiel-5"]),
            "worst-guess": number(max(off)),
        },
    )


def missed_stops(new: Mapping) -> tuple[list[Mapping], list[Mapping]]:
    """Guess (a) in the new decks: where the curve for solving once was wrong, and all others that
    were wrong."""
    wrong = [one for one in new["a"] if not number_is_right(one["name"], one["guess"], one["real"])]
    stops = [one for one in wrong if (one["name"], one["timing"]) == ("stopping_point", "once")]
    return stops, [one for one in wrong if one not in stops]


def curves_in_new_decks(new: Mapping) -> Facts:
    """Section 5: the curves of the main test in the five new decks, and the one that fails."""
    wrong, others = missed_stops(new)
    count = new["counts"]["a"]["right"]
    true(
        {
            "the count is the same": count["asked"] - count["right"] == len(wrong) + len(others),
            "every miss is about where unsafe solving once stops": not others,
            "that curve misses most of the new decks": len(wrong) > len(NEW_DECKS) / 2,
            "and is too high wherever it misses": all(one["guess"] > one["real"] for one in wrong),
            "copying does better": new["copies_right"] > count["right"],
        }
    )
    return from_file(
        "results/new_decks.json",
        {
            "curves-right": str(count["right"]),
            "curves-asked": str(count["asked"]),
            "neighbours-right": str(new["copies_right"]),
            "stops-missed": str(len(wrong)),
            "stops-missed-decks": listed([one["game"].removeprefix("leduc-") for one in wrong]),
            "stops-guessed": span([one["guess"] for one in wrong]),
            "stops-measured": span([one["real"] for one in wrong]),
        },
    )


def usual_stops(new: Mapping, stops: Mapping) -> Facts:
    """Section 5: where the usual start puts the points that the curve missed."""
    missed = [stops[one["game"]] for one in missed_stops(new)[0]]
    true(
        {
            "from the usual start it stops later there": all(
                one["usual"] > 1.2 * one["ours"] for one in missed
            )
        }
    )
    return from_file(
        "results/usual_start.json", {"usual-stops": span([one["usual"] for one in missed])}
    )


def early_decks(decks: Sequence[Deck], new: Mapping, copy_from: int) -> Facts:
    """Section 5: why unsafe solving once stops helping so early in some decks."""
    missed = [int(one["game"].removeprefix("leduc-")) for one in missed_stops(new)[0]]
    early, late = ([deck for deck in decks if deck.early is side] for side in (True, False))
    right = [deck for deck in early if deck.as_expected]
    bluffs, fewer = (sorted(deck.bluffed.centre / 100 for deck in some) for some in (early, late))
    folds = sorted(deck.folds.centre / 100 for deck in early)
    before = sorted(deck.folds_itself.centre / 100 for deck in early)
    true(
        {
            "the early decks are the missed ones and the copied one": sorted(
                deck.ranks for deck in early
            )
            == sorted([*missed, copy_from]),
            "solving hurts in all of them": all(deck.thinks.centre > 1 for deck in early),
            "the one line of play explains most of them": len(right) >= len(early) - 1,
            "a perfect opponent bluffs there far more than the blueprint": all(
                deck.bluffed.low > 10 * deck.itself.high for deck in early
            ),
            "and more than in the other decks": bluffs[0] > 1.2 * fewer[-1],
            "the solving agent folds there more often than the blueprint": all(
                deck.folds.low > deck.folds_itself.high for deck in early
            ),
        }
    )
    return from_file(
        "results/why_early.json, results/bluffs.json",
        {
            "early-decks": str(len(early)),
            "early-ranks": listed([deck.ranks for deck in early]),
            "early-surely": str(sum(deck.thinks.low > 1 for deck in early)),
            "early-explained": str(len(right)),
            "early-passes": str(PASSES),
            "early-bluffs": f"{percent(bluffs[0])} to {percent(bluffs[-1])}",
            "late-bluffs": f"{percent(fewer[0])} to {percent(fewer[-1])}",
            "late-ranks": listed([deck.ranks for deck in late]),
            "early-folds": f"{percent(folds[0])} to {percent(folds[-1])}",
            "early-folds-before": f"{percent(before[0])} to {percent(before[-1])}",
        },
    )


def stretch(ranks: Sequence[int]) -> str:
    """`10 and 13 to 20`: one deck, and a stretch of decks without a gap."""
    first, *rest = sorted(ranks)
    if rest != list(range(rest[0], rest[-1] + 1)):
        raise ValueError("these decks are no stretch")
    return f"{first} and {rest[0]} to {rest[-1]}"


def predictions(locked: Mapping, starts: Mapping, new: Mapping) -> Facts:
    """Section 5: the curves against the largest deck."""
    rows = locked["numbers"]
    right = sum(one["right"] for one in rows)
    outside = sum(not one["low"] <= one["rule"] <= one["high"] for one in rows)
    stops, low = starts["stops"]["leduc-20"], starts["yes_range"][0]
    other = starts["question_6_once"][-1]
    luck = starts["share_of_yes"]["new_drawn_again"]
    stop = next(one for one in rows if (one["name"], one["timing"]) == ("stopping_point", "once"))
    holds = {game: one["holds"] for game, one in starts["coverage"].items()}
    largest, others = holds["leduc-20"], sorted(v for k, v in holds.items() if k != "leduc-20")
    again = sorted(int(game.removeprefix("leduc-")) for game in holds)
    true(
        {
            "all eight predicted numbers count as right": right == len(rows) == 8,
            "the second solver's starts would say no": other["answer"] != YES,
            "the new starts lie just above the limit": 1 < stops["new"]["centre"] / low < 1.05,
            "the yes is close to a coin toss": 0.3 < luck < 0.7,
            "copying does almost as well": locked["copies_right"] >= right - 2,
            "intervals from few starts are too narrow in the largest deck": largest < 0.75,
            "and nearly right in the others": others[0] > 0.85,
            "the limit is where the curve from small decks is no longer close": abs(
                stop["small"] / CLOSE / low - 1
            )
            < 0.01,
        }
    )
    return {
        **from_file(
            "results/locked_games.json",
            {
                "predicted": str(len(rows)),
                "outside": str(outside),
                "copies-right": str(locked["copies_right"]),
                "stop-small": number(stop["small"]),
                "small-high": str(LONG_JUMP_FROM[1]),
            },
        ),
        **from_file(
            "results/more_starts.json",
            {
                "new-starts": str(len(NEW_SEEDS)),
                "stop-again": show(Interval(**stops["new"])),
                "stop-limit": number(low),
                "stop-luck": percent(luck),
                "again-ranks": stretch(again),
                "again-smaller": stretch(again[:-1]),
                "covers-largest": percent(largest),
                "covers-others": f"{percent(others[0])} to {percent(others[-1])}",
                "stop-second-solver": show(Interval(**other["found"])),
            },
        ),
        **curves_in_new_decks(new),
    }
