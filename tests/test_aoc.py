"""Tests for the aoc-bench helper script."""

import importlib.util
import sys
import textwrap
from pathlib import Path
from types import ModuleType

AOC_PATH = (
    Path(__file__).resolve().parents[1]
    / ".agents"
    / "skills"
    / "aoc-bench"
    / "scripts"
    / "aoc.py"
)


def load_aoc() -> ModuleType:
    """Import aoc.py from the skill directory, which is not a package."""
    module_name = "aoc_bench_helper"
    spec = importlib.util.spec_from_file_location(module_name, AOC_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


aoc = load_aoc()

CACHED_SOLUTION = """
import time
from functools import cache
from pathlib import Path

CALLS = 0


@cache
def solve(text: str) -> int:
    time.sleep(0.01)
    return len(text)


def record(name: str, text: str) -> None:
    # Log the per-module call count so the test can detect reuse.
    global CALLS
    CALLS += 1
    with Path(text.strip()).open("a", encoding="utf-8") as log:
        log.write(f"{name}:{CALLS}\\n")


def part_one(text: str) -> int:
    record("part_one", text)
    return solve(text)


def part_two(text: str) -> int:
    record("part_two", text)
    return solve(text) * 2
"""

DATACLASS_SOLUTION = """
from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar


@dataclass(slots=True, frozen=True)
class Point:
    DIMENSIONS: ClassVar[int] = 2
    x: int
    y: int

    def shifted(self, other: Point) -> Point:
        return Point(self.x + other.x, self.y + other.y)


def part_one(text: str) -> int:
    p = Point(1, 2).shifted(Point(3, 4))
    return p.x + p.y + len(text.strip())


def part_two(text: str) -> str:
    p = Point(0, len(text.strip()))
    return f"{p!r}:{Point.__slots__}"
"""

PART_ONE_ONLY_SOLUTION = """
def part_one(text: str) -> int:
    return len(text.strip())
"""


def write_script(tmp_path: Path, source: str) -> Path:
    """Write a dedented solution script into the temporary directory."""
    script = tmp_path / "solution.py"
    script.write_text(textwrap.dedent(source), encoding="utf-8")
    return script


def test_eval_reloads_module_for_every_run_and_part(tmp_path: Path) -> None:
    script = write_script(tmp_path, CACHED_SOLUTION)
    log_path = tmp_path / "calls.log"
    input_path = tmp_path / "input.txt"
    # The input doubles as the log path so the solution can report calls.
    input_path.write_text(str(log_path), encoding="utf-8")

    result = aoc.eval_script(
        script_path=script,
        input_path=input_path,
        part="both",
        runs=3,
        timeout=30,
    )

    answer = len(str(log_path))
    assert result["part_1"]["answer"] == str(answer)
    assert result["part_2"]["answer"] == str(answer * 2)
    for key in ("part_1", "part_2"):
        assert result[key]["runs"] == 3
        # A warm @cache hit would report microseconds instead of ~10 ms.
        assert result[key]["runtime_ms"] >= 9.0
    # Every call sees a fresh module, so the per-module counter is always 1.
    lines = log_path.read_text(encoding="utf-8").splitlines()
    assert lines == ["part_one:1"] * 3 + ["part_two:1"] * 3


def test_eval_supports_slotted_dataclass_with_future_annotations(
    tmp_path: Path,
) -> None:
    script = write_script(tmp_path, DATACLASS_SOLUTION)
    input_path = tmp_path / "input.txt"
    input_path.write_text("abc\n", encoding="utf-8")

    result = aoc.eval_script(
        script_path=script,
        input_path=input_path,
        part="both",
        runs=3,
        timeout=30,
        expected_1="13",
        expected_2="Point(x=0, y=3):('x', 'y')",
    )

    assert "error" not in result
    assert result["part_1"]["correct"] is True
    assert result["part_2"]["correct"] is True
    assert result["part_1"]["runs"] == 3
    assert result["part_2"]["runs"] == 3


def test_eval_reports_missing_part_two_without_losing_part_one(
    tmp_path: Path,
) -> None:
    script = write_script(tmp_path, PART_ONE_ONLY_SOLUTION)
    input_path = tmp_path / "input.txt"
    input_path.write_text("abcd\n", encoding="utf-8")

    result = aoc.eval_script(
        script_path=script,
        input_path=input_path,
        part="both",
        runs=3,
        timeout=30,
        expected_1="4",
    )

    assert result["part_1"]["answer"] == "4"
    assert result["part_1"]["correct"] is True
    assert result["part_1"]["runs"] == 3
    assert result["part_2"] == {"error": "Missing function part_two"}
    assert result["total_runtime_ms"] == result["part_1"]["runtime_ms"]
