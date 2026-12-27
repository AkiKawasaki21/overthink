"""Prove that stage 7 is finished: five new decks, the paper and the demo page.

Usage: ./run python scripts/prove_stop_3.py    (some minutes; needs the internet for GitHub)
Prints one PASS or FAIL line for each check, then READY FOR STOP 3 if all of them pass.
"""

import json
import re
import subprocess
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import yaml
from pypdf import PdfReader

from overthink import more_starts, proof, stop_3
from overthink.answers import all_answers
from overthink.guesses import NEW_DECKS
from overthink.intervals import Interval
from overthink.locks import PREDICTION
from overthink.new_decks import RUNS as NEW_RUNS
from overthink.new_decks import small_plan
from overthink.proof import Check
from overthink.runs import RUNS
from overthink.stop_3 import guarded, stand_together
from overthink.tables import show
from scripts import figures, made_again, page, paper, paper_numbers, references
from scripts.prove import ROOT, check_documents, check_quality

GOAL = "STOP 3"
AGAIN = (10, 13, 16, 20)  # the known decks with 200 more starts
PAPER, PAGE = ROOT / "paper", ROOT / "page"
TEXTS = ("paper.typ", "introduction.typ")
INCLUDED = '#include "introduction.typ"'
# The words of the introduction that the author approved, see question 27 in DECISIONS.md.
APPROVED_WORDS = "3cda8fa2dec63f7b5255e0997e00a34671e57a15410f7adf9d09448fd071006e"

Finding = tuple[bool, str]


def read(name: str) -> Any:
    return json.loads((ROOT / "results" / f"{name}.json").read_text())


def plan() -> dict:
    return json.loads((ROOT / "plan.json").read_text())


def words_of(name: str) -> str:
    return (ROOT / name).read_text()


# ---- STOP 2 and the number that was measured again -------------------------------------------


def the_same_answers() -> Finding:
    found = all_answers(plan(), ROOT / RUNS, words_of(PREDICTION))
    worked_out = {
        key: {timing: verdict.answer for timing, verdict in by_timing.items()}
        for key, by_timing in found.items()
    }
    return stop_3.same_answers(ROOT, worked_out)


def measured_again() -> Finding:
    decks = {
        f"leduc-{ranks}": more_starts.deck_path(ROOT / more_starts.FOLDER, ranks)
        for ranks in (*AGAIN, *NEW_DECKS)
    }
    setup = {
        "training": "full",
        "thinking": more_starts.KIND,
        "timing": more_starts.TIMING,
        "budget": more_starts.BUDGET,
        "levels": plan()["training"]["full"]["levels"],
        "solver": read("solver_checks")[0]["solver"],
    }
    return stop_3.starts_complete(decks, more_starts.SEEDS, setup)


def told_next_to_the_answer() -> Finding:
    """Wherever question 6 gets its yes, the new starts stand close by. Where the eight numbers
    are counted, so does the simple copy."""
    again = show(Interval(**read("more_starts")["stops"]["leduc-20"]["new"]))
    locked = read("locked_games")
    all_right, copies = len(locked["numbers"]), locked["copies_right"]
    count = f"{copies} of the {all_right}"
    asked: dict[str, list[tuple[str, ...]]] = {
        "README.md": [("| **yes** (3 of 3) † |", "† **", again, "coin toss"), (again, count)],
        "EXPLAIN.md": [(again, "coin toss", count)],
        "results/answers.md": [("Question 6, thinking once", again, "coin toss")],
        "results/summary.md": [("Question 6, thinking once", again, "coin toss", count)],
        "results/locked_games.md": [("Question 6, thinking once", again, "coin toss"), (count,)],
    }
    texts = {**{name: words_of(name) for name in asked}, "the paper": text_with_numbers()}
    asked["the paper"] = [(again, "coin toss", count)]
    for name, groups in asked.items():
        for words in groups:
            if not stand_together(texts[name], words):
                return False, f"{name} does not say together: {', '.join(words)}"
    return True, f"told in {', '.join(asked)}"


