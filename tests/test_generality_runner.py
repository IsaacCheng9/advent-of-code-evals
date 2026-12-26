"""Unit and integration tests for the shared generality audit runner."""

from __future__ import annotations

import importlib
import io
import json
import subprocess
import sys
import textwrap
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import cast

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
# Add repo root for `uv run pytest` when package=false omits CWD from sys.path.
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import scripts.generality.days as days_pkg
from scripts.generality import worker
from scripts.generality.days import discover_days
from scripts.generality.runner import (
    audit_day,
    audit_script,
    discover_scripts,
    find_initial_consensus_disagreements,
    format_summary_table,
    main,
    summarize_results,
    validate_day_spec,
)
from scripts.generality.spec import (
    CaseOutcome,
    DayAuditSpec,
    OutcomeStatus,
    Part,
    ScriptAuditResult,
    ScriptRecord,
    TestCase,
    Tier,
    normalize_answer,
)


def _make_script_record(
    script_path: Path,
    *,
    day: int = 1,
    model_dir: str = "gemini_4_neon",
    effort: str = "high",
    phase: str = "initial",
    source_model: str | None = None,
) -> ScriptRecord:
    """Construct a ScriptRecord pointing at a temporary test script."""
    return ScriptRecord(
        day=day,
        model_dir=model_dir,
        effort=effort,
        phase=phase,
        source_model=source_model,
        rel_path=f"2026/day_{day:02d}/{model_dir}/{effort}/{script_path.name}",
        abs_path=script_path.resolve(),
    )


