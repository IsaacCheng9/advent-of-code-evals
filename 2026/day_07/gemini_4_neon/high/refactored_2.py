"""Advent of Code 2026 Day 7: Lava Flows."""

import math
from collections import defaultdict, deque
from pathlib import Path

type Point = tuple[int, int]
type Equation = tuple[dict[str, int], int, int]
type Pivot = tuple[int, dict[str, int], int, int]


def _parse_pair(token: str, line: str) -> Point:
    """Parse a comma-separated integer coordinate pair."""
    parts = token.split(",")
    if len(parts) != 2:
        raise ValueError(f"Unrecognised instruction: {line!r}")
    try:
        return int(parts[0]), int(parts[1])
    except ValueError as exc:
        raise ValueError(f"Unrecognised instruction: {line!r}") from exc


def _parse_equations(text: str) -> list[Equation]:
    """Parse location instructions directly into sparse linear equations.

    Each instruction defines the same linear relation on x and y:
    - 'A is at x,y' -> A = (x, y)
    - 'B is dx,dy from A' -> B - A = (dx, dy)
    - 'C is between A and B' -> 2*C - A - B = (0, 0)

    Args:
        text: Raw puzzle input containing location instructions.

    Returns:
        Sparse integer equations as (coefficients, rhs_x, rhs_y) tuples.

    Raises:
        ValueError: If a line is malformed or directly self-contradictory.
    """
    equations: list[Equation] = []
    for raw_line in text.splitlines():
        tokens = raw_line.split()
        if not tokens:
            continue
        match tokens:
            case [name, "is", "at", coords]:
                x, y = _parse_pair(coords, raw_line)
                equations.append(({name: 1}, x, y))
            case [dst, "is", offset, "from", src]:
                dx, dy = _parse_pair(offset, raw_line)
                if dst == src:
                    if dx != 0 or dy != 0:
                        raise ValueError("Inconsistent location constraints")
                    continue
                equations.append(({dst: 1, src: -1}, dx, dy))
            case [mid, "is", "between", first, "and", second]:
                coeffs: dict[str, int] = {mid: 2}
                coeffs[first] = coeffs.get(first, 0) - 1
                coeffs[second] = coeffs.get(second, 0) - 1
                non_zero = {var: val for var, val in coeffs.items() if val}
                if non_zero:
                    equations.append((non_zero, 0, 0))
            case _:
                raise ValueError(f"Unrecognised instruction: {raw_line!r}")
    return equations


def _collect_component(
    equations: list[Equation], target: str
) -> tuple[list[int], dict[str, int]]:
    """Collect the connected component of target in BFS discovery order.

    Args:
        equations: All parsed location equations.
        target: Location name whose component to extract.

    Returns:
        Tuple of (equation_indices_in_bfs_order, location_degrees).

    Raises:
        ValueError: If target does not appear in any equation.
    """
    incident: dict[str, list[int]] = defaultdict(list)
    for idx, (coeffs, _, _) in enumerate(equations):
        for loc in coeffs:
            incident[loc].append(idx)

    if target not in incident:
        raise ValueError(f"Could not determine coordinates for {target}")

    seen_locs = {target}
    seen_eqs: set[int] = set()
    bfs_order: list[int] = []
    queue = deque([target])
    while queue:
        loc = queue.popleft()
        for idx in incident[loc]:
            if idx in seen_eqs:
                continue
            seen_eqs.add(idx)
            bfs_order.append(idx)
            for neighbour in equations[idx][0]:
                if neighbour not in seen_locs:
                    seen_locs.add(neighbour)
                    queue.append(neighbour)

    degrees = {loc: len(incident[loc]) for loc in seen_locs}
    return bfs_order, degrees


