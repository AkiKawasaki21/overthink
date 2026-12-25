"""Keeps the locked games closed until the author has seen the prediction.

The biggest game of each kind tests a prediction, so nobody may train or think on it until
both of these are true:
1. PREDICTION.md is on GitHub, unchanged.
2. The tag locked-games-approved exists and holds that same PREDICTION.md. It is only created
   after the author writes that the locked games may open.

Counting positions, scoring random play and finding the value of perfect play stay allowed.
"""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREDICTION = "PREDICTION.md"
UNLOCK_TAG = "locked-games-approved"


class LockedGameError(RuntimeError):
    """Someone tried to train or think on a locked game too early."""


def is_locked(family: str, size: int) -> bool:
    """Whether plan.json locks this game."""
    plan = json.loads((ROOT / "plan.json").read_text())
    return size in plan["games"][family]["locked"]


def _git(repo: Path, *words: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *words], cwd=repo, capture_output=True, check=False)


def _holds_this_prediction(repo: Path, commit: str) -> bool:
    """Whether a commit has the same prediction as this folder."""
    there = _git(repo, "show", f"{commit}:{PREDICTION}")
    here = repo / PREDICTION
    if there.returncode != 0 or not there.stdout.strip() or not here.exists():
        return False
    return here.read_bytes() == there.stdout


def prediction_is_public(repo: Path = ROOT) -> bool:
    """Whether the prediction in this folder is the one on GitHub."""
    # git also lets a branch follow another local one, which would prove nothing
    follows = _git(repo, "rev-parse", "--symbolic-full-name", "@{upstream}").stdout
    return follows.startswith(b"refs/remotes/origin/") and _holds_this_prediction(
        repo, "@{upstream}"
    )


def opening_is_approved(repo: Path = ROOT) -> bool:
    """Whether the author approved opening the locked games for this very prediction."""
    return _holds_this_prediction(repo, f"refs/tags/{UNLOCK_TAG}")


def locked_games_are_open(repo: Path = ROOT) -> bool:
    """Whether anyone may train or think on a locked game now."""
    return prediction_is_public(repo) and opening_is_approved(repo)


def require_open(family: str, size: int) -> None:
    """Stop unless this game may be trained and thought about now."""
    if is_locked(family, size) and not locked_games_are_open():
        raise LockedGameError(
            f"{family} {size} is locked until {PREDICTION} is on GitHub and the author has "
            f"approved it with the tag {UNLOCK_TAG}"
        )
