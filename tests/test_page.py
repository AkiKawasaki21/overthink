"""Checks of the demo page: it shows the results files, and it never leaves home."""

import json
import re
from copy import deepcopy

import pytest

from overthink import stop_3
from scripts import page


@pytest.fixture(scope="module")
def results():
    return [page.read(name) for name in page.READS]


@pytest.fixture(scope="module")
def built(results):
    return page.build(*results)


def between(text, start, end):
    begin = text.index(start) + len(start)
    return text[begin : text.index(end, begin)]


def test_the_saved_page_is_up_to_date(built):
    assert (page.PAGE / "index.html").read_text() == built


def test_no_number_is_typed_into_the_words():
    words = stop_3.visible_words((page.PAGE / "template.html").read_text())
    assert stop_3.numbers_in(words) == set()


def test_the_page_opens_no_connection(built):
    assert stop_3.connections(built) == []


def test_only_this_style_and_this_script_may_run(built):
    rule = between(built, 'http-equiv="Content-Security-Policy" content="', '"')
    css, js = between(built, "<style>", "</style>"), between(built, "<script>", "</script>")
    assert rule.startswith("default-src 'none'")
    assert page.checksum(css) in rule and page.checksum(js) in rule
    assert "unsafe" not in rule and "http" not in rule
    assert not re.search(r"\son[a-z]+=|\sstyle=", re.sub(r"(?s)<script.*?</script>", "", built))


def test_the_data_are_the_results_files(built, results):
    sliders, hand, *_ = results
    block = json.loads(between(built, 'id="data">', "</script>"))
    assert block["sliders"]["trained"] == sliders["trained"]
    for kind, found in block["sliders"]["kinds"].items():
        assert found["loss"] == sliders["kinds"][kind]["loss"]
        assert found["winner"] == sliders["kinds"][kind]["winner"]
    views = [mind["view"] for mind in block["hand"]["minds"]]
    assert [v["calls"] for v in views] == [hand["views"][k]["calls"] for k in ("0", "16", "1024")]


def test_the_two_sliders_and_the_hand_are_there(built):
    assert len(re.findall(r'<input type="range"', built)) == 2
    assert "One real hand" in built and "Without thinking" in built and "After 1,024 steps" in built


def test_every_suggestion_names_a_real_setting(built, results):
    sliders = results[0]
    asked = re.findall(r'data-training="(.*?)" data-steps="(.*?)" data-kind="(.*?)"', built)
    assert len(asked) == 3
    for training, steps, kind in asked:
        assert int(training) in sliders["training"] and int(steps) in sliders["steps"]
        assert kind in sliders["kinds"]


def test_a_sentence_that_is_no_longer_true_stops_the_page(results):
    sliders, hand, *rest = deepcopy(results)
    row = sliders["training"].index(sliders["begin"]["training"])
    sliders["kinds"]["simple"]["winner"][row][-1] = "close"
    with pytest.raises(ValueError, match="long thinking hurts at the start"):
        page.facts(sliders, hand, *rest)
    hand["views"]["1024"]["calling_is_worth"] = 3.0
    hand["views"]["0"]["believes"][-1] = 0.3
    with pytest.raises(ValueError, match="expects a bluff before thinking; .* look the same"):
        page.minds(hand)


def test_the_words_about_safe_thinking_are_checked(results):
    sliders, hand, *rest = deepcopy(results)
    assert page.least_safe_steps(sliders) == sorted(page.least_safe_steps(sliders))
    place = sliders["training"].index(page.STRONG)
    sliders["kinds"]["resolving"]["winner"][place] = ["thinker"] * len(sliders["steps"])
    with pytest.raises(ValueError, match="a better bot needs more safe steps; with that many"):
        page.facts(sliders, hand, *rest)


def test_the_price_is_the_most_hands_of_any_setting(results):
    sliders, hand, *rest = deepcopy(results)
    assert page.facts(sliders, hand, *rest)["price"].text == "3"
    rest[-1]["on_the_page"] = 6.2
    assert page.facts(sliders, hand, *rest)["price"].text == "7"


def test_the_words_about_too_few_steps_are_checked(results):
    sliders, hand, *rest = deepcopy(results)
    begin = sliders["begin"]["training"]
    assert page.helping_steps(sliders, begin, "simple") == [8, 16, 32]
    row = sliders["kinds"]["simple"]["winner"][sliders["training"].index(begin)]
    row[0] = "thinker"  # one step helps, two and four do not
    with pytest.raises(ValueError, match="in a row help; fewer hurt"):
        page.facts(sliders, hand, *rest)


def test_the_words_about_other_practice_are_checked(results):
    sliders, hand, calls, other, old, price = deepcopy(results)
    for turn in other["other_turns"]["sampled"].values():
        turn["many"]["centre"] = 0.9  # long thinking always helps
    for row in old["worth_every_move"].values():
        row["1024"]["centre"] = 0.9  # and always hurts in the other games
    with pytest.raises(ValueError, match="random hands the picture is mixed; in the two other"):
        page.facts(sliders, hand, calls, other, old, price)


def test_every_place_must_be_filled_and_every_part_used():
    assert page.fill("a [[one]]", {"one": "1"}) == "a 1"
    for parts in ({}, {"one": "1", "two": "2"}):
        with pytest.raises(ValueError, match="missing or never used"):
            page.fill("a [[one]]", parts)


@pytest.mark.parametrize(
    ("loss", "words"),
    [(0.4769, "48"), (2.77, "277"), (0.0995, "10"), (0.05, "5"), (0.000242, "0.024")],
)
def test_chips_are_written_like_on_the_page(loss, words):
    assert page.chips(loss) == words
