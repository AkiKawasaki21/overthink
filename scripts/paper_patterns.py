"""The numbers of Section 4 of the paper: the two patterns, and the decision behind the second one.

Each function reads some results files, checks the sentences of the paper that rest on them, and
gives back the numbers. See scripts/paper_numbers.py.
"""

from collections.abc import Mapping, Sequence

from overthink.guesses import NEW_DECKS
from overthink.last_call import FEW, KEPT, LAST_CALL
from overthink.measures import WEAK_SHARE
from overthink.patterns import FEW_STEPS, MANY_STEPS, RATE, RATE_WITHIN, near_the_rate
from overthink.tables import WAYS, number
from scripts import last_call_control as control
from scripts.other_training import ALWAYS
from scripts.paper_facts import Facts, centres, from_file, listed, percent, read, span, true
from scripts.speeds import BETTER
from scripts.strengths import SHARES

EVERYWHERE, FIRST_ANSWER, OPENING = "nowhere", "first answer to a raise", "check or raise"
DECKS = 9 + len(NEW_DECKS)
RATES_PER_DECK = 14  # seven lengths of a solve, once and nested
NEARLY = 0.1  # what the paper calls "almost" and "about" in Section 4.1
LONG = 256  # iterations: from here on, resolving after sampled training is "long enough"


def of_poker(found: Mapping[str, object]) -> list:
    return [one for name, one in found.items() if name.startswith("leduc")]


def rates_by_deck(old: Mapping, new: Mapping) -> dict[str, list[float | None]]:
    """All rates of each poker deck: both timings, and every number of steps."""
    found: dict[str, list[float | None]] = {}
    for name, row in old["passes_per_step"].items():
        if name.startswith("leduc"):
            found.setdefault(name.split()[0], []).extend(rate["middle"] for rate in row.values())
    for one in new["b"]:
        found.setdefault(one["game"], []).append(one["middle"])
    return found


def rates(old: Mapping, new: Mapping) -> Facts:
    """Section 4.1: where resolving stops helping, for each step."""
    every = rates_by_deck(old, new)
    fresh = {f"leduc-{ranks}" for ranks in NEW_DECKS}
    known = [near_the_rate(rate) for deck in every if deck not in fresh for rate in every[deck]]
    whole = {deck for deck, found in every.items() if all(map(near_the_rate, found))}
    others = [
        near_the_rate(rate["middle"])
        for name, row in old["passes_per_step"].items()
        if not name.startswith("leduc")
        for rate in row.values()
    ]
    counted, wholly = new["counts"]["b"]["right"], new["counts"]["b"]["wholly"]
    copied = new["copied_rates"]
    true(
        {
            "every deck has all its rates": {len(found) for found in every.values()}
            == {RATES_PER_DECK},
            "most known poker rates are close": sum(known) > 0.9 * len(known),
            "fewer than half of the others are": sum(others) < 0.5 * len(others),
            "guess (b) holds": new["counts"]["b"]["holds"],
            "a copy of the nearest deck is close everywhere": copied["near"] == copied["asked"],
        }
    )
    return {
        **from_file(
            "results/patterns.json",
            {
                "rate": str(RATE),
                "rate-within": str(RATE_WITHIN),
                "known-rates-near": str(sum(known)),
                "known-rates": str(len(known)),
                "other-rates-near": str(sum(others)),
                "other-rates": str(len(others)),
                "rates-per-deck": str(RATES_PER_DECK),
                "known-decks-near": str(len(whole - fresh)),
            },
        ),
        **from_file(
            "results/new_decks.json",
            {
                "new-decks": str(len(new["c"])),
                "new-rates-near": str(counted["right"]),
                "new-rates": str(counted["asked"]),
                "new-rates-wholly": str(wholly["right"]),
                "new-decks-near": str(new["whole_decks"]["right"]),
                "copied-near": str(copied["near"]),
                "copied-closer": str(copied["closer"]),
            },
        ),
    }


