"""Answers the plan's questions about the open games.

Usage: ./run python scripts/answers.py
Reads results/runs. Writes results/answers.json and results/answers.md.
"""

import json
from collections.abc import Mapping
from pathlib import Path

from overthink.answers import QUESTIONS, Verdict, open_answers
from overthink.intervals import Interval
from overthink.runs import RUNS

ROOT = Path(__file__).resolve().parent.parent
WAYS = {"once": "Once", "every_move": "Every move"}
MARKS = {
    "1": "worth above 1.25 in every game",
    "2": "a downward trend in both games: the whole interval below 1",
    "3": "ratio above 1.10 in every game, after 1,024 and after 4,096 steps",
    "4": "a downward trend in both games: the whole interval below 1",
    "5": "ratio below 1.05 in every game, for both kinds",
    "7": "worth above 1.10 for weak bots and above 1 for strong ones, in every game",
    "8": "at most 1.10 times the loss of thinking once, in every game",
}


def show(value) -> str:
    """Three digits that matter, with the 95% interval."""
    if isinstance(value, Interval):
        return f"{value.centre:.3g} ({value.low:.3g} to {value.high:.3g})"
    if isinstance(value, float):
        return f"{value:.3g}"
    if value is None:
        return "not reached"
    if isinstance(value, list):
        return ", ".join(value) or "none"
    return str(value)


def flat(evidence: Mapping, before: str = "") -> dict[str, object]:
    """Nested evidence as one list of lines."""
    lines: dict[str, object] = {}
    for key, value in evidence.items():
        name = f"{before}{key}"
        if isinstance(value, Mapping):
            lines |= flat(value, f"{name}: ")
        else:
            lines[name] = value
    return lines


def summary(found: Mapping[str, Mapping[str, Verdict]]) -> str:
    lines = [
        "| # | Question | Thinking once | Thinking every move | Yes means |",
        "|---|---|---|---|---|",
    ]
    for key, verdicts in found.items():
        cells = [f"**{verdicts[way].answer}**" if way in verdicts else "" for way in WAYS]
        lines.append(f"| {key} | {QUESTIONS[key].words} | {' | '.join(cells)} | {MARKS[key]} |")
    return "\n".join(lines)


def evidence_table(verdicts: Mapping[str, Verdict]) -> str:
    """The numbers behind one question, one column per way of thinking."""
    columns = {way: flat(verdict.evidence) for way, verdict in verdicts.items()}
    names = list(dict.fromkeys(name for column in columns.values() for name in column))
    lines = [
        "| | " + " | ".join(WAYS[way] for way in columns) + " |",
        "|---" * (len(columns) + 1) + "|",
    ]
    for name in names:
        cells = [show(column[name]) if name in column else "" for column in columns.values()]
        lines.append(f"| {name} | {' | '.join(cells)} |")
    return "\n".join(lines)


def report(found: Mapping[str, Mapping[str, Verdict]]) -> str:
    parts = [
        "# Answers on the open games",
        "Made by `scripts/answers.py` with the frozen code in `overthink/answers.py`. Full "
        "training passes, 20 random starts, 95% intervals in brackets. Tests 6 and 9 need the "
        "locked game. A weak bot loses 25% of what random play loses, a strong one 0.1%.",
        summary(found),
    ]
    for key, verdicts in found.items():
        parts += [f"## {key}. {QUESTIONS[key].words}", evidence_table(verdicts)]
    return "\n\n".join(parts) + "\n"


def main() -> None:
    plan = json.loads((ROOT / "plan.json").read_text())
    found = open_answers(plan, ROOT / RUNS)
    content = {
        key: {way: verdict._asdict() for way, verdict in verdicts.items()}
        for key, verdicts in found.items()
    }
    text = report(found)
    (ROOT / "results" / "answers.json").write_text(json.dumps(content, indent=1, allow_nan=False))
    (ROOT / "results" / "answers.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
