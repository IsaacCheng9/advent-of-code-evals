"""Unit tests for the Advent of Code 2026 Day 7 generality audit spec."""

from __future__ import annotations

import re
import sys
from fractions import Fraction
from pathlib import Path
from typing import Literal

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
# Add repo root for `uv run pytest` when package=false omits CWD from sys.path.
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.generality.days import discover_days
from scripts.generality.days.day_07 import (
    _build_case_entries,
    build_cases,
    get_spec,
    oracle_part_one,
    oracle_part_two,
)
from scripts.generality.runner import validate_day_spec

_STRICT_AT_RE = re.compile(r"^([A-Z]+) is at (-?\d+),(-?\d+)$")
_STRICT_OFFSET_RE = re.compile(r"^([A-Z]+) is ([+-]\d+),([+-]\d+) from ([A-Z]+)$")
_STRICT_BETWEEN_RE = re.compile(r"^([A-Z]+) is between ([A-Z]+) and ([A-Z]+)$")

type _ParsedRule = (
    tuple[Literal["at"], str, int, int]
    | tuple[Literal["offset"], str, int, int, str]
    | tuple[Literal["between"], str, str, str]
)


def _parse_strict_rules(text: str) -> list[_ParsedRule]:
    """Parse Day 7 text using strict problem.txt grammar rules.

    Args:
        text: Raw puzzle input text.

    Returns:
        List of structured rule tuples matching ``at``, ``offset``, or
        ``between``.

    Raises:
        AssertionError: If any non-empty line violates strict problem.txt
            formatting.
    """
    parsed: list[_ParsedRule] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if match := _STRICT_AT_RE.fullmatch(line):
            parsed.append(
                ("at", match.group(1), int(match.group(2)), int(match.group(3)))
            )
        elif match := _STRICT_OFFSET_RE.fullmatch(line):
            parsed.append(
                (
                    "offset",
                    match.group(1),
                    int(match.group(2)),
                    int(match.group(3)),
                    match.group(4),
                )
            )
        elif match := _STRICT_BETWEEN_RE.fullmatch(line):
            parsed.append(("between", match.group(1), match.group(2), match.group(3)))
        else:
            raise AssertionError(f"Line violates strict grammar: {line!r}")
    return parsed


