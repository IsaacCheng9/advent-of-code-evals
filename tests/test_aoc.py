"""Tests for the aoc-bench helper script."""

import importlib.util
import json
import sys
import textwrap
from pathlib import Path
from types import ModuleType

import pytest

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

SLOW_SOLUTION = """
import time


def part_one(text: str) -> int:
    time.sleep(0.55)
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
        warmup=0,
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


def test_eval_defaults_warm_up_once_and_report_distribution(
    tmp_path: Path,
) -> None:
    script = write_script(tmp_path, CACHED_SOLUTION)
    log_path = tmp_path / "calls.log"
    input_path = tmp_path / "input.txt"
    input_path.write_text(str(log_path), encoding="utf-8")

    result = aoc.eval_script(
        script_path=script,
        input_path=input_path,
        part="both",
        runs=aoc.DEFAULT_EVAL_RUNS,
        timeout=60,
    )

    for key in ("part_1", "part_2"):
        part = result[key]
        assert part["runs"] == 20
        ci = part["ci95_ms"]
        assert isinstance(ci, list) and len(ci) == 2
        assert part["min_ms"] <= ci[0] <= part["runtime_ms"] <= ci[1]
        assert part["min_ms"] <= part["mean_ms"]
    # One warmup plus 20 timed runs, each against a fresh module.
    lines = log_path.read_text(encoding="utf-8").splitlines()
    assert lines == ["part_one:1"] * 21 + ["part_two:1"] * 21


def test_eval_omits_ci_below_six_runs(tmp_path: Path) -> None:
    script = write_script(tmp_path, PART_ONE_ONLY_SOLUTION)
    input_path = tmp_path / "input.txt"
    input_path.write_text("abcd\n", encoding="utf-8")

    result = aoc.eval_script(
        script_path=script,
        input_path=input_path,
        part="1",
        runs=3,
        timeout=30,
    )

    assert result["part_1"]["runs"] == 3
    assert result["part_1"]["ci95_ms"] is None


def test_eval_caps_runs_when_first_measured_run_is_slow(
    tmp_path: Path,
) -> None:
    script = write_script(tmp_path, SLOW_SOLUTION)
    input_path = tmp_path / "input.txt"
    input_path.write_text("abcd\n", encoding="utf-8")

    result = aoc.eval_script(
        script_path=script,
        input_path=input_path,
        part="1",
        runs=aoc.DEFAULT_EVAL_RUNS,
        timeout=30,
        warmup=0,
    )

    assert result["part_1"]["answer"] == "4"
    assert result["part_1"]["runs"] == 3
    assert result["part_1"]["ci95_ms"] is None


@pytest.mark.parametrize(
    ("n", "expected"),
    [(1, None), (5, None), (6, [0, 5]), (10, [1, 8]), (20, [5, 14])],
)
def test_median_ci95_uses_exact_order_statistics(
    n: int, expected: list[int] | None
) -> None:
    assert aoc.median_ci95([float(i) for i in range(n)]) == expected


@pytest.mark.parametrize(
    ("runs", "warmup"),
    [(0, 1), (-1, 1), (1, -1)],
)
def test_eval_rejects_invalid_runs_and_warmup(
    tmp_path: Path, runs: int, warmup: int
) -> None:
    script = write_script(tmp_path, PART_ONE_ONLY_SOLUTION)
    input_path = tmp_path / "input.txt"
    input_path.write_text("abcd\n", encoding="utf-8")

    with pytest.raises(SystemExit):
        aoc.eval_script(
            script_path=script,
            input_path=input_path,
            part="1",
            runs=runs,
            timeout=30,
            warmup=warmup,
        )


TWO_PART_SOLUTION = """
def part_one(text: str) -> int:
    return len(text.strip())


def part_two(text: str) -> int:
    return len(text.strip()) * 2
