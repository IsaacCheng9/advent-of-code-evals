"""Advent of Code 2026 Day 7: Lava Flows."""

import math
import sys
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path

# Integer pivot row: (leading_coeff, ((col, coeff), ...), rhs_x, rhs_y).
type Pivot = tuple[int, tuple[tuple[int, int], ...], int, int]


@dataclass(frozen=True, slots=True)
class _Instructions:
    """Parsed location rules grouped by form, plus their undirected graph."""

    at_rules: list[tuple[str, int, int]]
    from_rules: list[tuple[str, int, int, str]]
    between_rules: list[tuple[str, str, str]]
    neighbors: dict[str, list[str]]


def _parse_instructions(text: str) -> _Instructions:
    """Parse location instructions and build their undirected constraint graph.

    Args:
        text: Raw puzzle input text.

    Returns:
        Parsed rules separated by kind alongside the undirected adjacency map.

    Raises:
        ValueError: If any non-empty line has an invalid format or coordinate.
    """
    at_rules: list[tuple[str, int, int]] = []
    from_rules: list[tuple[str, int, int, str]] = []
    between_rules: list[tuple[str, str, str]] = []
    neighbors: dict[str, list[str]] = defaultdict(list)

    for raw_line in text.splitlines():
        match raw_line.split():
            case []:
                continue
            case [target, "is", "at", coords]:
                x_str, y_str = coords.split(",")
                at_rules.append((target, int(x_str), int(y_str)))
            case [target, "is", delta, "from", source]:
                dx_str, dy_str = delta.split(",")
                from_rules.append((target, int(dx_str), int(dy_str), source))
                neighbors[target].append(source)
                neighbors[source].append(target)
            case [target, "is", "between", first, "and", second]:
                between_rules.append((target, first, second))
                neighbors[target].append(first)
                neighbors[first].append(target)
                neighbors[target].append(second)
                neighbors[second].append(target)
            case _:
                raise ValueError(f"Unrecognized instruction: {raw_line!r}")

    return _Instructions(at_rules, from_rules, between_rules, neighbors)


def _component_var_index(
    neighbors: dict[str, list[str]], target_name: str
) -> dict[str, int]:
    """Map locations in target_name's component to elimination columns.

    Orders variables by decreasing BFS distance so leaves eliminate first and
    target_name occupies the final column.

    Args:
        neighbors: Undirected adjacency list across all constraint rules.
        target_name: Location name whose connected component to index.

    Returns:
        Mapping from location name to zero-based column index.
    """
    bfs_order = [target_name]
    visited = {target_name}
    queue = deque(bfs_order)
    while queue:
        name = queue.popleft()
        for neighbor in neighbors.get(name, ()):
            if neighbor not in visited:
                visited.add(neighbor)
                bfs_order.append(neighbor)
                queue.append(neighbor)

    last = len(bfs_order) - 1
    return {name: last - idx for idx, name in enumerate(bfs_order)}


def _midpoint_row(target_col: int, first_col: int, second_col: int) -> dict[int, int]:
    """Build the sparse row for 2*target - first - second = 0."""
    if first_col == second_col:
        return {} if target_col == first_col else {target_col: 1, first_col: -1}
    if target_col == first_col:
        return {target_col: 1, second_col: -1}
    if target_col == second_col:
        return {target_col: 1, first_col: -1}
    return {target_col: 2, first_col: -1, second_col: -1}


