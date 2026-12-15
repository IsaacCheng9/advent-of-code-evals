"""Advent of Code 2026 Day 7: Lava Flows."""

import re
from collections import defaultdict, deque
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

type Coord = tuple[Fraction, Fraction]

AT_RE = re.compile(r"^([A-Z]+) is at (-?\d+),(-?\d+)$")
FROM_RE = re.compile(r"^([A-Z]+) is ([+-]?\d+),([+-]?\d+) from ([A-Z]+)$")
BETWEEN_RE = re.compile(r"^([A-Z]+) is between ([A-Z]+) and ([A-Z]+)$")


@dataclass(slots=True)
class _LinearRow:
    """Sparse linear equation sum(coeff * loc) = (rhs_x, rhs_y)."""

    coeffs: dict[str, Fraction]
    rhs_x: Fraction
    rhs_y: Fraction

    @classmethod
    def from_terms(
        cls,
        terms: tuple[tuple[str, int], ...],
        rhs_x: int,
        rhs_y: int,
    ) -> _LinearRow:
        """Build a row from (variable, coefficient) pairs and integer RHS."""
        coeffs: dict[str, Fraction] = {}
        for var, coeff in terms:
            updated = coeffs.get(var, Fraction(0)) + coeff
            if updated == 0:
                coeffs.pop(var, None)
            else:
                coeffs[var] = updated
        return cls(coeffs=coeffs, rhs_x=Fraction(rhs_x), rhs_y=Fraction(rhs_y))

    def copy(self) -> _LinearRow:
        """Return a shallow copy with an independent coefficient map."""
        return _LinearRow(
            coeffs=dict(self.coeffs),
            rhs_x=self.rhs_x,
            rhs_y=self.rhs_y,
        )

    def scale_by(self, divisor: Fraction) -> None:
        """Divide all coefficients and both right-hand sides by divisor."""
        if divisor == 1:
            return
        for var in self.coeffs:
            self.coeffs[var] /= divisor
        self.rhs_x /= divisor
        self.rhs_y /= divisor

    def subtract_scaled(self, other: _LinearRow, factor: Fraction) -> None:
        """Subtract factor * other from this row in place."""
        for var, coeff in other.coeffs.items():
            updated = self.coeffs.get(var, Fraction(0)) - factor * coeff
            if updated == 0:
                self.coeffs.pop(var, None)
            else:
                self.coeffs[var] = updated
        self.rhs_x -= factor * other.rhs_x
        self.rhs_y -= factor * other.rhs_y


def _parse_line(line: str) -> _LinearRow:
    """Parse a single location instruction into a linear equation."""
    if match := AT_RE.fullmatch(line):
        name, x, y = match.group(1), int(match.group(2)), int(match.group(3))
        return _LinearRow.from_terms(((name, 1),), x, y)

    if match := FROM_RE.fullmatch(line):
        target = match.group(1)
        dx, dy = int(match.group(2)), int(match.group(3))
        base = match.group(4)
        return _LinearRow.from_terms(((target, 1), (base, -1)), dx, dy)

    if match := BETWEEN_RE.fullmatch(line):
        mid, left, right = match.group(1), match.group(2), match.group(3)
        return _LinearRow.from_terms(((mid, 2), (left, -1), (right, -1)), 0, 0)

    raise ValueError(f"Unrecognised instruction: {line!r}")


def _parse_instructions(
    text: str,
) -> tuple[list[_LinearRow], dict[str, list[int]]]:
    """Parse instructions into linear equations and variable-to-row index."""
    equations: list[_LinearRow] = []
    var_to_rows: dict[str, list[int]] = defaultdict(list)

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        row_idx = len(equations)
        row = _parse_line(line)
        equations.append(row)
        for var in row.coeffs:
            var_to_rows[var].append(row_idx)

    return equations, var_to_rows


def _component_equations(
    target: str,
    equations: list[_LinearRow],
    var_to_rows: dict[str, list[int]],
) -> list[_LinearRow]:
    """Collect equations in the connected component containing target."""
    seen_vars = {target}
    seen_rows: set[int] = set()
    queue = deque([target])

    while queue:
        var = queue.popleft()
        for row_idx in var_to_rows.get(var, ()):
            if row_idx in seen_rows:
                continue
            seen_rows.add(row_idx)
            for neighbour in equations[row_idx].coeffs:
                if neighbour not in seen_vars:
                    seen_vars.add(neighbour)
                    queue.append(neighbour)

    return [equations[row_idx] for row_idx in sorted(seen_rows)]


def _solve_linear_system(equations: list[_LinearRow]) -> dict[str, Coord]:
    """Solve uniquely determined coordinates via sparse Gauss-Jordan.

    Run forward elimination to upper-triangular form in pivot-creation order,
    then back-eliminate in reverse pivot order to reach reduced row echelon
    form (up to column permutation). A variable is uniquely determined if and
    only if its pivot row has no remaining free variables.

    Args:
        equations: Linear equations over 2D location coordinates.

    Returns:
        Mapping from each uniquely determined location name to its exact
        (x, y) coordinate.

    Raises:
        ValueError: If the system of equations is inconsistent.
    """
    pivots: dict[str, _LinearRow] = {}
    pivot_order: list[str] = []
    pivot_rank: dict[str, int] = {}

    for equation in equations:
        row = equation.copy()

        # Eliminate existing pivots in creation order so no eliminated pivot
        # can be re-introduced by a later pivot row.
        while True:
            existing = [var for var in row.coeffs if var in pivot_rank]
            if not existing:
                break
            pivot = min(existing, key=pivot_rank.__getitem__)
            row.subtract_scaled(pivots[pivot], row.coeffs[pivot])

        if not row.coeffs:
            if row.rhs_x != 0 or row.rhs_y != 0:
                raise ValueError("Inconsistent linear system")
            continue

        pivot = min(row.coeffs)
        row.scale_by(row.coeffs[pivot])
        pivot_rank[pivot] = len(pivot_order)
        pivot_order.append(pivot)
        pivots[pivot] = row

    # Back-eliminate in reverse creation order. Each later pivot row already
    # contains only itself and free variables, so one pass yields RREF.
    for pivot in reversed(pivot_order):
        row = pivots[pivot]
        later_pivots = [var for var in row.coeffs if var != pivot and var in pivots]
        for other in later_pivots:
            row.subtract_scaled(pivots[other], row.coeffs[other])

    return {
        pivot: (row.rhs_x, row.rhs_y)
        for pivot, row in pivots.items()
        if len(row.coeffs) == 1
    }


def _solve_location(text: str, target: str) -> str:
    """Resolve and format the integer 'x,y' coordinates of target."""
    equations, var_to_rows = _parse_instructions(text)
    component = _component_equations(target, equations, var_to_rows)
    known = _solve_linear_system(component)

    if target not in known:
        raise ValueError(f"Could not determine coordinates of {target}")

    x, y = known[target]
    if x.denominator != 1 or y.denominator != 1:
        raise ValueError(f"Non-integer coordinates for {target}: {x},{y}")

    return f"{x.numerator},{y.numerator}"


def part_one(text: str) -> str:
    """Return the 'x,y' coordinates of the SHOVEL location.

    Args:
        text: Raw puzzle input containing location instructions.

    Returns:
        Comma-separated integer coordinates 'x,y' for SHOVEL.
    """
    return _solve_location(text, "SHOVEL")


def part_two(text: str) -> str:
    """Return the 'x,y' coordinates of the X location.

    Args:
        text: Raw puzzle input containing location instructions.

    Returns:
        Comma-separated integer coordinates 'x,y' for X.
    """
    return _solve_location(text, "X")


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
