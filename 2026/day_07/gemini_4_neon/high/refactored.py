"""Advent of Code 2026 Day 7: Lava Flows."""

import math
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path

type Point = tuple[int, int]


@dataclass(slots=True)
class _Equation:
    """Sparse linear equation sum(coeffs[v] * v) = (rhs_x, rhs_y)."""

    coeffs: dict[str, int]
    rhs_x: int
    rhs_y: int


def _parse_pair(token: str, line: str) -> tuple[int, int]:
    """Parse a comma-separated pair of integers from an instruction token."""
    parts = token.split(",")
    if len(parts) != 2:
        raise ValueError(f"Unrecognised instruction: {line!r}")
    return int(parts[0]), int(parts[1])


def _parse_equations(
    text: str,
) -> tuple[list[_Equation], dict[str, list[int]]]:
    """Parse location instructions directly into linear equations.

    Each instruction defines the same linear relation on x and y coordinates:
    - 'A is at x,y' -> A = (x, y)
    - 'B is dx,dy from A' -> B - A = (dx, dy)
    - 'C is between A and B' -> 2*C - A - B = (0, 0)

    Args:
        text: Raw puzzle input containing location instructions.

    Returns:
        A pair (equations, incident), where incident maps each location name
        to the indices of equations that reference it.

    Raises:
        ValueError: If a non-empty line does not match a known instruction.
    """
    equations: list[_Equation] = []
    incident: dict[str, list[int]] = defaultdict(list)

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        match line.split():
            case [name, "is", "at", coords]:
                x, y = _parse_pair(coords, line)
                eq = _Equation({name: 1}, x, y)
                locs: tuple[str, ...] = (name,)
            case [dst, "is", delta, "from", src]:
                dx, dy = _parse_pair(delta, line)
                coeffs = {} if dst == src else {dst: 1, src: -1}
                eq = _Equation(coeffs, dx, dy)
                locs = (dst, src)
            case [mid, "is", "between", first, "and", second]:
                coeffs = {mid: 2}
                coeffs[first] = coeffs.get(first, 0) - 1
                coeffs[second] = coeffs.get(second, 0) - 1
                coeffs = {loc: val for loc, val in coeffs.items() if val}
                eq = _Equation(coeffs, 0, 0)
                locs = (mid, first, second)
            case _:
                raise ValueError(f"Unrecognised instruction: {line!r}")

        eq_id = len(equations)
        equations.append(eq)
        for loc in locs:
            incident[loc].append(eq_id)

    return equations, incident


def _extract_component(
    equations: list[_Equation],
    incident: dict[str, list[int]],
    target: str,
) -> list[_Equation]:
    """Return all equations in the undirected connected component of target."""
    if target not in incident:
        raise ValueError(f"Could not determine coordinates for {target}")

    visited_locs = {target}
    visited_eqs: set[int] = set()
    component: list[_Equation] = []
    queue = deque([target])

    while queue:
        loc = queue.popleft()
        for eq_id in incident[loc]:
            if eq_id in visited_eqs:
                continue
            visited_eqs.add(eq_id)
            eq = equations[eq_id]
            component.append(eq)
            for neighbour in eq.coeffs:
                if neighbour not in visited_locs:
                    visited_locs.add(neighbour)
                    queue.append(neighbour)

    return component


