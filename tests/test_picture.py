"""Checks of the picture in README.md: it shows the results, and works on its own."""

import re
import xml.etree.ElementTree as ET

import pytest

from scripts import picture


@pytest.fixture(scope="module")
def found():
    return picture.collect()


@pytest.fixture(scope="module")
def drawn(found):
    return picture.draw(found)


def test_the_saved_picture_is_up_to_date(drawn):
    assert picture.PICTURE.read_text() == drawn


def test_it_is_a_picture_with_words_for_those_who_cannot_see_it(found, drawn):
    root = ET.fromstring(drawn)
    names = [child.tag.split("}")[1] for child in root]
    assert root.get("role") == "img" and names[:2] == ["title", "desc"]
    assert root[1].text == f"{picture.description(found)} {picture.noise(found)}"


def test_it_loads_nothing(drawn):
    assert re.findall(r"https?://[^\s\"]+", drawn) == ["http://www.w3.org/2000/svg"]
    assert not re.search(r"<(?:image|use|script|foreignObject)|@import|url\(", drawn)


def test_every_mark_lies_inside(drawn):
    root = ET.fromstring(drawn)
    _, _, width, height = map(float, root.get("viewBox").split())
    for text in root.iter("{http://www.w3.org/2000/svg}text"):
        assert 0 < float(text.get("x")) < width and 0 < float(text.get("y")) < height


def test_the_noise_is_told_too(found, drawn):
    assert found.clearly == {picture.FEW: 14, picture.MANY_STEPS: 11}
    assert "clearly help in all 14 decks, and 1,024 clearly hurt in 11." in drawn


def test_the_words_name_what_was_measured(found):
    few, many = found.everywhere[picture.FEW], found.everywhere[picture.MANY_STEPS]
    words = picture.description(found)
    assert f"{100 * (1 - few.high):.0f}% to {100 * (1 - few.low):.0f}% fewer chips" in words
    assert f"{100 * (many.low - 1):.0f}% to {100 * (many.high - 1):.0f}% more" in words


@pytest.mark.parametrize(
    ("steps", "span", "words"),
    [
        (16, picture.Span(0.7, 0.9, 1.01), "a few steps help in every deck"),
        (1024, picture.Span(0.99, 1.1, 1.2), "many steps hurt in every deck"),
        (None, picture.Span(0.6, 0.7, 1.02), "one answer turns that around"),
    ],
)
def test_a_story_that_is_no_longer_true_stops_the_picture(found, steps, span, words):
    if steps is None:
        other = found._replace(repaired=span)
    else:
        other = found._replace(everywhere={**found.everywhere, steps: span})
    with pytest.raises(ValueError, match=words):
        picture.draw(other)
