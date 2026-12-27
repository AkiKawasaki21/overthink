"""Checks that prove the project is ready for strangers.

They look at the abstract, at site/, at the beginning of README.md, at who did what, and at the list
of personal things in RELEASE.md, which is only on the author's computer. The checks of the earlier
stops are in proof.py and stop_3.py.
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
MESSAGES, NAMES = "messages of commits and tags", "names of files, branches and tags"
Places = dict[str, set[str]]  # [what was found][file, MESSAGES or NAMES]
# Who did what. The gaps between the parts are short, and nobody else may come in between. The
# author may only be named there as the one who was talked to, or as the owner of the answers.
GAP = r"(?:(?!(?<!with )the author\b(?!'s)).){0,60}?"
THE_AI_DID = (
    "a copy of the AI suggested the question, wrote the rules, and drafted the introduction and "
    "most answers"
)
THE_AUTHOR_DID = "the author picked the question and approved every stage"
CREDITS = {
    THE_AI_DID: rf"\b(?:copy|copies|instance)\b{GAP}suggested the question{GAP}"
    rf"wrote the (?:brief and the )?rules{GAP}drafted (?:the|the paper's) introduction and most of "
    r"(?:my|the author's) answers",
    THE_AUTHOR_DID: r"\b(?:the author|i)\b[^.]{0,30}picked the question[^.]{0,40}"
    r"approved every stage",
}
TOO_MUCH = "gives the author the question, the rules or the introduction"
AUTHOR = r"\b(?:the author|aleks[a]|i)\b"
CLAIMS = (
    rf"{AUTHOR}(?: \w+){{0,3}} (?:asked|chose|sets?|wrote|suggested)\b"
    r"[^.]{0,40}\b(?:questions?|rules|brief)\b"
    rf"|(?<!with ){AUTHOR}(?!'s)[^.]*\b(?:writes?|wrote|drafted)\b[^.]{{0,20}}\bintroduction\b"
    rf"|\bintroduction\b[^.]{{0,20}}\bby {AUTHOR}"
)
# Sentences of the earlier versions that are no longer true.
OUTDATED = (
    "do not have its code",
    "do not know why",
    "private for now",
    "except the introduction",
    "except for the introduction",
)
# Personal things that are there on purpose, by their row in RELEASE.md: [row][pattern].
# The brackets keep a pattern from finding itself.
LISTED = {
    "your name": r"Aleks[a]|Vujosevi[c]",
    "your university": r"Long Island Universit[y]",
    "your github name": r"[Aa]ki[Kk]awasaki2[1]|8139121[8]",
    "your email provider": r"Gmai[l]",
    "your computer": r"MacBoo[k]|\bM[4]\b|full interna[l]|batter[y]|the Mac (?:was|slep[t])"
    r"|drive[^.]{0,30}disconnec[t]|disconnec[t] costs|survive a disconnec[t]"
    r"|folders on this driv[e]|start a program from\s+this driv[e]|on your Ma[c]"
    r"|your computer and its ful[l]|Apple clan[g]",
    "your other work": r"iOS simulato[r]|nother agent is runnin[g]|nother agent share[s]"
    r"|another projec[t]|busy with other wor[k]",
    "interviews": r"[Ii]ntervie[w]|answers that the A[I] drafted",
}
# What must be in no version of any file: [what][pattern].
NEVER = {
    "a private address": r"(?i)[\w.+-]+@(?!users\.noreply\.github\.com|example\.(?:com|org))"
    r"[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}\b",
    "a mailbox": r"(?i)\b(?:gmail|googlemail|outlook|hotmail|yahoo|icloud|proton(?:mail)?)"
    r"\.(?:com|me|net)\b",
    "a home folder": r"(?:/Users/|/home/|\bC:\\+Users\\+|-Users-)[A-Za-z]\w+",
    "a drive": r"/Volumes/\w",
    "a key": r"BEGIN [A-Z ]*PRIVATE KEY|\bgh[pousr]_\w{30,}|\bgithub_pat_\w{20,}"
    r"|\bsk-[\w-]{20,}|\bAKIA[0-9A-Z]{16}",
    "a phone number": r"(?<!\w)\+\d(?:[ .()-]{0,2}\d){8,14}\b"
    r"|(?<![\w.-])\(?\d{3}\)?[ .-]{1,2}\d{3}[ .-]\d{4}(?![\w.-]*\d)",
}


# ---- the paper and README.md -----------------------------------------------------------------


def abstract_of(pages: Sequence[str]) -> str:
    """The words between the heading of the abstract and that of the introduction."""
    text = " ".join(" ".join(pages).split())
    begin = text.index("Abstract ") + len("Abstract ")
    return text[begin : text.index(" 1 Introduction", begin)]


def links_in(reader: PdfReader) -> set[str]:
    """Every address that a click in a PDF can open."""
    notes = [note.get_object() for one in reader.pages for note in one.get("/Annots", ())]
    return {str(note["/A"]["/URI"]) for note in notes if "/URI" in note.get("/A", {})}


def links_of(pdf: Path) -> set[str]:
    return links_in(PdfReader(pdf))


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
    """What a text does not say about who did what, or what it should no longer say. The three
    parts of each credit have to stand together, in this order, after the one who did them."""
    plain = " ".join(re.sub(r"[*_`]", "", text).split()).replace("\u2019", "'").lower()
    missing = [words for words, pattern in CREDITS.items() if not re.search(pattern, plain)]
    missing += [TOO_MUCH] if re.search(CLAIMS, plain) else []
    return missing + [f"still says {words!r}" for words in OUTDATED if words in plain]


# ---- site/ -----------------------------------------------------------------------------------


def stands_alone(folder: Path, allowed: Collection[str]) -> tuple[bool, str]:
    """The page needs nothing but the paper next to it. The allowed addresses are links that only a
    reader can follow."""
    files = {path.name for path in folder.iterdir()} - {".DS_Store"}  # the Mac makes that one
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
    """Every version of every file in all branches and tags: all the paths that it ever had."""
    found: defaultdict[str, set[str]] = defaultdict(set)
    for commit in git(repo, "rev-list", "--all").split():
        for line in git(repo, "ls-tree", "-r", "-z", commit).split("\0"):
            about, _, path = line.partition("\t")
            if path:
                found[about.split()[2]].add(path)
    return dict(found)


def contents(repo: Path, names: Iterable[str]) -> Iterable[tuple[str, bytes]]:
    """What is in these versions of files."""
    asked = "\n".join(names).encode()
    done = subprocess.run(
        ["git", "cat-file", "--batch"], cwd=repo, input=asked, capture_output=True, check=True
    ).stdout
    place = 0
    while place < len(done):
        end = done.index(b"\n", place)
        name, _, size = done[place:end].decode().split()
        yield name, done[end + 1 : end + 1 + int(size)]
        place = end + 2 + int(size)


def words_in(content: bytes) -> str:
    """The text of a file. Of a PDF: its pages, its links, and what it says about itself."""
    if content.startswith(b"%PDF"):
        reader = PdfReader(io.BytesIO(content))
        about = [str(value) for value in (reader.metadata or {}).values()]
        return "\n".join([*about, *links_in(reader), *(one.extract_text() for one in reader.pages)])
    if b"\0" in content:
        raise ValueError("this is no text")
    return content.decode("utf-8", "replace")


def scan(repo: Path, looks: Mapping[str, str]) -> Places:
    """Where these patterns are found: in any version of any file, in a message, or in a name."""
    paths = versions(repo)
    messages = git(repo, "log", "--all", "--format=%B")
    messages += git(repo, "for-each-ref", "refs/tags", "--format=%(contents)")
    names = {path for some in paths.values() for path in some}
    names |= set(git(repo, "for-each-ref", "--format=%(refname:short)").splitlines())

    def texts() -> Iterable[tuple[set[str], str]]:
        yield {MESSAGES}, messages
        yield {NAMES}, "\n".join(sorted(names))
        for name, content in contents(repo, paths):
            try:
                yield paths[name], words_in(content)
            except (ValueError, PyPdfError) as error:
                raise ValueError(f"cannot read {', '.join(sorted(paths[name]))}") from error

    patterns = {what: re.compile(pattern) for what, pattern in looks.items()}
    found: defaultdict[str, set[str]] = defaultdict(set)
    for places, text in texts():
        for what, pattern in patterns.items():
            if pattern.search(text):
                found[what] |= places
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
    rows = {
        line.split("|")[1].strip(" *").lower(): line
        for line in text.splitlines()
        if line.startswith("|")
    }

    def named(place: str, row: str) -> bool:
        if place in (MESSAGES, NAMES):
            return place in row
        words = {word.rstrip(".") for word in re.findall(r"[\w./-]+", row.replace("](", " "))}
        folders = [str(folder) for folder in Path(place).parents if str(folder) != "."]
        return any(one in words or f"{one}/" in words for one in (place, *folders))

    return [
        f"{what}: {place}"
        for what, places in found.items()
        for place in sorted(places)
        if not named(place, rows.get(what, ""))
    ]
