"""Checks that every version of the fast solver gets its own name."""

import pytest

from overthink import build, fast


def test_the_name_changes_with_the_code_and_the_compiler(tmp_path):
    code = tmp_path / "a.cpp"
    code.write_text("int one() { return 1; }")
    before = build.name_of([code], "clang 1")
    assert build.name_of([code], "clang 1") == before
    assert build.name_of([code], "clang 2") != before
    code.write_text("int one() { return 2; }")
    assert build.name_of([code], "clang 1") != before


def test_the_loaded_solver_is_made_from_this_code():
    assert fast.built_version() == build.solver_version()
    assert build.build().exists()


def test_a_failing_command_says_why():
    with pytest.raises(build.BuildError, match="no such file|failed"):
        build._run(build.COMPILER, "missing.cpp")
