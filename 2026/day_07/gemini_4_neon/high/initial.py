"""Advent of Code 2026 Day 7: Lava Flows."""

import re
from collections import defaultdict, deque
from fractions import Fraction
from pathlib import Path
from typing import Literal

type Point = tuple[int, int]
type AtRule = tuple[Literal["at"], str, int, int]
type FromRule = tuple[Literal["from"], str, int, int, str]
type BetweenRule = tuple[Literal["between"], str, str, str]
type Rule = AtRule | FromRule | BetweenRule
type LinearRow = tuple[dict[int, Fraction], Fraction, Fraction]

AT_PATTERN = re.compile(r"^([A-Z]+) is at ([+-]?\d+),([+-]?\d+)$")
FROM_PATTERN = re.compile(r"^([A-Z]+) is ([+-]?\d+),([+-]?\d+) from ([A-Z]+)$")
BETWEEN_PATTERN = re.compile(r"^([A-Z]+) is between ([A-Z]+) and ([A-Z]+)$")


def _parse_rules(text: str) -> list[Rule]:
    """Parse location instruction lines into structured rules.

    Args:
        text: Raw puzzle input containing location instructions.

    Returns:
        A list of parsed instruction tuples.

    Raises:
        ValueError: If a non-empty line does not match any known instruction.
    """
    rules: list[Rule] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if match := AT_PATTERN.match(line):
            name, x_str, y_str = match.groups()
            rules.append(("at", name, int(x_str), int(y_str)))
        elif match := FROM_PATTERN.match(line):
            target, dx_str, dy_str, source = match.groups()
            rules.append(("from", target, int(dx_str), int(dy_str), source))
        elif match := BETWEEN_PATTERN.match(line):
            mid, first, second = match.groups()
            rules.append(("between", mid, first, second))
        else:
            raise ValueError(f"Unrecognised instruction: {line!r}")
    return rules


def _rule_locations(rule: Rule) -> tuple[str, ...]:
    """Return all location names referenced by a rule."""
    if rule[0] == "at":
        return (rule[1],)
    if rule[0] == "from":
        return (rule[1], rule[4])
    return (rule[1], rule[2], rule[3])


def _rule_to_equation(rule: Rule, col_index: dict[str, int]) -> LinearRow:
    """Convert a location rule into a linear equation for x and y.

    Each rule induces the same linear combination on x and y coordinates:
    - 'A is at x,y' -> A = (x, y)
    - 'B is dx,dy from A' -> B - A = (dx, dy)
    - 'C is between A and B' -> 2*C - A - B = (0, 0)

    Args:
        rule: Parsed location rule.
        col_index: Mapping from location name to column index.

    Returns:
        Tuple of (column_coefficients, rhs_x, rhs_y).
    """
    coeffs: dict[int, Fraction] = defaultdict(Fraction)
    rhs_x = Fraction(0)
    rhs_y = Fraction(0)
    if rule[0] == "at":
        _, name, x, y = rule
        coeffs[col_index[name]] += 1
        rhs_x = Fraction(x)
        rhs_y = Fraction(y)
    elif rule[0] == "from":
        _, dst, dx, dy, src = rule
        coeffs[col_index[dst]] += 1
        coeffs[col_index[src]] -= 1
        rhs_x = Fraction(dx)
        rhs_y = Fraction(dy)
    else:
        _, mid, first, second = rule
        coeffs[col_index[mid]] += 2
        coeffs[col_index[first]] -= 1
        coeffs[col_index[second]] -= 1
    non_zero = {col: val for col, val in coeffs.items() if val != 0}
    return non_zero, rhs_x, rhs_y


