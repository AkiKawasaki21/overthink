"""Checks that prove the project is ready for strangers.

They look at the abstract, at site/, at the beginning of README.md, at who did what, and at the list
of personal things in RELEASE.md. The checks of the earlier stops are in proof.py and stop_3.py.
"""

import io
import re
import subprocess
from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from datetime import datetime
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from overthink.stop_3 import connections, git

SITE = ("index.html", "paper.pdf")
RELEASE_PARTS = ("## What strangers would see about you", "## Steps to publish")
MESSAGES = "messages of commits and tags"
Places = dict[str, set[str]]  # [what was found][file, or MESSAGES]
# What has to be said wherever the work is credited, and how it may be said.
CREDITS = {
    "suggested the question": r"suggested (?:this|the) question",
    "wrote the rules": r"wrote the (?:brief and the )?rules",
    "drafted most of the answers": r"drafted most of (?:my|the author's) answers",
    "picked the question": r"picked (?:this|the) question",
    "approved every stage": r"approved every stage",
    "writes the introduction": r"writes? (?:the|its|the paper's) introduction",
}
# Sentences of the earlier versions that gave the author too much, or are no longer true.
OUTDATED = (
    "the author chose the question",
    "the author asked the question",
    "i chose the question",
    "do not have its code",
    "do not know why",
    "private for now",
)
# Personal things that are there on purpose, by their row in RELEASE.md: [row][pattern].
# The brackets keep a pattern from finding itself.
LISTED = {
    "your name": r"Aleks[a]|Vujosevi[c]",
    "your university": r"Long Island Universit[y]",
    "your github name": r"AkiKawasaki2[1]|8139121[8]",
    "your computer": r"MacBoo[k]|\bM[4]\b|full interna[l]|batter[y]|the Mac (?:was|slep[t])"
    r"|drive[^.]{0,30}disconnec[t]|disconnec[t] costs",
    "your other work": r"iOS simulato[r]|nother agent is runnin[g]|another projec[t]"
    r"|busy with other wor[k]",
    "interviews": r"[Ii]ntervie[w]",
}
# What must be in no version of any file: [what][pattern].
NEVER = {
    "a private address": r"[\w.+-]+@(?!users\.noreply\.github\.com|example\.(?:com|org))"
    r"[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}\b",
    "a home folder": r"(?:/Users|/home)/[A-Za-z]\w+",
    "a drive": r"/Volumes/\w",
    "a key": r"-----BEGIN [A-Z ]*PRIVATE KEY|\bgh[pousr]_\w{30,}|\bsk-[\w-]{20,}"
    r"|\bAKIA[0-9A-Z]{16}",
    "a phone number": r"\+\d{1,3}[ .-]?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{2,4}\b",
}


# ---- the paper and README.md -----------------------------------------------------------------


def abstract_of(pages: Sequence[str]) -> str:
    """The words between the heading of the abstract and that of the introduction."""
    text = " ".join(" ".join(pages).split())
    begin = text.index("Abstract ") + len("Abstract ")
    return text[begin : text.index(" 1 Introduction", begin)]


def links_of(pdf: Path) -> set[str]:
    """Every address that a click in this PDF can open."""
    notes = [note.get_object() for one in PdfReader(pdf).pages for note in one.get("/Annots", ())]
    return {str(note["/A"]["/URI"]) for note in notes if "/URI" in note.get("/A", {})}


def begins_with_the_finding(text: str, folder: Path, links: Iterable[str]) -> tuple[bool, str]:
    """A title, the finding in two sentences, one picture, and the links."""
    title, finding, picture, listed, *_ = text.split("\n\n")
    sentences = re.split(r"(?<=[.!?])\**\s+", finding.strip())
    if not title.startswith("# ") or len(sentences) != 2 or "](" in finding:
        return False, "it does not begin with the finding in two sentences"
    shown = re.fullmatch(r"!\[([^\]]+)\]\(([^)]+)\)", picture.strip())
    if not shown or not (folder / shown[2]).exists():
        return False, "no picture with a description follows the finding"
    if text.count("![") + text.count("<img") != 1:
        return False, "there is more than one picture"
    if missing := [link for link in links if f"]({link})" not in listed]:
        return False, f"the links after the picture do not hold {', '.join(missing)}"
    return True, "the finding in two sentences, one picture, and the links"


def wrong_credits(text: str) -> list[str]:
    """What a text does not say about who did what, or what it should no longer say."""
    plain = " ".join(re.sub(r"[*_`]", "", text).split()).replace("\u2019", "'").lower()
    missing = [words for words, pattern in CREDITS.items() if not re.search(pattern, plain)]
    return missing + [f"still says {words!r}" for words in OUTDATED if words in plain]


# ---- site/ -----------------------------------------------------------------------------------


