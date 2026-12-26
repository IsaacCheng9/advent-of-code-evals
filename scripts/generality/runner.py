"""Runner, validator, consensus checker, summarizer, and CLI for generality."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import cast

from scripts.generality.days import discover_days
from scripts.generality.spec import (
    CaseOutcome,
    DayAuditSpec,
    OutcomeStatus,
    Part,
    ScriptAuditResult,
    ScriptRecord,
    TestCase,
    normalize_answer,
)

DAY_DIR_RE = re.compile(r"^day_(\d+)$")
KNOWN_PHASES = frozenset(
    {
        "initial",
        "refactored",
        "refactored_2",
        "refactored_3",
        "maintainable",
        "maintainable_guarded",
    }
)
SWAP_PREFIX = "refactored_from_"
VALID_TIERS = frozenset({"tier1", "tier2"})
VALID_PARTS = frozenset({1, 2})
VALID_STATUSES = frozenset({"pass", "wrong_answer", "exception", "timeout"})
STATUS_ORDER: tuple[OutcomeStatus, ...] = (
    "pass",
    "wrong_answer",
    "exception",
    "timeout",
)
PACKAGE_ROOT = Path(__file__).resolve().parents[2]
MAX_STDERR_CHARS = 300


def _classify_stem(stem: str, path: Path) -> tuple[str, str | None]:
    """Map a script filename stem to its (phase, source_model) pair.

    Args:
        stem: Filename without the .py suffix.
        path: Full path used in error reporting.

    Returns:
        Tuple of (phase, source_model), where source_model is set only for
        cross-model swap refactors.

    Raises:
        ValueError: If stem does not match any known phase convention.
    """
    if stem in KNOWN_PHASES:
        return stem, None
    if stem.startswith(SWAP_PREFIX):
        source_model = stem.removeprefix(SWAP_PREFIX)
        if source_model:
            return "swap", source_model
    raise ValueError(f"Unrecognised script phase stem {stem!r} at {path}")


def discover_scripts(
    repo_root: Path,
    year: int = 2026,
    day: int | None = None,
) -> list[ScriptRecord]:
    """Discover archived solution scripts under <year>/day_<dd>.

    Ignores __init__.py, private files/directories starting with '_', and
    hidden directories starting with '.'.

    Args:
        repo_root: Root directory of the repository.
        year: Advent of Code year directory to scan.
        day: Optional day number to restrict discovery to a single day.

    Returns:
        Deterministically sorted list of ScriptRecord entries.
    """
    year_dir = repo_root / str(year)
    if not year_dir.is_dir():
        return []

    day_dirs: list[tuple[int, Path]] = []
    for entry in year_dir.iterdir():
        if not entry.is_dir():
            continue
        match = DAY_DIR_RE.fullmatch(entry.name)
        if match is None:
            continue
        day_num = int(match.group(1))
        if day is not None and day_num != day:
            continue
        day_dirs.append((day_num, entry))

    records: list[ScriptRecord] = []
    for day_num, day_dir in sorted(day_dirs, key=lambda item: item[0]):
        for model_entry in sorted(day_dir.iterdir()):
            if not model_entry.is_dir() or model_entry.name.startswith(("_", ".")):
                continue
            for effort_entry in sorted(model_entry.iterdir()):
                if not effort_entry.is_dir() or effort_entry.name.startswith(
                    ("_", ".")
                ):
                    continue
                for script_path in sorted(effort_entry.glob("*.py")):
                    if script_path.name.startswith("_"):
                        continue
                    phase, source_model = _classify_stem(script_path.stem, script_path)
                    rel_path = script_path.relative_to(repo_root).as_posix()
                    records.append(
                        ScriptRecord(
                            day=day_num,
                            model_dir=model_entry.name,
                            effort=effort_entry.name,
                            phase=phase,
                            source_model=source_model,
                            rel_path=rel_path,
                            abs_path=script_path.resolve(),
                        )
                    )

    records.sort(key=lambda r: (r.day, r.model_dir, r.effort, r.rel_path))
    return records


def _worker_env() -> dict[str, str]:
    """Build a subprocess environment with PACKAGE_ROOT on PYTHONPATH."""
    env = os.environ.copy()
    root_str = str(PACKAGE_ROOT)
    existing = env.get("PYTHONPATH")
    if existing:
        parts = existing.split(os.pathsep)
        if root_str not in parts:
            env["PYTHONPATH"] = f"{root_str}{os.pathsep}{existing}"
    else:
        env["PYTHONPATH"] = root_str
    return env


def _serialize_cases(cases: Sequence[TestCase]) -> list[dict[str, object]]:
    """Serialize TestCase instances into the JSON structure worker.py reads."""
    return [
        {
            "case_id": case.case_id,
            "tier": case.tier,
            "category": case.category,
            "part": case.part,
            "text": case.text,
            "expected": case.expected,
        }
        for case in cases
    ]


def _parse_worker_outcomes(
    stdout: str,
    cases: Sequence[TestCase],
) -> tuple[CaseOutcome, ...] | None:
    """Parse and validate JSON outcomes emitted by worker.py.

    Args:
        stdout: Standard output captured from the worker subprocess.
        cases: Expected sequence of TestCase objects in payload order.

    Returns:
        Tuple of CaseOutcome objects on success, or None if output is invalid
        or does not match the expected cases.
    """
    try:
        parsed = json.loads(stdout)
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, list) or len(parsed) != len(cases):
        return None

    outcomes: list[CaseOutcome] = []
    for item, case in zip(parsed, cases, strict=True):
        if not isinstance(item, dict):
            return None
        if item.get("case_id") != case.case_id:
            return None
        status = item.get("status")
        if status not in VALID_STATUSES:
            return None
        actual_raw = item.get("actual")
        error_type_raw = item.get("error_type")
        error_msg_raw = item.get("error_message")
        elapsed_raw = item.get("elapsed_ms", 0.0)
        if not isinstance(elapsed_raw, (int, float)):
            return None
        outcomes.append(
            CaseOutcome(
                case_id=case.case_id,
                tier=case.tier,
                category=case.category,
                part=case.part,
                status=cast(OutcomeStatus, status),
                expected=case.expected,
                actual=None if actual_raw is None else str(actual_raw),
                error_type=None if error_type_raw is None else str(error_type_raw),
                error_message=None if error_msg_raw is None else str(error_msg_raw),
                elapsed_ms=float(elapsed_raw),
            )
        )
    return tuple(outcomes)


def _format_subprocess_error(returncode: int, stderr: str) -> str:
    """Create a concise error description for a failed worker subprocess."""
    detail = " ".join(stderr.split())
    if len(detail) > MAX_STDERR_CHARS:
        detail = f"{detail[: MAX_STDERR_CHARS - 3]}..."
    base = (
        f"Worker exited with code {returncode}"
        if returncode != 0
        else "Worker produced invalid output (exit code 0)"
    )
    return f"{base}: {detail}" if detail else base


def _invoke_worker(
    script: ScriptRecord,
    cases: Sequence[TestCase],
    timeout_s: float,
    hard_timeout_s: float,
) -> tuple[tuple[CaseOutcome, ...] | None, str | None, float]:
    """Run worker.py in a subprocess for a batch of cases.

    Args:
        script: ScriptRecord for the target script.
        cases: Non-empty sequence of TestCase items to execute.
        timeout_s: Per-case SIGALRM timeout forwarded to worker.py.
        hard_timeout_s: Outer subprocess wall-clock timeout in seconds.

    Returns:
        Tuple of (outcomes_or_none, failure_reason_or_none, elapsed_ms).
        failure_reason is "timeout" when subprocess.TimeoutExpired occurred,
        an error message string when the worker crashed or emitted bad JSON,
        or None on success.
    """
    payload = json.dumps(
        {
            "script_path": str(script.abs_path),
            "timeout_s": timeout_s,
            "cases": _serialize_cases(cases),
        }
    )
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "scripts.generality.worker"],
            input=payload,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=hard_timeout_s,
            env=_worker_env(),
            check=False,
        )
    except subprocess.TimeoutExpired:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return None, "timeout", elapsed_ms

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    if proc.returncode != 0:
        return (
            None,
            _format_subprocess_error(proc.returncode, proc.stderr),
            elapsed_ms,
        )

    outcomes = _parse_worker_outcomes(proc.stdout, cases)
    if outcomes is None:
        return (
            None,
            _format_subprocess_error(proc.returncode, proc.stderr),
            elapsed_ms,
        )
    return outcomes, None, elapsed_ms


def _single_case_failure_outcome(
    case: TestCase,
    failure_reason: str,
    timeout_s: float,
    elapsed_ms: float,
) -> CaseOutcome:
    """Build a CaseOutcome when an isolated single-case subprocess fails."""
    if failure_reason == "timeout":
        return CaseOutcome(
            case_id=case.case_id,
            tier=case.tier,
            category=case.category,
            part=case.part,
            status="timeout",
            expected=case.expected,
            actual=None,
            error_type="TimeoutError",
            error_message=f"Exceeded timeout of {timeout_s:g}s (worker killed)",
            elapsed_ms=elapsed_ms,
        )
    return CaseOutcome(
        case_id=case.case_id,
        tier=case.tier,
        category=case.category,
        part=case.part,
        status="exception",
        expected=case.expected,
        actual=None,
        error_type="SubprocessError",
        error_message=failure_reason,
        elapsed_ms=elapsed_ms,
    )


def audit_script(
    script: ScriptRecord,
    cases: Sequence[TestCase],
    timeout_s: float = 5.0,
) -> ScriptAuditResult:
    """Audit one solution script across all provided test cases.

    Runs the full case list in a single worker subprocess first for speed. If
    the batch worker crashes (for example via sys.exit or a segfault), emits
    invalid JSON, or hits the outer wall-clock timeout (for example when
    SIGALRM is ignored or blocked in C code), falls back to running each case
    in its own isolated subprocess so sibling cases are never tainted.

    Args:
        script: ScriptRecord identifying the script to test.
        cases: Sequence of TestCase items to evaluate.
        timeout_s: Per-case timeout budget in seconds.

    Returns:
        ScriptAuditResult containing one CaseOutcome per input TestCase.

    Raises:
        ValueError: If timeout_s is not positive and finite.
    """
    _validate_timeout_s(timeout_s)
    if not cases:
        return ScriptAuditResult(script=script, outcomes=())

    # Scale startup overhead with timeout_s so short-timeout tests stay fast
    # while production runs (timeout_s >= 2.5s) keep a full 5s grace window.
    startup_grace_s = min(5.0, max(1.0, timeout_s * 2.0))
    batch_timeout_s = timeout_s * len(cases) + startup_grace_s
    outcomes, failure_reason, elapsed_ms = _invoke_worker(
        script,
        cases,
        timeout_s=timeout_s,
        hard_timeout_s=batch_timeout_s,
    )
    if outcomes is not None:
        return ScriptAuditResult(script=script, outcomes=outcomes)

    if len(cases) == 1:
        assert failure_reason is not None
        single = _single_case_failure_outcome(
            cases[0], failure_reason, timeout_s, elapsed_ms
        )
        return ScriptAuditResult(script=script, outcomes=(single,))

    isolated_outcomes: list[CaseOutcome] = []
    single_hard_timeout = timeout_s + startup_grace_s
    for case in cases:
        single_outcomes, single_reason, single_elapsed_ms = _invoke_worker(
            script,
            (case,),
            timeout_s=timeout_s,
            hard_timeout_s=single_hard_timeout,
        )
        if single_outcomes is not None:
            isolated_outcomes.append(single_outcomes[0])
        else:
            assert single_reason is not None
            isolated_outcomes.append(
                _single_case_failure_outcome(
                    case, single_reason, timeout_s, single_elapsed_ms
                )
            )
    return ScriptAuditResult(script=script, outcomes=tuple(isolated_outcomes))


def audit_day(
    spec: DayAuditSpec,
    repo_root: Path,
    *,
    year: int = 2026,
    timeout_s: float = 5.0,
    workers: int = 4,
    phases: set[str] | None = None,
    models: set[str] | None = None,
) -> list[ScriptAuditResult]:
    """Audit all matching archived scripts for a single day specification.

    Args:
        spec: DayAuditSpec providing test cases for the day.
        repo_root: Root directory of the repository.
        year: Advent of Code year directory to scan.
        timeout_s: Per-case timeout budget in seconds.
        workers: Maximum number of concurrent worker subprocesses.
        phases: Optional allowlist of script phases (e.g. {'initial'}).
        models: Optional allowlist of model directory names.

    Returns:
        Deterministically sorted list of ScriptAuditResult objects.

    Raises:
        ValueError: If timeout_s is not positive and finite, build_cases()
            raises an exception, or a script has an unrecognised phase stem.
    """
    _validate_timeout_s(timeout_s)
    cases = _build_spec_cases(spec)
    scripts = discover_scripts(repo_root, year=year, day=spec.day)
    if phases is not None:
        scripts = [script for script in scripts if script.phase in phases]
    if models is not None:
        scripts = [script for script in scripts if script.model_dir in models]
    if not scripts:
        return []

    max_workers = max(1, workers)
    if max_workers == 1 or len(scripts) == 1:
        return [audit_script(script, cases, timeout_s=timeout_s) for script in scripts]

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        results = list(
            executor.map(
                lambda script: audit_script(script, cases, timeout_s=timeout_s),
                scripts,
            )
        )
    return results


def _validate_timeout_s(timeout_s: float) -> None:
    """Validate that a per-case timeout is positive and finite."""
    if not math.isfinite(timeout_s) or timeout_s <= 0:
        raise ValueError(f"timeout_s must be positive and finite, got {timeout_s}")


def _build_spec_cases(spec: DayAuditSpec) -> list[TestCase]:
    """Invoke spec.build_cases() and wrap unexpected errors as ValueError."""
    try:
        return spec.build_cases()
    except Exception as exc:
        raise ValueError(
            f"Day {spec.day}: build_cases() raised {type(exc).__name__}: {exc}"
        ) from exc


def _lookup_verified_answer(
    verified_answers: dict[str, object],
    part: Part,
) -> tuple[bool, str | None]:
    """Look up a verified answer under '1'/'2' or 'part_1'/'part_2'."""
    for key in (str(part), f"part_{part}"):
        if key in verified_answers:
            return True, normalize_answer(verified_answers[key])
    return False, None


def _invoke_oracle(
    oracle: Callable[[str], object],
    text: str,
    *,
    day: int,
    part: Part,
    context: str,
) -> str | None:
    """Invoke a day oracle and wrap unexpected exceptions as ValueError."""
    oracle_name = "oracle_part_one" if part == 1 else "oracle_part_two"
    try:
        return normalize_answer(oracle(text))
    except Exception as exc:
        raise ValueError(
            f"Day {day}: {oracle_name} raised {type(exc).__name__} on {context}: {exc}"
        ) from exc


def validate_day_spec(
    spec: DayAuditSpec,
    repo_root: Path,
    year: int = 2026,
) -> list[TestCase]:
    """Validate a DayAuditSpec against its oracles and repo ground truth.

    Checks that both tier1 and tier2 cases are present, case IDs are unique,
    parts are valid, every test case matches its oracle, and the oracles agree
    with verified_answers on the day's real input.txt.

    Args:
        spec: DayAuditSpec to validate.
        repo_root: Root directory of the repository.
        year: Advent of Code year directory containing day_<dd>.

    Returns:
        The validated list of TestCase objects returned by spec.build_cases().

    Raises:
        FileNotFoundError: If input.txt or results.json is missing.
        TypeError: If build_cases() yields a non-TestCase or results.json
            lacks a verified_answers mapping.
        ValueError: If any structural or oracle validation check fails.
    """
    cases = _build_spec_cases(spec)
    if not isinstance(cases, list) or not cases:
        raise ValueError(f"Day {spec.day}: build_cases() returned no test cases")

    seen_ids: set[str] = set()
    has_tier1 = False
    has_tier2 = False

    for case in cases:
        if not isinstance(case, TestCase):
            raise TypeError(
                f"Day {spec.day}: expected TestCase, got {type(case).__name__}"
            )
        if not case.case_id or not case.case_id.strip():
            raise ValueError(f"Day {spec.day}: empty case_id is not allowed")
        if case.case_id in seen_ids:
            raise ValueError(f"Day {spec.day}: duplicate case_id {case.case_id!r}")
        seen_ids.add(case.case_id)

        if case.tier not in VALID_TIERS:
            raise ValueError(
                f"Day {spec.day}: case {case.case_id!r} has invalid tier {case.tier!r}"
            )
        if case.tier == "tier1":
            has_tier1 = True
        else:
            has_tier2 = True

        if case.part not in VALID_PARTS:
            raise ValueError(
                f"Day {spec.day}: case {case.case_id!r} has invalid part {case.part!r}"
            )
        if spec.part_two_is_none and case.part == 2 and case.expected is not None:
            raise ValueError(
                f"Day {spec.day}: case {case.case_id!r} expects {case.expected!r} "
                "for part 2, but part_two_is_none is True"
            )

        oracle = spec.oracle_part_one if case.part == 1 else spec.oracle_part_two
        actual = _invoke_oracle(
            oracle,
            case.text,
            day=spec.day,
            part=case.part,
            context=f"case {case.case_id!r}",
        )
        if actual != case.expected:
            raise ValueError(
                f"Day {spec.day}: oracle mismatch on case {case.case_id!r} "
                f"(part {case.part}): expected {case.expected!r}, got {actual!r}"
            )

    if not has_tier1:
        raise ValueError(f"Day {spec.day}: missing tier1 test cases")
    if not has_tier2:
        raise ValueError(f"Day {spec.day}: missing tier2 test cases")

    day_dir = repo_root / str(year) / f"day_{spec.day:02d}"
    input_path = day_dir / "input.txt"
    results_path = day_dir / "results.json"
    raw_input = input_path.read_text(encoding="utf-8")
    results_data = json.loads(results_path.read_text(encoding="utf-8"))
    verified_raw = results_data.get("verified_answers")
    if not isinstance(verified_raw, dict):
        raise TypeError(
            f"Day {spec.day}: {results_path} missing 'verified_answers' mapping"
        )

    has_v1, verified_p1 = _lookup_verified_answer(verified_raw, 1)
    if not has_v1:
        raise ValueError(
            f"Day {spec.day}: verified_answers missing part 1 in {results_path}"
        )
    actual_p1 = _invoke_oracle(
        spec.oracle_part_one,
        raw_input,
        day=spec.day,
        part=1,
        context="real input",
    )
    if actual_p1 != verified_p1:
        raise ValueError(
            f"Day {spec.day}: oracle_part_one mismatch on real input: "
            f"expected {verified_p1!r}, got {actual_p1!r}"
        )

    has_v2, verified_p2 = _lookup_verified_answer(verified_raw, 2)
    actual_p2 = _invoke_oracle(
        spec.oracle_part_two,
        raw_input,
        day=spec.day,
        part=2,
        context="real input",
    )
    if spec.part_two_is_none:
        if has_v2 and verified_p2 is not None:
            raise ValueError(
                f"Day {spec.day}: part_two_is_none is True but verified_answers "
                f"defines part 2 as {verified_p2!r}"
            )
        if actual_p2 is not None:
            raise ValueError(
                f"Day {spec.day}: oracle_part_two returned {actual_p2!r} on real "
                "input, expected None because part_two_is_none is True"
            )
    else:
        if not has_v2:
            raise ValueError(
                f"Day {spec.day}: verified_answers missing part 2 in {results_path} "
                "(set part_two_is_none=True if day has no part 2)"
            )
        if actual_p2 != verified_p2:
            raise ValueError(
                f"Day {spec.day}: oracle_part_two mismatch on real input: "
                f"expected {verified_p2!r}, got {actual_p2!r}"
            )

    return cases


def find_initial_consensus_disagreements(
    results: Sequence[ScriptAuditResult],
) -> list[dict[str, object]]:
    """Flag test cases where strictly more than half of initial scripts fail.

    High initial-script failure rates on a synthetic case often signal an
    under-specified edge case or a bug in the oracle rather than a refactor
    regression, so surfacing them helps audit spec quality.

    Args:
        results: Sequence of ScriptAuditResult objects (all phases allowed;
            only phase == 'initial' scripts are inspected).

    Returns:
        List of dictionaries describing each flagged (day, case_id, part)
        entry, including failure counts and most common wrong answers.
    """
    grouped: dict[tuple[int, str, Part], list[CaseOutcome]] = defaultdict(list)
    for result in results:
        if result.script.phase != "initial":
            continue
        for outcome in result.outcomes:
            key = (result.script.day, outcome.case_id, outcome.part)
            grouped[key].append(outcome)

    disagreements: list[dict[str, object]] = []
    for (day, case_id, part), outcomes in grouped.items():
        total = len(outcomes)
        failed = sum(1 for outcome in outcomes if outcome.status != "pass")
        if failed * 2 <= total:
            continue

        status_counts: Counter[str] = Counter(outcome.status for outcome in outcomes)
        wrong_answers: Counter[str | None] = Counter(
            outcome.actual for outcome in outcomes if outcome.status == "wrong_answer"
        )
        ranked_wrong = sorted(
            wrong_answers.items(),
            key=lambda item: (-item[1], "" if item[0] is None else item[0]),
        )
        sample = outcomes[0]
        disagreements.append(
            {
                "day": day,
                "case_id": case_id,
                "part": part,
                "tier": sample.tier,
                "category": sample.category,
                "expected": sample.expected,
                "total_initial": total,
                "failed_count": failed,
                "passed_count": total - failed,
                "failure_rate": round(failed / total, 4),
                "status_counts": {
                    status: status_counts.get(status, 0) for status in STATUS_ORDER
                },
                "most_common_wrong_answers": [
                    {"answer": answer, "count": count} for answer, count in ranked_wrong
                ],
            }
        )

    disagreements.sort(
        key=lambda item: (
            -cast(int, item["failed_count"]),
            cast(int, item["day"]),
            cast(str, item["case_id"]),
            cast(int, item["part"]),
        )
    )
    return disagreements


def _empty_bucket(include_scripts: bool = False) -> dict[str, int]:
    """Initialize a zeroed status-counter dict for summary aggregation."""
    bucket: dict[str, int] = {}
    if include_scripts:
        bucket["scripts"] = 0
        bucket["scripts_all_pass"] = 0
    bucket["total"] = 0
    for status in STATUS_ORDER:
        bucket[status] = 0
    return bucket


def _record_bucket(
    bucket: dict[str, int],
    outcomes: Sequence[CaseOutcome],
    include_scripts: bool = False,
) -> None:
    """Add one script's outcomes into a summary bucket."""
    if include_scripts:
        bucket["scripts"] += 1
        if all(outcome.status == "pass" for outcome in outcomes):
            bucket["scripts_all_pass"] += 1
    for outcome in outcomes:
        bucket["total"] += 1
        bucket[outcome.status] += 1


