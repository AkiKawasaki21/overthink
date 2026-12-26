"""Every check of STOP 3 must fail when its rule is broken."""

import json
import subprocess
from datetime import UTC, datetime

import pytest

from overthink import stop_3
from overthink.new_decks import STARTED
from tests.repos import commit, git

ANSWERS = {"answers": {"1": {"once": {"answer": "no"}}, "6": {"once": {"answer": "yes"}}}}
GIVEN = {"1": {"once": "no"}, "6": {"once": "yes"}}


def head(repo):
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def approved(tmp_path):
    """A repository as STOP 2 left it."""
    git(tmp_path, "init", "-b", "main")
    commit(tmp_path, "PREDICTION.md", "124 passes")
    commit(tmp_path, "solver/leduc.h", "int main")
    commit(tmp_path, "results/runs/leduc-20/full-simple.json", "{}")
    commit(tmp_path, "results/solver_checks.json", "[]")
    commit(tmp_path, "results/answers.json", json.dumps(ANSWERS))
    commit(tmp_path, "results/answers.md", "# Answers\n\n| 6 | yes |\n")
    git(tmp_path, "tag", stop_3.BEFORE)
    return tmp_path


def test_a_check_that_breaks_is_a_check_that_fails():
    def broken():
        raise KeyError("no such file")

    found = stop_3.guarded("Something", broken)
    assert not found.passed and "KeyError" in found.detail
    assert stop_3.guarded("Something", lambda: (True, "fine")) == ("Something", True, "fine")


@pytest.mark.parametrize(
    "name", ["PREDICTION.md", "solver/leduc.h", "results/runs/leduc-20/full-simple.json"]
)
def test_what_stop_2_rests_on_may_not_change(approved, name):
    assert stop_3.nothing_touched(approved)[0]
    (approved / name).write_text("changed")
    assert not stop_3.nothing_touched(approved)[0]
    commit(approved, name, "changed")
    assert not stop_3.nothing_touched(approved)[0]


def test_a_new_file_among_the_raw_results_is_seen(approved):
    (approved / "results" / "runs" / "extra.json").write_text("{}")
    assert not stop_3.nothing_touched(approved)[0]


def test_the_answers_must_be_the_approved_ones(approved):
    assert stop_3.same_answers(approved, GIVEN)[0]
    assert not stop_3.same_answers(approved, {**GIVEN, "6": {"once": "no"}})[0]
    changed = {"answers": {**ANSWERS["answers"], "1": {"once": {"answer": "yes"}}}}
    commit(approved, "results/answers.json", json.dumps(changed))
    assert not stop_3.same_answers(approved, GIVEN)[0]


def test_reports_may_grow_but_not_lose_a_line(approved):
    path = approved / "results" / "answers.md"
    path.write_text(path.read_text() + "\nA note.\n")
    assert stop_3.reports_only_grew(approved)[0]
    path.write_text("# Answers\n\n| 6 | no |\n")
    passed, detail = stop_3.reports_only_grew(approved)
    assert not passed and "| 6 | yes |" in detail


def test_old_lines_may_not_be_hidden_in_a_comment(approved):
    path = approved / "results" / "answers.md"
    path.write_text(f"# Better answers\n\n<!--\n{path.read_text()}-->\n")
    assert not stop_3.reports_only_grew(approved)[0]


def test_every_copy_of_a_line_counts_and_so_does_the_order():
    old = ["a", "same", "b", "same"]
    assert stop_3.lost_line(old, ["new", "a", "same", "b", "new", "same"]) is None
    assert stop_3.lost_line(old, ["a", "same", "b"]) == "same"
    assert stop_3.lost_line(old, ["b", "same", "a", "same"]) == "b"


@pytest.fixture
def guessed(approved):
    """The guesses and their rules, then the first new deck."""
    for name in (*stop_3.RULES, *stop_3.MORE_RULES):
        commit(approved, name, f"rule {name}")
    pushed = head(approved)
    start = {"guesses_on_github_in": pushed, "first_run_began": "2026-12-26T10:10:04+00:00"}
    commit(approved, str(STARTED), json.dumps(start))
    return approved, pushed