def _solve_location(rules: list[Rule], target: str) -> Point:
    """Solve the exact integer coordinates of target via sparse RREF.

    Restricts the linear system to the undirected connected component of
    target so unrelated instructions are ignored, then performs exact
    rational Gauss-Jordan elimination. This resolves cyclic dependencies and
    cancelling underdetermined variables that simple propagation cannot.

    Args:
        rules: All parsed location rules.
        target: The location name to solve for.

    Returns:
        The resolved integer (x, y) coordinates of target.

    Raises:
        ValueError: If target is absent, constraints are inconsistent, or
            target is not uniquely determined as integer coordinates.
    """
    incident: dict[str, list[int]] = defaultdict(list)
    for idx, rule in enumerate(rules):
        for loc in _rule_locations(rule):
            incident[loc].append(idx)

    if target not in incident:
        raise ValueError(f"Could not determine coordinates for {target}")

    component_locs: set[str] = set()
    component_rule_ids: set[int] = set()
    bfs: deque[str] = deque([target])
    while bfs:
        loc = bfs.popleft()
        if loc in component_locs:
            continue
        component_locs.add(loc)
        for idx in incident[loc]:
            component_rule_ids.add(idx)
            for neighbour in _rule_locations(rules[idx]):
                if neighbour not in component_locs:
                    bfs.append(neighbour)

    col_index = {name: i for i, name in enumerate(sorted(component_locs))}
    pivots: dict[int, LinearRow] = {}
    col_to_pivots: dict[int, set[int]] = defaultdict(set)

    for idx in sorted(component_rule_ids):
        coeffs, rhs_x, rhs_y = _rule_to_equation(rules[idx], col_index)

        # Eliminate all existing pivot columns; pivot rows contain no other
        # pivot columns, so a single pass suffices.
        for pivot_col in [col for col in coeffs if col in pivots]:
            pivot_coeffs, p_rhs_x, p_rhs_y = pivots[pivot_col]
            factor = coeffs[pivot_col]
            for col, val in pivot_coeffs.items():
                updated = coeffs.get(col, Fraction(0)) - factor * val
                if updated == 0:
                    coeffs.pop(col, None)
                else:
                    coeffs[col] = updated
            rhs_x -= factor * p_rhs_x
            rhs_y -= factor * p_rhs_y

        if not coeffs:
            if rhs_x != 0 or rhs_y != 0:
                raise ValueError("Inconsistent location constraints")
            continue

        # Choose the column appearing in the fewest existing pivot rows to
        # minimise fill-in during back-elimination.
        pivot_col = min(coeffs, key=lambda col: len(col_to_pivots[col]))
        inv = Fraction(1, 1) / coeffs[pivot_col]
        coeffs = {col: val * inv for col, val in coeffs.items()}
        rhs_x *= inv
        rhs_y *= inv

        for other_pivot in list(col_to_pivots[pivot_col]):
            other_coeffs, o_rhs_x, o_rhs_y = pivots[other_pivot]
            factor = other_coeffs[pivot_col]
            for col, val in coeffs.items():
                updated = other_coeffs.get(col, Fraction(0)) - factor * val
                if updated == 0:
                    if col in other_coeffs:
                        del other_coeffs[col]
                        col_to_pivots[col].discard(other_pivot)
                else:
                    if col not in other_coeffs:
                        col_to_pivots[col].add(other_pivot)
                    other_coeffs[col] = updated
            pivots[other_pivot] = (
                other_coeffs,
                o_rhs_x - factor * rhs_x,
                o_rhs_y - factor * rhs_y,
            )

        pivots[pivot_col] = (coeffs, rhs_x, rhs_y)
        for col in coeffs:
            col_to_pivots[col].add(pivot_col)

    target_col = col_index[target]
    if target_col not in pivots:
        raise ValueError(f"Could not determine coordinates for {target}")
    target_coeffs, tx, ty = pivots[target_col]
    if len(target_coeffs) != 1:
        raise ValueError(f"Could not determine coordinates for {target}")
    if tx.denominator != 1 or ty.denominator != 1:
        raise ValueError(f"Non-integer coordinates for {target}: ({tx}, {ty})")
    return (tx.numerator, ty.numerator)


def part_one(text: str) -> int | str:
    """Find the 2D coordinates of SHOVEL from the location instructions.

    Args:
        text: Raw puzzle input text.

    Returns:
        The coordinates of SHOVEL formatted as 'x,y'.

    Raises:
        ValueError: If SHOVEL coordinates cannot be determined.
    """
    rules = _parse_rules(text)
    x, y = _solve_location(rules, "SHOVEL")
    return f"{x},{y}"


def part_two(text: str) -> int | str:
    """Find the 2D coordinates of X from the location instructions.

    Args:
        text: Raw puzzle input text.

    Returns:
        The coordinates of X formatted as 'x,y'.

    Raises:
        ValueError: If X coordinates cannot be determined.
    """
    rules = _parse_rules(text)
    x, y = _solve_location(rules, "X")
    return f"{x},{y}"


def main() -> None:
    """Run Parts 1 and 2 on the Day 7 puzzle input and print the results."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
