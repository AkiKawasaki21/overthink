"""Prove that everything is ready for strangers, and that nothing has been published.

It checks all that the proof of STOP 3 checks, and then what the author asked for after it.

Usage: ./run python scripts/prove_stop_4.py    (some minutes; needs the internet for GitHub)
Prints one PASS or FAIL line for each check, then READY FOR STOP 4 if all of them pass.
"""

import json
import re
import subprocess
from collections.abc import Callable
from datetime import datetime

import yaml

from overthink import guesses, last_call, proof, stop_3, stop_4
from overthink.locks import PREDICTION
from overthink.stop_3 import git, guarded
from scripts import page, paper, picture, references, site
from scripts.paper_release import LICENSE_NAME, REPOSITORY
from scripts.prove import ROOT, check_documents, check_quality
from scripts.prove_stop_3 import CHECKS as OF_STOP_3
from scripts.prove_stop_3 import Finding, forbids_connections, pdf_pages, read

GOAL = "STOP 4"
FIRST, APPROVED = proof.APPROVED_TAG, "stop-3-approved"
SITE = site.SITE
MOST_WORDS, ABOUT_EIGHT = 170, range(6, 11)  # in the abstract: words, and how many numbers
INTRODUCTION = 400  # words that the author may still write
NEW_WORK, ITS_SECTION = "lisy2016", "Setup"  # that section is the third
CAME_WITH = "d32cb62"  # the commit that added the second solver, as the author gave it to us
SECOND_SOLVER = "second_solver"
AGREES = {"repairs": (6, 10, 14, 15, 18), "stops": (15, 18), "usual": (6, 10, 14)}  # ranks
READ_FIRST = ("site/index.html", "paper/paper.pdf", "EXPLAIN.md")
ANSWERED = range(20, 24)  # questions in DECISIONS.md
MIT = ("MIT License", "Permission is hereby granted, free of charge", 'PROVIDED "AS IS"')
CREATIVE_COMMONS = page.LINKS["license"]
JUDGES = tuple(
    dict.fromkeys((PREDICTION, "PLAN.md", "plan.json", *guesses.RULES, *last_call.RULES))
)


def words_of(name: str) -> str:
    return (ROOT / name).read_text()


# ---- the paper -------------------------------------------------------------------------------


def abstract_is_short() -> Finding:
    abstract = stop_4.abstract_of(pdf_pages())
    words, numbers = len(abstract.split()), len(stop_3.NUMBER.findall(abstract))
    passed = words <= MOST_WORDS and numbers in ABOUT_EIGHT
    return passed, f"{words} words and {numbers} numbers"


def introduction_fits() -> Finding:
    pages = paper.pages_with_introduction(INTRODUCTION)
    return pages <= paper.MOST_PAGES, f"with {INTRODUCTION} words it has {pages} pages"


def new_references_opened() -> Finding:
    """`every_reference_opened` compares the works with their check. This one asks what is new."""
    before = yaml.safe_load(git(ROOT, "show", f"{APPROVED}:paper/references.yml"))
    works = yaml.safe_load(references.REFERENCES.read_text())
    checked = json.loads(references.CHECKED.read_text())
    new = [key for key in works if key not in before]
    if NEW_WORK not in new:
        return False, f"{NEW_WORK} is not in the list"
    for key in new:
        if key not in checked:
            return False, f"{key} was never opened"
        if wrong := references.problems(checked[key]):
            return False, f"{key}: {wrong[0]}"
    text = stop_3.without_comments(paper.SOURCE.read_text())
    if f"@{NEW_WORK}" not in stop_3.section(text, ITS_SECTION):
        return False, f"{NEW_WORK} is not cited in Section 3"
    days = sorted({checked[key]["opened"][:10] for key in new})
    return True, f"{', '.join(new)}, opened on {' and '.join(days)}, cited in Section 3"


# ---- the second solver -----------------------------------------------------------------------


