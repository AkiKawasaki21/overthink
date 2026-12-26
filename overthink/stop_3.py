"""Checks that prove stage 7 is finished: the new decks, the paper and the demo page.

The checks of the earlier stops (proof.py) are frozen, so these live in their own file. They catch
mistakes and shortcuts. When the guesses were pushed is taken from GitHub's own record, which nobody
here can write.
"""

import json
import math
import re
import subprocess
from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import datetime
from pathlib import Path

from overthink import more_starts
from overthink.guesses import NEW_DECKS, RULES, changed_since
from overthink.last_call import RULES as MORE_RULES
from overthink.new_decks import FOLDER as NEW_DECKS_FOLDER
from overthink.new_decks import STARTED
from overthink.proof import Check

BEFORE = "stop-2-approved"
# What STOP 2 rests on: the prediction, the solver, every raw result, the checks of the solver, and
# the reports that nobody makes again because they ran the solver for a long time.
UNTOUCHED = (
    "PREDICTION.md",
    "solver",
    "results/runs",
    "results/solver_checks.json",
    "results/locked_checks.json",
    "results/recipes.json",
    "results/game_sizes.json",
)
LAST_CALLS = "results/last_call.json"  # known and new decks together
# Raw values that a run wrote once: whole folders, and a part of some reports' files.
RAW_FOLDERS = ("results/new_decks/runs", "results/more_starts")
RAW_PARTS = {
    "results/bluffs.json": "decks",
    "results/why_early.json": "decks",
    "results/last_call.json": "runs",
    "results/last_call_control.json": "runs",
    "results/last_call_strengths.json": "runs",
    "results/in_step.json": "runs",
}
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
# Words in a page, in small letters, that would load something, send something or leave the page.
CONNECTIONS = (
    "fetch(",
    "xmlhttprequest",
    "websocket",
    "eventsource",
    "sendbeacon",
    "import(",
    "@import",
    "importscripts",
    "serviceworker",
    "url(",
    "eval(",
    "window.open",
    "location",
    "src=",
    "srcset",
    "action=",
    "refresh",
    "<link",
    "<img",
    "<iframe",
    "<object",
    "<embed",
    "<form",
    "<base",
)
NAMES_ONLY = ("http://www.w3.org/2000/svg",)  # the name of a format, never opened
TOGETHER = 900  # characters between words that stand together, about one paragraph


def guarded(name: str, work: Callable[[], tuple[bool, str]]) -> Check:
    """One line of the proof. A check that breaks is a check that fails."""
    try:
        return Check(name, *work())
    except Exception as error:  # noqa: BLE001
        return Check(name, False, f"cannot be checked ({type(error).__name__}: {error})")


def git(repo: Path, *words: str) -> str:
    done = subprocess.run(["git", *words], cwd=repo, capture_output=True, text=True, check=False)
    if done.returncode:
        raise RuntimeError(done.stderr.strip() or f"git {words[0]} failed")
    return done.stdout


# ---- the results of STOP 2 -------------------------------------------------------------------


def nothing_touched(repo: Path) -> tuple[bool, str]:
    """The prediction, the solver and every raw result are what they were at STOP 2."""
    changed = git(repo, "diff", "--name-only", BEFORE, "--", *UNTOUCHED).split()
    extra = git(repo, "status", "--porcelain", "--", *UNTOUCHED).split()
    if changed or extra:
        return False, f"changed: {', '.join((changed + extra)[:3])}"
    count = len(git(repo, "ls-files", "--", *UNTOUCHED).split("\n")) - 1
    return True, f"{count} files, all as they were at {BEFORE}"


def raw_values(text: str, part: str) -> dict[str, object]:
    """The raw values in one version of a results file, for each deck."""
    found = json.loads(text)[part]
    return found if isinstance(found, dict) else {str(deck["ranks"]): deck for deck in found}


