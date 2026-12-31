"""Shared fixtures for the test suite."""

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def puzzle_input(request: pytest.FixtureRequest) -> str:
    """Return the real input for the requesting module's day.

    Advent of Code asks people not to republish puzzle inputs, so they are
    git-ignored and absent from a fresh clone. Skip the test in that case.
    """
    day = request.module.get_spec().day
    path = REPO_ROOT / "2026" / f"day_{day:02d}" / "input.txt"
    if not path.is_file():
        pytest.skip(f"Day {day} puzzle input is not available")
    return path.read_text(encoding="utf-8")