def summarize_results(results: Sequence[ScriptAuditResult]) -> dict[str, object]:
    """Aggregate audit results into a JSON-serializable summary report.

    Args:
        results: Sequence of ScriptAuditResult objects to aggregate.

    Returns:
        Dictionary with totals by status, tier, phase, model, and day, plus
        initial consensus disagreements and per-script detailed outcomes.
    """
    by_status: dict[str, int] = {status: 0 for status in STATUS_ORDER}
    by_tier: dict[str, dict[str, int]] = {
        "tier1": _empty_bucket(),
        "tier2": _empty_bucket(),
    }
    by_phase: dict[str, dict[str, int]] = {}
    by_model: dict[str, dict[str, int]] = {}
    by_day: dict[str, dict[str, int]] = {}
    script_entries: list[dict[str, object]] = []
    total_outcomes = 0

    for result in results:
        script = result.script
        outcomes = result.outcomes
        phase_bucket = by_phase.setdefault(
            script.phase, _empty_bucket(include_scripts=True)
        )
        model_bucket = by_model.setdefault(
            script.model_dir, _empty_bucket(include_scripts=True)
        )
        day_key = str(script.day)
        day_bucket = by_day.setdefault(day_key, _empty_bucket(include_scripts=True))

        _record_bucket(phase_bucket, outcomes, include_scripts=True)
        _record_bucket(model_bucket, outcomes, include_scripts=True)
        _record_bucket(day_bucket, outcomes, include_scripts=True)

        script_status_counts: dict[str, int] = {status: 0 for status in STATUS_ORDER}
        for outcome in outcomes:
            total_outcomes += 1
            by_status[outcome.status] += 1
            script_status_counts[outcome.status] += 1
            tier_bucket = by_tier[outcome.tier]
            tier_bucket["total"] += 1
            tier_bucket[outcome.status] += 1

        script_entries.append(
            {
                "day": script.day,
                "model_dir": script.model_dir,
                "effort": script.effort,
                "phase": script.phase,
                "source_model": script.source_model,
                "rel_path": script.rel_path,
                "all_pass": all(outcome.status == "pass" for outcome in outcomes),
                "status_counts": script_status_counts,
                "outcomes": [
                    {
                        "case_id": outcome.case_id,
                        "tier": outcome.tier,
                        "category": outcome.category,
                        "part": outcome.part,
                        "status": outcome.status,
                        "expected": outcome.expected,
                        "actual": outcome.actual,
                        "error_type": outcome.error_type,
                        "error_message": outcome.error_message,
                        "elapsed_ms": round(outcome.elapsed_ms, 3),
                    }
                    for outcome in outcomes
                ],
            }
        )

    return {
        "total_scripts": len(results),
        "total_outcomes": total_outcomes,
        "by_status": by_status,
        "by_tier": by_tier,
        "by_phase": dict(sorted(by_phase.items())),
        "by_model": dict(sorted(by_model.items())),
        "by_day": dict(sorted(by_day.items(), key=lambda item: int(item[0]))),
        "initial_consensus_disagreements": find_initial_consensus_disagreements(
            results
        ),
        "scripts": script_entries,
    }


