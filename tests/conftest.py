"""Fixtures shared by several test files."""

import pytest

from tests.repos import git


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-b", "main")
    return tmp_path


@pytest.fixture
def pushed_repo(repo, tmp_path_factory):
    """A repository with a remote to push to."""
    remote = tmp_path_factory.mktemp("remote")
    git(remote, "init", "--bare")
    git(repo, "remote", "add", "origin", str(remote))
    return repo
