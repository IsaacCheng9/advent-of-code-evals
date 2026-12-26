"""Core data types and helpers for the Advent of Code generality audit."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Literal

Tier = Literal["tier1", "tier2"]
Part = Literal[1, 2]
OutcomeStatus = Literal["pass", "wrong_answer", "exception", "timeout"]


@dataclass(frozen=True, slots=True)
class TestCase:
    """Single generality test case for one Advent of Code puzzle part."""

    __test__: ClassVar[bool] = False

    case_id: str
    tier: Tier
    category: str
    part: Part
    text: str
    expected: str | None
    description: str = ""


@dataclass(frozen=True, slots=True)
class DayAuditSpec:
    """Specification binding a day's oracles to its generality test cases."""

    day: int
    title: str
    oracle_part_one: Callable[[str], object]
    oracle_part_two: Callable[[str], object]
    build_cases: Callable[[], list[TestCase]]
    part_two_is_none: bool = False


@dataclass(frozen=True, slots=True)
class ScriptRecord:
    """Metadata locating one archived solution script in the repository."""

    day: int
    model_dir: str
    effort: str
    phase: str
    source_model: str | None
    rel_path: str
    abs_path: Path


@dataclass(frozen=True, slots=True)
class CaseOutcome:
    """Execution outcome for one test case against one solution script."""

    case_id: str
    tier: Tier
    category: str
    part: Part
    status: OutcomeStatus
    expected: str | None
    actual: str | None
    error_type: str | None
    error_message: str | None
    elapsed_ms: float


@dataclass(frozen=True, slots=True)
class ScriptAuditResult:
    """Complete set of case outcomes for one audited solution script."""

    script: ScriptRecord
    outcomes: tuple[CaseOutcome, ...]


def normalize_answer(value: object) -> str | None:
    """Normalize a solution or oracle return value for exact comparison.

    Args:
        value: Raw value returned by a solution function or reference oracle.

    Returns:
        None when value is None, otherwise str(value) with surrounding
        whitespace stripped.
    """
    if value is None:
        return None
    return str(value).strip()