def record(commit_name, time="2026-12-26T10:09:54Z"):
    return [
        {"after": "another", "timestamp": "2026-12-26T09:00:00Z"},
        {"after": commit_name, "timestamp": time},
        {"after": commit_name, "timestamp": "2026-12-27T09:00:00Z"},
    ]


def test_guesses_that_came_first_pass(guessed):
    repo, pushed = guessed
    passed, detail = stop_3.guesses_came_first(repo, record(pushed))
    assert passed and "10:09:54" in detail and "10:10:04" in detail


def test_guesses_that_github_got_too_late_fail(guessed):
    repo, pushed = guessed
    late = record(pushed, "2026-12-26T10:10:05Z")
    assert not stop_3.guesses_came_first(repo, late)[0]
    with pytest.raises(ValueError, match="no push"):
        stop_3.guesses_came_first(repo, record("something else"))


@pytest.mark.parametrize("name", [stop_3.RULES[0], stop_3.RULES[2], *stop_3.MORE_RULES])
def test_a_rule_that_changed_after_the_start_fails(guessed, name):
    repo, pushed = guessed
    (repo / name).write_text("easier")
    passed, detail = stop_3.guesses_came_first(repo, record(pushed))
    assert not passed and name in detail


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("results/new_decks/runs/leduc-14/full-simple.json", "{}"),
        ("results/more_starts/leduc-19.json", "{}"),
        ("results/last_call.json", '{"ratios": {"leduc-17": 1}}'),
    ],
)
def test_a_result_that_was_committed_before_the_guesses_fails(approved, name, content):
    commit(approved, name, content)
    git(approved, "rm", name)  # taking it away again does not help
    git(approved, "commit", "-m", "hide it")
    for name in (*stop_3.RULES, *stop_3.MORE_RULES):
        commit(approved, name, f"rule {name}")
    start = {
        "guesses_on_github_in": head(approved),
        "first_run_began": "2026-12-26T10:10:04+00:00",
    }
    commit(approved, str(STARTED), json.dumps(start))
    passed, detail = stop_3.guesses_came_first(approved, record(start["guesses_on_github_in"]))
    assert not passed and "before the guesses" in detail


def test_the_time_of_a_push_is_its_first():
    assert stop_3.pushed_at(record("abc"), "abc") == datetime(2026, 12, 26, 10, 9, 54, tzinfo=UTC)


SETUP = {"solver": "v1", "thinking": "simple", "budget": 1024}


def deck(folder, game="leduc-9", first=0.1, **changes):
    content = {
        **SETUP,
        "game": game,
        "seeds": [1, 2],
        "levels": [1, 2],
        "loss_trained": [[first, 0.2], [0.3, 0.4]],
        "loss_thinking": [[0.1, 0.2], [0.3, 0.4]],
        **changes,
    }
    path = folder / f"{game}.json"
    path.write_text(json.dumps(content))
    return {game: path}


@pytest.mark.parametrize(
    "change",
    [
        {"seeds": [1, 3]},
        {"solver": "v2"},
        {"budget": 512},
        {"loss_trained": [[0.1, 0.2]]},
        {"loss_thinking": [[], []]},
        {"loss_thinking": [[0.1, 0.2], [0.3, None]]},
        {"loss_thinking": [[0.1, 0.2], [0.3, -0.4]]},
    ],
)
def test_every_new_start_must_be_there(tmp_path, change):
    assert stop_3.starts_complete(deck(tmp_path), (1, 2), SETUP)[0]
    assert not stop_3.starts_complete(deck(tmp_path, **change), (1, 2), SETUP)[0]


def test_one_deck_may_not_stand_in_for_another(tmp_path):
    first, second = deck(tmp_path), deck(tmp_path, "leduc-8", first=0.11)
    assert stop_3.starts_complete({**first, **second}, (1, 2), SETUP)[0]
    copied = deck(tmp_path, "leduc-8")
    assert not stop_3.starts_complete({**first, **copied}, (1, 2), SETUP)[0]
    assert not stop_3.starts_complete({"leduc-8": first["leduc-9"]}, (1, 2), SETUP)[0]


def test_digits_typed_into_the_paper_are_found():
    fine = """// 14 decks, only a comment
    Worth #n("few-worth") times in @fig-rate2 @burch2014 <sec-1>. #rows("table-2")
    See https://example.org // 7 more"""
    assert stop_3.typed_digits(fine) == []
    assert stop_3.typed_digits("Worth 1.32 times") == ["1.32"]
    assert stop_3.typed_digits('#n("few") of 14') == ["14"]