def versions(repo: Path, name: str) -> list[str]:
    """What a file held at STOP 2, if it was there, and after every later commit that changed it."""
    then = git(repo, "ls-tree", "--name-only", BEFORE, "--", name).split()
    later = git(repo, "log", "--reverse", "--format=%H", f"{BEFORE}..HEAD", "--", name).split()
    return [git(repo, "show", f"{commit}:{name}") for commit in ([BEFORE] if then else []) + later]


def raw_never_edited(repo: Path) -> tuple[bool, str]:
    """No raw value was changed or taken away after the commit that first kept it. The runs that
    made them can be repeated, but only a few of them are. More decks may follow later."""
    since = f"{BEFORE}..HEAD"
    options = ("log", "--format=", "--name-only", "--diff-filter=a", since, "--")
    changed = git(repo, *options, *RAW_FOLDERS).split()
    waiting = git(repo, "status", "--porcelain", "--", *RAW_FOLDERS, *RAW_PARTS).split("\n")[:-1]
    if changed or waiting:
        return False, f"changed: {', '.join((changed + waiting)[:3])}"
    for name, part in RAW_PARTS.items():
        kept: dict[str, object] = {}
        for text in versions(repo, name):
            found = raw_values(text, part)
            if wrong := [deck for deck, values in kept.items() if found.get(deck) != values]:
                return False, f"{name}: raw values of {', '.join(wrong[:3])} were changed"
            kept = found
        if not kept:
            return False, f"{name} was never committed"
    files = git(repo, "ls-files", "--", *RAW_FOLDERS).split("\n")[:-1]
    return True, f"{len(files)} files and {len(RAW_PARTS)} parts, none changed since its run"


def answers_of(content: Mapping) -> dict[str, dict[str, str]]:
    return {
        key: {timing: found["answer"] for timing, found in by_timing.items()}
        for key, by_timing in content["answers"].items()
    }


def same_answers(repo: Path, worked_out: Mapping[str, Mapping[str, str]]) -> tuple[bool, str]:
    """The frozen code still gives the nine answers that STOP 2 was approved with."""
    then = answers_of(json.loads(git(repo, "show", f"{BEFORE}:results/answers.json")))
    now = answers_of(json.loads((repo / "results" / "answers.json").read_text()))
    given = {key: dict(by_timing) for key, by_timing in worked_out.items()}
    if not then == now == given:
        return False, "an answer is not what it was"
    return True, f"{len(then)} questions, worked out again from the raw results"


def lost_line(old: Iterable[str], new: Iterable[str]) -> str | None:
    """The first old line that is missing from the new text, or no longer in its old order."""
    rest = iter(new)
    return next((line for line in old if line not in rest), None)  # `in` moves `rest` forward


def reports_only_grew(repo: Path) -> tuple[bool, str]:
    """No line of a report was taken away, moved or hidden after STOP 2. Notes may be new."""
    names = git(repo, "ls-tree", "--name-only", BEFORE, "results/").split()
    reports = [name for name in names if name.endswith(".md")]
    for name in reports:
        now = (repo / name).read_text()
        lost = lost_line(git(repo, "show", f"{BEFORE}:{name}").splitlines(), now.splitlines())
        if lost is not None:
            return False, f"{name} lost the line {lost[:60]!r}"
        if "<!--" in now:
            return False, f"{name} has hidden text"
    return True, f"{len(reports)} reports, no line taken away"


# ---- the guesses -----------------------------------------------------------------------------