def _format_bucket_table(
    heading: str,
    buckets: dict[str, dict[str, int]],
    include_scripts: bool = False,
) -> list[str]:
    """Render a compact ASCII table for one summary breakdown section."""
    if not buckets:
        return []
    lines = [f"\n{heading}:"]
    if include_scripts:
        header = (
            f"  {'Name':<22} {'Scripts':>7} {'AllPass':>7} "
            f"{'Pass':>6} {'Wrong':>6} {'Exc':>5} {'Time':>5}"
        )
    else:
        header = (
            f"  {'Name':<22} {'Total':>7} {'Pass':>6} "
            f"{'Wrong':>6} {'Exc':>5} {'Time':>5}"
        )
    lines.append(header)
    for name, counts in buckets.items():
        if include_scripts:
            lines.append(
                f"  {name:<22} {counts['scripts']:>7} {counts['scripts_all_pass']:>7} "
                f"{counts['pass']:>6} {counts['wrong_answer']:>6} "
                f"{counts['exception']:>5} {counts['timeout']:>5}"
            )
        else:
            lines.append(
                f"  {name:<22} {counts['total']:>7} {counts['pass']:>6} "
                f"{counts['wrong_answer']:>6} {counts['exception']:>5} "
                f"{counts['timeout']:>5}"
            )
    return lines


