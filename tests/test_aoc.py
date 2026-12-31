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


PHASES = ("initial", "refactored", "refactored_2", "refactored_3")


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
    for phase in PHASES:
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
    for phase in PHASES:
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
            for phase in PHASES
        ]


def test_retime_skips_absent_optional_and_unknown_phases(tmp_path: Path) -> None:
    before = make_recorded_day(tmp_path, 1)
    run_entry = before["models"]["model_a"]["high"]
    del run_entry["refactored_2"], run_entry["refactored_3"]
    run_entry["custom_phase"] = {"script": "model_a/high/custom_phase.py"}
    aoc.save_results(aoc.day_dir_path(tmp_path, 2026, 1), before)

    summary = aoc.retime_days(tmp_path, 2026, day=1, runs=6, warmup=0, timeout=30)

    after = read_results(tmp_path, 1)["models"]["model_a"]["high"]
    assert [e["phase"] for e in summary["days"][0]["entries"]] == [
        "initial",
        "refactored",
    ]
    assert after["custom_phase"] == run_entry["custom_phase"]
    assert set(after) == {"provider", "initial", "refactored", "custom_phase"}


def test_record_adds_repeat_beside_existing_refactor(tmp_path: Path) -> None:
    before = make_recorded_day(tmp_path, 1)["models"]["model_a"]["high"]
    day_dir = aoc.day_dir_path(tmp_path, 2026, 1)

    aoc.record_phase(
        tmp_path,
        2026,
        1,
        "model_a",
        "high",
        "refactored_2",
        day_dir / "model_a" / "high" / "refactored_2.py",
        runs=6,
        timeout=30,
        wall_seconds=12.0,
    )

    after = read_results(tmp_path, 1)["models"]["model_a"]["high"]
    assert after["refactored"] == before["refactored"]
    assert after["refactored_2"]["script"] == "model_a/high/refactored_2.py"
    assert after["refactored_2"]["part_2"]["correct"] is True
    assert after["refactored_2"]["wall_seconds"] == 12.0