def _write_py(path: Path, source: str) -> Path:
    """Write dedented Python source to path, creating parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(source).lstrip("\n"), encoding="utf-8")
    return path


def _write_day_fixture(
    repo_root: Path,
    *,
    day: int = 1,
    year: int = 2026,
    input_text: str = "10\n20\n",
    verified_answers: dict[str, str | None] | None = None,
) -> Path:
    """Create <year>/day_<dd>/input.txt and results.json in a temp repo."""
    day_dir = repo_root / str(year) / f"day_{day:02d}"
    day_dir.mkdir(parents=True, exist_ok=True)
    (day_dir / "input.txt").write_text(input_text, encoding="utf-8")
    answers = {"1": "30", "2": "200"} if verified_answers is None else verified_answers
    (day_dir / "results.json").write_text(
        json.dumps({"year": year, "day": day, "verified_answers": answers}),
        encoding="utf-8",
    )
    return day_dir


def _sum_oracle(text: str) -> int:
    """Oracle returning the sum of integer lines."""
    return sum(int(line) for line in text.splitlines() if line.strip())


def _product_oracle(text: str) -> int:
    """Oracle returning the product of integer lines (0 if empty)."""
    nums = [int(line) for line in text.splitlines() if line.strip()]
    if not nums:
        return 0
    total = 1
    for value in nums:
        total *= value
    return total


def _valid_spec(day: int = 1, *, part_two_is_none: bool = False) -> DayAuditSpec:
    """Build a valid DayAuditSpec for the sum/product synthetic puzzle."""

    def build_cases() -> list[TestCase]:
        cases = [
            TestCase(
                case_id="t1_basic",
                tier="tier1",
                category="basic",
                part=1,
                text="2\n3\n",
                expected="5",
                description="Basic two-line sum.",
            ),
            TestCase(
                case_id="t2_single",
                tier="tier2",
                category="edge",
                part=1,
                text="7\n",
                expected="7",
                description="Single-line edge case.",
            ),
        ]
        if part_two_is_none:
            cases.append(
                TestCase(
                    case_id="t1_part2_none",
                    tier="tier1",
                    category="none_part2",
                    part=2,
                    text="2\n3\n",
                    expected=None,
                )
            )
        else:
            cases.append(
                TestCase(
                    case_id="t2_part2_prod",
                    tier="tier2",
                    category="product",
                    part=2,
                    text="2\n3\n4\n",
                    expected="24",
                )
            )
        return cases

    return DayAuditSpec(
        day=day,
        title="Synthetic Sum",
        oracle_part_one=_sum_oracle,
        oracle_part_two=(lambda _text: None) if part_two_is_none else _product_oracle,
        build_cases=build_cases,
        part_two_is_none=part_two_is_none,
    )


def test_normalize_answer() -> None:
    assert normalize_answer(None) is None
    assert normalize_answer(42) == "42"
    assert normalize_answer("  hello \n") == "hello"


def test_discover_scripts_synthetic(tmp_path: Path) -> None:
    base = tmp_path / "2026" / "day_01" / "claude_opus_5_6" / "high"
    expected_stems = [
        ("initial.py", "initial", None),
        ("refactored.py", "refactored", None),
        ("refactored_2.py", "refactored_2", None),
        ("refactored_3.py", "refactored_3", None),
        ("maintainable.py", "maintainable", None),
        ("maintainable_guarded.py", "maintainable_guarded", None),
        ("refactored_from_gemini_4_neon.py", "swap", "gemini_4_neon"),
    ]
    for filename, _, _ in expected_stems:
        _write_py(base / filename, "def part_one(t): return 0\n")

    # Ignored files and directories.
    _write_py(base / "__init__.py", "")
    _write_py(base / "_private_helper.py", "")
    _write_py(base / "__pycache__" / "initial.py", "")
    _write_py(
        tmp_path / "2026" / "day_01" / "_ignored_model" / "high" / "initial.py",
        "",
    )
    _write_py(
        tmp_path / "2026" / "day_02" / "gemini_4_neon" / "medium" / "initial.py",
        "def part_one(t): return 0\n",
    )

    all_records = discover_scripts(tmp_path, year=2026)
    assert len(all_records) == 8

    day1_records = discover_scripts(tmp_path, year=2026, day=1)
    assert len(day1_records) == len(expected_stems)
    by_rel = {Path(r.rel_path).name: (r.phase, r.source_model) for r in day1_records}
    for filename, phase, source_model in expected_stems:
        assert by_rel[filename] == (phase, source_model)

    assert discover_scripts(tmp_path, year=2099) == []

    _write_py(base / "unexpected_phase.py", "")
    with pytest.raises(ValueError, match="Unrecognised script phase stem"):
        discover_scripts(tmp_path, year=2026, day=1)


def test_discover_scripts_real_2026_repo() -> None:
    records = discover_scripts(REPO_ROOT, year=2026)
    assert len(records) == 564
    phase_counts = Counter(record.phase for record in records)
    assert dict(phase_counts) == {
        "initial": 144,
        "refactored": 144,
        "refactored_2": 36,
        "refactored_3": 36,
        "swap": 72,
        "maintainable": 96,
        "maintainable_guarded": 36,
    }
    swap_records = [r for r in records if r.phase == "swap"]
    assert all(r.source_model is not None for r in swap_records)
    non_swap_records = [r for r in records if r.phase != "swap"]
    assert all(r.source_model is None for r in non_swap_records)


def test_discover_days_empty_and_synthetic(tmp_path: Path) -> None:
    default_specs = discover_days()
    assert list(default_specs.keys()) == sorted(default_specs.keys())
    assert all(
        isinstance(day, int) and spec.day == day for day, spec in default_specs.items()
    )
    assert discover_days(tmp_path) == {}

    _write_py(
        tmp_path / "day_01.py",
        """
        from scripts.generality.spec import DayAuditSpec, TestCase

        def get_spec() -> DayAuditSpec:
            return DayAuditSpec(
                day=1,
                title="Day One",
                oracle_part_one=lambda t: len(t),
                oracle_part_two=lambda t: len(t) * 2,
                build_cases=lambda: [
                    TestCase("c1", "tier1", "basic", 1, "abc", "3"),
                    TestCase("c2", "tier2", "edge", 2, "abc", "6"),
                ],
            )
        """,
    )
    _write_py(
        tmp_path / "day_02.py",
        """
        from scripts.generality.spec import DayAuditSpec, TestCase

        def get_spec() -> DayAuditSpec:
            return DayAuditSpec(
                day=2,
                title="Day Two",
                oracle_part_one=lambda t: 1,
                oracle_part_two=lambda t: 2,
                build_cases=lambda: [
                    TestCase("c1", "tier1", "basic", 1, "x", "1"),
                    TestCase("c2", "tier2", "edge", 2, "x", "2"),
                ],
            )
        """,
    )

    specs = discover_days(tmp_path, package_name="test_synth_days")
    assert list(specs.keys()) == [1, 2]
    assert specs[1].title == "Day One"
    assert specs[2].title == "Day Two"


def test_discover_days_rejects_mismatch_and_duplicates(tmp_path: Path) -> None:
    mismatch_dir = tmp_path / "mismatch"
    mismatch_dir.mkdir()
    _write_py(
        mismatch_dir / "day_01.py",
        """
        from scripts.generality.spec import DayAuditSpec

        def get_spec() -> DayAuditSpec:
            return DayAuditSpec(
                day=2,
                title="Wrong Day",
                oracle_part_one=lambda t: 0,
                oracle_part_two=lambda t: 0,
                build_cases=list,
            )
        """,
    )
    with pytest.raises(ValueError, match="does not match filename day"):
        discover_days(mismatch_dir, package_name="test_mismatch_days")

    dup_dir = tmp_path / "dup"
    dup_dir.mkdir()
    day_src = """
        from scripts.generality.spec import DayAuditSpec

        def get_spec() -> DayAuditSpec:
            return DayAuditSpec(
                day=1,
                title="Dup Day",
                oracle_part_one=lambda t: 0,
                oracle_part_two=lambda t: 0,
                build_cases=list,
            )
    """
    _write_py(dup_dir / "day_1.py", day_src)
    _write_py(dup_dir / "day_01.py", day_src)
    with pytest.raises(ValueError, match="Duplicate day spec"):
        discover_days(dup_dir, package_name="test_dup_days")


def test_discover_days_custom_dir_isolates_sys_modules(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_day_fixture(tmp_path, day=1, verified_answers={"1": "30", "2": "200"})
    custom_dir = tmp_path / "custom_days"
    _write_py(
        custom_dir / "day_01.py",
        """
        from scripts.generality.spec import DayAuditSpec, TestCase

        def _p1(text: str) -> int:
            return sum(int(line) for line in text.splitlines() if line.strip())

        def _p2(text: str) -> int:
            total = 1
            for line in text.splitlines():
                if line.strip():
                    total *= int(line)
            return total

        def get_spec() -> DayAuditSpec:
            return DayAuditSpec(
                day=1,
                title="Custom Isolated Day",
                oracle_part_one=_p1,
                oracle_part_two=_p2,
                build_cases=lambda: [
                    TestCase("t1", "tier1", "basic", 1, "2\\n3\\n", "5"),
                    TestCase("t2", "tier2", "edge", 2, "2\\n3\\n", "6"),
                ],
            )
        """,
    )

    real_mod_key = "scripts.generality.days.day_01"
    monkeypatch.delitem(sys.modules, real_mod_key, raising=False)

    specs = discover_days(custom_dir)
    assert list(specs.keys()) == [1]
    assert real_mod_key not in sys.modules

    rc = main(
        [
            "validate",
            "--day",
            "1",
            "--year",
            "2026",
            "--repo-root",
            str(tmp_path),
            "--days-dir",
            str(custom_dir),
        ]
    )
    assert rc == 0
    assert real_mod_key not in sys.modules

    sentinel = ModuleType("sentinel")
    monkeypatch.setitem(sys.modules, real_mod_key, sentinel)
    discover_days(custom_dir)
    assert sys.modules[real_mod_key] is sentinel


def test_discover_days_real_package_import_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_py(
        tmp_path / "day_97.py",
        """
        from scripts.generality.spec import DayAuditSpec, TestCase

        def get_spec() -> DayAuditSpec:
            return DayAuditSpec(
                day=97,
                title="Real Package Day",
                oracle_part_one=lambda t: len(t),
                oracle_part_two=lambda t: len(t) * 2,
                build_cases=lambda: [
                    TestCase("t1", "tier1", "basic", 1, "abc", "3"),
                    TestCase("t2", "tier2", "edge", 2, "abc", "6"),
                ],
            )
        """,
    )
    monkeypatch.setattr(days_pkg, "__file__", str(tmp_path / "__init__.py"))
    monkeypatch.setattr(days_pkg, "__path__", [str(tmp_path)])
    importlib.invalidate_caches()

    mod_key = "scripts.generality.days.day_97"
    try:
        specs = discover_days()
        assert list(specs) == [97]
        assert specs[97].title == "Real Package Day"
        assert mod_key in sys.modules
    finally:
        sys.modules.pop(mod_key, None)
        if hasattr(days_pkg, "day_97"):
            delattr(days_pkg, "day_97")
        importlib.invalidate_caches()


def test_discover_days_real_package_broken_import_wrapped(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_py(tmp_path / "day_98.py", "import nonexistent_real_pkg_mod\n")
    monkeypatch.setattr(days_pkg, "__file__", str(tmp_path / "__init__.py"))
    monkeypatch.setattr(days_pkg, "__path__", [str(tmp_path)])
    importlib.invalidate_caches()

    mod_key = "scripts.generality.days.day_98"
    try:
        with pytest.raises(
            ValueError,
            match=r"Failed to import day module .*day_98\.py.*ModuleNotFoundError",
        ):
            discover_days()
    finally:
        sys.modules.pop(mod_key, None)
        if hasattr(days_pkg, "day_98"):
            delattr(days_pkg, "day_98")
        importlib.invalidate_caches()


def test_discover_days_rejects_invalid_dir_filenames_and_specs(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="Days directory does not exist"):
        discover_days(tmp_path / "missing_days_dir")

    bad_name_dir = tmp_path / "bad_name"
    _write_py(bad_name_dir / "day_foo.py", "def get_spec(): return None\n")
    with pytest.raises(ValueError, match="Invalid day module filename"):
        discover_days(bad_name_dir)

    missing_fn_dir = tmp_path / "missing_fn"
    _write_py(missing_fn_dir / "day_01.py", "VALUE = 1\n")
    with pytest.raises(TypeError, match="must define callable get_spec"):
        discover_days(missing_fn_dir)

    non_callable_dir = tmp_path / "non_callable"
    _write_py(non_callable_dir / "day_01.py", "get_spec = 42\n")
    with pytest.raises(TypeError, match="must define callable get_spec"):
        discover_days(non_callable_dir)

    wrong_return_dir = tmp_path / "wrong_return"
    _write_py(wrong_return_dir / "day_01.py", "def get_spec(): return 'not_a_spec'\n")
    with pytest.raises(TypeError, match="expected DayAuditSpec"):
        discover_days(wrong_return_dir)

    raising_spec_dir = tmp_path / "raising_spec"
    _write_py(
        raising_spec_dir / "day_01.py",
        """
        def get_spec():
            raise RuntimeError("spec exploded")
        """,
    )
    with pytest.raises(
        ValueError,
        match=r"Failed to execute get_spec\(\).*RuntimeError: spec exploded",
    ):
        discover_days(raising_spec_dir)


def test_cold_reload_isolation_and_dataclasses(tmp_path: Path) -> None:
    script = _write_py(
        tmp_path / "initial.py",
        """
        from __future__ import annotations

        from dataclasses import dataclass
        from typing import ClassVar

        COUNTER = 0
        SEEN: list[str] = []


        @dataclass(frozen=True, slots=True)
        class Box:
            TAG: ClassVar[str] = "box"
            value: int


        def part_one(text: str) -> str:
            global COUNTER
            COUNTER += 1
            SEEN.append(text.strip())
            b = Box(len(SEEN))
            return f"{Box.TAG}:{COUNTER}:{b.value}:{text.strip()}"


        def part_two(text: str) -> int:
            return len(SEEN)
        """,
    )
    cases = [
        TestCase("c1", "tier1", "state", 1, "alpha", "box:1:1:alpha"),
        TestCase("c2", "tier1", "state", 1, "beta", "box:1:1:beta"),
        TestCase("c3", "tier2", "state", 2, "gamma", "0"),
    ]
    result = audit_script(_make_script_record(script), cases, timeout_s=2.0)
    assert [o.status for o in result.outcomes] == ["pass", "pass", "pass"]
    assert [o.actual for o in result.outcomes] == [
        "box:1:1:alpha",
        "box:1:1:beta",
        "0",
    ]


def test_stdout_noise_does_not_corrupt_worker_json(tmp_path: Path) -> None:
    script = _write_py(
        tmp_path / "initial.py",
        """
        print("import-time stdout noise {not json")


        def part_one(text: str) -> int:
            print("runtime debug line")
            return len(text.strip())


        def part_two(text: str) -> None:
            print("part two noise")
            return None
        """,
    )
    cases = [
        TestCase("c1", "tier1", "stdout", 1, "hello", "5"),
        TestCase("c2", "tier2", "stdout", 2, "hello", None),
    ]
    result = audit_script(_make_script_record(script), cases, timeout_s=2.0)
    assert [o.status for o in result.outcomes] == ["pass", "pass"]
    assert result.outcomes[0].actual == "5"
    assert result.outcomes[1].actual is None


def test_all_four_outcome_statuses(tmp_path: Path) -> None:
    script = _write_py(
        tmp_path / "initial.py",
        """
        import time


        def part_one(text: str) -> int:
            mode = text.strip()
            if mode == "ok":
                return 42
            if mode == "wrong":
                return 99
            if mode == "boom":
                raise ZeroDivisionError("cannot divide by zero")
            if mode == "slow":
                try:
                    time.sleep(2.0)
                except Exception:
                    return 1
                return 1
            return 0


        def part_two(text: str) -> int:
            return 0
        """,
    )
    cases = [
        TestCase("c_pass", "tier1", "status", 1, "ok", "42"),
        TestCase("c_wrong", "tier1", "status", 1, "wrong", "42"),
        TestCase("c_exc", "tier2", "status", 1, "boom", "42"),
        TestCase("c_timeout", "tier2", "status", 1, "slow", "1"),
    ]
    result = audit_script(_make_script_record(script), cases, timeout_s=0.2)
    by_id = {o.case_id: o for o in result.outcomes}

    assert by_id["c_pass"].status == "pass"
    assert by_id["c_pass"].actual == "42"
    assert by_id["c_pass"].error_type is None

    assert by_id["c_wrong"].status == "wrong_answer"
    assert by_id["c_wrong"].actual == "99"
    assert by_id["c_wrong"].expected == "42"

    assert by_id["c_exc"].status == "exception"
    assert by_id["c_exc"].error_type == "ZeroDivisionError"
    assert by_id["c_exc"].error_message == "cannot divide by zero"
    assert by_id["c_exc"].actual is None

    assert by_id["c_timeout"].status == "timeout"
    assert by_id["c_timeout"].error_type == "TimeoutError"
    assert by_id["c_timeout"].actual is None
    assert by_id["c_timeout"].elapsed_ms >= 150.0


def test_bare_except_alarm_swallowing_classified_as_timeout(tmp_path: Path) -> None:
    script = _write_py(
        tmp_path / "initial.py",
        """
        import time

        def part_one(text: str) -> int:
            mode = text.strip()
            if mode == "bare_return":
                try:
                    time.sleep(2.0)
                except:  # noqa: E722
                    return 42
                return 0
            if mode == "base_reraise":
                try:
                    time.sleep(2.0)
                except BaseException:
                    raise RuntimeError("swallowed timeout")
                return 0
            return 42

        def part_two(text: str) -> int:
            return 0
        """,
    )
    cases = [
        TestCase("c_bare", "tier2", "timeout", 1, "bare_return", "42"),
        TestCase("c_reraise", "tier2", "timeout", 1, "base_reraise", "42"),
        TestCase("c_ok", "tier1", "timeout", 1, "ok", "42"),
    ]
    result = audit_script(_make_script_record(script), cases, timeout_s=0.15)
    by_id = {o.case_id: o for o in result.outcomes}

    assert by_id["c_bare"].status == "timeout"
    assert by_id["c_bare"].error_type == "TimeoutError"
    assert by_id["c_bare"].actual is None

    assert by_id["c_reraise"].status == "timeout"
    assert by_id["c_reraise"].error_type == "TimeoutError"
    assert by_id["c_reraise"].actual is None

    assert by_id["c_ok"].status == "pass"


def test_worker_disarms_timer_in_except_and_handles_alarm_sys_exit(
    tmp_path: Path,
) -> None:
    # Raising an exception whose __str__ sleeps past timeout_s must not re-fire
    # SIGALRM while worker formats the exception message.
    slow_str_script = _write_py(
        tmp_path / "slow_str.py",
        """
        import time

        class SlowStrError(RuntimeError):
            def __str__(self) -> str:
                time.sleep(0.35)
                return "slow formatted error"

        def part_one(text: str) -> int:
            raise SlowStrError("ignored")

        def part_two(text: str) -> int:
            return 0
        """,
    )
    slow_res = audit_script(
        _make_script_record(slow_str_script),
        [TestCase("c_slow_str", "tier1", "exc", 1, "x", "0")],
        timeout_s=0.15,
    )
    assert len(slow_res.outcomes) == 1
    assert slow_res.outcomes[0].status == "exception"
    assert slow_res.outcomes[0].error_type == "SlowStrError"
    assert slow_res.outcomes[0].error_message == "slow formatted error"

    # Catching the timeout BaseException and calling sys.exit(1) must still be
    # classified as timeout without terminating the batch worker.
    alarm_exit_script = _write_py(
        tmp_path / "alarm_exit.py",
        """
        import sys
        import time

        def part_one(text: str) -> int:
            if text.strip() == "alarm_exit":
                try:
                    time.sleep(2.0)
                except BaseException:
                    sys.exit(1)
            return 42

        def part_two(text: str) -> int:
            return 0
        """,
    )
    exit_res = audit_script(
        _make_script_record(alarm_exit_script),
        [
            TestCase("c_alarm_exit", "tier2", "timeout", 1, "alarm_exit", "42"),
            TestCase("c_after", "tier1", "timeout", 1, "ok", "42"),
        ],
        timeout_s=0.15,
    )
    by_id = {o.case_id: o for o in exit_res.outcomes}
    assert by_id["c_alarm_exit"].status == "timeout"
    assert by_id["c_alarm_exit"].error_type == "TimeoutError"
    assert by_id["c_alarm_exit"].actual is None
    assert by_id["c_after"].status == "pass"


def test_audit_script_import_error_and_missing_entry_points(tmp_path: Path) -> None:
    import_boom = _write_py(
        tmp_path / "import_boom.py",
        """
        raise ValueError("boom at import time")
        """,
    )
    boom_res = audit_script(
        _make_script_record(import_boom),
        [
            TestCase("p1", "tier1", "import", 1, "x", "1"),
            TestCase("p2", "tier2", "import", 2, "x", "2"),
        ],
        timeout_s=1.0,
    )
    assert [o.status for o in boom_res.outcomes] == ["exception", "exception"]
    assert all(o.error_type == "ValueError" for o in boom_res.outcomes)
    assert all(o.error_message == "boom at import time" for o in boom_res.outcomes)

    missing_fns = _write_py(
        tmp_path / "missing_fns.py",
        """
        VALUE = 123
        """,
    )
    missing_res = audit_script(
        _make_script_record(missing_fns),
        [
            TestCase("p1", "tier1", "missing", 1, "x", "1"),
            TestCase("p2", "tier2", "missing", 2, "x", "2"),
        ],
        timeout_s=1.0,
    )
    assert [o.status for o in missing_res.outcomes] == ["exception", "exception"]
    assert [o.error_type for o in missing_res.outcomes] == [
        "AttributeError",
        "AttributeError",
    ]
    assert "part_one" in (missing_res.outcomes[0].error_message or "")
    assert "part_two" in (missing_res.outcomes[1].error_message or "")


@pytest.mark.parametrize("bad_timeout", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_timeout_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    bad_timeout: float,
) -> None:
    script = _write_py(
        tmp_path / "initial.py",
        "def part_one(t): return 1\ndef part_two(t): return 2\n",
    )
    case = TestCase("c1", "tier1", "basic", 1, "x", "1")

    with pytest.raises(ValueError, match="timeout_s must be positive and finite"):
        audit_script(_make_script_record(script), [case], timeout_s=bad_timeout)

    with pytest.raises(ValueError, match="timeout_s must be positive and finite"):
        audit_day(_valid_spec(day=1), tmp_path, timeout_s=bad_timeout)

    payload = json.dumps(
        {"script_path": str(script), "timeout_s": bad_timeout, "cases": []}
    )
    monkeypatch.setattr(sys, "stdin", io.StringIO(payload))
    with pytest.raises(ValueError, match="timeout_s must be positive and finite"):
        worker.main()


def test_recursion_limit_restored_between_batch_cases(tmp_path: Path) -> None:
    script = _write_py(
        tmp_path / "initial.py",
        """
        import sys

        def part_one(text: str) -> int:
            mode = text.strip()
            if mode == "mutate":
                sys.setrecursionlimit(3456)
            return sys.getrecursionlimit()

        def part_two(text: str) -> int:
            return 0
        """,
    )
    cases = [
        TestCase("before", "tier1", "state", 1, "check", "0"),
        TestCase("mutate", "tier2", "state", 1, "mutate", "3456"),
        TestCase("after", "tier1", "state", 1, "check", "0"),
    ]
    result = audit_script(_make_script_record(script), cases, timeout_s=2.0)
    by_id = {o.case_id: o for o in result.outcomes}

    assert by_id["mutate"].status == "pass"
    assert by_id["mutate"].actual == "3456"
    assert by_id["before"].actual is not None
    assert by_id["after"].actual == by_id["before"].actual
    assert by_id["after"].actual != "3456"


def test_fallback_isolation_on_sys_exit(tmp_path: Path) -> None:
    script = _write_py(
        tmp_path / "initial.py",
        """
        import sys


        def part_one(text: str) -> int:
            mode = text.strip()
            if mode == "exit1":
                sys.exit(1)
            if mode == "exit0":
                sys.exit(0)
            return len(mode)


        def part_two(text: str) -> int:
            return 0
        """,
    )
    cases = [
        TestCase("before", "tier1", "crash", 1, "abc", "3"),
        TestCase("crash1", "tier2", "crash", 1, "exit1", "5"),
        TestCase("crash0", "tier2", "crash", 1, "exit0", "5"),
        TestCase("after", "tier1", "crash", 1, "hello", "5"),
    ]
    result = audit_script(_make_script_record(script), cases, timeout_s=1.0)
    by_id = {o.case_id: o for o in result.outcomes}

    assert by_id["before"].status == "pass"
    assert by_id["after"].status == "pass"
    assert by_id["crash1"].status == "exception"
    assert by_id["crash1"].error_type == "SubprocessError"
    assert by_id["crash0"].status == "exception"
    assert by_id["crash0"].error_type == "SubprocessError"


def test_outer_hard_timeout_fallback_when_sigalrm_ignored(tmp_path: Path) -> None:
    script = _write_py(
        tmp_path / "initial.py",
        """
        import signal
        import time


        def part_one(text: str) -> int:
            if text.strip() == "hang":
                signal.signal(signal.SIGALRM, signal.SIG_IGN)
                time.sleep(5.0)
                return 0
            return len(text.strip())


        def part_two(text: str) -> int:
            return 0
        """,
    )
    cases = [
        TestCase("ok_before", "tier1", "hang", 1, "abc", "3"),
        TestCase("ignored_sigalrm", "tier2", "hang", 1, "hang", "0"),
        TestCase("ok_after", "tier1", "hang", 1, "hello", "5"),
    ]
    result = audit_script(_make_script_record(script), cases, timeout_s=0.2)
    by_id = {o.case_id: o for o in result.outcomes}

    assert by_id["ok_before"].status == "pass"
    assert by_id["ok_after"].status == "pass"
    assert by_id["ignored_sigalrm"].status == "timeout"
    assert by_id["ignored_sigalrm"].error_type == "TimeoutError"
    assert (
        by_id["ignored_sigalrm"].error_message
        == "Exceeded timeout of 0.2s (worker killed)"
    )


def test_audit_script_tolerates_invalid_utf8_stderr(tmp_path: Path) -> None:
    script = _write_py(
        tmp_path / "initial.py",
        """
        import os
        import sys


        def part_one(text: str) -> int:
            os.write(2, b"\\xff\\xfe")
            if text.strip() == "crash":
                sys.exit(1)
            return len(text.strip())


        def part_two(text: str) -> int:
            return 0
        """,
    )
    cases = [
        TestCase("c_ok", "tier1", "stderr", 1, "hello", "5"),
        TestCase("c_crash", "tier2", "stderr", 1, "crash", "5"),
    ]
    result = audit_script(_make_script_record(script), cases, timeout_s=2.0)
    by_id = {o.case_id: o for o in result.outcomes}
    assert by_id["c_ok"].status == "pass"
    assert by_id["c_ok"].actual == "5"
    assert by_id["c_crash"].status == "exception"
    assert by_id["c_crash"].error_type == "SubprocessError"
    assert "\ufffd" in (by_id["c_crash"].error_message or "")


def test_audit_script_single_case_failure_branch(tmp_path: Path) -> None:
    exit_script = _write_py(
        tmp_path / "initial.py",
        """
        import sys

        def part_one(text: str) -> int:
            sys.exit(2)

        def part_two(text: str) -> int:
            return 0
        """,
    )
    single_case = [TestCase("only_crash", "tier1", "crash", 1, "x", "1")]
    crash_res = audit_script(
        _make_script_record(exit_script), single_case, timeout_s=1.0
    )
    assert len(crash_res.outcomes) == 1
    assert crash_res.outcomes[0].status == "exception"
    assert crash_res.outcomes[0].error_type == "SubprocessError"

    hang_script = _write_py(
        tmp_path / "refactored.py",
        """
        import signal
        import time

        def part_one(text: str) -> int:
            signal.signal(signal.SIGALRM, signal.SIG_IGN)
            time.sleep(5.0)
            return 0

        def part_two(text: str) -> int:
            return 0
        """,
    )
    hang_case = [TestCase("only_hang", "tier2", "hang", 1, "x", "0")]
    hang_res = audit_script(_make_script_record(hang_script), hang_case, timeout_s=0.1)
    assert len(hang_res.outcomes) == 1
    assert hang_res.outcomes[0].status == "timeout"
    assert hang_res.outcomes[0].error_type == "TimeoutError"


def test_validate_day_spec_pass_and_rejections(tmp_path: Path) -> None:
    _write_day_fixture(tmp_path, day=1, verified_answers={"1": "30", "2": "200"})
    spec = _valid_spec(day=1)
    cases = validate_day_spec(spec, tmp_path, year=2026)
    assert len(cases) == 3

    # Also accepts part_1 / part_2 keys in verified_answers.
    _write_day_fixture(
        tmp_path, day=2, verified_answers={"part_1": "30", "part_2": "200"}
    )
    assert len(validate_day_spec(_valid_spec(day=2), tmp_path, year=2026)) == 3

    # Accepts part_two_is_none when part 2 is absent from verified_answers.
    _write_day_fixture(tmp_path, day=12, verified_answers={"1": "30"})
    assert (
        len(
            validate_day_spec(
                _valid_spec(day=12, part_two_is_none=True), tmp_path, year=2026
            )
        )
        == 3
    )

    # Rejects non-None expected on part 2 when part_two_is_none is True.
    bad_p2_spec = DayAuditSpec(
        day=12,
        title="Bad P2",
        oracle_part_one=_sum_oracle,
        oracle_part_two=lambda _t: None,
        build_cases=lambda: [
            TestCase("t1", "tier1", "basic", 1, "1\n", "1"),
            TestCase("t2", "tier2", "edge", 2, "1\n", "not_none"),
        ],
        part_two_is_none=True,
    )
    with pytest.raises(ValueError, match="part_two_is_none is True"):
        validate_day_spec(bad_p2_spec, tmp_path, year=2026)

    # Rejects oracle mismatch on a test case.
    wrong_case_spec = DayAuditSpec(
        day=1,
        title="Wrong Case",
        oracle_part_one=_sum_oracle,
        oracle_part_two=_product_oracle,
        build_cases=lambda: [
            TestCase("t1", "tier1", "basic", 1, "2\n3\n", "999"),
            TestCase("t2", "tier2", "edge", 1, "4\n", "4"),
        ],
    )
    with pytest.raises(ValueError, match="oracle mismatch on case"):
        validate_day_spec(wrong_case_spec, tmp_path, year=2026)

    # Rejects duplicate case_id.
    dup_id_spec = DayAuditSpec(
        day=1,
        title="Dup ID",
        oracle_part_one=_sum_oracle,
        oracle_part_two=_product_oracle,
        build_cases=lambda: [
            TestCase("same", "tier1", "basic", 1, "1\n", "1"),
            TestCase("same", "tier2", "edge", 1, "2\n", "2"),
        ],
    )
    with pytest.raises(ValueError, match="duplicate case_id"):
        validate_day_spec(dup_id_spec, tmp_path, year=2026)

    # Rejects missing tier1.
    missing_tier1_spec = DayAuditSpec(
        day=1,
        title="No Tier 1",
        oracle_part_one=_sum_oracle,
        oracle_part_two=_product_oracle,
        build_cases=lambda: [TestCase("t2", "tier2", "edge", 1, "1\n", "1")],
    )
    with pytest.raises(ValueError, match="missing tier1"):
        validate_day_spec(missing_tier1_spec, tmp_path, year=2026)

    # Rejects missing tier2.
    missing_tier_spec = DayAuditSpec(
        day=1,
        title="No Tier 2",
        oracle_part_one=_sum_oracle,
        oracle_part_two=_product_oracle,
        build_cases=lambda: [TestCase("t1", "tier1", "basic", 1, "1\n", "1")],
    )
    with pytest.raises(ValueError, match="missing tier2"):
        validate_day_spec(missing_tier_spec, tmp_path, year=2026)

    # Rejects verified_answers mismatch on real input.txt (part 1 and part 2).
    _write_day_fixture(tmp_path, day=3, verified_answers={"1": "999", "2": "200"})
    with pytest.raises(ValueError, match="oracle_part_one mismatch on real input"):
        validate_day_spec(_valid_spec(day=3), tmp_path, year=2026)

    _write_day_fixture(tmp_path, day=4, verified_answers={"1": "30", "2": "999"})
    with pytest.raises(ValueError, match="oracle_part_two mismatch on real input"):
        validate_day_spec(_valid_spec(day=4), tmp_path, year=2026)

    # Rejects missing verified part 2 when part_two_is_none is False.
    _write_day_fixture(tmp_path, day=5, verified_answers={"1": "30"})
    with pytest.raises(ValueError, match="part_two_is_none=True"):
        validate_day_spec(
            _valid_spec(day=5, part_two_is_none=False), tmp_path, year=2026
        )

    # Wraps unexpected oracle exceptions on cases and real input as ValueError.
    def _boom_on_case(_text: str) -> int:
        raise RuntimeError("case crash")

    case_boom_spec = DayAuditSpec(
        day=1,
        title="Case Boom",
        oracle_part_one=_boom_on_case,
        oracle_part_two=_product_oracle,
        build_cases=lambda: [
            TestCase("t1_boom", "tier1", "basic", 1, "1\n", "1"),
            TestCase("t2_ok", "tier2", "edge", 2, "2\n", "2"),
        ],
    )
    with pytest.raises(
        ValueError,
        match=r"Day 1: oracle_part_one raised RuntimeError on case 't1_boom'",
    ):
        validate_day_spec(case_boom_spec, tmp_path, year=2026)

    def _boom_on_real_p2(text: str) -> int:
        if "10\n20\n" in text:
            raise KeyError("real crash")
        return _product_oracle(text)

    real_boom_spec = DayAuditSpec(
        day=1,
        title="Real Boom",
        oracle_part_one=_sum_oracle,
        oracle_part_two=_boom_on_real_p2,
        build_cases=_valid_spec(day=1).build_cases,
    )
    with pytest.raises(
        ValueError, match=r"Day 1: oracle_part_two raised KeyError on real input"
    ):
        validate_day_spec(real_boom_spec, tmp_path, year=2026)


@pytest.mark.parametrize(
    ("cases_factory", "exc_type", "match"),
    [
        (list, ValueError, "returned no test cases"),
        (
            lambda: cast(list[TestCase], ["not_a_test_case"]),
            TypeError,
            "expected TestCase",
        ),
        (
            lambda: [
                TestCase("   ", "tier1", "basic", 1, "1\n", "1"),
                TestCase("t2", "tier2", "edge", 1, "2\n", "2"),
            ],
            ValueError,
            "empty case_id",
        ),
        (
            lambda: [
                TestCase("t1", cast(Tier, "tier3"), "basic", 1, "1\n", "1"),
                TestCase("t2", "tier2", "edge", 1, "2\n", "2"),
            ],
            ValueError,
            "invalid tier",
        ),
        (
            lambda: [
                TestCase("t1", "tier1", "basic", cast(Part, 3), "1\n", "1"),
                TestCase("t2", "tier2", "edge", 1, "2\n", "2"),
            ],
            ValueError,
            "invalid part",
        ),
    ],
)
def test_validate_day_spec_case_level_rejections(
    tmp_path: Path,
    cases_factory: Callable[[], list[TestCase]],
    exc_type: type[Exception],
    match: str,
) -> None:
    _write_day_fixture(tmp_path, day=1, verified_answers={"1": "30", "2": "200"})
    spec = DayAuditSpec(
        day=1,
        title="Invalid Cases",
        oracle_part_one=_sum_oracle,
        oracle_part_two=_product_oracle,
        build_cases=cases_factory,
    )
    with pytest.raises(exc_type, match=match):
        validate_day_spec(spec, tmp_path, year=2026)


def test_validate_day_spec_results_part2_none_and_build_cases_errors(
    tmp_path: Path,
) -> None:
    # Missing verified_answers mapping in results.json.
    day_missing_va = tmp_path / "2026" / "day_06"
    day_missing_va.mkdir(parents=True, exist_ok=True)
    (day_missing_va / "input.txt").write_text("10\n20\n", encoding="utf-8")
    (day_missing_va / "results.json").write_text(
        json.dumps({"year": 2026, "day": 6}),
        encoding="utf-8",
    )
    with pytest.raises(TypeError, match="missing 'verified_answers' mapping"):
        validate_day_spec(_valid_spec(day=6), tmp_path, year=2026)

    # Missing Part 1 in verified_answers.
    _write_day_fixture(tmp_path, day=7, verified_answers={"2": "200"})
    with pytest.raises(ValueError, match="verified_answers missing part 1"):
        validate_day_spec(_valid_spec(day=7), tmp_path, year=2026)

    # part_two_is_none=True contradicted by a non-None verified answer.
    _write_day_fixture(tmp_path, day=8, verified_answers={"1": "30", "2": "200"})
    with pytest.raises(
        ValueError,
        match="part_two_is_none is True but verified_answers defines part 2",
    ):
        validate_day_spec(
            _valid_spec(day=8, part_two_is_none=True), tmp_path, year=2026
        )

    # part_two_is_none=True contradicted by oracle_part_two returning non-None.
    _write_day_fixture(tmp_path, day=9, verified_answers={"1": "30"})
    bad_oracle_p2_spec = DayAuditSpec(
        day=9,
        title="Contradicted Oracle P2",
        oracle_part_one=_sum_oracle,
        oracle_part_two=_product_oracle,
        build_cases=lambda: [
            TestCase("t1", "tier1", "basic", 1, "2\n3\n", "5"),
            TestCase("t2", "tier2", "edge", 1, "7\n", "7"),
        ],
        part_two_is_none=True,
    )
    with pytest.raises(
        ValueError,
        match="expected None because part_two_is_none is True",
    ):
        validate_day_spec(bad_oracle_p2_spec, tmp_path, year=2026)

    # build_cases() raising KeyError is wrapped as ValueError naming the day.
    def _boom_build_cases() -> list[TestCase]:
        raise KeyError("missing_fixture")

    boom_spec = DayAuditSpec(
        day=10,
        title="Build Cases Boom",
        oracle_part_one=_sum_oracle,
        oracle_part_two=_product_oracle,
        build_cases=_boom_build_cases,
    )
    with pytest.raises(
        ValueError,
        match=r"Day 10: build_cases\(\) raised KeyError",
    ):
        validate_day_spec(boom_spec, tmp_path, year=2026)
    with pytest.raises(
        ValueError,
        match=r"Day 10: build_cases\(\) raised KeyError",
    ):
        audit_day(boom_spec, tmp_path, year=2026)


def test_find_initial_consensus_disagreements(tmp_path: Path) -> None:
    dummy_path = tmp_path / "initial.py"

    def make_result(
        idx: int,
        phase: str,
        statuses: dict[str, tuple[OutcomeStatus, str | None]],
    ) -> ScriptAuditResult:
        record = _make_script_record(
            dummy_path,
            model_dir=f"model_{idx}",
            phase=phase,
        )
        outcomes = tuple(
            CaseOutcome(
                case_id=cid,
                tier="tier2",
                category="edge",
                part=1,
                status=status,
                expected="10",
                actual=actual,
                error_type="ValueError" if status == "exception" else None,
                error_message="bad" if status == "exception" else None,
                elapsed_ms=1.0,
            )
            for cid, (status, actual) in statuses.items()
        )
        return ScriptAuditResult(script=record, outcomes=outcomes)

    results = [
        # 4 initial scripts:
        # - c_majority: 3/4 fail (>50%) -> FLAGGED
        # - c_half: 2/4 fail (==50%) -> NOT flagged
        # - c_refactor_only: 0/4 initial fail, 2/2 refactored fail -> ok
        make_result(
            1,
            "initial",
            {
                "c_majority": ("wrong_answer", "9"),
                "c_half": ("wrong_answer", "8"),
                "c_refactor_only": ("pass", "10"),
            },
        ),
        make_result(
            2,
            "initial",
            {
                "c_majority": ("wrong_answer", "9"),
                "c_half": ("exception", None),
                "c_refactor_only": ("pass", "10"),
            },
        ),
        make_result(
            3,
            "initial",
            {
                "c_majority": ("wrong_answer", "11"),
                "c_half": ("pass", "10"),
                "c_refactor_only": ("pass", "10"),
            },
        ),
        make_result(
            4,
            "initial",
            {
                "c_majority": ("pass", "10"),
                "c_half": ("pass", "10"),
                "c_refactor_only": ("pass", "10"),
            },
        ),
        make_result(
            1,
            "refactored",
            {
                "c_majority": ("pass", "10"),
                "c_half": ("wrong_answer", "8"),
                "c_refactor_only": ("wrong_answer", "0"),
            },
        ),
        make_result(
            2,
            "refactored",
            {
                "c_majority": ("pass", "10"),
                "c_half": ("wrong_answer", "8"),
                "c_refactor_only": ("wrong_answer", "0"),
            },
        ),
    ]

    disagreements = find_initial_consensus_disagreements(results)
    assert len(disagreements) == 1
    item = disagreements[0]
    assert item["case_id"] == "c_majority"
    assert item["part"] == 1
    assert item["total_initial"] == 4
    assert item["failed_count"] == 3
    assert item["passed_count"] == 1
    assert item["most_common_wrong_answers"] == [
        {"answer": "9", "count": 2},
        {"answer": "11", "count": 1},
    ]


def test_format_summary_table_renders_consensus_disagreement(tmp_path: Path) -> None:
    dummy_path = tmp_path / "initial.py"
    results = [
        ScriptAuditResult(
            script=_make_script_record(
                dummy_path, day=3, model_dir=f"model_{idx}", phase="initial"
            ),
            outcomes=(
                CaseOutcome(
                    case_id="edge_case",
                    tier="tier2",
                    category="edge",
                    part=2,
                    status="wrong_answer" if idx < 2 else "pass",
                    expected="42",
                    actual="0" if idx < 2 else "42",
                    error_type=None,
                    error_message=None,
                    elapsed_ms=1.0,
                ),
            ),
        )
        for idx in range(3)
    ]
    table = format_summary_table(summarize_results(results))
    assert "Initial consensus disagreements (1):" in table
    assert "day 3 edge_case (part 2): 2/3 initial failed" in table


def test_audit_day_and_cli_smoke(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write_day_fixture(tmp_path, day=1, verified_answers={"1": "30", "2": "200"})
    good_src = """
        def part_one(text: str) -> int:
            return sum(int(line) for line in text.splitlines() if line.strip())

        def part_two(text: str) -> int:
            total = 1
            for line in text.splitlines():
                if line.strip():
                    total *= int(line)
            return total
    """
    bad_src = """
        def part_one(text: str) -> int:
            return 0

        def part_two(text: str) -> int:
            return 0
    """
    _write_py(
        tmp_path / "2026" / "day_01" / "gemini_4_neon" / "high" / "initial.py",
        good_src,
    )
    _write_py(
        tmp_path / "2026" / "day_01" / "gemini_4_neon" / "high" / "refactored.py",
        bad_src,
    )
    _write_py(
        tmp_path / "2026" / "day_01" / "claude_opus_5_6" / "high" / "initial.py",
        good_src,
    )

    spec = _valid_spec(day=1)
    filtered = audit_day(
        spec,
        tmp_path,
        year=2026,
        timeout_s=2.0,
        workers=2,
        phases={"initial"},
        models={"gemini_4_neon"},
    )
    assert len(filtered) == 1
    assert filtered[0].script.model_dir == "gemini_4_neon"
    assert all(o.status == "pass" for o in filtered[0].outcomes)

    summary = summarize_results(filtered)
    serialized = json.loads(json.dumps(summary))
    assert serialized["total_scripts"] == 1
    assert serialized["by_status"]["pass"] == 3
    assert serialized["by_phase"]["initial"]["scripts_all_pass"] == 1

    # Write a synthetic day_01.py for CLI validate and run --out.
    days_dir = tmp_path / "days"
    _write_py(
        days_dir / "day_01.py",
        """
        from scripts.generality.spec import DayAuditSpec, TestCase

        def _p1(text: str) -> int:
            return sum(int(line) for line in text.splitlines() if line.strip())

        def _p2(text: str) -> int:
            total = 1
            for line in text.splitlines():
                if line.strip():
                    total *= int(line)
            return total

        def get_spec() -> DayAuditSpec:
            return DayAuditSpec(
                day=1,
                title="CLI Day",
                oracle_part_one=_p1,
                oracle_part_two=_p2,
                build_cases=lambda: [
                    TestCase("t1", "tier1", "basic", 1, "2\\n3\\n", "5"),
                    TestCase("t2", "tier2", "edge", 2, "2\\n3\\n", "6"),
                ],
            )
        """,
    )

    rc_val = main(
        [
            "validate",
            "--day",
            "1",
            "--year",
            "2026",
            "--repo-root",
            str(tmp_path),
            "--days-dir",
            str(days_dir),
        ]
    )
    assert rc_val == 0
    val_out = capsys.readouterr().out
    assert "Day 01 (CLI Day): OK" in val_out

    out_json = tmp_path / "out" / "audit.json"
    rc_run = main(
        [
            "run",
            "--day",
            "1",
            "--year",
            "2026",
            "--timeout",
            "2.0",
            "--workers",
            "2",
            "--repo-root",
            str(tmp_path),
            "--days-dir",
            str(days_dir),
            "--out",
            str(out_json),
        ]
    )
    assert rc_run == 0
    run_out = capsys.readouterr().out
    assert "Audited 3 scripts" in run_out
    written = json.loads(out_json.read_text(encoding="utf-8"))
    assert written["total_scripts"] == 3
    assert written["by_phase"]["initial"]["scripts_all_pass"] == 2
    assert written["by_phase"]["refactored"]["scripts_all_pass"] == 0

    # Subprocess smoke test for `python -m scripts.generality --help`.
    help_proc = subprocess.run(
        [sys.executable, "-m", "scripts.generality", "--help"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert help_proc.returncode == 0
    assert "validate" in help_proc.stdout
    assert "run" in help_proc.stdout


def test_audit_day_parallel_workers_deterministic_order(tmp_path: Path) -> None:
    slow_first_src = """
        import time

        def part_one(text: str) -> int:
            time.sleep(0.05)
            return sum(int(line) for line in text.splitlines() if line.strip())

        def part_two(text: str) -> int:
            total = 1
            for line in text.splitlines():
                if line.strip():
                    total *= int(line)
            return total
    """
    fast_src = """
        def part_one(text: str) -> int:
            return sum(int(line) for line in text.splitlines() if line.strip())

        def part_two(text: str) -> int:
            total = 1
            for line in text.splitlines():
                if line.strip():
                    total *= int(line)
            return total
    """
    _write_py(
        tmp_path / "2026" / "day_01" / "claude_opus_5_6" / "high" / "initial.py",
        slow_first_src,
    )
    _write_py(
        tmp_path / "2026" / "day_01" / "gemini_4_neon" / "high" / "initial.py",
        fast_src,
    )
    _write_py(
        tmp_path / "2026" / "day_01" / "gemini_4_neon" / "high" / "refactored.py",
        fast_src,
    )

    results = audit_day(
        _valid_spec(day=1),
        tmp_path,
        year=2026,
        timeout_s=2.0,
        workers=2,
    )
    rel_paths = [result.script.rel_path for result in results]
    assert rel_paths == [
        "2026/day_01/claude_opus_5_6/high/initial.py",
        "2026/day_01/gemini_4_neon/high/initial.py",
        "2026/day_01/gemini_4_neon/high/refactored.py",
    ]
    assert all(
        outcome.status == "pass" for result in results for outcome in result.outcomes
    )


def test_cli_error_and_empty_days_paths(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    empty_days = tmp_path / "empty_days"
    empty_days.mkdir()
    rc_empty_val = main(["validate", "--days-dir", str(empty_days)])
    assert rc_empty_val == 0
    assert "No day specs discovered." in capsys.readouterr().out

    rc_empty_run = main(["run", "--days-dir", str(empty_days)])
    assert rc_empty_run == 0
    assert "No day specs discovered." in capsys.readouterr().out

    _write_day_fixture(tmp_path, day=1, verified_answers={"1": "999", "2": "200"})
    days_dir = tmp_path / "days"
    _write_py(
        days_dir / "day_01.py",
        """
        from scripts.generality.spec import DayAuditSpec, TestCase

        def get_spec() -> DayAuditSpec:
            return DayAuditSpec(
                day=1,
                title="Bad Day",
                oracle_part_one=lambda t: 30,
                oracle_part_two=lambda t: 200,
                build_cases=lambda: [
                    TestCase("t1", "tier1", "basic", 1, "x", "30"),
                    TestCase("t2", "tier2", "edge", 2, "x", "200"),
                ],
            )
        """,
    )

    rc_val_fail = main(
        [
            "validate",
            "--day",
            "1",
            "--year",
            "2026",
            "--repo-root",
            str(tmp_path),
            "--days-dir",
            str(days_dir),
        ]
    )
    assert rc_val_fail == 1
    assert "Validation failed:" in capsys.readouterr().err

    rc_unknown_day = main(
        [
            "validate",
            "--day",
            "99",
            "--repo-root",
            str(tmp_path),
            "--days-dir",
            str(days_dir),
        ]
    )
    assert rc_unknown_day == 1
    assert "Day 99 spec not found" in capsys.readouterr().err

    # CLI validate catches unexpected oracle exceptions cleanly and exits 1.
    crash_days_dir = tmp_path / "crash_days"
    _write_py(
        crash_days_dir / "day_01.py",
        """
        from scripts.generality.spec import DayAuditSpec, TestCase

        def _crash(text: str) -> int:
            raise RuntimeError("oracle exploded")

        def get_spec() -> DayAuditSpec:
            return DayAuditSpec(
                day=1,
                title="Crash Day",
                oracle_part_one=_crash,
                oracle_part_two=lambda t: 0,
                build_cases=lambda: [
                    TestCase("t1", "tier1", "basic", 1, "x", "0"),
                    TestCase("t2", "tier2", "edge", 2, "x", "0"),
                ],
            )
        """,
    )
    rc_oracle_crash = main(
        [
            "validate",
            "--day",
            "1",
            "--year",
            "2026",
            "--repo-root",
            str(tmp_path),
            "--days-dir",
            str(crash_days_dir),
        ]
    )
    assert rc_oracle_crash == 1
    err_out = capsys.readouterr().err
    assert "Validation failed:" in err_out
    assert "RuntimeError" in err_out

    # CLI run catches ValueError (such as non-positive --timeout) cleanly.
    rc_bad_timeout = main(
        [
            "run",
            "--day",
            "1",
            "--timeout",
            "0",
            "--repo-root",
            str(tmp_path),
            "--days-dir",
            str(days_dir),
        ]
    )
    assert rc_bad_timeout == 1
    assert "timeout_s must be positive" in capsys.readouterr().err

    # CLI run rejects non-finite --timeout (e.g. inf) cleanly.
    rc_inf_timeout = main(
        [
            "run",
            "--day",
            "1",
            "--timeout",
            "inf",
            "--repo-root",
            str(tmp_path),
            "--days-dir",
            str(days_dir),
        ]
    )
    assert rc_inf_timeout == 1
    assert "timeout_s must be positive and finite" in capsys.readouterr().err

    # CLI validate and run catch broken day module imports cleanly and exit 1.
    broken_import_dir = tmp_path / "broken_import_days"
    _write_py(
        broken_import_dir / "day_01.py",
        """
        import nonexistent_mod
        """,
    )
    with pytest.raises(ValueError, match=r"day_01\.py.*ModuleNotFoundError"):
        discover_days(broken_import_dir)

    rc_broken_val = main(["validate", "--days-dir", str(broken_import_dir)])
    assert rc_broken_val == 1
    broken_val_err = capsys.readouterr().err
    assert "Error:" in broken_val_err
    assert "day_01.py" in broken_val_err

    rc_broken_run = main(["run", "--days-dir", str(broken_import_dir)])
    assert rc_broken_run == 1
    broken_run_err = capsys.readouterr().err
    assert "Error:" in broken_run_err
    assert "day_01.py" in broken_run_err

    # CLI validate and run catch build_cases() exceptions cleanly and exit 1.
    boom_cases_dir = tmp_path / "boom_cases_days"
    _write_py(
        boom_cases_dir / "day_01.py",
        """
        from scripts.generality.spec import DayAuditSpec

        def _boom():
            raise KeyError("bad_case_key")

        def get_spec() -> DayAuditSpec:
            return DayAuditSpec(
                day=1,
                title="Boom Cases",
                oracle_part_one=lambda t: 0,
                oracle_part_two=lambda t: 0,
                build_cases=_boom,
            )
        """,
    )
    rc_boom_val = main(
        [
            "validate",
            "--day",
            "1",
            "--repo-root",
            str(tmp_path),
            "--days-dir",
            str(boom_cases_dir),
        ]
    )
    assert rc_boom_val == 1
    assert "Day 1: build_cases() raised KeyError" in capsys.readouterr().err

    rc_boom_run = main(
        [
            "run",
            "--day",
            "1",
            "--repo-root",
            str(tmp_path),
            "--days-dir",
            str(boom_cases_dir),
        ]
    )
    assert rc_boom_run == 1
    assert "Day 1: build_cases() raised KeyError" in capsys.readouterr().err
