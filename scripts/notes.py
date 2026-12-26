"""The note that stands next to the yes for question 6, thinking once, wherever it appears."""

import json
from collections.abc import Mapping

from overthink.answers import TARGET, YES
from overthink.intervals import Interval
from overthink.tables import RESULTS, number, show

SOURCE = "more_starts"


def new_starts_note(content: Mapping | None = None) -> str:
    """What 200 new random starts say about that yes, for reports in the results folder."""
    content = content or json.loads((RESULTS / f"{SOURCE}.json").read_text())
    stops = content["stops"]["{}-{}".format(*TARGET)]
    old, new = (Interval(**stops[name]) for name in ("planned", "new"))
    share = content["share_of_yes"]["new_drawn_again"]
    if content["question_6_once"][1]["answer"] != YES:
        raise ValueError("the new starts say no: write other words")
    return (
        "**Question 6, thinking once, measured again.** This yes leans on a number that 20 random "
        "starts cannot pin down. With 200 new starts, thinking once stops helping after "
        f"{show(new)} passes with {TARGET[1]} ranks, not {number(old.centre)}. The frozen rule "
        f"still says yes, but only just: below {number(content['yes_range'][0])} it says no. If "
        f"the new starts are drawn again, it is a yes in {share:.1%} of the draws, so it is close "
        "to a coin toss. The answer stays as the plan scored it. See "
        f"[{SOURCE}.md]({SOURCE}.md)."
    )