"""

PRESERVED_RUN_FIELDS = {
    "wall_seconds": 42.5,
    "attempts_part_1": 2,
    "attempts_part_2": 1,
    "notes": "Kept verbatim.",
}


def make_recorded_day(repo: Path, day: int) -> dict:
    """Create a day directory with stale results.json and solution scripts."""
    day_dir = aoc.day_dir_path(repo, 2026, day)
    script_dir = day_dir / "model_a" / "high"
    script_dir.mkdir(parents=True)
    (day_dir / "input.txt").write_text("abcd\n", encoding="utf-8")
    stale = {
        "runtime_ms": 999.0,
        "runs": 1,
        "correct": False,
        "answer": "stale",
    }
    phases = {}
    for phase in ("initial", "refactored"):
        (script_dir / f"{phase}.py").write_text(
            textwrap.dedent(TWO_PART_SOLUTION), encoding="utf-8"
        )
        phases[phase] = {
            "script": f"model_a/high/{phase}.py",
            "part_1": dict(stale),
            "part_2": dict(stale),
            "total_runtime_ms": 1998.0,
            **PRESERVED_RUN_FIELDS,
        }
    results = {
        "year": 2026,
        "day": day,
        "verified_answers": {"1": "4", "2": "8"},
        "wrong_submissions": {"1": ["3"], "2": []},
        "models": {"model_a": {"high": {"provider": "prov", **phases}}},
    }
    aoc.save_results(day_dir, results)
    return results


def read_results(repo: Path, day: int) -> dict:
    """Load results.json for a 2026 day from the fake repository."""
    path = aoc.day_dir_path(repo, 2026, day) / "results.json"
    return json.loads(path.read_text(encoding="utf-8"))


def assert_retimed(before: dict, after: dict) -> None:
    """Check fresh metrics were persisted and recorded metadata kept."""
    assert after["verified_answers"] == before["verified_answers"]
    assert after["wrong_submissions"] == before["wrong_submissions"]
    run_entry = after["models"]["model_a"]["high"]
    assert run_entry["provider"] == "prov"
    for phase in ("initial", "refactored"):
        entry = run_entry[phase]
        assert entry["script"] == f"model_a/high/{phase}.py"
        for field, value in PRESERVED_RUN_FIELDS.items():
            assert entry[field] == value
        for key, answer in (("part_1", "4"), ("part_2", "8")):
            part = entry[key]
            assert part["answer"] == answer
            assert part["correct"] is True
            assert part["runs"] == 6
            assert part["runtime_ms"] < 999.0
            assert part["min_ms"] <= part["mean_ms"]
            assert isinstance(part["ci95_ms"], list)
        assert entry["total_runtime_ms"] == round(
            entry["part_1"]["runtime_ms"] + entry["part_2"]["runtime_ms"], 4
        )


def test_retime_single_day_only_touches_that_day(tmp_path: Path) -> None:
    before_1 = make_recorded_day(tmp_path, 1)
    before_2 = make_recorded_day(tmp_path, 2)

    summary = aoc.retime_days(tmp_path, 2026, day=1, runs=6, warmup=0, timeout=30)

    assert [d["day"] for d in summary["days"]] == [1]
    assert_retimed(before_1, read_results(tmp_path, 1))
    assert read_results(tmp_path, 2) == before_2


def test_retime_whole_year_refreshes_every_phase(tmp_path: Path) -> None:
    before = {day: make_recorded_day(tmp_path, day) for day in (2, 1)}
    # Non-numeric and non-ASCII day directories must be skipped cleanly.
    for bogus in ("day_ab", "day_\u00b2\u00b3"):
        bogus_dir = tmp_path / "2026" / bogus
        bogus_dir.mkdir(parents=True)
        (bogus_dir / "results.json").write_text("{}", encoding="utf-8")

    summary = aoc.retime_days(tmp_path, 2026, runs=6, warmup=0, timeout=30)

    assert summary["year"] == 2026
    assert [d["day"] for d in summary["days"]] == [1, 2]
    for day_summary in summary["days"]:
        day = day_summary["day"]
        after = read_results(tmp_path, day)
        assert_retimed(before[day], after)
        run_entry = after["models"]["model_a"]["high"]
        assert day_summary["entries"] == [
            {
                "model": "model_a",
                "effort": "high",
                "phase": phase,
                "total_runtime_ms": run_entry[phase]["total_runtime_ms"],
                "part_1_correct": True,
                "part_2_correct": True,
            }
            for phase in ("initial", "refactored")
        ]


def test_retime_preserves_existing_entry_when_script_errors(tmp_path: Path) -> None:
    before = make_recorded_day(tmp_path, 1)
    broken = aoc.day_dir_path(tmp_path, 2026, 1) / "model_a" / "high" / "refactored.py"
    broken.write_text("raise RuntimeError('boom')\n", encoding="utf-8")

    summary = aoc.retime_days(tmp_path, 2026, day=1, runs=6, warmup=0, timeout=30)

    after = read_results(tmp_path, 1)
    # Initial succeeds and refreshes; refactored errors and keeps old entry.
    assert after["models"]["model_a"]["high"]["initial"]["part_1"]["runs"] == 6
    assert (
        after["models"]["model_a"]["high"]["refactored"]
        == before["models"]["model_a"]["high"]["refactored"]
    )
    entries = {e["phase"]: e for e in summary["days"][0]["entries"]}
    assert "error" not in entries["initial"]
    assert "boom" in entries["refactored"]["error"]
    assert entries["refactored"]["total_runtime_ms"] is None


@pytest.mark.parametrize("failure_kind", ["missing_key", "missing_file"])
def test_retime_validates_all_targets_before_mutating(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    failure_kind: str,
) -> None:
    before_1 = make_recorded_day(tmp_path, 1)
    before_2 = make_recorded_day(tmp_path, 2)
    day_2_dir = aoc.day_dir_path(tmp_path, 2026, 2)
    if failure_kind == "missing_key":
        del before_2["models"]["model_a"]["high"]["refactored"]["script"]
        aoc.save_results(day_2_dir, before_2)
    else:
        (day_2_dir / "model_a" / "high" / "refactored.py").unlink()

    with pytest.raises(SystemExit):
        aoc.retime_days(tmp_path, 2026, runs=6, warmup=0, timeout=30)

    payload = json.loads(capsys.readouterr().out)
    assert payload["error"] == "script_missing"
    # Day 1 must remain untouched because validation failed before writing.
    assert read_results(tmp_path, 1) == before_1


@pytest.mark.parametrize(
    ("runs", "warmup", "expected_error"),
    [(0, 1, "invalid_runs"), (6, -1, "invalid_warmup")],
)
def test_retime_invalid_counts_leave_results_untouched(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    runs: int,
    warmup: int,
    expected_error: str,
) -> None:
    before = make_recorded_day(tmp_path, 1)

    with pytest.raises(SystemExit):
        aoc.retime_days(tmp_path, 2026, day=1, runs=runs, warmup=warmup)

    payload = json.loads(capsys.readouterr().out)
    assert payload["error"] == expected_error
    assert read_results(tmp_path, 1) == before


@pytest.mark.parametrize("day", [1, None])
def test_retime_fails_cleanly_without_results(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    day: int | None,
) -> None:
    (tmp_path / "2026" / "day_01").mkdir(parents=True)

    with pytest.raises(SystemExit):
        aoc.retime_days(tmp_path, 2026, day=day)

    payload = json.loads(capsys.readouterr().out)
    assert payload["error"] == "results_missing"


@pytest.mark.parametrize(
    "argv",
    [
        ["eval", "--script", "s.py", "--input", "i.txt"],
        [
            "record",
            "--model",
            "m",
            "--effort",
            "high",
            "--phase",
            "initial",
            "--script",
            "s.py",
        ],
        ["retime", "--year", "2026"],
    ],
)
def test_parser_defaults_to_twenty_runs_and_one_warmup(argv: list[str]) -> None:
    args = aoc.build_parser().parse_args(argv)

    assert args.runs == 20
    assert args.warmup == 1
    assert args.timeout == 60


def test_parser_retime_defaults_to_every_day() -> None:
    args = aoc.build_parser().parse_args(["retime"])

    assert args.day is None