def test_the_introduction_may_only_hold_bullet_points():
    good = "// for the author\n\n- *One.* A point\n  that goes on.\n- Two.\n"
    assert stop_3.only_bullet_points(good) == (True, "2 bullet points and nothing else")
    for bad in (
        good + "We study poker.\n",
        good + "\n  We study poker, and the line starts with spaces.\n",
        "// nothing\n",
        "  text without a point\n- One.\n",
    ):
        assert not stop_3.only_bullet_points(bad)[0], bad


def test_a_section_ends_where_the_next_one_begins():
    source = (
        '= Introduction\n\n#include "introduction.typ"\n\n= Setup <sec>\n\nText.\n== Part\nMore.\n'
    )
    assert stop_3.section(source, "Introduction") == '#include "introduction.typ"'
    assert stop_3.section(source, "Setup") == "Text.\n== Part\nMore."
    with pytest.raises(ValueError, match="no section"):
        stop_3.section(source, "Results")


PRINTED = """We use 20 games [3], [14]. It is worth 1.32 times (Figure 2, Section 4.1).
4.1 Safe solves grow with training
"""
SOURCES = "References\n[1] A. Author, 2017, pp. 602-608."
HEADINGS = ["Safe solves grow with training"]


def test_printed_numbers_must_be_known():
    pages = [PRINTED + "1", SOURCES + "\n2"]
    assert stop_3.unknown_numbers(pages, HEADINGS, ["20", "1.16 to 1.32"]) == []
    assert stop_3.unknown_numbers(pages, HEADINGS, ["20"]) == ["1.32"]
    longer = [PRINTED.replace("1.32", "1,024") + "1", SOURCES + "\n2"]
    assert stop_3.unknown_numbers(longer, HEADINGS, ["20", "1,024"]) == []


def test_only_real_headings_and_page_numbers_are_left_out():
    pages = [PRINTED + "57 Percent of all bots lost.\n1", SOURCES + "\n2"]
    assert stop_3.unknown_numbers(pages, HEADINGS, ["20", "1.32"]) == ["57"]
    wrong_page = [PRINTED + "7", SOURCES + "\n2"]
    assert stop_3.unknown_numbers(wrong_page, HEADINGS, ["20", "1.32"]) == ["7"]


def test_headings_are_read_without_their_labels():
    source = "= Setup <sec-setup>\n\nA = 3.\n\n== Safe solves grow with training\n"
    assert stop_3.headings_in(source) == ["Setup", "Safe solves grow with training"]


def test_cited_works_are_found_by_their_whole_name():
    assert stop_3.cited(
        "as @brown2017 and @brown20 show", ["brown2017", "brown2020", "brown20"]
    ) == {
        "brown2017",
        "brown20",
    }


@pytest.mark.parametrize(
    "words",
    [
        '<script src="https://example.org/a.js"></script>',
        '<link rel="stylesheet" href="a.css">',
        "<style>b { background: url(a.png) }</style>",
        "<script>fetch('data.json')</script>",
        '<img src="a.png">',
        '<a href="//example.org">there</a>',
        "<style>@import 'a.css'</style>",
        "<script>open('wss://example.org')</script>",
        "<p>Go to http://example.org</p>",
        '<IMG SRC="a.png">',
        '<script>window.location.href = "x?d=1"</script>',
        '<meta http-equiv="refresh" content="0;x.html">',
        '<form action="x"></form>',
    ],
)
def test_everything_that_could_open_a_connection_is_found(words):
    assert stop_3.connections(f"<p>Text</p>{words}")


def test_a_page_that_stays_at_home_passes():
    page = '<svg xmlns="http://www.w3.org/2000/svg"></svg><a href="../paper/paper.pdf">PDF</a>'
    code = "<style>a{grid-template-rows:auto}</style><script>const a = 1; // a note</script>"
    assert stop_3.connections(page + code) == []


def test_visible_words_leave_out_code_and_drawings():
    page = (
        '<title>T 1</title><style>b{top:2px}</style><p aria-label="5 aces">Up to <b>3</b></p>'
        "<script>4</script>"
    )
    assert stop_3.numbers_in(stop_3.visible_words(page)) == {"1", "3", "5"}


