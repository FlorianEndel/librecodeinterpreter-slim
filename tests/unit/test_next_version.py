"""Version bumps from Conventional Commits."""

import importlib.util
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location(
    "next_version", Path(__file__).parents[2] / "scripts" / "next_version.py"
)
next_version = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(next_version)
bump = next_version.bump


@pytest.mark.parametrize(
    "messages,expected",
    [
        ([], ""),
        (["docs: x", "chore(deps): y", "ci: z", "Merge pull request #1"], ""),
        (["fix(deps): update numpy"], "1.2.4"),
        (["fix: a", "feat: b"], "1.3.0"),
        (["feat(api)!: drop x"], "2.0.0"),
        (["fix: a\n\nBREAKING CHANGE: b"], "2.0.0"),
    ],
)
def test_bump(messages, expected):
    assert bump("1.2.3", messages) == expected


def test_force_patch_for_base_refresh():
    assert bump("1.2.3", ["docs: x"], force_patch=True) == "1.2.4"
    assert bump("1.2.3", ["feat: x"], force_patch=True) == "1.3.0"


def test_first_release():
    assert bump(None, []) == "1.0.0"