def second_solver_untouched() -> Finding:
    changed = git(ROOT, "diff", "--name-only", CAME_WITH, "--", SECOND_SOLVER).split()
    changed += git(ROOT, "status", "--porcelain", "--", SECOND_SOLVER).split()
    if changed:
        return False, f"changed: {changed[-1]}"
    if zips := git(ROOT, "log", "--all", "--format=", "--name-only", "--", "*.zip").split():
        return False, f"in the history: {zips[0]}"
    count = len(git(ROOT, "ls-files", "--", SECOND_SOLVER).splitlines())
    return True, f"{count} files as they came in commit {CAME_WITH}, and no zip"


def second_solver_agrees() -> Finding:
    """Its report is made again by `reports_made_again`, which also repeats some of its runs."""
    found = read("second_solver")
    for part, ranks in AGREES.items():
        if set(found[part]) != {f"leduc-{one}" for one in ranks}:
            return False, f"{part}: it agrees with {', '.join(found[part])}"
    count = f"{found['agree']} of the {found['asked']} numbers"
    if f"agrees on {count}" not in " ".join(" ".join(pdf_pages()).split()):
        return False, f"the paper does not say that it agrees on {count}"
    if f"https://{REPOSITORY}/tree/main/{SECOND_SOLVER}" not in stop_4.links_of(paper.PDF):
        return False, "the paper does not link its code"
    return True, f"on {count}, on the repair, the curve that fails and the usual start"


# ---- site/ -----------------------------------------------------------------------------------


def site_is_built() -> Finding:
    built = page.build(*(page.read(name) for name in page.READS), online=True)
    if (SITE / site.INDEX.name).read_text() != built:
        return False, "site/index.html is not what the results files give"
    if (SITE / site.PDF.name).read_bytes() != paper.PDF.read_bytes():
        return False, "site/paper.pdf is another paper"
    return True, "the page was built again and is the same, and so is the paper"


def site_works_alone() -> Finding:
    passed, detail = stop_4.stands_alone(SITE, page.LINKS.values())
    strict, rule = forbids_connections((SITE / site.INDEX.name).read_text())
    if not passed or not strict:
        return False, rule if passed else detail
    return True, f"{detail}; {rule}"


# ---- the documents ---------------------------------------------------------------------------


def readme_begins_well() -> Finding:
    text, found = words_of("README.md"), picture.collect()
    passed, detail = stop_4.begins_with_the_finding(text, ROOT, READ_FIRST)
    if not passed:
        return False, detail
    if " ".join(text.split("\n\n")[1].split()) != picture.FINDING:
        return False, "it begins with another finding"
    name = f"results/{picture.PICTURE.name}"
    if words_of(name) != picture.draw(found):
        return False, "the picture is not what the results files give"
    if f"![{picture.description(found)}]({name})" not in text:
        return False, "the words for the picture are not what the results files give"
    return True, detail


def credits_are_exact() -> Finding:
    texts = {
        "the paper": " ".join(pdf_pages()),
        "the page": stop_3.visible_words((SITE / site.INDEX.name).read_text()),
        **{name: words_of(name) for name in ("README.md", "EXPLAIN.md")},
    }
    for name, text in texts.items():
        if wrong := stop_4.wrong_credits(text):
            return False, f"{name}: {wrong[0]}"
    return True, f"the same in {', '.join(texts)}"


def licensed() -> Finding:
    owner = page.OWNER.search(words_of("LICENSE"))
    if not owner or any(words not in words_of("LICENSE") for words in MIT):
        return False, "LICENSE is not the MIT license"
    for name in ("paper/LICENSE.md", "page/LICENSE.md"):
        text = words_of(name)
        if not LICENSE_NAME.search(text) or CREATIVE_COMMONS not in text:
            return False, f"{name} is not CC BY 4.0"
    if "License: CC BY 4.0" not in " ".join(pdf_pages()[0].split()):
        return False, "page 1 of the paper does not name its license"
    return True, f"MIT for the code, CC BY 4.0 for the paper and the page, {owner[1]}"


def answered() -> Finding:
    text = words_of("DECISIONS.md")
    for number in ANSWERED:
        question = text[text.index(f"## {number}. ") :].split("\n## ")[0]
        if not re.search(r"\*\*Your answer:\*\* \S", question):
            return False, f"question {number} has no answer"
    return True, f"questions {ANSWERED[0]} to {ANSWERED[-1]} of DECISIONS.md"


