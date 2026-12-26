"""Isolated subprocess worker for executing generality audit test cases."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import math
import signal
import sys
import time
from pathlib import Path
from types import FrameType, ModuleType
from typing import cast

from scripts.generality.spec import OutcomeStatus, Part, Tier, normalize_answer

MAX_ERROR_MESSAGE_CHARS = 500


class _CaseTimeoutError(BaseException):
    """Raised by SIGALRM when a single test case exceeds its time budget."""


def _load_fresh_module(script_path: Path, module_name: str) -> ModuleType:
    """Load a standalone script into a fresh module with cold global state.

    Args:
        script_path: Absolute path to the Python script under test.
        module_name: Unique synthetic module name for sys.modules.

    Returns:
        The freshly executed module object.

    Raises:
        RuntimeError: If importlib cannot create a module spec or loader.
    """
    spec = importlib.util.spec_from_file_location(module_name, script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load module from {script_path}")
    module = importlib.util.module_from_spec(spec)
    # Register before exec so postponed annotations and dataclasses resolve.
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop(module_name, None)
        raise
    return module


def _format_error_message(exc: Exception) -> str:
    """Return a concise single-line representation of an exception message.

    Args:
        exc: Exception raised by the target script.

    Returns:
        Normalized error message truncated to MAX_ERROR_MESSAGE_CHARS.
    """
    collapsed = " ".join(str(exc).split())
    if len(collapsed) <= MAX_ERROR_MESSAGE_CHARS:
        return collapsed
    return f"{collapsed[: MAX_ERROR_MESSAGE_CHARS - 3]}..."


def run_case(
    script_path: Path,
    case: dict[str, object],
    timeout_s: float,
    index: int,
) -> dict[str, object]:
    """Execute one test case against a cold-loaded copy of script_path.

    Args:
        script_path: Path to the solution script to import and invoke.
        case: Serialized TestCase dictionary from the worker payload.
        timeout_s: Per-case timeout in seconds enforced via SIGALRM.
        index: Zero-based case index used to mint a fresh module name.

    Returns:
        JSON-serializable dictionary matching CaseOutcome fields.
    """
    case_id = str(case["case_id"])
    tier = cast(Tier, case["tier"])
    category = str(case["category"])
    part = cast(Part, case["part"])
    text = str(case["text"])
    expected_raw = case.get("expected")
    expected = None if expected_raw is None else normalize_answer(expected_raw)

    module_name = f"_aoc_generality_target_{index}"
    fn_name = "part_one" if part == 1 else "part_two"

    status: OutcomeStatus
    actual: str | None = None
    error_type: str | None = None
    error_message: str | None = None

    alarm_fired = False

    def _handle_alarm(signum: int, frame: FrameType | None) -> None:
        nonlocal alarm_fired
        del signum, frame
        alarm_fired = True
        raise _CaseTimeoutError("Case timed out")

    prev_recursion_limit = sys.getrecursionlimit()
    prev_handler = signal.signal(signal.SIGALRM, _handle_alarm)
    t0 = time.perf_counter()
    try:
        signal.setitimer(signal.ITIMER_REAL, timeout_s)
        with contextlib.redirect_stdout(io.StringIO()):
            module = _load_fresh_module(script_path, module_name)
            fn = getattr(module, fn_name, None)
            if fn is None:
                raise AttributeError(
                    f"Missing function {fn_name!r} in {script_path.name}"
                )
            if not callable(fn):
                raise TypeError(
                    f"Attribute {fn_name!r} in {script_path.name} is not callable"
                )
            raw_result = fn(text)
        # Disarm immediately after execution so late alarms cannot fire below.
        signal.setitimer(signal.ITIMER_REAL, 0.0)
        if alarm_fired:
            raise _CaseTimeoutError("Case timed out")
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        actual = normalize_answer(raw_result)
        status = "pass" if actual == expected else "wrong_answer"
    except _CaseTimeoutError:
        signal.setitimer(signal.ITIMER_REAL, 0.0)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        status = "timeout"
        error_type = "TimeoutError"
        error_message = f"Exceeded timeout of {timeout_s:g}s"
    except Exception as exc:  # noqa: BLE001
        signal.setitimer(signal.ITIMER_REAL, 0.0)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if alarm_fired:
            status = "timeout"
            error_type = "TimeoutError"
            error_message = f"Exceeded timeout of {timeout_s:g}s"
        else:
            status = "exception"
            error_type = type(exc).__name__
            error_message = _format_error_message(exc)
    except BaseException:
        signal.setitimer(signal.ITIMER_REAL, 0.0)
        if not alarm_fired:
            raise
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        status = "timeout"
        error_type = "TimeoutError"
        error_message = f"Exceeded timeout of {timeout_s:g}s"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0.0)
        signal.signal(signal.SIGALRM, prev_handler)
        sys.setrecursionlimit(prev_recursion_limit)
        sys.modules.pop(module_name, None)

    return {
        "case_id": case_id,
        "tier": tier,
        "category": category,
        "part": part,
        "status": status,
        "expected": expected,
        "actual": actual,
        "error_type": error_type,
        "error_message": error_message,
        "elapsed_ms": elapsed_ms,
    }


def main() -> int:
    """Read a JSON batch payload from stdin and emit outcome JSON on stdout.

    Returns:
        Process exit code (0 on success).

    Raises:
        TypeError: If payload 'cases' is not a list.
        ValueError: If timeout_s is not positive and finite.
    """
    payload = json.loads(sys.stdin.read())
    script_path = Path(str(payload["script_path"]))
    timeout_s = float(payload["timeout_s"])
    if not math.isfinite(timeout_s) or timeout_s <= 0:
        raise ValueError(f"timeout_s must be positive and finite, got {timeout_s}")

    raw_cases = payload["cases"]
    if not isinstance(raw_cases, list):
        raise TypeError("Payload 'cases' must be a list")

    outcomes = [
        run_case(script_path, case, timeout_s, index)
        for index, case in enumerate(raw_cases)
    ]
    sys.stdout.write(json.dumps(outcomes))
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