def format_summary_table(summary: dict[str, object]) -> str:
    """Format a summarize_results dictionary as a concise terminal report."""
    by_status = cast(dict[str, int], summary["by_status"])
    by_tier = cast(dict[str, dict[str, int]], summary["by_tier"])
    by_phase = cast(dict[str, dict[str, int]], summary["by_phase"])
    by_model = cast(dict[str, dict[str, int]], summary["by_model"])
    by_day = cast(dict[str, dict[str, int]], summary["by_day"])
    disagreements = cast(
        list[dict[str, object]], summary["initial_consensus_disagreements"]
    )

    summary_line = (
        f"Audited {summary['total_scripts']} scripts "
        f"({summary['total_outcomes']} case evaluations): "
        f"pass={by_status['pass']}, wrong={by_status['wrong_answer']}, "
        f"exception={by_status['exception']}, timeout={by_status['timeout']}"
    )
    lines = [summary_line]
    lines.extend(_format_bucket_table("By Tier", by_tier, include_scripts=False))
    lines.extend(_format_bucket_table("By Phase", by_phase, include_scripts=True))
    lines.extend(_format_bucket_table("By Model", by_model, include_scripts=True))
    lines.extend(_format_bucket_table("By Day", by_day, include_scripts=True))

    if disagreements:
        lines.append(f"\nInitial consensus disagreements ({len(disagreements)}):")
        for item in disagreements:
            lines.append(
                f"  day {item['day']} {item['case_id']} (part {item['part']}): "
                f"{item['failed_count']}/{item['total_initial']} initial failed"
            )
    return "\n".join(lines)