# ---- personal things and the history ---------------------------------------------------------


def nothing_private() -> Finding:
    """In no version of any file and in no message, in all branches and tags."""
    for what, places in stop_4.scan(ROOT, stop_4.NEVER).items():
        return False, f"{what} in {', '.join(sorted(places)[:3])}"
    who = stop_4.people(ROOT)
    if len(who) != 1 or not all(one.endswith("@users.noreply.github.com>") for one in who):
        return False, f"commits show {len(who)} people, or an address that is not GitHub's own"
    count = len(git(ROOT, "rev-list", "--all").split())
    return True, f"no private address, key, phone number or folder in {count} commits"


def list_is_complete() -> Finding:
    text, found = words_of("RELEASE.md"), stop_4.scan(ROOT, stop_4.LISTED)
    if missing := stop_4.not_listed(text, found):
        return False, f"missing in RELEASE.md: {missing[0]}"
    if absent := [words for words in stop_4.RELEASE_PARTS if words not in text]:
        return False, f"RELEASE.md does not have: {absent[0]}"
    places = len({place for some in found.values() for place in some})
    return True, f"{len(found)} kinds of personal things in {places} files, all on the list"


def judges_unchanged() -> Finding:
    if changed := git(ROOT, "diff", "--name-only", APPROVED, "--", *JUDGES).split():
        return False, f"changed: {', '.join(changed)}"
    return True, f"{len(JUDGES)} files, all as they were at {APPROVED}"


def history_kept() -> Finding:
    """Nobody rewrote a branch after the plan was approved, and every approved commit is here."""
    made = git(ROOT, "for-each-ref", "--format=%(creatordate:iso-strict)", f"refs/tags/{FIRST}")
    if late := stop_4.rewritten(stop_3.pushes(ROOT), datetime.fromisoformat(made.strip())):
        return False, f"rewritten: {late[0]}"
    tags = git(ROOT, "tag", "--merged", "HEAD").split()
    if missing := set(git(ROOT, "tag").split()) - set(tags):
        return False, f"not in this branch: {', '.join(sorted(missing))}"
    return True, f"no forced push since {FIRST}, and all {len(tags)} tags are part of it"


def no_website() -> Finding:
    done = subprocess.run(
        ["gh", "api", f"repos/{REPOSITORY.partition('/')[2]}", "--jq", "[.private, .has_pages]"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    private, website = json.loads(done.stdout)
    return private and not website, f"private: {private}, website on GitHub: {website}"


CHECKS: tuple[tuple[str, Callable[[], Finding]], ...] = (
    ("What judges the results is unchanged", judges_unchanged),
    ("The abstract has at most 170 words and about eight numbers", abstract_is_short),
    ("About 400 words of introduction still fit into 8 pages", introduction_fits),
    ("Every new reference was opened", new_references_opened),
    ("The second solver is here as it came", second_solver_untouched),
    ("The second solver agrees where the paper says so", second_solver_agrees),
    ("Paper, page, README.md and EXPLAIN.md say who did what", credits_are_exact),
    ("README.md begins with the finding, one picture and the links", readme_begins_well),
    ("site/ is built from the results files", site_is_built),
    ("site/ works alone and loads nothing from the internet", site_works_alone),
    ("The licenses are there", licensed),
    ("The author's answers are written down", answered),
    ("Nothing private is in the files or the history", nothing_private),
    ("RELEASE.md lists every personal thing", list_is_complete),
    ("The history was not rewritten", history_kept),
    ("The repository is private and has no website", no_website),
)


def main() -> int:
    found = [
        proof.check_plan_frozen(ROOT),
        *(guarded(name, work) for name, work in (*OF_STOP_3, *CHECKS)),
        check_quality(),
        check_documents(GOAL),
        proof.check_tag_on_github(ROOT, stop_3.BEFORE),
        proof.check_tag_on_github(ROOT, APPROVED),
        proof.check_no_co_authors(ROOT),
        proof.check_pushed(ROOT),
    ]
    print(proof.summary(found, GOAL))
    return 0 if all(check.passed for check in found) else 1


if __name__ == "__main__":
    raise SystemExit(main())