def _eliminate_row(
    coeffs: dict[str, int],
    rx: int,
    ry: int,
    pivots: dict[str, Pivot],
) -> Point:
    """Eliminate all existing pivot variables from a row in rank order.

    Eliminating the lowest-ranked pivot present guarantees that no previously
    eliminated pivot can be reintroduced, so forward elimination alone puts
    the system into row-echelon form using exact integer arithmetic.

    Args:
        coeffs: Mutable sparse coefficient mapping for the current row.
        rx: Right-hand side for x.
        ry: Right-hand side for y.
        pivots: Existing pivots indexed by pivot variable name.

    Returns:
        Updated (rx, ry) after eliminating all pivot variables from coeffs.
    """
    while True:
        pivot_var: str | None = None
        min_rank = len(pivots)
        for var in coeffs:
            pivot = pivots.get(var)
            if pivot is not None and pivot[0] < min_rank:
                min_rank = pivot[0]
                pivot_var = var
        if pivot_var is None:
            return rx, ry

        _, p_coeffs, p_rx, p_ry = pivots[pivot_var]
        pv = p_coeffs[pivot_var]
        cv = coeffs[pivot_var]
        if pv == 1:
            m_piv = cv
        else:
            divisor = math.gcd(pv, cv)
            m_row = pv // divisor
            m_piv = cv // divisor
            if m_row != 1:
                for var in coeffs:
                    coeffs[var] *= m_row
                rx *= m_row
                ry *= m_row

        for var, val in p_coeffs.items():
            updated = coeffs.get(var, 0) - m_piv * val
            if updated:
                coeffs[var] = updated
            else:
                coeffs.pop(var, None)
        rx -= m_piv * p_rx
        ry -= m_piv * p_ry


def _normalise_row(
    coeffs: dict[str, int],
    rx: int,
    ry: int,
    pivot_var: str,
) -> Point:
    """Reduce a row by its GCD and make the pivot coefficient positive."""
    divisor = math.gcd(*coeffs.values(), rx, ry)
    if coeffs[pivot_var] < 0:
        divisor = -divisor
    if divisor != 1:
        for var in coeffs:
            coeffs[var] //= divisor
        rx //= divisor
        ry //= divisor
    return rx, ry


def _solve_location(equations: list[Equation], target: str) -> Point:
    """Solve the exact integer coordinates of target via sparse elimination.

    Restricts elimination to the connected component of target, processed in
    reverse BFS order (leaves inward) to minimise fill-in. Deferring target as
    a pivot until it is the sole variable in a row ensures that forward
    elimination alone isolates target whenever it is uniquely determined,
    without back-elimination or rational arithmetic.

    Args:
        equations: All parsed location equations.
        target: The location name to solve for.

    Returns:
        The resolved integer (x, y) coordinates of target.

    Raises:
        ValueError: If target is absent, constraints are inconsistent, or
            target is not uniquely determined as integer coordinates.
    """
    bfs_order, degrees = _collect_component(equations, target)
    pivots: dict[str, Pivot] = {}

    for idx in reversed(bfs_order):
        base_coeffs, rx, ry = equations[idx]
        coeffs = dict(base_coeffs)
        rx, ry = _eliminate_row(coeffs, rx, ry, pivots)

        if not coeffs:
            if rx != 0 or ry != 0:
                raise ValueError("Inconsistent location constraints")
            continue

        # Never pivot on target while another variable remains; pick the
        # lowest-degree variable to minimise fill-in.
        if len(coeffs) == 1:
            pivot_var = next(iter(coeffs))
        else:
            pivot_var = min(
                (var for var in coeffs if var != target),
                key=degrees.__getitem__,
            )

        rx, ry = _normalise_row(coeffs, rx, ry, pivot_var)
        pivots[pivot_var] = (len(pivots), coeffs, rx, ry)

    if target not in pivots:
        raise ValueError(f"Could not determine coordinates for {target}")
    _, target_coeffs, tx, ty = pivots[target]
    coeff = target_coeffs[target]
    if tx % coeff != 0 or ty % coeff != 0:
        raise ValueError(
            f"Non-integer coordinates for {target}: ({tx}/{coeff}, {ty}/{coeff})"
        )
    return tx // coeff, ty // coeff


def part_one(text: str) -> str:
    """Find the 2D coordinates of SHOVEL from the location instructions.

    Args:
        text: Raw puzzle input text.

    Returns:
        The coordinates of SHOVEL formatted as 'x,y'.

    Raises:
        ValueError: If SHOVEL coordinates cannot be determined.
    """
    x, y = _solve_location(_parse_equations(text), "SHOVEL")
    return f"{x},{y}"


def part_two(text: str) -> str:
    """Find the 2D coordinates of X from the location instructions.

    Args:
        text: Raw puzzle input text.

    Returns:
        The coordinates of X formatted as 'x,y'.

    Raises:
        ValueError: If X coordinates cannot be determined.
    """
    x, y = _solve_location(_parse_equations(text), "X")
    return f"{x},{y}"


def main() -> None:
    """Run Parts 1 and 2 on the Day 7 puzzle input and print the results."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
