"""Keeps the locked games closed until the prediction is public.

The biggest game of each kind tests a prediction, so nobody may train or think on it
before PREDICTION.md is on GitHub. Counting positions and scoring random play are allowed.
"""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREDICTION = "PREDICTION.md"


class LockedGameError(RuntimeError):
    """Someone tried to train or think on a locked game too early."""


def is_locked(family: str, size: int) -> bool:
    """Whether plan.json locks this game."""
    plan = json.loads((ROOT / "plan.json").read_text())
    return size in plan["games"][family]["locked"]


def prediction_is_public(repo: Path = ROOT) -> bool:
    """Whether the prediction in this folder is the one on GitHub."""
    pushed = subprocess.run(
        ["git", "show", f"@{{upstream}}:{PREDICTION}"], cwd=repo, capture_output=True, check=False
    )
    here = repo / PREDICTION
    if pushed.returncode != 0 or not pushed.stdout.strip() or not here.exists():
        return False
    return here.read_bytes() == pushed.stdout


def require_open(family: str, size: int) -> None:
    """Stop unless this game may be trained and thought about now."""
    if is_locked(family, size) and not prediction_is_public():
        raise LockedGameError(f"{family} {size} is locked until {PREDICTION} is on GitHub")