def _normalize_pivot(col: int, row: dict[int, int], rhs_x: int, rhs_y: int) -> Pivot:
    """Normalize a sparse row into a canonical integer pivot at col.

    Removes col from row, makes the leading coefficient positive, and divides
    out any common factor across coefficients and right-hand sides.
    """
    lead = row.pop(col)
    if lead < 0:
        lead = -lead
        rhs_x = -rhs_x
        rhs_y = -rhs_y
        sign = -1
    else:
        sign = 1

    divisor = math.gcd(lead, *row.values(), rhs_x, rhs_y) if lead > 1 else 1
    if divisor > 1:
        lead //= divisor
        rhs_x //= divisor
        rhs_y //= divisor

    if sign == 1 and divisor == 1:
        rest = tuple(row.items())
    else:
        rest = tuple((k, val * sign // divisor) for k, val in row.items())
    return (lead, rest, rhs_x, rhs_y)


def _insert_equation(
    pivots: list[Pivot | None],
    row: dict[int, int],
    rhs_x: int,
    rhs_y: int,
    target_name: str,
) -> None:
    """Insert a linear equation into the sparse row-echelon basis.

    Uses fraction-free integer elimination so every pivot stays exact without
    Fraction overhead. Both axes share identical coefficients, so one row
    eliminates x and y simultaneously.

    Args:
        pivots: Sparse row-echelon basis indexed by leading column.
        row: Mutable mapping from variable column to non-zero coefficient.
        rhs_x: Right-hand side for the x coordinate equation.
        rhs_y: Right-hand side for the y coordinate equation.
        target_name: Target location name used in error messages.

    Raises:
        ValueError: If the equation contradicts existing pivots.
    """
    while row:
        col = min(row)
        pivot = pivots[col]
        if pivot is None:
            pivots[col] = _normalize_pivot(col, row, rhs_x, rhs_y)
            return

        pivot_lead, pivot_rest, pivot_x, pivot_y = pivot
        row_coeff = row.pop(col)
        if pivot_lead == 1:
            pivot_scale = row_coeff
        else:
            divisor = math.gcd(pivot_lead, row_coeff)
            row_scale = pivot_lead // divisor
            pivot_scale = row_coeff // divisor
            if row_scale != 1:
                for k, val in row.items():
                    row[k] = val * row_scale
                rhs_x *= row_scale
                rhs_y *= row_scale

        for pcol, pval in pivot_rest:
            updated = row.get(pcol, 0) - pivot_scale * pval
            if updated:
                row[pcol] = updated
            else:
                row.pop(pcol, None)
        rhs_x -= pivot_scale * pivot_x
        rhs_y -= pivot_scale * pivot_y

    if rhs_x != 0 or rhs_y != 0:
        raise ValueError(f"Conflicting constraints in component of {target_name!r}")


def _resolve_location(instructions: _Instructions, target_name: str) -> tuple[int, int]:
    """Resolve exact integer coordinates for a target location.

    Restricts the linear system to target_name's connected component with
    target_name in the final column. In row echelon form, target_name is
    uniquely determined if and only if that final column receives a pivot,
    even when other variables in the component remain underdetermined.

    Args:
        instructions: Parsed puzzle instructions and adjacency graph.
        target_name: Location name to resolve.

    Returns:
        Integer (x, y) coordinates of target_name.

    Raises:
        ValueError: If constraints conflict, target_name is underdetermined,
            or its resolved coordinates are not integers.
    """
    var_index = _component_var_index(instructions.neighbors, target_name)
    pivots: list[Pivot | None] = [None] * len(var_index)

    # Seed direct coordinates first so they form unit pivots immediately.
    for target, x, y in instructions.at_rules:
        if (col := var_index.get(target)) is not None:
            _insert_equation(pivots, {col: 1}, x, y, target_name)

    for target, dx, dy, source in instructions.from_rules:
        if (t_col := var_index.get(target)) is not None:
            s_col = var_index[source]
            row = {} if t_col == s_col else {t_col: 1, s_col: -1}
            _insert_equation(pivots, row, dx, dy, target_name)

    for target, first, second in instructions.between_rules:
        if (t_col := var_index.get(target)) is not None:
            row = _midpoint_row(t_col, var_index[first], var_index[second])
            _insert_equation(pivots, row, 0, 0, target_name)

    target_col = len(var_index) - 1
    pivot = pivots[target_col]
    if pivot is None:
        raise ValueError(f"Could not resolve coordinates for {target_name!r}")

    coeff, _, rhs_x, rhs_y = pivot
    if rhs_x % coeff != 0 or rhs_y % coeff != 0:
        raise ValueError(
            f"Expected integer coordinates for {target_name!r}, "
            f"got {rhs_x}/{coeff},{rhs_y}/{coeff}"
        )
    return (rhs_x // coeff, rhs_y // coeff)


def _solve_target(text: str, target_name: str) -> str:
    """Resolve a target location and format its integer coordinates."""
    x, y = _resolve_location(_parse_instructions(text), target_name)
    return f"{x},{y}"


def part_one(text: str) -> str:
    """Find the coordinates of the SHOVEL location.

    Args:
        text: Raw puzzle input text.

    Returns:
        The SHOVEL coordinates formatted as "x,y".
    """
    return _solve_target(text, "SHOVEL")


def part_two(text: str) -> str:
    """Find the coordinates of the X location.

    Args:
        text: Raw puzzle input text.

    Returns:
        The X coordinates formatted as "x,y".
    """
    return _solve_target(text, "X")


def main() -> None:
    """Run both parts on a given input path or the day's default input."""
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
