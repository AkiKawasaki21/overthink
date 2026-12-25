"""Checks that numbers and links in the documents for readers are real."""

import re

import pytest

from overthink.locks import ROOT

DOCUMENTS = ["README.md", "EXPLAIN.md"]
NUMBER = r"-?\d[\d,]*(?:\.\d+)?%?"
WITH_INTERVAL = re.compile(rf"{NUMBER} \({NUMBER} to {NUMBER}\)")
LINK = re.compile(r"\]\(([^)#:]+)\)")


def generated() -> str:
    """Every report that a script wrote."""
    reports = [*sorted((ROOT / "results").glob("*.md")), ROOT / "PREDICTION.md"]
    return "\n".join(path.read_text() for path in reports if path.exists())


@pytest.mark.parametrize("name", DOCUMENTS)
def test_every_number_with_an_interval_comes_from_a_script(name):
    made = set(WITH_INTERVAL.findall(generated()))
    typed = WITH_INTERVAL.findall((ROOT / name).read_text())
    assert [number for number in typed if number not in made] == []


@pytest.mark.parametrize("name", [*DOCUMENTS, "PLAN.md", "DECISIONS.md", "RELATED.md"])
def test_every_link_to_a_file_works(name):
    links = LINK.findall((ROOT / name).read_text())
    assert [link for link in links if not (ROOT / link).exists()] == []


def test_the_pattern_finds_what_it_should():
    text = "worth 2.19 (2.06 to 2.33), 19% (15% to 23%), 1,015 (918 to 1,121) and 7 (seven)"
    assert WITH_INTERVAL.findall(text) == [
        "2.19 (2.06 to 2.33)",
        "19% (15% to 23%)",
        "1,015 (918 to 1,121)",
    ]
