"""The numbers of the paper about its second solver, its random starts, and where things are. And
the words of the abstract that stand for a number.

Each function checks the sentences of the paper that rest on a results file, and gives back the
numbers. See scripts/paper_numbers.py.
"""

import re
from collections.abc import Mapping

from overthink.patterns import MANY_STEPS
from scripts.paper_facts import ROOT, Facts, from_file, listed, percent, read, true

REPOSITORY = "github.com/AkiKawasaki21/overthink"
ITS_README = "second_solver/README.md"
WEAK_TRAINING = "6 to 9"  # iterations, "six to nine" in the abstract
LICENSE = "paper/LICENSE.md"
LICENSE_NAME = re.compile(r"CC BY \d\.\d")


def ranks_in(decks: Mapping[str, object]) -> str:
    """`6, 10 and 14`, from the names of the decks."""
    return listed([int(deck.removeprefix("leduc-")) for deck in decks])


def second_solver(found: Mapping) -> Facts:
    """Section 3: where the second reviewer's solver agrees with ours. Its report already stops if
    a deck disagrees, so here only the counts can go wrong."""
    measured = [one for one in found["numbers"] if one["theirs"]]
    other = [one for one in measured if not one["agrees"]]
    true(
        {
            "all but one of the numbers that it measured agree": len(other) == 1
            and found["agree"] == len(measured) - 1 == 5,
            "the other one is the shaky one": (other[0]["name"], other[0]["timing"])
            == ("stopping_point", "once"),
            "its solver trains the same blueprints": all(
                one["training_off"] < 1e-9 for one in found["repairs"].values()
            ),
            "all its solves are equally long": f"Thinking takes {MANY_STEPS:,} steps."
            in (ROOT / ITS_README).read_text(),
        }
    )
    return from_file(
        "results/second_solver.json",
        {
            "second-agree": str(found["agree"]),
            "second-left-out": str(found["asked"] - len(measured)),
            "second-repairs": ranks_in(found["repairs"]),
            "second-curve": ranks_in(found["stops"]),
            "second-usual": ranks_in(found["usual"]),
            "second-starts": str(other[0]["starts"]),
        },
    )


def usual_start(found: Mapping) -> Facts:
    """Section 3: part of the reason why the usual start trains worse poker blueprints."""
    gone = sorted(deck["gone"]["centre"] for deck in found["decks"].values())
    right = found["right"]
    true(
        {
            "a shared first strategy loses part of the gain in every deck": right["shared_mix"]
            == right["asked"]
            == len(gone),
            "but not all of it": gone[-1] < 1,
            "random sizes of the regrets bring nothing": right["own_amount"] == 0
            and all(deck["gain"]["own amount"]["centre"] < 1 for deck in found["decks"].values()),
        }
    )
    return from_file(
        "results/in_step.json", {"alike-gone": f"{percent(gone[0])} to {percent(gone[-1])}"}
    )


def words_of_the_abstract(facts: Facts) -> None:
    """Stops the paper if a word that stands for a number there is no longer true."""

    def ends(name: str) -> tuple[float, float]:
        low, high = facts[name].text.split(" to ")
        return float(low), float(high)

    usual = float(facts["usual-rate"].text)
    true(
        {
            "a weak poker blueprint has had six to nine iterations": facts["weak-training"].text
            == WEAK_TRAINING,
            "the rate is about one from the usual start": abs(usual - 1) < 0.05,
            "solving once helps more than the repair and than short solves": ends("harm-once")[1]
            < min(ends("harm-kept-last")[0], ends("harm-short")[0]),
        }
    )


def addresses() -> Facts:
    """Where the code is, and what readers may do with the paper."""
    name = LICENSE_NAME.search((ROOT / LICENSE).read_text())
    if not name:
        raise ValueError(f"{LICENSE} does not name the license")
    return {
        **from_file("scripts/paper_release.py", {"repository": REPOSITORY}),
        **from_file(LICENSE, {"license": name[0]}),
    }


def collect() -> Facts:
    return {**second_solver(read("second_solver")), **usual_start(read("in_step")), **addresses()}