# ---- the new decks ---------------------------------------------------------------------------


def all_new_runs() -> Finding:
    done = proof.check_runs(ROOT / NEW_RUNS, small_plan(plan()), "open")
    checked = {row["solver"] for row in read("solver_checks")}
    used = {json.loads(path.read_text())["solver"] for path in (ROOT / NEW_RUNS).rglob("*.json")}
    if checked != used:
        return False, f"made by solver {sorted(used)}, but {sorted(checked)} was checked"
    return done.passed, done.detail


def reports_made_again() -> Finding:
    """Every number that a document can read comes out the same from the raw runs."""
    if wrong := made_again.all_reports():
        return False, f"different: {', '.join(wrong)}"
    return True, f"{len(made_again.REPORTS)} reports worked out from the raw runs, all the same"


def runs_made_again() -> Finding:
    """The runs of the new decks agree with each other and with the solver."""
    if wrong := [*made_again.all_that_disagree(), *made_again.all_repeats()]:
        return False, f"different: {', '.join(wrong)}"
    return True, f"{len(made_again.repeats())} random starts run again, all the same"


def guesses_counted() -> Finding:
    """Says which guesses were right. `reports_made_again` checks that the counts are true."""
    counts, more = read("new_decks")["counts"], read("last_call")["guess_d_right"]
    if set(more) != {f"leduc-{ranks}" for ranks in NEW_DECKS}:
        return False, "guess (d) was not counted for every new deck"
    told = [
        f"({letter}) {count['right']['right']} of {count['right']['asked']} right, "
        f"{'holds' if count['holds'] else 'fails'}"
        for letter, count in counts.items()
    ]
    holds = "holds" if all(more.values()) else "fails"
    return True, "; ".join([*told, f"(d) {sum(more.values())} of {len(more)} right, {holds}"])


# ---- the paper -------------------------------------------------------------------------------


def pdf_pages() -> list[str]:
    return [one.extract_text() for one in PdfReader(paper.PDF).pages]


def text_with_numbers() -> str:
    """The text of the paper in one piece, so that no page ends inside a paragraph.
    `built_from_the_results` checks that the PDF is made from it."""
    facts = json.loads(paper_numbers.NUMBERS.read_text())["facts"]
    text = stop_3.without_comments((PAPER / "paper.typ").read_text())
    return re.sub(r'#n\("([a-z0-9_-]+)"\)', lambda name: facts[name[1]]["text"], text)


def short_enough() -> Finding:
    pages = len(PdfReader(paper.PDF).pages)
    return pages <= paper.MOST_PAGES, f"{pages} pages"


def built_from_the_results() -> Finding:
    """Numbers, figures and PDF are exactly what the results files and the text give now."""
    if json.loads(paper_numbers.NUMBERS.read_text()) != paper_numbers.content():
        return False, "paper/numbers.json is not what the results files give"
    with tempfile.TemporaryDirectory(dir=ROOT / ".cache") as folder:
        drawn = figures.draw_all(Path(folder))
        if {path.name for path in drawn} != {path.name for path in figures.FOLDER.iterdir()}:
            return False, "paper/figures holds other files than the script draws"
        for path in drawn:
            if path.read_text() != (figures.FOLDER / path.name).read_text():
                return False, f"{path.name} is not what the results files give"
        again = Path(folder) / "paper.pdf"
        paper.compile_to(again)
        if again.read_bytes() != paper.PDF.read_bytes():
            return False, "paper.pdf was not built from this text and these numbers"
    return True, "numbers, figures and PDF made again, and all are the same"


