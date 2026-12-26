"""Shared generality audit framework for Advent of Code solutions."""

from __future__ import annotations

from scripts.generality.days import discover_days
from scripts.generality.runner import (
    audit_day,
    audit_script,
    discover_scripts,
    find_initial_consensus_disagreements,
    format_summary_table,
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

__all__ = [
    "CaseOutcome",
    "DayAuditSpec",
    "OutcomeStatus",
    "Part",
    "ScriptAuditResult",
    "ScriptRecord",
    "TestCase",
    "Tier",
    "audit_day",
    "audit_script",
    "discover_days",
    "discover_scripts",
    "find_initial_consensus_disagreements",
    "format_summary_table",
    "normalize_answer",
    "summarize_results",
    "validate_day_spec",
]