def usual_start(found: Mapping, old: Mapping, new: Mapping) -> Facts:
    """Sections 4.1 and 4.2 for the usual start of CFR+, where all regrets are zero."""
    compared = found["compared"]
    usual = [
        rate
        for row in found["usual_rates"].values()
        for by_steps in row.values()
        for rate in by_steps.values()
        if isinstance(rate, float)
    ]
    ours = [rate for row in rates_by_deck(old, new).values() for rate in row if rate is not None]
    turns = [one["turns"] for one in found["usual_turns"].values()]
    true(
        {
            "the usual start gives about one pass per step": abs(compared["usual"] - 1) < NEARLY,
            "and a higher rate than random starts": compared["higher"] > 0.9 * compared["cells"],
            "every deck was looked at": len(turns) == DECKS,
            "no rate from our starts is missing": len(ours) == DECKS * RATES_PER_DECK,
            "the turn shows in nearly all decks": sum(turns) >= DECKS - 1,
        }
    )
    every = [*usual, *ours]
    return {
        **from_file(
            "results/other_training.json",
            {
                "usual-rate": number(compared["usual"]),
                "random-rate": number(compared["random"]),
                "usual-turns": str(sum(turns)),
            },
        ),
        **from_file(
            "results/other_training.json, results/patterns.json, results/new_decks.json",
            {"rate-lowest": f"{min(every):.1f}", "rate-highest": f"{max(every):.1f}"},
        ),
    }


def shares_left(one: Mapping) -> list[float]:
    """The share of the loss that is left after the longest solves, from weak to good bots."""
    return centres([one["left"], *(one["left_better"][str(share)] for share in BETTER)])


def powers(found: Mapping) -> Facts:
    """Section 4.1: why resolving has to keep up with training."""
    poker = [one for row in of_poker(found) for one in row.values()]
    dice = [one for name, row in found.items() if name.startswith("liars") for one in row.values()]
    slow = found["goofspiel-5"]["once"]

    def of(some: Sequence[Mapping], key: str) -> list[float]:
        return centres(one[key] for one in some)

    true(
        {
            "every deck was looked at": len(poker) == DECKS * len(WAYS),
            "in poker break-even training grows nearly in proportion": 0.8
            < min(of(poker, "growth"))
            < max(of(poker, "growth"))
            < 1 + 1.2 * NEARLY,
            "both powers are close": all(
                abs(one["solving"]["centre"] / one["training"]["centre"] - 1) < 0.15
                for one in poker
            ),
            "what is left of the loss hardly depends on training": all(
                max(shares) < 1.15 * min(shares) for shares in map(shares_left, poker)
            ),
            "in Goofspiel with 5 cards there is little to gain": slow["left"]["centre"]
            > 1 - NEARLY
            > max(share for one in poker for share in shares_left(one)),
            "and break-even training grows slowly": slow["growth"]["centre"] < 0.5,
        }
    )
    return from_file(
        "results/speeds.json",
        {
            "growth": span(of(poker, "growth")),
            "power-training": span(of(poker, "training")),
            "power-solving": span(of(poker, "solving")),
            "share-left": span([share for one in poker for share in shares_left(one)]),
            "share-left-at": listed([percent(WEAK_SHARE), *(percent(share) for share in BETTER)]),
            "goofspiel-left": number(slow["left"]["centre"]),
            "goofspiel-growth": number(slow["growth"]["centre"]),
            "liars-growth": span(of(dice, "growth")),
        },
    )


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
    turning = [name for name in others if old["more_steps_hurt"][name]]
    gaining = [name for name in turning if best_worth(old, name) > 1]
    right = new["counts"]["c"]
    true(
        {
            "guess (c) holds": right["holds"],
            "in all new decks, with the whole interval": right["wholly"]["right"]
            == right["right"]["right"]
            == right["right"]["asked"]
            == len(NEW_DECKS),
            "a few steps help every weak bot": min(few) > 1,
            "many steps hurt every weak bot": max(many) < 1,
            "resolving helps every weak bot": min(safe) > 1,
            "solving once with many steps helps more than nested solving ever does": min(once)
            > max(few),
            "one other game turns from gain to loss": len(gaining) == 1,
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
            {"others-turn": str(len(turning)), "others-turn-real": str(len(gaining))},
        ),
        **from_file(
            "results/side_questions.json, results/new_decks.json",
            {"safe-worth": span(safe), "once-worth": span(once)},
        ),
        **from_file(
            "results/new_decks.json",
            {"new-turns": str(right["right"]["right"])},
        ),
    }