def every_number_known() -> Finding:
    """No result is typed by hand, and every printed number is one that a script read."""
    sources = {name: (PAPER / name).read_text() for name in TEXTS}
    if typed := [digits for text in sources.values() for digits in stop_3.typed_digits(text)]:
        return False, f"typed by hand: {typed[:3]}"
    found = json.loads(paper_numbers.NUMBERS.read_text())
    known = [fact["text"] for fact in found["facts"].values()]
    known += [cell for table in found["tables"].values() for row in table["rows"] for cell in row]
    known += [stop_3.visible_words(path.read_text()) for path in figures.FOLDER.glob("*.svg")]
    headings = stop_3.headings_in(sources["paper.typ"])
    if unknown := stop_3.unknown_numbers(pdf_pages(), headings, known):
        return False, f"nobody knows where these come from: {unknown[:5]}"
    return True, f"{len(found['facts'])} named numbers, none typed by hand, none unexplained"


def every_reference_opened() -> Finding:
    works, claims = (
        yaml.safe_load(path.read_text()) for path in (references.REFERENCES, references.CLAIMS)
    )
    checked = json.loads(references.CHECKED.read_text())
    text = "\n".join((PAPER / name).read_text() for name in TEXTS)
    if not stop_3.cited(text, works) == set(works) == set(checked) == set(claims):
        return False, "the works in the list, in the text and in the check are not the same"
    for key, one in checked.items():
        asked = (works[key]["url"], claims[key]["pdf"], set(claims[key]["look_for"]))
        if (one["url"], one["pdf"], set(one["words_found"])) != asked or not asked[2]:
            return False, f"{key}: something else was opened or looked for"
        if wrong := references.problems(one):
            return False, f"{key}: {wrong[0]}"
    if references.FOR_READERS.read_text() != references.report(works, claims, checked) + "\n":
        return False, "paper/REFERENCES.md is not what the check found"
    days = sorted({one["opened"][:10] for one in checked.values()})
    return True, f"{len(works)} links opened on {' and '.join(days)}, each showed its title"


def introduction_is_approved() -> Finding:
    """The second Claude drafted the introduction, and the author approved it word for word."""
    if stop_3.section((PAPER / "paper.typ").read_text(), "Introduction") != INCLUDED:
        return False, "paper.typ adds something to the introduction"
    first, _, text = (PAPER / "introduction.typ").read_text().partition("\n")
    if first != paper.DRAFTED_BY:
        return False, "it does not say who drafted it"
    if stop_3.fingerprint(text) != APPROVED_WORDS:
        return False, "these are not the words that the author approved"
    count = sum(not word.startswith("@") for word in text.split())
    return True, f"{count} words, as the author approved them"


def says_what_failed() -> Finding:
    text = " ".join(" ".join(pdf_pages()).split())
    abstract = text[text.index("Abstract") : text.index("Introduction")]
    parts = {"what failed": "failed" in abstract, "how AI was used": "How AI was used" in text}
    missing = [words for words, there in parts.items() if not there]
    return not missing, f"missing: {missing}" if missing else "the abstract names what failed"


# ---- the page --------------------------------------------------------------------------------


def typed_on_the_page(parts: Sequence[str], template: str) -> list[str]:
    """Numbers that someone typed into the words of the page, its script or its style."""
    return [
        *sorted(stop_3.numbers_in(stop_3.visible_words(template))),
        *(words for part in parts for words in stop_3.words_in_code(part)),
    ]


def page_from_the_results() -> Finding:
    text, found = (PAGE / "index.html").read_text(), [page.read(name) for name in page.READS]
    if text != page.build(*found):
        return False, "page/index.html is not what the results files give"
    parts = [(PAGE / name).read_text() for name in ("page.js", "page.css")]
    if typed := typed_on_the_page(parts, (PAGE / "template.html").read_text()):
        return False, f"typed by hand: {typed[:3]}"
    known = stop_3.numbers_in(" ".join(fact.text for fact in page.facts(*found).values()))
    told = stop_3.numbers_in(
        " ".join(f"{one['title']} {one['story']}" for one in page.minds(found[1]))
    )
    if told - known:
        return False, f"typed by hand: {sorted(told - known)}"
    return True, "built again from the results files, no number typed by hand"


