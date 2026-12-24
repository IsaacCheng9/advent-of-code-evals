"""Advent of Code 2026 Day 7: Lava Flows."""

import math
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path

type Point = tuple[int, int]


@dataclass(slots=True)
class _Equation:
    """Linear constraint sum(coeffs[v] * v) = (rhs_x, rhs_y) over integers."""

    coeffs: dict[str, int]
    rhs_x: int
    rhs_y: int

    def reduce(self) -> None:
        """Divide all coefficients and right-hand sides by their GCD."""
        divisor = math.gcd(*self.coeffs.values(), self.rhs_x, self.rhs_y)
        if divisor > 1:
            for var in self.coeffs:
                self.coeffs[var] //= divisor
            self.rhs_x //= divisor
            self.rhs_y //= divisor


def _parse_pair(token: str) -> Point:
    """Parse a comma-separated integer pair 'x,y'."""
    x_str, y_str = token.split(",")
    return int(x_str), int(y_str)


def _parse_system(
    text: str,
) -> tuple[list[_Equation], dict[str, list[int]]]:
    """Parse location instructions into linear equations and incidence lists.

    Each instruction defines the same linear combination on x and y:
    - 'A is at x,y' -> A = (x, y)
    - 'B is dx,dy from A' -> B - A = (dx, dy)
    - 'C is between A and B' -> 2*C - A - B = (0, 0)

    Args:
        text: Raw puzzle input containing location instructions.

    Returns:
        A pair of (equations, incident) mapping each location name to the
        indices of all equations referencing it.

    Raises:
        ValueError: If any non-empty line is malformed.
    """
    equations: list[_Equation] = []
    incident: dict[str, list[int]] = defaultdict(list)
    for raw_line in text.splitlines():
        parts = raw_line.split()
        if not parts:
            continue
        eq_id = len(equations)
        match parts:
            case [name, "is", "at", coords]:
                x, y = _parse_pair(coords)
                equations.append(_Equation({name: 1}, x, y))
                refs = (name,)
            case [dst, "is", offset, "from", src]:
                dx, dy = _parse_pair(offset)
                coeffs = {} if dst == src else {dst: 1, src: -1}
                equations.append(_Equation(coeffs, dx, dy))
                refs = (dst,) if dst == src else (dst, src)
            case [mid, "is", "between", first, "and", second]:
                coeffs: dict[str, int] = {mid: 2}
                for var in (first, second):
                    updated = coeffs.get(var, 0) - 1
                    if updated:
                        coeffs[var] = updated
                    else:
                        coeffs.pop(var, None)
                equations.append(_Equation(coeffs, 0, 0))
                refs = tuple(dict.fromkeys((mid, first, second)))
            case _:
                raise ValueError(f"Unrecognised instruction: {raw_line.strip()!r}")
        for var in refs:
            incident[var].append(eq_id)
    return equations, incident


def _component_equation_ids(
    equations: list[_Equation],
    incident: dict[str, list[int]],
    target: str,
) -> set[int]:
    """Return equation indices in the undirected connected component of target.

    Args:
        equations: Parsed linear equations.
        incident: Mapping from location name to incident equation indices.
        target: Target location name.

    Returns:
        Set of equation indices reachable from target.
    """
    seen_vars = {target}
    comp_eq_ids: set[int] = set()
    queue = deque([target])
    while queue:
        var = queue.popleft()
        for eq_id in incident[var]:
            if eq_id in comp_eq_ids:
                continue
            comp_eq_ids.add(eq_id)
            for neighbour in equations[eq_id].coeffs:
                if neighbour not in seen_vars:
                    seen_vars.add(neighbour)
                    queue.append(neighbour)
    return comp_eq_ids


def _subtract_pivot(
    eq: _Equation,
    pivot: _Equation,
    var: str,
) -> tuple[list[str], list[str]]:
    """Eliminate var from eq using exact integer arithmetic with pivot.

    Replaces eq with (p_c / g) * eq - (e_c / g) * pivot where g = gcd(p_c, e_c)
    and reduces the resulting row by its overall GCD to bound coefficient size.

    Args:
        eq: Target equation to update in place (must contain var).
        pivot: Pivot equation used to eliminate var (must contain var).
        var: Variable name to eliminate from eq.

    Returns:
        Tuple of (added_vars, removed_vars) excluding var itself.
    """
    e_coeff = eq.coeffs.pop(var)
    p_coeff = pivot.coeffs[var]
    divisor = math.gcd(p_coeff, e_coeff)
    m_eq = p_coeff // divisor
    m_pivot = e_coeff // divisor
    if m_eq < 0:
        m_eq = -m_eq
        m_pivot = -m_pivot

    if m_eq != 1:
        for other in eq.coeffs:
            eq.coeffs[other] *= m_eq
        eq.rhs_x *= m_eq
        eq.rhs_y *= m_eq

    added: list[str] = []
    removed: list[str] = []
    for other, p_val in pivot.coeffs.items():
        if other == var:
            continue
        updated = eq.coeffs.get(other, 0) - m_pivot * p_val
        if updated:
            if other not in eq.coeffs:
                added.append(other)
            eq.coeffs[other] = updated
        elif other in eq.coeffs:
            del eq.coeffs[other]
            removed.append(other)

    eq.rhs_x -= m_pivot * pivot.rhs_x
    eq.rhs_y -= m_pivot * pivot.rhs_y
    if eq.coeffs:
        eq.reduce()
    return added, removed