def best_worth(old: Mapping, game: str) -> float:
    """What the best number of steps is worth to a weak bot."""
    return old["worth_every_move"][game][str(old["best_steps"][game])]["centre"]


def strengths(found: Mapping) -> Facts:
    """Section 4.2: which blueprints gain from a few steps and lose from many."""
    counts, decks = found["counts"], len(found["ratios"])

    def shares(few_help: int, many_hurt: int) -> list[float]:
        """Strengths at which a few steps help in so many decks, and many hurt in so many."""
        wanted = few_help, many_hurt
        found = {s: (counts[str(s)]["few_help"], counts[str(s)]["many_hurt"]) for s in SHARES}
        return [share for share in SHARES if found[share] == wanted]

    whole, always, never = shares(decks, decks), shares(decks, 0), shares(0, decks)
    weak = found["training"][str(WEAK_SHARE)]
    true(
        {
            "every deck was looked at": decks == DECKS,
            "weak blueprints turn in every deck": WEAK_SHARE in whole,
            "two strengths gain from both": len(always) == 2 and min(always) > max(whole),
            "two lose from both": len(never) == 2 and max(never) < min(whole),
            "strengths go from weak to strong": list(SHARES) == sorted(SHARES, reverse=True),
        }
    )
    return from_file(
        "results/strengths.json",
        {
            "weak-training": f"{min(weak):.0f} to {max(weak):.0f}",
            "always-gains": " and ".join(map(percent, always)),
            "never-gains": " and ".join(map(percent, never)),
        },
    )


def other_blueprints(found: Mapping) -> Facts:
    """Section 4.2: the same two questions after sampled training and with neural networks."""
    sampled, network = found["other_turns"]["sampled"], found["other_turns"]["network"]
    many = {deck: one["many"]["centre"] for deck, one in sampled.items()}
    helped = [ratio for ratio in many.values() if ratio < 1]
    every = [*sampled.values(), *network.values()]
    smallest = sampled["leduc-3"]
    asked = len(sampled) * RATES_PER_DECK

    def rates_after(training: str, from_steps: int = 0) -> list[float | str]:
        """Every rate of resolving, or only those of solves at least this long."""
        return [
            rate
            for row in found["other_rates"][training].values()
            for by_steps in row.values()
            for steps, rate in by_steps.items()
            if int(steps) >= from_steps
        ]

    true(
        {
            "few steps are the best length there too": all(
                one["best"] in FEW_STEPS for one in every
            ),
            "in the smallest deck even few steps hurt": smallest["few"]["centre"] > 1,
            "and it is the only one where many hurt": len(helped) == len(sampled) - 1
            and many["leduc-3"] > 1,
            "so no deck turns after sampled training": not any(
                one["turns"] for one in sampled.values()
            ),
            "both kinds were run in the same decks": sampled.keys() == network.keys(),
            "the rates were asked as often as in the new decks": asked
            == len(NEW_DECKS) * RATES_PER_DECK,
            "with networks resolving always helped": set(rates_after("network")) == {ALWAYS},
            "after sampled training long resolving always helped": set(rates_after("sampled", LONG))
            == {ALWAYS},
        }
    )
    return from_file(
        "results/other_training.json",
        {
            "sampled-decks": str(len(sampled)),
            "sampled-still-help": str(len(helped)),
            "sampled-many": span(helped),
            "network-turns": str(sum(one["turns"] for one in network.values())),
            "sampled-rates-near": str(found["near"]["sampled"]),
            "network-rates-near": str(found["near"]["network"]),
        },
    )


def alike(some: Sequence[float], others: Sequence[float], within: float) -> bool:
    """Whether two lists hold nearly the same ratios, deck by deck."""
    return all(abs(one / other - 1) < within for one, other in zip(some, others, strict=True))