def test_numbers_typed_into_code_are_found():
    fine = 'const HANDS = 100; box("0 0 26 8"); say(`${HANDS} hands`); ns("http://www.w3.org/2000/svg")'
    assert stop_3.words_in_code(fine) == []
    assert stop_3.words_in_code("say('it wins 73 chips')") == ["it wins 73 chips"]
    assert stop_3.words_in_code("say(`lost ${n} of 99 hands`)") == ["lost  of 99 hands"]
    assert stop_3.words_in_code('b::after { content: "over 9 decks" }') == ["over 9 decks"]


def test_comments_are_not_part_of_the_text():
    source = "One. // two\nhttps://a.example three /* four\n\nfive */ six"
    assert stop_3.without_comments(source).split() == ["One.", "https://a.example", "three", "six"]


def test_words_must_stand_together():
    near = "It is 109 (94.7 to 126), close to a\ncoin toss."
    assert stop_3.stand_together(near, ["109 (94.7 to 126)", "coin toss"])
    assert not stop_3.stand_together(near, ["109 (94.7 to 126)", "6 of the 8"])
    far = near + " word" * stop_3.TOGETHER + " 6 of the 8"
    assert not stop_3.stand_together(far, ["coin toss", "6 of the 8"])


RUNS = {"runs": {"3": [1.0, 2.0]}}


@pytest.fixture
def kept(tmp_path):
    """A repository with raw values, as the runs of stage 7 left them."""
    git(tmp_path, "init", "-b", "main")
    commit(tmp_path, "results/bluffs.json", json.dumps({"decks": [{"ranks": 3, "same": [1.0]}]}))
    git(tmp_path, "tag", stop_3.BEFORE)
    commit(tmp_path, "results/why_early.json", json.dumps({"decks": [{"ranks": 14, "same": [2]}]}))
    commit(tmp_path, "results/last_call.json", json.dumps(RUNS))
    commit(tmp_path, "results/last_call_control.json", json.dumps(RUNS))
    commit(tmp_path, "results/last_call_strengths.json", json.dumps(RUNS))
    commit(tmp_path, "results/in_step.json", json.dumps(RUNS))
    commit(tmp_path, "results/more_starts/leduc-10.json", "{}")
    commit(tmp_path, "results/new_decks/runs/leduc-14/full-simple.json", "{}")
    return tmp_path


def test_more_decks_and_other_words_around_the_raw_values_are_fine(kept):
    more = {"solver": "a", "runs": {**RUNS["runs"], "4": [3.0]}}
    commit(kept, "results/last_call.json", json.dumps(more))
    commit(kept, "results/more_starts/leduc-13.json", "{}")
    assert stop_3.raw_never_edited(kept) == (
        True,
        "3 files and 6 parts, none changed since its run",
    )


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("results/last_call.json", {"runs": {"3": [1.0, 2.5]}}),
        ("results/last_call_control.json", {"runs": {"4": [1.0, 2.0]}}),  # a deck is gone
        ("results/last_call_strengths.json", {"runs": {"3": [1.0, 2.5]}}),
        ("results/in_step.json", {"runs": {"3": [1.0, 2.5]}}),
        ("results/bluffs.json", {"decks": [{"ranks": 3, "same": [1.5]}]}),
        ("results/why_early.json", {"decks": [{"ranks": 14, "same": [2.5]}]}),
        ("results/more_starts/leduc-10.json", {"a": 1}),
        ("results/new_decks/runs/leduc-14/full-simple.json", {"a": 1}),
    ],
)
def test_a_raw_value_that_was_edited_is_seen(kept, name, content):
    before = (kept / name).read_text()
    (kept / name).write_text(json.dumps(content))
    assert not stop_3.raw_never_edited(kept)[0]  # not even committed
    commit(kept, name, json.dumps(content))
    assert not stop_3.raw_never_edited(kept)[0]
    commit(kept, name, before)  # taking it back leaves a trace
    assert not stop_3.raw_never_edited(kept)[0]


def test_raw_values_must_be_committed(kept):
    git(kept, "rm", "-q", "results/why_early.json")
    git(kept, "commit", "-m", "m")
    with pytest.raises(RuntimeError, match="why_early"):
        stop_3.raw_never_edited(kept)