def _select_specs(
    specs: dict[int, DayAuditSpec],
    requested_days: Sequence[int] | None,
) -> list[DayAuditSpec]:
    """Select requested day specs or return all discovered specs in order."""
    if not requested_days:
        return [specs[day] for day in sorted(specs)]
    selected: list[DayAuditSpec] = []
    for day in sorted(set(requested_days)):
        if day not in specs:
            raise ValueError(f"Day {day} spec not found")
        selected.append(specs[day])
    return selected


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser for python -m scripts.generality."""
    parser = argparse.ArgumentParser(
        prog="python -m scripts.generality",
        description="Validate and run Advent of Code generality audits.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser(
        "validate",
        help="Validate discovered day specs against their oracles and results.json.",
    )
    validate_parser.add_argument(
        "--day",
        type=int,
        action="append",
        help="Day number to validate (repeatable; defaults to all discovered days).",
    )
    validate_parser.add_argument(
        "--year",
        type=int,
        default=2026,
        help="Advent of Code year directory (default: 2026).",
    )
    validate_parser.add_argument(
        "--repo-root",
        type=Path,
        default=PACKAGE_ROOT,
        help="Repository root path (defaults to current repository).",
    )
    validate_parser.add_argument(
        "--days-dir",
        type=Path,
        default=None,
        help="Override directory containing day_*.py spec modules.",
    )

    run_parser = subparsers.add_parser(
        "run",
        help="Run generality audit test cases across archived solution scripts.",
    )
    run_parser.add_argument(
        "--day",
        type=int,
        action="append",
        help="Day number to audit (repeatable; defaults to all discovered days).",
    )
    run_parser.add_argument(
        "--year",
        type=int,
        default=2026,
        help="Advent of Code year directory (default: 2026).",
    )
    run_parser.add_argument(
        "--timeout",
        type=float,
        default=5.0,
        help="Per-case timeout in seconds (default: 5.0).",
    )
    run_parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Maximum parallel worker subprocesses (default: 4).",
    )
    run_parser.add_argument(
        "--phase",
        action="append",
        help="Filter to one or more script phases (repeatable).",
    )
    run_parser.add_argument(
        "--model",
        action="append",
        help="Filter to one or more model directory names (repeatable).",
    )
    run_parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional path to write full JSON summary output.",
    )
    run_parser.add_argument(
        "--repo-root",
        type=Path,
        default=PACKAGE_ROOT,
        help="Repository root path (defaults to current repository).",
    )
    run_parser.add_argument(
        "--days-dir",
        type=Path,
        default=None,
        help="Override directory containing day_*.py spec modules.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for validating specs and running generality audits.

    Args:
        argv: Optional argument list; defaults to sys.argv[1:].

    Returns:
        Exit status code (0 on success, 1 on validation or discovery error).
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    repo_root: Path = args.repo_root.resolve()

    try:
        specs = discover_days(days_dir=args.days_dir)
        selected = _select_specs(specs, args.day)
    except (FileNotFoundError, RuntimeError, TypeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.command == "validate":
        if not selected:
            print("No day specs discovered.")
            return 0
        for spec in selected:
            try:
                cases = validate_day_spec(spec, repo_root, year=args.year)
            except (FileNotFoundError, TypeError, ValueError) as exc:
                print(f"Validation failed: {exc}", file=sys.stderr)
                return 1
            tier1_count = sum(1 for case in cases if case.tier == "tier1")
            tier2_count = sum(1 for case in cases if case.tier == "tier2")
            print(
                f"Day {spec.day:02d} ({spec.title}): OK "
                f"({len(cases)} cases: tier1={tier1_count}, tier2={tier2_count})"
            )
        return 0

    phases = set(args.phase) if args.phase else None
    models = set(args.model) if args.model else None
    try:
        _validate_timeout_s(args.timeout)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    all_results: list[ScriptAuditResult] = []
    if not selected:
        print("No day specs discovered.")
    for spec in selected:
        try:
            all_results.extend(
                audit_day(
                    spec,
                    repo_root,
                    year=args.year,
                    timeout_s=args.timeout,
                    workers=args.workers,
                    phases=phases,
                    models=models,
                )
            )
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    summary = summarize_results(all_results)
    if selected:
        print(format_summary_table(summary))
    if args.out is not None:
        out_path: Path = args.out
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            f"{json.dumps(summary, indent=2)}\n",
            encoding="utf-8",
        )
    return 0