def last_calls(calls: Mapping, checks: Mapping) -> Facts:
    """Section 4.3: the decision that turns the loss into a gain."""
    rows = list(calls["ratios"].values())
    many = {kept: centres(row[kept][str(MANY_STEPS)] for row in rows) for kept in KEPT}
    new = [calls["ratios"][f"leduc-{ranks}"][LAST_CALL][str(MANY_STEPS)] for ranks in NEW_DECKS]
    right = calls["guess_d_right"]
    weak, strong = (
        {way: centres(row[way] for row in decks.values()) for way in control.WAYS_TO_PLAY}
        for decks in (checks["ratios"]["weak"], checks["ratios"]["strong"])
    )
    others = [*zip(many[FIRST_ANSWER], many[EVERYWHERE], strict=True)]
    others += zip(many[OPENING], many[EVERYWHERE], strict=True)
    kept, planned, once = (
        weak[way] for way in (control.TRAINED_LAST, control.PLANNED_LAST, control.ONCE)
    )
    true(
        {
            "all decks were tried": len(rows) == len(kept) == len(strong[control.ONCE]) == DECKS,
            "both runs give the same losses": alike(weak[control.NESTED], many[EVERYWHERE], 1e-6)
            and alike(kept, many[LAST_CALL], 1e-6),
            "the first solve answers as well as the blueprint": alike(kept, planned, NEARLY),
            "solving once is better still": all(
                one < min(pair) for one, *pair in zip(once, kept, planned, strict=True)
            ),
            "strong blueprints are hurt far beyond that decision": min(strong[control.TRAINED_LAST])
            > 20,
            "long solves hurt in every deck": min(many[EVERYWHERE]) > 1,
            "keeping the last answer undoes it": max(many[LAST_CALL]) < 1,
            "keeping another answer makes it worse": all(kept > none for kept, none in others),
            "guess (d) holds": sum(right.values()) == len(right) == len(NEW_DECKS),
            "with the whole interval": all(cell["high"] < 1 for cell in new),
        }
    )
    return {
        **from_file(
            "results/last_call.json",
            {
                "harm": span(many[EVERYWHERE]),
                "harm-kept-last": span(many[LAST_CALL]),
                "harm-kept-others": span([*many[FIRST_ANSWER], *many[OPENING]]),
                "new-last-calls": str(sum(right.values())),
            },
        ),
        **from_file(
            "results/last_call_control.json",
            {
                "harm-planned-last": span(weak[control.PLANNED_LAST]),
                "harm-once": span(weak[control.ONCE]),
                "strong-harm": span(strong[control.NESTED]),
                "strong-kept-last": span(strong[control.TRAINED_LAST]),
                "strong-kept-answers": span(strong[control.TRAINED_RAISED]),
                "strong-once": span(strong[control.ONCE]),
            },
        ),
    }


def hand(found: Mapping) -> Facts:
    """Table 2: one real hand."""
    cards, spot, views = found["cards"], found["spot"], found["views"]
    before, few, many = (views[key] for key in ("0", str(FEW), str(MANY_STEPS)))
    bots, called = found["bots"], found["bots_that_fold_there_and_called_before"]
    true(
        {
            "the bot folds a hand that it called": many["calls"] < 0.05 < 0.5 < before["calls"],
            "after a few iterations calling pays": few["calling_is_worth"] > 0,
            "after many the best response raises with every card": all(
                many["perfect_opponent_raises_with"]
            ),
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
    random_play = read_random_play(found["ranks"])
    facts = {
        "hand-ranks": str(found["ranks"]),
        "hand-training": str(found["passes"]),
        "hand-share": percent(before["loss"] / random_play),
        "hand-fold": str(found["fold_costs"]),
        "hand-bots": str(bots),
    }
    for name, view in (("before", before), ("few", few), ("many", many)):
        raises = [
            c for c, does in zip(cards, view["perfect_opponent_raises_with"], strict=True) if does
        ]
        facts |= {
            f"hand-{name}-calls": percent(view["calls"]),
            f"hand-{name}-ace": percent(view["believes"][spot["table"]]),
            f"hand-{name}-worth": f"{view['calling_is_worth']:.2f}".replace("-", "−"),
            f"hand-{name}-cards": f"all {len(cards)}" if raises == cards else ", ".join(raises),
            f"hand-{name}-loss": f"{view['loss']:.3f}",
        }
    return from_file("results/one_hand.json", facts)


def read_random_play(ranks: int) -> float:
    """What random play loses in one deck."""
    return float(read(f"runs/leduc-{ranks}/full-simple")["random_play_loss"])