def pushes(repo: Path) -> list[Mapping]:
    """GitHub's own list of all pushes, the newest first."""
    address = git(repo, "remote", "get-url", "origin").strip()
    name = re.sub(r"^.*github\.com[:/]|\.git$", "", address)
    done = subprocess.run(
        ["gh", "api", "--paginate", "--slurp", f"repos/{name}/activity?per_page=100"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode:
        raise RuntimeError("GitHub does not answer")
    return [one for some in json.loads(done.stdout) for one in some]


def pushed_at(found: Iterable[Mapping], commit: str) -> datetime:
    """When GitHub received a commit as the newest of a branch."""
    times = [datetime.fromisoformat(one["timestamp"]) for one in found if one["after"] == commit]
    if not times:
        raise ValueError(f"GitHub has no push of {commit[:7]}")
    return min(times)


def touched_by(repo: Path, commit: str) -> list[str]:
    """Commits up to this one, itself too, that ever held a result of a new deck."""
    starts = [str(more_starts.deck_path(more_starts.FOLDER, ranks)) for ranks in NEW_DECKS]
    found = git(repo, "log", "--format=%h", commit, "--", str(NEW_DECKS_FOLDER), *starts).split()
    for ranks in NEW_DECKS:  # the file of the last calls also holds the known decks
        words = ("-S", f'"leduc-{ranks}"', commit, "--", LAST_CALLS)
        found += git(repo, "log", "--format=%h", *words).split()
    return found


def guesses_came_first(repo: Path, record: Iterable[Mapping]) -> tuple[bool, str]:
    """The guesses and the rules that judge them were on GitHub before the first new deck ran."""
    started = json.loads((repo / STARTED).read_text())
    commit, began = started["guesses_on_github_in"], started["first_run_began"]
    if changed := changed_since(commit, repo, (*RULES, *MORE_RULES)):
        return False, f"changed after the start: {', '.join(changed)}"
    if early := touched_by(repo, commit):
        return False, f"commit {early[0]} had a result of a new deck before the guesses"
    received = pushed_at(record, commit)
    if received >= datetime.fromisoformat(began):
        return False, f"GitHub got the guesses at {received:%H:%M:%S}, the first run began before"
    return True, (
        f"GitHub's record: pushed at {received:%H:%M:%S} UTC. Our record: first run at "
        f"{datetime.fromisoformat(began):%H:%M:%S}. Rules unchanged, no earlier result"
    )


def is_loss(value: object) -> bool:
    return isinstance(value, float) and math.isfinite(value) and value > 0


def starts_complete(
    decks: Mapping[str, Path], seeds: Sequence[int], setup: Mapping[str, object]
) -> tuple[bool, str]:
    """Every deck has all its new random starts, made in the way that `setup` names."""
    seen = set()
    for game, path in decks.items():
        content = json.loads(path.read_text())
        wrong = [key for key, value in {**setup, "game": game}.items() if content[key] != value]
        if wrong or content["seeds"] != list(seeds):
            return False, f"{path.name} has another {wrong[0] if wrong else 'list of starts'}"
        for name in ("loss_trained", "loss_thinking"):
            rows, width = content[name], len(content["levels"])
            if len(rows) != len(seeds) or any(len(row) != width for row in rows):
                return False, f"{path.name} does not hold every start"
            if not all(is_loss(value) for row in rows for value in row):
                return False, f"{path.name} has something that is not a loss"
        seen.add(json.dumps(content["loss_trained"]))
    if len(seen) != len(decks):
        return False, "two decks hold the same numbers"
    return True, f"{len(decks)} decks with {len(seeds)} new starts each"


# ---- the paper -------------------------------------------------------------------------------


def without_comments(source: str) -> str:
    """The text of the paper that gets printed. The // of an address begins no comment."""
    return re.sub(r"(?s)/\*.*?\*/|(?<!:)//[^\n]*", "", source)


def typed_digits(source: str) -> list[str]:
    """Digits that someone typed into the text of the paper. Names of numbers do not count."""
    text = without_comments(source)
    text = re.sub(r'\b(?:n|rows)\("[a-z0-9_-]+"\)', "", text)  # a number asked for by its name
    text = re.sub(r"@[a-z][a-z0-9-]*|<[a-z][a-z0-9-]*>", "", text)  # references and labels
    return re.findall(r"\S*\d\S*", text)


def only_bullet_points(source: str) -> tuple[bool, str]:
    """The introduction is left to the author: nothing but bullet points and comments. A point may
    go on in the next line, but not after an empty one."""
    points, inside = 0, False
    for line in source.splitlines():
        if line.startswith("//"):
            continue
        goes_on = inside and line.startswith("  ")
        if line.startswith("- "):
            points += 1
        elif line.strip() and not goes_on:
            return False, f"not a bullet point: {line.strip()[:60]!r}"
        inside = bool(line.strip())
    return points > 0, f"{points} bullet points and nothing else"


def section(source: str, name: str) -> str:
    """The text of one main section of the paper, without its heading."""
    found = re.search(rf"(?ms)^= {re.escape(name)}[^\n]*\n(.*?)(?=^= |\Z)", source)
    if not found:
        raise ValueError(f"no section {name!r}")
    return found[1].strip()


def numbers_in(text: str) -> set[str]:
    return {found.rstrip(",") for found in NUMBER.findall(text)}


def headings_in(source: str) -> list[str]:
    """The words of every heading in the text of the paper."""
    return [
        re.sub(r"\s*<[^>]*>\s*$", "", words).strip()
        for words in re.findall(r"(?m)^=+ (.*)$", source)
    ]


def body_of(pages: Sequence[str], headings: Sequence[str]) -> str:
    """The printed words without what only counts or points: the number under each page and before
    each heading, the numbers of figures, tables, sections and sources, and the list of sources."""
    kept = [
        re.sub(rf"\n\s*{place}\s*$", "", "\n" + page.strip()) for place, page in enumerate(pages, 1)
    ]
    text = "\n".join(kept)
    text = text[: text.rindex("\nReferences")]
    for words in headings:
        spaced = r"\s+".join(map(re.escape, words.split()))
        text = re.sub(rf"(?m)^\s*\d+(?:\.\d+)?\s+{spaced}\s*$", " ", text)
    text = re.sub(r"\[\d+\]", " ", text)
    return re.sub(r"(?:Section|Figure|Table)\s+\d+(?:\.\d+)?", " ", text)


def unknown_numbers(
    pages: Sequence[str], headings: Sequence[str], known: Iterable[str]
) -> list[str]:
    """Numbers in the printed paper that no results file and no axis of a figure explains."""
    allowed = {number for words in known for number in numbers_in(words)}
    return sorted(numbers_in(body_of(pages, headings)) - allowed)


def cited(source: str, keys: Iterable[str]) -> set[str]:
    return {key for key in keys if re.search(rf"@{key}\b", source)}


# ---- the page --------------------------------------------------------------------------------


def connections(page: str) -> list[str]:
    """Everything in a page that could load something, send something or leave the page."""
    text = page
    for name in NAMES_ONLY:
        text = text.replace(name, "")
    text = text.lower()
    found = [words for words in CONNECTIONS if words in text]
    return found + re.findall(r"(?:\b(?:https?|wss?|ftp):|[\"'(])//[^\s\"'<>)]*", text)


def visible_words(page: str) -> str:
    """What a reader sees or hears before any script runs, with descriptions for screen readers."""
    spoken = re.findall(r'(?:aria-label|alt|title|placeholder)="([^"]*)"', page)
    text = re.sub(r"(?s)<(script|style|symbol)\b.*?</\1>", " ", page)
    return " ".join([re.sub(r"<[^>]*>", " ", text), *spoken])


def words_in_code(code: str) -> list[str]:
    """The texts in a page's script or style that have words and digits: numbers typed by hand."""
    texts = re.findall(r'"([^"\n]*)"|\'([^\'\n]*)\'|`([^`]*)`', code)
    fixed = [re.sub(r"\$\{[^}]*\}", "", "".join(found)) for found in texts]
    return [
        one
        for one in fixed
        if re.search(r"\d", one) and re.search(r"[A-Za-z]{3}", one) and one not in NAMES_ONLY
    ]


def stand_together(text: str, words: Sequence[str]) -> bool:
    """Whether all these words stand close to one another, somewhere in the text."""
    plain = " ".join(text.split())
    places = [[found.start() for found in re.finditer(re.escape(one), plain)] for one in words]
    return any(
        all(any(abs(place - first) <= TOGETHER for place in some) for some in places)
        for first in places[0]
    )
