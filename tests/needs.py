"""Marks for tests that need something which a fresh copy of the project does not have."""

import pytest

from scripts import paper

typst = pytest.mark.skipif(
    not (paper.ROOT / ".cache" / "typst").exists(), reason="Typst is not here, see README.md"
)