def _solve_location(text: str, target: str) -> Point:
    """Solve the exact integer coordinates of target via variable elimination.

    Restricts the system to the connected component of target, then eliminates
    every non-target variable using exact integer arithmetic. Variables of
    degree 1 are free and their sole equation is discarded; unit equations and
    degree-2 chains are eliminated before higher-degree variables to minimise
    fill-in. After all non-target variables are eliminated, only equations
    involving target remain.

    Args:
        text: Raw puzzle input text.
        target: The location name to solve for.

    Returns:
        The resolved integer (x, y) coordinates of target.

    Raises:
        ValueError: If target is absent, constraints are inconsistent, or
            target is not uniquely determined as integer coordinates.
    """
    equations, incident = _parse_system(text)
    if target not in incident:
        raise ValueError(f"Could not determine coordinates for {target}")

    comp_eq_ids = _component_equation_ids(equations, incident, target)
    var_to_eqs: dict[str, set[int]] = defaultdict(set)
    unit_eqs: deque[int] = deque()
    for eq_id in comp_eq_ids:
        eq = equations[eq_id]
        if not eq.coeffs:
            if eq.rhs_x != 0 or eq.rhs_y != 0:
                raise ValueError("Inconsistent location constraints")
            continue
        for var in eq.coeffs:
            var_to_eqs[var].add(eq_id)
        if len(eq.coeffs) == 1:
            unit_eqs.append(eq_id)

    deg1_vars: deque[str] = deque()
    deg2_vars: deque[str] = deque()

    def enqueue_if_low_degree(var: str) -> None:
        if var == target:
            return
        degree = len(var_to_eqs[var])
        if degree == 1:
            deg1_vars.append(var)
        elif degree == 2:
            deg2_vars.append(var)

    for var in var_to_eqs:
        enqueue_if_low_degree(var)

    def eliminate(var: str, pivot_id: int | None = None) -> None:
        eqs = var_to_eqs.pop(var, None)
        if not eqs:
            return
        if len(eqs) == 1:
            # A non-target variable appearing in one equation is free.
            (eq_id,) = eqs
            eq = equations[eq_id]
            for other in eq.coeffs:
                if other != var:
                    var_to_eqs[other].discard(eq_id)
                    enqueue_if_low_degree(other)
            eq.coeffs.clear()
            return

        if pivot_id is None or pivot_id not in eqs:
            pivot_id = min(eqs, key=lambda eid: len(equations[eid].coeffs))
        pivot = equations[pivot_id]
        for other in pivot.coeffs:
            if other != var:
                var_to_eqs[other].discard(pivot_id)
        eqs.discard(pivot_id)

        for eq_id in eqs:
            eq = equations[eq_id]
            added, removed = _subtract_pivot(eq, pivot, var)
            for other in added:
                var_to_eqs[other].add(eq_id)
            for other in removed:
                var_to_eqs[other].discard(eq_id)
                enqueue_if_low_degree(other)

            if not eq.coeffs:
                if eq.rhs_x != 0 or eq.rhs_y != 0:
                    raise ValueError("Inconsistent location constraints")
            elif len(eq.coeffs) == 1:
                unit_eqs.append(eq_id)

        for other in pivot.coeffs:
            if other != var:
                enqueue_if_low_degree(other)
        pivot.coeffs.clear()

    while True:
        if deg1_vars:
            var = deg1_vars.popleft()
            eqs = var_to_eqs.get(var)
            if eqs and len(eqs) == 1:
                eliminate(var)
        elif unit_eqs:
            eq_id = unit_eqs.popleft()
            coeffs = equations[eq_id].coeffs
            if len(coeffs) == 1:
                (var,) = coeffs
                if var != target and var in var_to_eqs:
                    eliminate(var, eq_id)
        elif deg2_vars:
            var = deg2_vars.popleft()
            eqs = var_to_eqs.get(var)
            if eqs and len(eqs) <= 2:
                eliminate(var)
        else:
            remaining = [v for v, eqs in var_to_eqs.items() if v != target and eqs]
            if not remaining:
                break
            # Fall back to the fewest equations, then the sparsest pivot row.
            best = min(
                remaining,
                key=lambda v: (
                    len(var_to_eqs[v]),
                    min(len(equations[eid].coeffs) for eid in var_to_eqs[v]),
                ),
            )
            eliminate(best)

    return _extract_target_point(equations, var_to_eqs.get(target), target)


def _extract_target_point(
    equations: list[_Equation],
    target_eq_ids: set[int] | None,
    target: str,
) -> Point:
    """Validate remaining target equations and return integer coordinates."""
    if not target_eq_ids:
        raise ValueError(f"Could not determine coordinates for {target}")

    ref: tuple[int, int, int] | None = None
    for eq_id in target_eq_ids:
        eq = equations[eq_id]
        coeff = eq.coeffs[target]
        if ref is None:
            ref = (coeff, eq.rhs_x, eq.rhs_y)
        else:
            r_coeff, r_x, r_y = ref
            if eq.rhs_x * r_coeff != r_x * coeff or eq.rhs_y * r_coeff != r_y * coeff:
                raise ValueError("Inconsistent location constraints")

    assert ref is not None
    coeff, rhs_x, rhs_y = ref
    if rhs_x % coeff != 0 or rhs_y % coeff != 0:
        raise ValueError(
            f"Non-integer coordinates for {target}: ({rhs_x}/{coeff}, {rhs_y}/{coeff})"
        )
    return (rhs_x // coeff, rhs_y // coeff)


def part_one(text: str) -> str:
    """Find the 2D coordinates of SHOVEL from the location instructions.

    Args:
        text: Raw puzzle input text.

    Returns:
        The coordinates of SHOVEL formatted as 'x,y'.

    Raises:
        ValueError: If SHOVEL coordinates cannot be determined.
    """
    x, y = _solve_location(text, "SHOVEL")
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
    x, y = _solve_location(text, "X")
    return f"{x},{y}"


def main() -> None:
    """Run Parts 1 and 2 on the Day 7 puzzle input and print the results."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