def stands_alone(folder: Path, allowed: Collection[str]) -> tuple[bool, str]:
    """The page needs nothing but the paper next to it. The allowed addresses are links that only a
    reader can follow."""
    files = {path.name for path in folder.iterdir() if not path.name.startswith(".")}
    if files != set(SITE):
        return False, f"the folder holds {', '.join(sorted(files))}"
    page = (folder / SITE[0]).read_text()
    rest = page
    for address in allowed:
        if f'<a href="{address}">' not in page:
            return False, f"the link to {address} is missing"
        rest = rest.replace(f'<a href="{address}">', "<a>")
    if found := connections(rest):
        return False, f"it could open {found[:3]}"
    targets = re.findall(r'\b(?:href|src)="([^"]*)"', rest)
    for target in targets:
        if target.startswith("#"):
            if f'id="{target[1:]}"' not in page:
                return False, f"{target} is no place in the page"
        elif target not in files:
            return False, f"{target} is not in the folder"
    return True, f"{SITE[0]} and {SITE[1]}, and {len(allowed)} links that only a click can open"


# ---- personal things -------------------------------------------------------------------------


def versions(repo: Path) -> dict[str, set[str]]:
    """Every version of every file in all branches and tags: the paths that it ever had."""
    found = defaultdict(set)
    for line in git(repo, "rev-list", "--all", "--objects").splitlines():
        name, _, path = line.partition(" ")
        if path:
            found[name].add(path)
    return found


def contents(repo: Path, names: Iterable[str]) -> Iterable[tuple[str, bytes]]:
    """The content of files in git, by the name of the version. Folders are left out."""
    asked = "\n".join(names).encode()
    done = subprocess.run(
        ["git", "cat-file", "--batch"], cwd=repo, input=asked, capture_output=True, check=True
    ).stdout
    place = 0
    while place < len(done):
        end = done.index(b"\n", place)
        name, kind, size = done[place:end].decode().split()
        content = done[end + 1 : end + 1 + int(size)]
        place = end + 2 + int(size)
        if kind == "blob":
            yield name, content


def words_in(content: bytes) -> str:
    """The text of a file. Of a PDF: what its pages say, and what its author field says."""
    if not content.startswith(b"%PDF"):
        return "" if b"\0" in content else content.decode("utf-8", "replace")
    reader = PdfReader(io.BytesIO(content))
    about = [str(value) for value in (reader.metadata or {}).values()]
    return "\n".join([*about, *(page.extract_text() for page in reader.pages)])


def scan(repo: Path, looks: Mapping[str, str]) -> Places:
    """Where these patterns are found: in any version of any file, or in a message."""
    paths = versions(repo)
    found: defaultdict[str, set[str]] = defaultdict(set)
    patterns = {what: re.compile(pattern) for what, pattern in looks.items()}
    for name, content in contents(repo, paths):
        try:
            text = words_in(content)
        except PyPdfError as error:
            raise ValueError(f"cannot read {', '.join(sorted(paths[name]))}") from error
        for what, pattern in patterns.items():
            if pattern.search(text):
                found[what] |= paths[name]
    messages = git(repo, "log", "--all", "--format=%B")
    messages += git(repo, "for-each-ref", "refs/tags", "--format=%(contents)")
    for what, pattern in patterns.items():
        if pattern.search(messages):
            found[what].add(MESSAGES)
    return dict(found)


def people(repo: Path) -> set[str]:
    """Every name with its address that a commit or a tag shows."""
    commits = git(repo, "log", "--all", "--format=%an <%ae>%n%cn <%ce>").splitlines()
    tags = git(repo, "for-each-ref", "refs/tags", "--format=%(taggername) %(taggeremail)")
    return {one.strip() for one in [*commits, *tags.splitlines()] if one.strip()}


def rewritten(record: Iterable[Mapping], since: datetime) -> list[str]:
    """Branches that somebody replaced by force or deleted, by GitHub's own list of pushes."""
    return [
        f"{one['ref']} at {one['timestamp']}"
        for one in record
        if one["activity_type"] in ("force_push", "branch_deletion")
        and datetime.fromisoformat(one["timestamp"]) > since
    ]


def not_listed(text: str, found: Mapping[str, Collection[str]]) -> list[str]:
    """Places of personal things that their row in the list does not name. Naming a folder names
    everything in it."""
    rows = {}
    for line in text.splitlines():
        if line.startswith("|"):
            what = line.split("|")[1].strip(" *").lower()
            rows[what] = set(re.findall(r"[\w./-]+", line.replace("](", " ").replace(")", " ")))

    def named(path: str, words: set[str]) -> bool:
        folders = [str(folder) for folder in Path(path).parents if str(folder) != "."]
        return any(one in words or f"{one}/" in words for one in (path, *folders))

    return [
        f"{what}: {path}"
        for what, places in found.items()
        for path in sorted(places)
        if not named(path, rows.get(what, set()))
    ]