def forbids_connections(text: str) -> Finding:
    """The page's own security policy, which the browser enforces."""
    rule = page.policy(*((PAGE / name).read_text() for name in ("page.css", "page.js")))
    tag = f'<meta http-equiv="Content-Security-Policy" content="{rule}">'
    if "default-src 'none'" not in rule or text.count("http-equiv") != 1 or "<!--" in text:
        return False, "its security policy does not forbid every connection"
    if not 0 < text.find(tag) < text.index("<style"):
        return False, "its security policy comes too late, or is not there"
    return True, "its own policy forbids every connection"


def page_loads_nothing() -> Finding:
    text = (PAGE / "index.html").read_text()
    if found := stop_3.connections(text):
        return False, f"it could open {found[:3]}"
    passed, detail = forbids_connections(text)
    return passed, f"no outside address, and {detail}" if passed else detail


def sliders_begin_with_the_harm() -> Finding:
    found = read("two_sliders")
    begin = found["begin"]
    row, column = found["training"].index(begin["training"]), found["steps"].index(begin["steps"])
    who = found["kinds"]["simple"]["winner"][row][column]
    detail = f"{begin['training']} rounds of practice and {begin['steps']:,} steps, winner: {who}"
    return who == "player" and column == len(found["steps"]) - 1, detail


# ---- the repository --------------------------------------------------------------------------


def still_private() -> Finding:
    done = subprocess.run(
        ["gh", "repo", "view", "--json", "visibility", "--jq", ".visibility"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout.strip() == "PRIVATE", done.stdout.strip().lower()


CHECKS: tuple[tuple[str, Callable[[], Finding]], ...] = (
    ("The raw results of STOP 2 are untouched", lambda: stop_3.nothing_touched(ROOT)),
    ("The nine answers are unchanged", the_same_answers),
    ("The reports of STOP 2 only grew", lambda: stop_3.reports_only_grew(ROOT)),
    ("One number was measured again with 200 new starts", measured_again),
    ("The new starts are told next to that answer", told_next_to_the_answer),
    (
        "The guesses were pushed before the five new decks ran",
        lambda: stop_3.guesses_came_first(ROOT, stop_3.pushes(ROOT)),
    ),
    ("All runs of the five new decks are complete", all_new_runs),
    ("No raw value was edited after its run", lambda: stop_3.raw_never_edited(ROOT)),
    ("The solver gives these runs again", runs_made_again),
    ("Every report comes from the raw runs", reports_made_again),
    ("The guesses were counted by the pushed rules", guesses_counted),
    ("The paper has at most 8 pages", short_enough),
    ("The paper is built from the results files", built_from_the_results),
    ("Every number in the paper comes from a results file", every_number_known),
    ("Every reference has a link that was opened", every_reference_opened),
    ("The introduction has the words that the author approved", introduction_is_approved),
    ("The paper says what failed and how AI was used", says_what_failed),
    ("Every number on the page comes from a results file", page_from_the_results),
    ("The page loads nothing from the internet", page_loads_nothing),
    ("The sliders start where longer thinking hurts", sliders_begin_with_the_harm),
    ("The repository is still private", still_private),
)


def main() -> int:
    found: list[Check] = [
        proof.check_plan_frozen(ROOT),
        *(guarded(name, work) for name, work in CHECKS),
        check_quality(),
        check_documents(GOAL),
        proof.check_tag_on_github(ROOT, stop_3.BEFORE),
        proof.check_no_co_authors(ROOT),
        proof.check_pushed(ROOT),
    ]
    print(proof.summary(found, GOAL))
    return 0 if all(check.passed for check in found) else 1


if __name__ == "__main__":
    raise SystemExit(main())