class _LinearSystem:
    """Exact integer sparse Gaussian elimination solver for one target.

    Eliminates every variable other than target in minimum-fill order:
    1. Unit equations (1 variable) substitute without adding new terms.
    2. Degree-1 variables appear in a single equation, which is independent
       of the rest of the system and can be dropped without changing
       consistency or the solutions of other variables.
    3. Degree-2 variables contract two equations into one.
    4. Remaining variables fall back to minimum-degree Markowitz elimination.

    All arithmetic stays in exact integers scaled by minimal GCD factors,
    avoiding rational object overhead while handling cyclic dependencies,
    fractional intermediates, and cancelling underdetermined variables.
    """

    def __init__(self, equations: list[_Equation], target: str) -> None:
        """Initialise active equation indices and elimination queues."""
        self.target = target
        self.active: dict[int, _Equation] = {}
        self.var_eqs: dict[str, set[int]] = defaultdict(set)
        self.unit_eqs: deque[int] = deque()
        self.low_deg: deque[str] = deque()

        for eq_id, eq in enumerate(equations):
            if not eq.coeffs:
                if eq.rhs_x != 0 or eq.rhs_y != 0:
                    raise ValueError("Inconsistent location constraints")
                continue
            self.active[eq_id] = eq
            for var in eq.coeffs:
                self.var_eqs[var].add(eq_id)
            if len(eq.coeffs) == 1:
                self.unit_eqs.append(eq_id)

        for var, eq_ids in self.var_eqs.items():
            if var != target and len(eq_ids) <= 2:
                self.low_deg.append(var)

    def _remove_var_ref(self, var: str, eq_id: int) -> None:
        """Detach an equation from a variable and enqueue low-degree vars."""
        eq_ids = self.var_eqs[var]
        eq_ids.discard(eq_id)
        if var != self.target and 1 <= len(eq_ids) <= 2:
            self.low_deg.append(var)

    def _drop_equation(self, eq_id: int) -> _Equation:
        """Remove an equation from the active system and index."""
        eq = self.active.pop(eq_id)
        for var in eq.coeffs:
            self._remove_var_ref(var, eq_id)
        return eq

    def _cancel_variable(self, eq_id: int, pivot: _Equation, var: str) -> None:
        """Eliminate var from active[eq_id] using pivot in exact integers."""
        eq = self.active[eq_id]
        coeffs = eq.coeffs
        a = coeffs[var]
        b = pivot.coeffs[var]

        # Normalise the sign of g so mul_eq is always positive, avoiding a
        # sign-flip pass over coeffs whenever b divides a (notably b = -1).
        g = math.gcd(a, b)
        if b < 0:
            g = -g
        mul_eq = b // g
        mul_pivot = a // g

        rhs_x = eq.rhs_x
        rhs_y = eq.rhs_y
        if mul_eq != 1:
            for loc in coeffs:
                coeffs[loc] *= mul_eq
            rhs_x *= mul_eq
            rhs_y *= mul_eq

        for loc, pivot_coeff in pivot.coeffs.items():
            updated = coeffs.get(loc, 0) - mul_pivot * pivot_coeff
            if updated:
                if loc not in coeffs:
                    self.var_eqs[loc].add(eq_id)
                coeffs[loc] = updated
            elif loc in coeffs:
                del coeffs[loc]
                self._remove_var_ref(loc, eq_id)

        rhs_x -= mul_pivot * pivot.rhs_x
        rhs_y -= mul_pivot * pivot.rhs_y

        if not coeffs:
            if rhs_x != 0 or rhs_y != 0:
                raise ValueError("Inconsistent location constraints")
            self.active.pop(eq_id)
            return

        # Divide by the row GCD to keep intermediate integers small.
        row_gcd = math.gcd(rhs_x, rhs_y, *coeffs.values())
        if row_gcd > 1:
            for loc in coeffs:
                coeffs[loc] //= row_gcd
            rhs_x //= row_gcd
            rhs_y //= row_gcd

        eq.rhs_x = rhs_x
        eq.rhs_y = rhs_y
        if len(coeffs) == 1:
            self.unit_eqs.append(eq_id)

    def _eliminate(self, var: str, pivot_id: int) -> None:
        """Eliminate var across all active equations using pivot_id."""
        pivot = self._drop_equation(pivot_id)
        for other_id in list(self.var_eqs[var]):
            self._cancel_variable(other_id, pivot, var)

    def _next_pivot(self) -> tuple[str, int] | None:
        """Select the next (variable, pivot_eq_id) pair to eliminate."""
        while self.unit_eqs:
            eq_id = self.unit_eqs.popleft()
            eq = self.active.get(eq_id)
            if eq is None or len(eq.coeffs) != 1:
                continue
            (var,) = eq.coeffs
            if var != self.target:
                return var, eq_id

        while self.low_deg:
            var = self.low_deg.popleft()
            eq_ids = self.var_eqs[var]
            degree = len(eq_ids)
            if degree == 1:
                return var, next(iter(eq_ids))
            if degree == 2:
                first_id, second_id = eq_ids
                if len(self.active[first_id].coeffs) <= len(
                    self.active[second_id].coeffs
                ):
                    return var, first_id
                return var, second_id

        remaining = [
            var for var, eq_ids in self.var_eqs.items() if var != self.target and eq_ids
        ]
        if not remaining:
            return None
        var = min(remaining, key=lambda v: len(self.var_eqs[v]))
        pivot_id = min(self.var_eqs[var], key=lambda eid: len(self.active[eid].coeffs))
        return var, pivot_id

    def solve(self) -> Point:
        """Eliminate all non-target variables and return target's point.

        Returns:
            The resolved integer (x, y) coordinates of target.

        Raises:
            ValueError: If constraints are inconsistent, target is
                underdetermined, or target has non-integer coordinates.
        """
        while (choice := self._next_pivot()) is not None:
            self._eliminate(*choice)

        answer: Point | None = None
        for eq in self.active.values():
            coeff = eq.coeffs[self.target]
            if eq.rhs_x % coeff != 0 or eq.rhs_y % coeff != 0:
                raise ValueError(
                    f"Non-integer coordinates for {self.target}: "
                    f"({eq.rhs_x}/{coeff}, {eq.rhs_y}/{coeff})"
                )
            point = (eq.rhs_x // coeff, eq.rhs_y // coeff)
            if answer is None:
                answer = point
            elif answer != point:
                raise ValueError("Inconsistent location constraints")

        if answer is None:
            raise ValueError(f"Could not determine coordinates for {self.target}")
        return answer


def _solve_location(text: str, target: str) -> Point:
    """Parse puzzle input and solve exact integer coordinates for target."""
    equations, incident = _parse_equations(text)
    component = _extract_component(equations, incident, target)
    return _LinearSystem(component, target).solve()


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