def test_record_rejects_repeat_without_original_refactor(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    before = make_recorded_day(tmp_path, 1)
    script = aoc.day_dir_path(tmp_path, 2026, 1) / "model_a/high/refactored_2.py"

    with pytest.raises(SystemExit):
        aoc.record_phase(
            tmp_path,
            2026,
            1,
            "model_b",
            "high",
            "refactored_2",
            script,
            runs=6,
            timeout=30,
        )

    assert json.loads(capsys.readouterr().out)["error"] == "baseline_missing"
    assert read_results(tmp_path, 1) == before


def test_record_adds_swap_beside_existing_refactor(tmp_path: Path) -> None:
    day_data = make_recorded_day(tmp_path, 1)
    day_data["models"]["model-b"] = {
        "high": {
            "provider": "prov_b",
            "initial": {"script": "model_b/high/initial.py"},
        }
    }
    aoc.save_results(aoc.day_dir_path(tmp_path, 2026, 1), day_data)

    day_dir = aoc.day_dir_path(tmp_path, 2026, 1)
    swap_script = day_dir / "model_a" / "high" / "refactored_from_model_b.py"
    swap_script.write_text(textwrap.dedent(TWO_PART_SOLUTION), encoding="utf-8")

    aoc.record_phase(
        tmp_path,
        2026,
        1,
        "model_a",
        "high",
        "refactored_from_model_b",
        swap_script,
        runs=6,
        timeout=30,
        wall_seconds=15.0,
    )

    after = read_results(tmp_path, 1)["models"]["model_a"]["high"]
    assert after["refactored"] == day_data["models"]["model_a"]["high"]["refactored"]
    assert (
        after["refactored_from_model_b"]["script"]
        == "model_a/high/refactored_from_model_b.py"
    )
    assert after["refactored_from_model_b"]["part_2"]["correct"] is True
    assert after["refactored_from_model_b"]["wall_seconds"] == 15.0


@pytest.mark.parametrize(
    ("model", "phase", "expected_error"),
    [
        ("model_a", "refactored_from_BAD", "invalid_phase"),
        ("model_a", "refactored_from_", "invalid_phase"),
        ("model_a", "refactored_from_model_a", "invalid_swap"),
        ("model_b", "refactored_from_model_a", "baseline_missing"),
        ("model_a", "refactored_from_missing_model", "source_missing"),
    ],
)
def test_record_rejects_invalid_swap_phases(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    model: str,
    phase: str,
    expected_error: str,
) -> None:
    before = make_recorded_day(tmp_path, 1)
    script = aoc.day_dir_path(tmp_path, 2026, 1) / "model_a/high/refactored.py"

    with pytest.raises(SystemExit):
        aoc.record_phase(
            tmp_path,
            2026,
            1,
            model,
            "high",
            phase,
            script,
            runs=6,
            timeout=30,
        )

    assert json.loads(capsys.readouterr().out)["error"] == expected_error
    assert read_results(tmp_path, 1) == before


def test_retime_refreshes_recorded_swap_phases(tmp_path: Path) -> None:
    day_data = make_recorded_day(tmp_path, 1)
    day_dir = aoc.day_dir_path(tmp_path, 2026, 1)
    swap_script = day_dir / "model_a" / "high" / "refactored_from_model_b.py"
    swap_script.write_text(textwrap.dedent(TWO_PART_SOLUTION), encoding="utf-8")
    day_data["models"]["model_a"]["high"]["refactored_from_model_b"] = {
        "script": "model_a/high/refactored_from_model_b.py",
        "part_1": {"runtime_ms": 999.0, "runs": 1, "answer": "stale"},
        "part_2": {"runtime_ms": 999.0, "runs": 1, "answer": "stale"},
        "total_runtime_ms": 1998.0,
        "lines": 999,
        "non_empty_lines": 999,
        "ruff_issues": 99,
        **PRESERVED_RUN_FIELDS,
    }
    day_data["models"]["model_a"]["high"]["custom_phase"] = {
        "script": "model_a/high/custom_phase.py"
    }
    aoc.save_results(day_dir, day_data)

    summary = aoc.retime_days(tmp_path, 2026, day=1, runs=6, warmup=0, timeout=30)

    after = read_results(tmp_path, 1)["models"]["model_a"]["high"]
    assert [e["phase"] for e in summary["days"][0]["entries"]] == [
        *PHASES,
        "refactored_from_model_b",
    ]
    swapped = after["refactored_from_model_b"]
    assert swapped["part_1"]["runs"] == 6
    assert swapped["part_1"]["correct"] is True
    assert swapped["notes"] == PRESERVED_RUN_FIELDS["notes"]
    assert after["custom_phase"] == {"script": "model_a/high/custom_phase.py"}


@pytest.mark.parametrize("phase", ["maintainable", "maintainable_guarded"])
def test_record_and_retime_ablation_phases(tmp_path: Path, phase: str) -> None:
    day_data = make_recorded_day(tmp_path, 1)
    day_dir = aoc.day_dir_path(tmp_path, 2026, 1)
    ablation_script = day_dir / "model_a" / "high" / f"{phase}.py"
    ablation_script.write_text(textwrap.dedent(TWO_PART_SOLUTION), encoding="utf-8")

    aoc.record_phase(
        tmp_path,
        2026,
        1,
        "model_a",
        "high",
        phase,
        ablation_script,
        runs=6,
        timeout=30,
        wall_seconds=12.5,
        notes="test note",
    )

    after_record = read_results(tmp_path, 1)["models"]["model_a"]["high"]
    assert (
        after_record["refactored"]
        == day_data["models"]["model_a"]["high"]["refactored"]
    )
    assert after_record[phase]["script"] == f"model_a/high/{phase}.py"
    assert after_record[phase]["part_1"]["correct"] is True
    assert after_record[phase]["part_2"]["correct"] is True
    assert after_record[phase]["wall_seconds"] == 12.5
    assert after_record[phase]["notes"] == "test note"

    # Mutate timing to confirm retime refreshes the ablation entry and preserves metadata.
    stored = read_results(tmp_path, 1)
    stored["models"]["model_a"]["high"][phase]["part_1"]["runs"] = 1
    aoc.save_results(day_dir, stored)

    summary = aoc.retime_days(tmp_path, 2026, day=1, runs=6, warmup=0, timeout=30)
    assert [e["phase"] for e in summary["days"][0]["entries"]] == [*PHASES, phase]
    refreshed = read_results(tmp_path, 1)["models"]["model_a"]["high"][phase]
    assert refreshed["part_1"]["runs"] == 6
    assert refreshed["wall_seconds"] == 12.5
    assert refreshed["notes"] == "test note"


def test_record_rejects_ablation_without_initial(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    before = make_recorded_day(tmp_path, 1)
    script = aoc.day_dir_path(tmp_path, 2026, 1) / "model_a/high/initial.py"

    with pytest.raises(SystemExit):
        aoc.record_phase(
            tmp_path,
            2026,
            1,
            "missing_model",
            "high",
            "maintainable_guarded",
            script,
            runs=6,
            timeout=30,
        )

    assert json.loads(capsys.readouterr().out)["error"] == "baseline_missing"
    assert read_results(tmp_path, 1) == before


@pytest.mark.parametrize(
    "phase",
    ["refactored_from_gpt_6_3_astra", "maintainable", "maintainable_guarded"],
)
def test_record_cli_phase_validation(phase: str) -> None:
    parser = aoc.build_parser()
    parsed = parser.parse_args(
        [
            "record",
            "--model",
            "gemini-4-neon",
            "--effort",
            "high",
            "--phase",
            phase,
            "--script",
            "foo.py",
        ]
    )
    assert parsed.phase == phase

    with pytest.raises(SystemExit):
        parser.parse_args(
            [
                "record",
                "--model",
                "gemini-4-neon",
                "--effort",
                "high",
                "--phase",
                "refactored_from_BAD!",
                "--script",
                "foo.py",
            ]
        )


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


def _make_summary_entry(
    *,
    runtime_ms: float,
    lines: int,
    wall_seconds: float,
    correct: bool = True,
    attempts_p1: int = 1,
    attempts_p2: int = 1,
    ci_half: float | None = None,
) -> dict:
    """Build a minimal recorded phase entry for summary tests."""
    half = round(runtime_ms / 2, 4)
    part_1: dict = {"answer": "1", "runtime_ms": half, "runs": 20, "correct": correct}
    part_2: dict = {"answer": "2", "runtime_ms": half, "runs": 20, "correct": correct}
    if ci_half is not None:
        part_ci = [round(half - ci_half / 2, 4), round(half + ci_half / 2, 4)]
        part_1["ci95_ms"] = part_ci
        part_2["ci95_ms"] = list(part_ci)
    return {
        "script": "model/effort/phase.py",
        "part_1": part_1,
        "part_2": part_2,
        "total_runtime_ms": runtime_ms,
        "lines": lines,
        "ruff_issues": 0,
        "wall_seconds": wall_seconds,
        "attempts_part_1": attempts_p1,
        "attempts_part_2": attempts_p2,
    }


def _write_summary_day(repo: Path, day: int, models: dict) -> None:
    """Persist a synthetic results.json for a 2026 day."""
    day_dir = aoc.day_dir_path(repo, 2026, day)
    day_dir.mkdir(parents=True, exist_ok=True)
    aoc.save_results(
        day_dir,
        {
            "year": 2026,
            "day": day,
            "verified_answers": {"1": "1", "2": "2"},
            "wrong_submissions": {"1": [], "2": []},
            "models": models,
        },
    )


def test_render_year_summary_ranks_by_geomean_and_details_hide_attempts(
    tmp_path: Path,
) -> None:
    _write_summary_day(
        tmp_path,
        1,
        {
            "claude-opus-5-5": {
                "high": {
                    "initial": _make_summary_entry(
                        runtime_ms=4.0, lines=50, wall_seconds=30.0
                    ),
                    "refactored": _make_summary_entry(
                        runtime_ms=1.0, lines=45, wall_seconds=30.0
                    ),
                }
            },
            "gemini-4-neon": {
                "medium": {
                    "initial": _make_summary_entry(
                        runtime_ms=2.0, lines=80, wall_seconds=90.0
                    ),
                    "refactored": _make_summary_entry(
                        runtime_ms=8.0, lines=100, wall_seconds=60.0
                    ),
                }
            },
        },
    )
    _write_summary_day(
        tmp_path,
        2,
        {
            "claude-opus-5-5": {
                "high": {
                    "initial": _make_summary_entry(
                        runtime_ms=9.0, lines=60, wall_seconds=30.0
                    ),
                    "refactored": _make_summary_entry(
                        runtime_ms=4.0, lines=55, wall_seconds=30.0
                    ),
                }
            },
            "gemini-4-neon": {
                "medium": {
                    "initial": _make_summary_entry(
                        runtime_ms=1.0, lines=70, wall_seconds=30.0
                    ),
                    "refactored": _make_summary_entry(
                        runtime_ms=0.02, lines=90, wall_seconds=30.0
                    ),
                }
            },
        },
    )

    markdown, day_count, config_count = aoc.render_year_summary(tmp_path, 2026)
    details = aoc.render_year_details(tmp_path, 2026)

    assert day_count == 2
    assert config_count == 2
    # Opus geomean = sqrt(1 * 4) = 2.00 ms and sum = 5.00 ms.
    opus_row = (
        "| Claude Opus 5.5 | `high` | 4/4 | 2.00 ms | 5.00 ms | 100 | 1.0m | 1.0m |"
    )
    # Gemini geomean = sqrt(8 * 0.02) = 0.40 ms and sum = 8.02 ms.
    gemini_row = (
        "| Gemini 4 Neon | `medium` | 4/4 | 0.40 ms | 8.02 ms | 190 | 2.0m | 1.5m |"
    )
    # Gemini ranks first on geomean despite its larger sum and later model ID.
    assert f"{gemini_row}\n{opus_row}\n" in markdown
    assert "(2026/README.md)" in markdown
    # Matrix bolds the fastest verified run on each day.
    assert "| 01 | **1.00 ms** | 8.00 ms |" in details
    assert "| 02 | 4.00 ms | **0.020 ms** |" in details
    # Attempts column is omitted when every run passed on the first attempt.
    assert "Attempts (P1/P2)" not in details
    assert "| Ref Bounds (ms) |" in details


def test_render_year_details_bolds_overlapping_ci_and_formats_bounds(
    tmp_path: Path,
) -> None:
    _write_summary_day(
        tmp_path,
        1,
        {
            "claude-opus-5-5": {
                "high": {
                    "initial": _make_summary_entry(
                        runtime_ms=0.25, lines=50, wall_seconds=30.0
                    ),
                    "refactored": _make_summary_entry(
                        runtime_ms=0.180, lines=48, wall_seconds=30.0, ci_half=0.008
                    ),
                },
                "xhigh": {
                    "initial": _make_summary_entry(
                        runtime_ms=0.25, lines=50, wall_seconds=30.0
                    ),
                    "refactored": _make_summary_entry(
                        runtime_ms=0.200, lines=48, wall_seconds=30.0, ci_half=0.004
                    ),
                },
            },
            "gemini-4-neon": {
                "high": {
                    "initial": _make_summary_entry(
                        runtime_ms=0.25, lines=50, wall_seconds=30.0
                    ),
                    "refactored": _make_summary_entry(
                        runtime_ms=0.174, lines=48, wall_seconds=30.0, ci_half=0.010
                    ),
                }
            },
        },
    )

    details = aoc.render_year_details(tmp_path, 2026)

    # Gemini high ([0.164, 0.184]) overlaps Opus high ([0.172, 0.188]),
    # while Opus xhigh ([0.196, 0.204]) is cleanly separated.
    assert "| 01 | **0.18 ms** | 0.20 ms | **0.17 ms** |" in details
    assert "[0.164, 0.184]" in details
    assert "[0.172, 0.188]" in details
    assert "[0.196, 0.204]" in details


def test_render_year_summary_flags_failed_refactors_and_shows_retries(
    tmp_path: Path,
) -> None:
    _write_summary_day(
        tmp_path,
        1,
        {
            "claude-opus-5-5": {
                "high": {
                    "initial": _make_summary_entry(
                        runtime_ms=5.0,
                        lines=50,
                        wall_seconds=45.0,
                        attempts_p1=2,
                        attempts_p2=1,
                    ),
                    "refactored": _make_summary_entry(
                        runtime_ms=0.5,
                        lines=40,
                        wall_seconds=30.0,
                        correct=False,
                    ),
                }
            },
            "gemini-4-neon": {
                "high": {
                    "initial": _make_summary_entry(
                        runtime_ms=6.0, lines=60, wall_seconds=60.0
                    ),
                    "refactored": _make_summary_entry(
                        runtime_ms=3.0, lines=70, wall_seconds=60.0
                    ),
                }
            },
        },
    )

    markdown, _, _ = aoc.render_year_summary(tmp_path, 2026)
    details = aoc.render_year_details(tmp_path, 2026)

    # Failed refactor is excluded from winning/geomean and labelled (fail).
    assert "| 01 | 0.50 ms (fail) | **3.00 ms** |" in details
    opus_row = "| Claude Opus 5.5 | `high` | 1/2 | - | - |"
    assert opus_row in markdown
    # A configuration without a verified refactored runtime ranks last.
    assert markdown.index("| Gemini 4 Neon |") < markdown.index(opus_row)
    assert "Attempts (P1/P2)" in details
    assert "| 2 / 1 |" in details


def test_render_year_summary_handles_part_one_only_finale_day(
    tmp_path: Path,
) -> None:
    def _make_finale_phase(
        runtime_ms: float,
        ci95_ms: list[float],
        lines: int,
        wall_seconds: float,
        *,
        include_attempts: bool = False,
    ) -> dict:
        entry: dict = {
            "script": "model/effort/phase.py",
            "part_1": {
                "answer": "42",
                "runtime_ms": runtime_ms,
                "runs": 20,
                "ci95_ms": ci95_ms,
                "correct": True,
            },
            "part_2": {
                "answer": None,
                "runtime_ms": 0.0,
                "runs": 20,
                "ci95_ms": None,
            },
            "total_runtime_ms": runtime_ms,
            "lines": lines,
            "ruff_issues": 0,
            "wall_seconds": wall_seconds,
        }
        if include_attempts:
            entry["attempts_part_1"] = 1
        return entry

    day_dir = aoc.day_dir_path(tmp_path, 2026, 12)
    day_dir.mkdir(parents=True, exist_ok=True)
    aoc.save_results(
        day_dir,
        {
            "year": 2026,
            "day": 12,
            "verified_answers": {"1": "42"},
            "wrong_submissions": {"1": [], "2": []},
            "models": {
                "claude-opus-5-5": {
                    "high": {
                        "initial": _make_finale_phase(
                            20.0, [19.0, 21.0], 100, 60.0, include_attempts=True
                        ),
                        "refactored": _make_finale_phase(10.0, [9.5, 10.5], 90, 40.0),
                    },
                    "xhigh": {
                        "initial": _make_finale_phase(
                            22.0, [21.0, 23.0], 110, 70.0, include_attempts=True
                        ),
                        "refactored": _make_finale_phase(10.8, [10.2, 11.4], 95, 50.0),
                    },
                },
                "gemini-4-neon": {
                    "high": {
                        "initial": _make_finale_phase(
                            30.0, [29.0, 31.0], 120, 80.0, include_attempts=True
                        ),
                        "refactored": _make_finale_phase(15.0, [14.5, 15.5], 105, 60.0),
                    }
                },
            },
        },
    )

    markdown, day_count, config_count = aoc.render_year_summary(tmp_path, 2026)
    details = aoc.render_year_details(tmp_path, 2026)

    assert day_count == 1
    assert config_count == 3
    assert "| Claude Opus 5.5 | `high` | 1/1 | 10.00 ms | 10.00 ms |" in markdown
    assert "| Claude Opus 5.5 | `xhigh` | 1/1 | 10.80 ms | 10.80 ms |" in markdown
    assert "| Gemini 4 Neon | `high` | 1/1 | 15.00 ms | 15.00 ms |" in markdown
    assert "(fail)" not in details
    assert "| 12 | **10.00 ms** | **10.80 ms** | 15.00 ms |" in details
    assert "[9.50, 10.50]" in details
    assert "[10.20, 11.40]" in details
    assert "[14.50, 15.50]" in details
    assert "Attempts (P1/P2)" not in details


def test_summary_ignores_repeat_refactors(tmp_path: Path) -> None:
    run_entry = {
        "initial": _make_summary_entry(runtime_ms=2.0, lines=50, wall_seconds=30.0),
        "refactored": _make_summary_entry(runtime_ms=1.0, lines=48, wall_seconds=25.0),
    }
    models = {"gemini-4-neon": {"high": run_entry}}
    _write_summary_day(tmp_path, 1, models)
    before = (
        aoc.render_year_summary(tmp_path, 2026),
        aoc.render_year_details(tmp_path, 2026),
    )

    for phase in ("refactored_2", "refactored_3", "refactored_from_gpt_6_3_astra"):
        run_entry[phase] = _make_summary_entry(
            runtime_ms=0.1, lines=10, wall_seconds=5.0
        )
    _write_summary_day(tmp_path, 1, models)

    assert before == (
        aoc.render_year_summary(tmp_path, 2026),
        aoc.render_year_details(tmp_path, 2026),
    )


def test_update_readme_summary_replaces_section_and_preserves_siblings(
    tmp_path: Path,
) -> None:
    _write_summary_day(
        tmp_path,
        1,
        {
            "claude-opus-5-5": {
                "high": {
                    "initial": _make_summary_entry(
                        runtime_ms=2.0, lines=50, wall_seconds=30.0
                    ),
                    "refactored": _make_summary_entry(
                        runtime_ms=1.0, lines=48, wall_seconds=25.0
                    ),
                }
            }
        },
    )
    readme = tmp_path / "README.md"
    readme.write_text(
        "# Title\n\n## 2026 Summary\n\nold stale table\n\n## Appendix\n\nKeep me.\n",
        encoding="utf-8",
    )

    result = aoc.update_readme_summary(tmp_path, 2026)

    details = tmp_path / "2026" / "README.md"
    assert result == {
        "readme": str(readme),
        "details": str(details),
        "year": 2026,
        "days": 1,
        "configs": 1,
    }
    assert details.read_text(encoding="utf-8").startswith("# 2026 Per-Day Results\n")
    text = readme.read_text(encoding="utf-8")
    assert text.startswith("# Title\n\n## 2026 Summary\n")
    assert "old stale table" not in text
    assert "model time.\n\n## Appendix\n\nKeep me.\n" in text


def test_update_readme_summary_appends_when_section_absent(tmp_path: Path) -> None:
    _write_summary_day(
        tmp_path,
        1,
        {
            "claude-opus-5-5": {
                "high": {
                    "initial": _make_summary_entry(
                        runtime_ms=2.0, lines=50, wall_seconds=30.0
                    ),
                }
            }
        },
    )
    readme = tmp_path / "README.md"
    readme.write_text("# Title\n\nIntro.\n", encoding="utf-8")

    aoc.update_readme_summary(tmp_path, 2026)

    text = readme.read_text(encoding="utf-8")
    assert text.startswith("# Title\n\nIntro.\n\n## 2026 Summary\n")
    details = (tmp_path / "2026" / "README.md").read_text(encoding="utf-8")
    assert "| 01 | - |" in details


@pytest.mark.parametrize("ending", ["", "  ", "\n", "\u00a0\n"])
def test_update_readme_summary_replaces_bare_heading_at_end_of_file(
    tmp_path: Path, ending: str
) -> None:
    _write_summary_day(tmp_path, 1, {})
    readme = tmp_path / "README.md"
    readme.write_text(f"# Title\n\n## 2026 Summary{ending}", encoding="utf-8")

    aoc.update_readme_summary(tmp_path, 2026)

    text = readme.read_text(encoding="utf-8")
    assert text.startswith("# Title\n\n## 2026 Summary\n")
    assert text.count("## 2026 Summary") == 1


def test_update_readme_summary_fails_cleanly_without_readme(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write_summary_day(tmp_path, 1, {})

    with pytest.raises(SystemExit):
        aoc.update_readme_summary(tmp_path, 2026)

    payload = json.loads(capsys.readouterr().out)
    assert payload["error"] == "readme_missing"


def test_parser_summary_defaults() -> None:
    args = aoc.build_parser().parse_args(["summary", "--year", "2026"])

    assert args.year == 2026
    assert args.write is False


def test_benchmark_configs_cover_all_twelve_active_tiers() -> None:
    configs = [
        (cfg.model, cfg.model_dir, cfg.effort, cfg.provider, cfg.option_key)
        for cfg in aoc.BENCHMARK_CONFIGS
    ]

    assert configs == [
        ("claude-opus-5-5", "claude_opus_5_5", "medium", "claudeAgent", "effort"),
        ("claude-opus-5-5", "claude_opus_5_5", "high", "claudeAgent", "effort"),
        ("claude-opus-5-5", "claude_opus_5_5", "xhigh", "claudeAgent", "effort"),
        ("claude-opus-5-6", "claude_opus_5_6", "medium", "claudeAgent", "effort"),
        ("claude-opus-5-6", "claude_opus_5_6", "high", "claudeAgent", "effort"),
        ("claude-opus-5-6", "claude_opus_5_6", "xhigh", "claudeAgent", "effort"),
        ("gemini-4-neon", "gemini_4_neon", "medium", "antigravity", "thought_level"),
        ("gemini-4-neon", "gemini_4_neon", "high", "antigravity", "thought_level"),
        ("gemini-4-neon", "gemini_4_neon", "xhigh", "antigravity", "thought_level"),
        ("gpt-6.3-astra", "gpt_6_3_astra", "medium", "codex", "reasoningEffort"),
        ("gpt-6.3-astra", "gpt_6_3_astra", "high", "codex", "reasoningEffort"),
        ("gpt-6.3-astra", "gpt_6_3_astra", "xhigh", "codex", "reasoningEffort"),
    ]
    for cfg in aoc.BENCHMARK_CONFIGS:
        assert cfg.model in aoc.MODEL_LABELS
        assert cfg.effort in aoc.EFFORT_ORDER


def test_extract_part_one_text_splits_before_part_two_header() -> None:
    problem = (
        "--- Day 1: Example ---\n\n"
        "Solve part one.\n\n"
        "--- Part Two ---\n\n"
        "Secret part two text.\n"
    )

    assert aoc.extract_part_one_text(problem) == (
        "--- Day 1: Example ---\n\nSolve part one.\n"
    )


def test_extract_part_one_text_keeps_part_one_only_and_inline_mentions() -> None:
    problem = (
        "\n--- Day 1: Solo ---\n\nNo split on inline --- Part Two --- mention.\n\n"
    )

    assert aoc.extract_part_one_text(problem) == (
        "--- Day 1: Solo ---\n\nNo split on inline --- Part Two --- mention.\n"
    )
    assert aoc.extract_part_one_text("   \n\n") == ""


def test_prepare_part1_single_day_skips_existing_unless_forced(
    tmp_path: Path,
) -> None:
    day1_dir = aoc.day_dir_path(tmp_path, 2026, 1)
    day2_dir = aoc.day_dir_path(tmp_path, 2026, 2)
    day1_dir.mkdir(parents=True)
    day2_dir.mkdir(parents=True)
    (day1_dir / "problem.txt").write_text(
        "--- Day 1 ---\n\nPart 1 body.\n\n--- Part Two ---\n\nPart 2 body.\n",
        encoding="utf-8",
    )
    (day2_dir / "problem.txt").write_text(
        "--- Day 2 ---\n\nDay 2 body.\n",
        encoding="utf-8",
    )

    first = aoc.prepare_part1(tmp_path, 2026, day=1)

    part1_path = day1_dir / "problem_part1.txt"
    assert first == {
        "year": 2026,
        "days": [
            {
                "day": 1,
                "problem_part1_path": str(part1_path),
                "status": "written",
                "stripped_part_two": True,
            }
        ],
    }
    assert part1_path.read_text(encoding="utf-8") == "--- Day 1 ---\n\nPart 1 body.\n"
    assert not (day2_dir / "problem_part1.txt").exists()

    part1_path.write_text("sentinel\n", encoding="utf-8")
    skipped = aoc.prepare_part1(tmp_path, 2026, day=1)

    assert skipped == {
        "year": 2026,
        "days": [
            {
                "day": 1,
                "problem_part1_path": str(part1_path),
                "status": "skipped",
            }
        ],
    }
    assert part1_path.read_text(encoding="utf-8") == "sentinel\n"

    forced = aoc.prepare_part1(tmp_path, 2026, day=1, force=True)

    assert forced["days"][0]["status"] == "written"
    assert forced["days"][0]["stripped_part_two"] is True
    assert part1_path.read_text(encoding="utf-8") == "--- Day 1 ---\n\nPart 1 body.\n"


def test_prepare_part1_whole_year_handles_part_one_only_and_bogus_dirs(
    tmp_path: Path,
) -> None:
    day1_dir = aoc.day_dir_path(tmp_path, 2026, 1)
    day2_dir = aoc.day_dir_path(tmp_path, 2026, 2)
    day1_dir.mkdir(parents=True)
    day2_dir.mkdir(parents=True)
    (day1_dir / "problem.txt").write_text(
        "--- Day 1 ---\n\nP1.\n\n--- Part Two ---\n\nP2.\n",
        encoding="utf-8",
    )
    (day2_dir / "problem.txt").write_text(
        "--- Day 2 ---\n\nOnly part one.\n",
        encoding="utf-8",
    )
    # Non-numeric and non-ASCII day directories must be skipped cleanly.
    for bogus in ("day_ab", "day_\u00b2\u00b3"):
        bogus_dir = tmp_path / "2026" / bogus
        bogus_dir.mkdir(parents=True)
        (bogus_dir / "problem.txt").write_text("ignore\n", encoding="utf-8")

    result = aoc.prepare_part1(tmp_path, 2026)

    assert result["year"] == 2026
    assert [entry["day"] for entry in result["days"]] == [1, 2]
    assert result["days"][0]["status"] == "written"
    assert result["days"][0]["stripped_part_two"] is True
    assert result["days"][1]["status"] == "written"
    assert result["days"][1]["stripped_part_two"] is False
    assert (day1_dir / "problem_part1.txt").read_text(
        encoding="utf-8"
    ) == "--- Day 1 ---\n\nP1.\n"
    assert (day2_dir / "problem_part1.txt").read_text(
        encoding="utf-8"
    ) == "--- Day 2 ---\n\nOnly part one.\n"


@pytest.mark.parametrize("day", [1, None])
def test_prepare_part1_fails_cleanly_when_problem_missing(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    day: int | None,
) -> None:
    (tmp_path / "2026" / "day_01").mkdir(parents=True)

    with pytest.raises(SystemExit):
        aoc.prepare_part1(tmp_path, 2026, day=day)

    payload = json.loads(capsys.readouterr().out)
    assert payload["error"] == "problem_missing"


def test_prepare_part1_validates_all_days_before_writing(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    day1_dir = aoc.day_dir_path(tmp_path, 2026, 1)
    day2_dir = aoc.day_dir_path(tmp_path, 2026, 2)
    day1_dir.mkdir(parents=True)
    day2_dir.mkdir(parents=True)
    (day1_dir / "problem.txt").write_text("--- Day 1 ---\n\nP1.\n", encoding="utf-8")
    # Day 2 is a recorded day missing problem.txt, so nothing should be written.
    aoc.save_results(
        day2_dir,
        {
            "year": 2026,
            "day": 2,
            "verified_answers": {"1": "1"},
            "wrong_submissions": {"1": [], "2": []},
            "models": {},
        },
    )

    with pytest.raises(SystemExit):
        aoc.prepare_part1(tmp_path, 2026)

    payload = json.loads(capsys.readouterr().out)
    assert payload["error"] == "problem_missing"
    assert not (day1_dir / "problem_part1.txt").exists()


def test_parser_prepare_part1_defaults_and_flags() -> None:
    default_args = aoc.build_parser().parse_args(["prepare-part1", "--year", "2026"])
    assert default_args.year == 2026
    assert default_args.day is None
    assert default_args.force is False

    flagged_args = aoc.build_parser().parse_args(
        ["prepare-part1", "--year", "2026", "--day", "7", "--force"]
    )
    assert flagged_args.year == 2026
    assert flagged_args.day == 7
    assert flagged_args.force is True


def test_render_year_orders_all_nine_configs_with_partial_coverage(
    tmp_path: Path,
) -> None:
    def _pair(init_ms: float, ref_ms: float, lines: int) -> dict:
        return {
            "initial": _make_summary_entry(
                runtime_ms=init_ms, lines=lines, wall_seconds=30.0
            ),
            "refactored": _make_summary_entry(
                runtime_ms=ref_ms, lines=lines, wall_seconds=30.0
            ),
        }

    # Insert models and efforts out of order to verify that row ranking and
    # column order do not depend on it.
    _write_summary_day(
        tmp_path,
        1,
        {
            "gpt-6.3-astra": {
                "xhigh": _pair(2.2, 1.2, 95),
                "medium": _pair(2.8, 1.8, 75),
                "high": _pair(2.5, 1.5, 85),
            },
            "gemini-4-neon": {
                "xhigh": _pair(2.0, 1.0, 100),
                "medium": _pair(4.0, 3.0, 80),
                "high": _pair(3.0, 2.0, 90),
            },
            "claude-opus-5-5": {
                "xhigh": _pair(6.0, 4.0, 70),
                "medium": _pair(8.0, 6.0, 50),
                "high": _pair(7.0, 5.0, 60),
            },
        },
    )
    # Day 2 omits Opus medium, Gemini xhigh, and Astra tiers for partial coverage.
    _write_summary_day(
        tmp_path,
        2,
        {
            "claude-opus-5-5": {
                "high": _pair(7.0, 5.0, 60),
                "xhigh": _pair(6.0, 4.0, 70),
            },
            "gemini-4-neon": {
                "medium": _pair(4.0, 3.0, 80),
                "high": _pair(3.0, 2.0, 90),
            },
        },
    )

    markdown, day_count, config_count = aoc.render_year_summary(tmp_path, 2026)
    details = aoc.render_year_details(tmp_path, 2026)

    assert day_count == 2
    assert config_count == 9
    expected_leaderboard_prefixes = [
        "| Gemini 4 Neon | `xhigh` | 2/2 | 1.00 ms | 1.00 ms |",
        "| GPT-6.3 Astra | `xhigh` | 2/2 | 1.20 ms | 1.20 ms |",
        "| GPT-6.3 Astra | `high` | 2/2 | 1.50 ms | 1.50 ms |",
        "| GPT-6.3 Astra | `medium` | 2/2 | 1.80 ms | 1.80 ms |",
        "| Gemini 4 Neon | `high` | 4/4 | 2.00 ms | 4.00 ms |",
        "| Gemini 4 Neon | `medium` | 4/4 | 3.00 ms | 6.00 ms |",
        "| Claude Opus 5.5 | `xhigh` | 4/4 | 4.00 ms | 8.00 ms |",
        "| Claude Opus 5.5 | `high` | 4/4 | 5.00 ms | 10.00 ms |",
        "| Claude Opus 5.5 | `medium` | 2/2 | 6.00 ms | 6.00 ms |",
    ]
    positions = [markdown.index(prefix) for prefix in expected_leaderboard_prefixes]
    assert positions == sorted(positions)
    assert (
        "| Day | Opus 5.5 `medium` | Opus 5.5 `high` | Opus 5.5 `xhigh` "
        "| Gemini `medium` | Gemini `high` | Gemini `xhigh` "
        "| Astra `medium` | Astra `high` | Astra `xhigh` |" in details
    )
    assert (
        "| 01 | 6.00 ms | 5.00 ms | 4.00 ms | 3.00 ms | 2.00 ms "
        "| **1.00 ms** | 1.80 ms | 1.50 ms | 1.20 ms |" in details
    )
    assert (
        "| 02 | - | 5.00 ms | 4.00 ms | 3.00 ms | **2.00 ms** | - | - | - | - |"
        in details
    )
    assert "| 01 | GPT-6.3 Astra | `medium` | 2.80 | 1.80 |" in details
    assert "| 01 | GPT-6.3 Astra | `high` | 2.50 | 1.50 |" in details
    assert "| 01 | GPT-6.3 Astra | `xhigh` | 2.20 | 1.20 |" in details


def test_model_labels_include_claude_opus_5_6() -> None:
    assert aoc._model_labels("claude-opus-5-5") == ("Claude Opus 5.5", "Opus 5.5")
    assert aoc._model_labels("claude-opus-5-6") == ("Claude Opus 5.6", "Opus 5.6")
