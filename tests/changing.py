"""Changes some words in a file, for the tests that spoil a copy of the paper or the page."""

import re
from pathlib import Path


def change(path: Path, old: str, new: str) -> None:
    """Replaces the first place that has these words, wherever its lines break."""
    words = r"\s+".join(re.escape(word) for word in old.split())
    text, count = re.subn(words, lambda _: new, path.read_text(), count=1)
    assert count == 1, f"{path.name} does not say {old!r}"
    path.write_text(text)
