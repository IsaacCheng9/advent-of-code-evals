"""Advent of Code 2026 Day 7: Lava Flows."""

import re
import sys
from collections import defaultdict, deque
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

type Point = tuple[Fraction, Fraction]

AT_PATTERN = re.compile(r"([A-Z]+) is at ([+-]?\d+),([+-]?\d+)")
FROM_PATTERN = re.compile(r"([A-Z]+) is ([+-]?\d+),([+-]?\d+) from ([A-Z]+)")
BETWEEN_PATTERN = re.compile(r"([A-Z]+) is between ([A-Z]+) and ([A-Z]+)")


@dataclass(frozen=True, slots=True)
class AtRule:
    """Direct coordinate assignment for a location."""

    target: str
    x: int
    y: int


@dataclass(frozen=True, slots=True)
class OffsetRule:
    """Coordinate definition relative to another location."""

    target: str
    dx: int
    dy: int
    source: str


@dataclass(frozen=True, slots=True)
class MidpointRule:
    """Coordinate definition halfway between two locations."""

    target: str
    first: str
    second: str


type Rule = AtRule | OffsetRule | MidpointRule


def _parse_rules(text: str) -> list[Rule]:
    """Parse location instructions from puzzle input.

    Args:
        text: Raw puzzle input text.

    Returns:
        Parsed location rules in input order.

    Raises:
        ValueError: If any non-empty line does not match a known rule format.
    """
    rules: list[Rule] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if match := AT_PATTERN.fullmatch(line):
            target, x_str, y_str = match.groups()
            rules.append(AtRule(target, int(x_str), int(y_str)))
        elif match := FROM_PATTERN.fullmatch(line):
            target, dx_str, dy_str, source = match.groups()
            rules.append(OffsetRule(target, int(dx_str), int(dy_str), source))
        elif match := BETWEEN_PATTERN.fullmatch(line):
            target, first, second = match.groups()
            rules.append(MidpointRule(target, first, second))
        else:
            raise ValueError(f"Unrecognized instruction: {line!r}")
    return rules


def _rule_to_equation(
    rule: Rule, var_index: dict[str, int]
) -> tuple[dict[int, Fraction], Fraction, Fraction]:
    """Convert a rule into a sparse linear equation for x and y coordinates.

    Both axes share identical variable coefficients, so a single sparse row
    represents both equations simultaneously.

    Args:
        rule: Parsed location rule.
        var_index: Mapping from location name to column index.

    Returns:
        Tuple of (coefficients, rhs_x, rhs_y).
    """
    match rule:
        case AtRule(target=target, x=x, y=y):
            return ({var_index[target]: Fraction(1)}, Fraction(x), Fraction(y))
        case OffsetRule(target=target, dx=dx, dy=dy, source=source):
            if target == source:
                return ({}, Fraction(dx), Fraction(dy))
            row = {
                var_index[target]: Fraction(1),
                var_index[source]: Fraction(-1),
            }
            return (row, Fraction(dx), Fraction(dy))
        case MidpointRule(target=target, first=first, second=second):
            coeffs: dict[int, Fraction] = defaultdict(Fraction)
            coeffs[var_index[target]] += 2
            coeffs[var_index[first]] -= 1
            coeffs[var_index[second]] -= 1
            row = {col: val for col, val in coeffs.items() if val != 0}
            return (row, Fraction(0), Fraction(0))


def _resolve_location(rules: list[Rule], target_name: str) -> Point:
    """Resolve exact coordinates for a target via sparse Gaussian elimination.

    Restricts the linear system to the undirected connected component of
    target_name and orders variables by decreasing BFS distance so target_name
    occupies the final column. In row echelon form, target_name is uniquely
    determined if and only if that final column receives a pivot, even when
    other variables in the component remain underdetermined.

    Args:
        rules: All parsed location rules.
        target_name: Location name to resolve.

    Returns:
        Exact fractional (x, y) coordinates of the requested location.

    Raises:
        ValueError: If constraints conflict or the target is underdetermined.
    """
    neighbors: dict[str, list[str]] = defaultdict(list)
    for rule in rules:
        match rule:
            case AtRule():
                pass
            case OffsetRule(target=target, source=source):
                neighbors[target].append(source)
                neighbors[source].append(target)
            case MidpointRule(target=target, first=first, second=second):
                neighbors[target].append(first)
                neighbors[first].append(target)
                neighbors[target].append(second)
                neighbors[second].append(target)

    bfs_order: list[str] = [target_name]
    visited: set[str] = {target_name}
    queue: deque[str] = deque([target_name])
    while queue:
        name = queue.popleft()
        for neighbor in neighbors.get(name, ()):
            if neighbor not in visited:
                visited.add(neighbor)
                bfs_order.append(neighbor)
                queue.append(neighbor)

    # Reverse BFS order so leaves eliminate first and target_name is last.
    var_order = list(reversed(bfs_order))
    var_index = {name: idx for idx, name in enumerate(var_order)}
    pivots: dict[int, tuple[dict[int, Fraction], Fraction, Fraction]] = {}

    for rule in rules:
        if rule.target not in visited:
            continue
        row, rhs_x, rhs_y = _rule_to_equation(rule, var_index)
        while row:
            col = min(row)
            if col in pivots:
                pivot_row, pivot_x, pivot_y = pivots[col]
                factor = row[col]
                for pcol, pval in pivot_row.items():
                    updated = row.get(pcol, Fraction(0)) - factor * pval
                    if updated == 0:
                        row.pop(pcol, None)
                    else:
                        row[pcol] = updated
                rhs_x -= factor * pivot_x
                rhs_y -= factor * pivot_y
            else:
                inv = Fraction(1) / row[col]
                normalized = {c: val * inv for c, val in row.items()}
                pivots[col] = (normalized, rhs_x * inv, rhs_y * inv)
                break
        else:
            if rhs_x != 0 or rhs_y != 0:
                raise ValueError(
                    f"Conflicting constraints in component of {target_name!r}"
                )

    target_col = len(var_order) - 1
    if target_col not in pivots:
        raise ValueError(f"Could not resolve coordinates for {target_name!r}")
    _, x, y = pivots[target_col]
    return (x, y)


def _solve_target(text: str, target_name: str) -> str:
    """Resolve a target location and format its integer coordinates.

    Args:
        text: Raw puzzle input text.
        target_name: Location name to resolve.

    Returns:
        Coordinates formatted as "x,y".

    Raises:
        ValueError: If the location cannot be resolved to integer coordinates.
    """
    rules = _parse_rules(text)
    x, y = _resolve_location(rules, target_name)
    if x.denominator != 1 or y.denominator != 1:
        raise ValueError(f"Expected integer coordinates for {target_name}, got {x},{y}")
    return f"{x.numerator},{y.numerator}"


def part_one(text: str) -> int | str:
    """Find the coordinates of the SHOVEL location.

    Args:
        text: Raw puzzle input text.

    Returns:
        The SHOVEL coordinates formatted as "x,y".
    """
    return _solve_target(text, "SHOVEL")


def part_two(text: str) -> int | str | None:
    """Find the coordinates of the X location.

    Args:
        text: Raw puzzle input text.

    Returns:
        The X coordinates formatted as "x,y".
    """
    return _solve_target(text, "X")


def main() -> None:
    """Run solutions against the given input file or the day's default input."""
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    part2_result = part_two(text)
    if part2_result is not None:
        print(f"Part 2: {part2_result}")


if __name__ == "__main__":
    main()