def _iterative_substitute(
    text: str,
    *,
    bidirectional: bool,
    floor_div: bool = False,
) -> dict[str, tuple[Fraction, Fraction]]:
    """Run iterative one-unknown-at-a-time substitution until a fixpoint.

    Args:
        text: Raw Day 7 puzzle input text.
        bidirectional: If True, also solve RHS unknowns from known LHS/sibling
            variables. If False, solve only LHS from RHS.
        floor_div: If True, compute midpoint coordinates with integer floor
            division ``// 2`` to simulate the classic integer-midpoint bug.

    Returns:
        Mapping from resolved variable names to their coordinates.
    """
    rules = _parse_strict_rules(text)
    known: dict[str, tuple[Fraction, Fraction]] = {}
    changed = True
    while changed:
        changed = False
        for rule in rules:
            if rule[0] == "at":
                _, name, x, y = rule
                if name not in known:
                    known[name] = (Fraction(x), Fraction(y))
                    changed = True
            elif rule[0] == "offset":
                _, lhs, dx, dy, rhs = rule
                if lhs not in known and rhs in known:
                    rx, ry = known[rhs]
                    known[lhs] = (rx + dx, ry + dy)
                    changed = True
                elif bidirectional and rhs not in known and lhs in known:
                    lx, ly = known[lhs]
                    known[rhs] = (lx - dx, ly - dy)
                    changed = True
            else:
                _, mid, left, right = rule
                if mid not in known and left in known and right in known:
                    lx, ly = known[left]
                    rx, ry = known[right]
                    if floor_div:
                        mx = Fraction(int(lx + rx) // 2)
                        my = Fraction(int(ly + ry) // 2)
                    else:
                        mx = (lx + rx) / 2
                        my = (ly + ry) / 2
                    known[mid] = (mx, my)
                    changed = True
                elif (
                    bidirectional
                    and left not in known
                    and mid in known
                    and right in known
                ):
                    mx, my = known[mid]
                    rx, ry = known[right]
                    known[left] = (2 * mx - rx, 2 * my - ry)
                    changed = True
                elif (
                    bidirectional
                    and right not in known
                    and mid in known
                    and left in known
                ):
                    mx, my = known[mid]
                    lx, ly = known[left]
                    known[right] = (2 * mx - lx, 2 * my - ly)
                    changed = True
    return known


def test_discover_days_loads_day_07() -> None:
    """discover_days() discovers and loads the Day 7 audit specification."""
    specs = discover_days()
    assert 7 in specs
    spec = specs[7]
    assert spec.day == 7
    assert spec.title == "Lava Flows"
    assert spec.part_two_is_none is False


def test_validate_day_spec_passes() -> None:
    """Verify validate_day_spec() on Day 7 cases and the real input."""
    spec = get_spec()
    cases = validate_day_spec(spec, REPO_ROOT)
    assert len(cases) > 0
    raw_input = (REPO_ROOT / "2026" / "day_07" / "input.txt").read_text(
        encoding="utf-8"
    )
    assert oracle_part_one(raw_input) == "17193,13857"
    assert oracle_part_two(raw_input) == "10066,19624"


def test_build_cases_deterministic_and_complete() -> None:
    """build_cases() is deterministic and covers Tier 1 and Tier 2 suites."""
    cases_first = build_cases()
    cases_second = build_cases()
    assert cases_first == cases_second

    by_id = {case.case_id: case for case in cases_first}
    assert len(by_id) == len(cases_first)

    tier1 = [case for case in cases_first if case.tier == "tier1"]
    tier2 = [case for case in cases_first if case.tier == "tier2"]
    assert len(tier1) >= 5
    assert len(tier2) >= 18

    assert by_id["t1_example_p1"].expected == "10185,13797"
    assert by_id["t1_example_p1"].part == 1

    tier1_categories = {case.category for case in tier1}
    assert {"worked_example", "acyclic_dag", "coupled_part2"} <= tier1_categories

    tier2_categories = {case.category for case in tier2}
    expected_tier2 = {
        "coupled_part1",
        "rational_intermediates",
        "negative_and_zero",
        "underdetermined_components",
        "redundant_equations",
        "adversarial_ordering",
        "large_coordinates",
        "edge_names_and_direct",
    }
    assert expected_tier2 <= tier2_categories


def test_all_generated_systems_match_planted_witness() -> None:
    """Every rule in every generated case holds identically on its witness."""
    entries = _build_case_entries()
    assert len(entries) == len(build_cases())

    for entry in entries:
        rules = _parse_strict_rules(entry.case.text)
        assert len(rules) > 0, entry.case.case_id
        witness = entry.witness

        for rule in rules:
            if rule[0] == "at":
                _, name, x, y = rule
                assert name in witness, (entry.case.case_id, name)
                assert witness[name] == (Fraction(x), Fraction(y)), (
                    entry.case.case_id,
                    rule,
                )
            elif rule[0] == "offset":
                _, lhs, dx, dy, rhs = rule
                assert lhs in witness and rhs in witness, (
                    entry.case.case_id,
                    rule,
                )
                lx, ly = witness[lhs]
                rx, ry = witness[rhs]
                assert (lx - rx, ly - ry) == (Fraction(dx), Fraction(dy)), (
                    entry.case.case_id,
                    rule,
                )
            else:
                _, mid, left, right = rule
                assert mid in witness and left in witness and right in witness, (
                    entry.case.case_id,
                    rule,
                )
                mx, my = witness[mid]
                lx, ly = witness[left]
                rx, ry = witness[right]
                assert (2 * mx, 2 * my) == (lx + rx, ly + ry), (
                    entry.case.case_id,
                    rule,
                )

        target = "SHOVEL" if entry.case.part == 1 else "X"
        tx, ty = witness[target]
        assert tx.denominator == 1 and ty.denominator == 1
        assert entry.case.expected == f"{tx.numerator},{ty.numerator}"


def _measure_target_dependency_dag(
    text: str,
    target: str,
) -> tuple[int, int, set[str]]:
    """Measure ancestor count, max depth, and rule kinds feeding ``target``.

    Args:
        text: Raw Day 7 puzzle input text with unique LHS rules.
        target: Target location name to walk backwards from.

    Returns:
        Tuple of ``(ancestor_count, max_depth, reachable_rule_kinds)``.
    """
    rules = _parse_strict_rules(text)
    deps: dict[str, tuple[str, ...]] = {}
    kinds: dict[str, str] = {}
    for rule in rules:
        lhs = rule[1]
        assert lhs not in deps, lhs
        kinds[lhs] = rule[0]
        if rule[0] == "at":
            deps[lhs] = ()
        elif rule[0] == "offset":
            deps[lhs] = (rule[4],)
        else:
            deps[lhs] = (rule[2], rule[3])

    depths: dict[str, int] = {}
    visiting: set[str] = set()

    def walk(node: str) -> int:
        if node in depths:
            return depths[node]
        assert node not in visiting, node
        visiting.add(node)
        parents = deps[node]
        depth = 0 if not parents else 1 + max(walk(parent) for parent in parents)
        visiting.remove(node)
        depths[node] = depth
        return depth

    target_depth = walk(target)
    ancestors = set(depths) - {target}
    reachable_kinds = {kinds[node] for node in depths}
    return len(ancestors), target_depth, reachable_kinds


def test_acyclic_dag_cases_have_deep_full_dependency_graphs() -> None:
    """Tier 1 DAG cases feed SHOVEL from all main variables at depth."""
    by_id = {case.case_id: case for case in build_cases()}

    for case_id, expected_main_size, min_depth in (
        ("t1_dag_p1_s1", 45, 6),
        ("t1_dag_p1_s2", 140, 8),
    ):
        ancestors, shovel_depth, reachable_kinds = _measure_target_dependency_dag(
            by_id[case_id].text,
            "SHOVEL",
        )
        assert ancestors == expected_main_size - 1, case_id
        assert shovel_depth >= min_depth, case_id
        assert {"at", "offset", "between"} <= reachable_kinds, case_id


def test_coupled_cases_genuinely_stall_iterative_substitution() -> None:
    """Coupled cases stall both LHS-only and bidirectional substitution."""
    by_id = {case.case_id: case for case in build_cases()}

    # Acyclic Tier 1 Part 1 cases resolve via plain LHS-only substitution.
    for case_id in ("t1_example_p1", "t1_dag_p1_s1", "t1_dag_p1_s2"):
        solved = _iterative_substitute(by_id[case_id].text, bidirectional=False)
        assert "SHOVEL" in solved
        sx, sy = solved["SHOVEL"]
        assert f"{sx.numerator},{sy.numerator}" == by_id[case_id].expected

    # Coupled Part 1 and Part 2 cases stall both substitution variants.
    coupled_ids = (
        ("t1_coupled_p2_s1", "X"),
        ("t1_coupled_p2_s2", "X"),
        ("t2_coupled_p1_small", "SHOVEL"),
        ("t2_coupled_p1_medium", "SHOVEL"),
        ("t2_rational_thirds_coupled_p1", "SHOVEL"),
        ("t2_rational_thirds_coupled_p2", "X"),
    )
    for case_id, target in coupled_ids:
        case = by_id[case_id]
        lhs_only = _iterative_substitute(case.text, bidirectional=False)
        bidir = _iterative_substitute(case.text, bidirectional=True)
        assert target not in lhs_only, f"{case_id} solved by LHS substitution"
        assert target not in bidir, f"{case_id} solved by bidir substitution"


def test_tier2_stress_properties() -> None:
    """Verify structural invariants of each Tier 2 stress category."""
    entries = {entry.case.case_id: entry for entry in _build_case_entries()}

    # Half-integer acyclic intermediates break integer floor division '// 2'.
    for case_id, target in (
        ("t2_half_int_acyclic_p1", "SHOVEL"),
        ("t2_half_int_acyclic_p2", "X"),
    ):
        entry = entries[case_id]
        assert any(
            pt[0].denominator > 1 or pt[1].denominator > 1
            for pt in entry.witness.values()
        )
        truncated = _iterative_substitute(
            entry.case.text,
            bidirectional=False,
            floor_div=True,
        )
        tx, ty = truncated[target]
        assert f"{tx.numerator},{ty.numerator}" != entry.case.expected

    # Denominator-3 coupled intermediates have non-power-of-two denominators.
    thirds = entries["t2_rational_thirds_coupled_p1"]
    assert any(
        pt[0].denominator == 3 or pt[1].denominator == 3
        for pt in thirds.witness.values()
    )

    # Negative and zero cases cover 0,0, negative targets, and signed +/-0.
    neg_a_p1 = entries["t2_neg_zero_a_p1"].case
    neg_a_p2 = entries["t2_neg_zero_a_p2"].case
    neg_b_p1 = entries["t2_neg_zero_b_p1"].case
    neg_b_p2 = entries["t2_neg_zero_b_p2"].case
    assert neg_a_p1.expected == "0,0"
    assert neg_a_p2.expected is not None and neg_a_p2.expected.startswith("-")
    assert neg_b_p1.expected is not None and neg_b_p1.expected.startswith("-")
    assert neg_b_p2.expected == "0,0"
    assert "+0,-0" in neg_a_p1.text
    assert "-0,+0" in neg_a_p1.text
    assert "+0,+0" in neg_a_p1.text

    # Underdetermined case has fewer equations than variables.
    under = entries["t2_underdetermined_p1"]
    under_rules = _parse_strict_rules(under.case.text)
    assert len(under_rules) < len(under.witness)

    # Redundant case has strictly more equations than variables, exact
    # duplicates, and swapped-endpoint 'between' duplicates in both components.
    red = entries["t2_redundant_p1"]
    red_lines = [line for line in red.case.text.splitlines() if line.strip()]
    assert len(red_lines) > len(red.witness)
    assert len(set(red_lines)) < len(red_lines)
    red_between = {
        (rule[1], rule[2], rule[3])
        for rule in _parse_strict_rules(red.case.text)
        if rule[0] == "between"
    }
    swapped_midpoints = {
        lhs
        for lhs, left, right in red_between
        if left != right and (lhs, right, left) in red_between
    }
    assert any(name == "SHOVEL" or name.startswith("RS") for name in swapped_midpoints)
    assert any(name == "X" or name.startswith("RX") for name in swapped_midpoints)

    # Reverse chain puts SHOVEL on line 1.
    rev_lines = entries["t2_reverse_chain_p1"].case.text.splitlines()
    assert rev_lines[0].startswith("SHOVEL is ")

    # Large coordinates reach at least 10^7 scale.
    large = entries["t2_large_coords_p1"]
    assert any(
        abs(pt[0]) >= 10_000_000 or abs(pt[1]) >= 10_000_000
        for pt in large.witness.values()
    )


def test_oracle_rejects_invalid_and_unsolvable_inputs() -> None:
    """Oracle raises ValueError on malformed, inconsistent, or free inputs."""
    with pytest.raises(ValueError, match="Unrecognized"):
        oracle_part_one("SHOVEL equals 1,2\n")

    with pytest.raises(ValueError, match="Inconsistent"):
        oracle_part_one("SHOVEL is at 1,2\nSHOVEL is at 3,4\n")

    with pytest.raises(ValueError, match="Inconsistent"):
        oracle_part_one("SHOVEL is at 1,2\nSHOVEL is at 1,4\n")

    with pytest.raises(ValueError, match="not uniquely determined"):
        oracle_part_one("A is at 1,2\n")

    with pytest.raises(ValueError, match="free variables"):
        oracle_part_two("X is +1,+2 from Y\n")

    with pytest.raises(ValueError, match="non-integer"):
        oracle_part_one("A is at 0,0\nB is at 1,0\nSHOVEL is between A and B\n")
