"""Advent of Code 2026 Day 7: Lava Flows."""

import re
from collections import defaultdict, deque
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

type Point = tuple[int, int]

_AT_PATTERN = re.compile(r"^([A-Z]+) is at ([+-]?\d+),([+-]?\d+)$")
_FROM_PATTERN = re.compile(r"^([A-Z]+) is ([+-]?\d+),([+-]?\d+) from ([A-Z]+)$")
_BETWEEN_PATTERN = re.compile(r"^([A-Z]+) is between ([A-Z]+) and ([A-Z]+)$")


@dataclass(slots=True)
class Equation:
    """Linear constraint sum(coeff * location) = (rhs_x, rhs_y) over Q."""

    coeffs: dict[str, Fraction]
    rhs_x: Fraction
    rhs_y: Fraction

    @classmethod
    def from_terms(
        cls,
        terms: Iterable[tuple[str, int]],
        rhs_x: int,
        rhs_y: int,
    ) -> Equation:
        """Build an equation by combining like terms and dropping zeros.

        Args:
            terms: Pairs of (location_name, integer_coefficient).
            rhs_x: Right-hand side for the x coordinate.
            rhs_y: Right-hand side for the y coordinate.

        Returns:
            A sparse Equation containing only non-zero coefficients.
        """
        coeffs: dict[str, Fraction] = {}
        for name, weight in terms:
            updated = coeffs.get(name, Fraction(0)) + weight
            if updated == 0:
                coeffs.pop(name, None)
            else:
                coeffs[name] = updated
        return cls(
            coeffs=coeffs,
            rhs_x=Fraction(rhs_x),
            rhs_y=Fraction(rhs_y),
        )

    def copy(self) -> Equation:
        """Return an independent copy of this equation."""
        return Equation(dict(self.coeffs), self.rhs_x, self.rhs_y)

    def scale(self, factor: Fraction) -> None:
        """Multiply all coefficients and both right-hand sides by factor."""
        for name in self.coeffs:
            self.coeffs[name] *= factor
        self.rhs_x *= factor
        self.rhs_y *= factor

    def subtract_scaled(self, other: Equation, factor: Fraction) -> None:
        """Subtract factor * other from this equation in place."""
        for name, coeff in other.coeffs.items():
            updated = self.coeffs.get(name, Fraction(0)) - factor * coeff
            if updated == 0:
                self.coeffs.pop(name, None)
            else:
                self.coeffs[name] = updated
        self.rhs_x -= factor * other.rhs_x
        self.rhs_y -= factor * other.rhs_y


class SparseLinearSystem:
    """Incremental sparse Gauss-Jordan (RREF) solver over the rationals.

    Maintains the invariant that each pivot variable has coefficient 1 in its
    own row and 0 in every other stored pivot row. This resolves cyclic
    dependencies and underdetermined systems where free variables cancel out
    for the queried location.
    """

    def __init__(self) -> None:
        """Initialise an empty linear system."""
        self._pivots: dict[str, Equation] = {}
        self._var_to_pivots: dict[str, set[str]] = defaultdict(set)

    def add_equation(self, equation: Equation) -> None:
        """Incorporate an equation into the reduced row echelon form.

        Args:
            equation: Linear constraint to add; left unmodified by this call.

        Raises:
            ValueError: If the equation contradicts existing constraints.
        """
        row = equation.copy()
        self._reduce_against_pivots(row)

        if not row.coeffs:
            if row.rhs_x != 0 or row.rhs_y != 0:
                raise ValueError("Inconsistent location constraints")
            return

        # Choose the variable appearing in the fewest existing pivot rows to
        # minimise fill-in during back-elimination, breaking ties by name.
        pivot = min(
            row.coeffs,
            key=lambda name: (len(self._var_to_pivots[name]), name),
        )
        row.scale(Fraction(1) / row.coeffs[pivot])
        self._back_eliminate(pivot, row)

        self._pivots[pivot] = row
        for name in row.coeffs:
            self._var_to_pivots[name].add(pivot)

    def _reduce_against_pivots(self, row: Equation) -> None:
        """Eliminate all existing pivot variables from row in place."""
        # Snapshot matching pivot names because subtraction mutates row.coeffs.
        # Pivot rows contain no other pivot variables, so one pass suffices.
        pivot_names = [name for name in row.coeffs if name in self._pivots]
        for pivot in pivot_names:
            row.subtract_scaled(self._pivots[pivot], row.coeffs[pivot])

    def _back_eliminate(self, pivot: str, pivot_row: Equation) -> None:
        """Eliminate pivot from all previously stored pivot rows."""
        for other_pivot in list(self._var_to_pivots[pivot]):
            other_row = self._pivots[other_pivot]
            other_row.subtract_scaled(pivot_row, other_row.coeffs[pivot])
            # Only variables present in pivot_row can enter or leave other_row.
            for name in pivot_row.coeffs:
                if name in other_row.coeffs:
                    self._var_to_pivots[name].add(other_pivot)
                else:
                    self._var_to_pivots[name].discard(other_pivot)

    def resolve_point(self, name: str) -> Point:
        """Return the uniquely determined integer coordinates of a location.

        In any RREF of a consistent linear system, a variable is uniquely
        determined if and only if it is a pivot whose row contains no other
        non-zero entries.

        Args:
            name: Location name to resolve.

        Returns:
            The exact integer (x, y) coordinates of name.

        Raises:
            ValueError: If name is underdetermined or has non-integer
                coordinates.
        """
        row = self._pivots.get(name)
        if row is None or len(row.coeffs) != 1:
            raise ValueError(f"Could not determine coordinates for {name}")
        if row.rhs_x.denominator != 1 or row.rhs_y.denominator != 1:
            raise ValueError(
                f"Non-integer coordinates for {name}: ({row.rhs_x}, {row.rhs_y})"
            )
        return (row.rhs_x.numerator, row.rhs_y.numerator)


def _parse_equation(line: str) -> Equation:
    """Parse one instruction line into a 2D linear equation.

    Each instruction form imposes the same linear relation on x and y:
    - 'A is at x,y' -> A = (x, y)
    - 'B is dx,dy from A' -> B - A = (dx, dy)
    - 'C is between A and B' -> 2*C - A - B = (0, 0)

    Args:
        line: Stripped non-empty instruction line.

    Returns:
        The corresponding Equation.

    Raises:
        ValueError: If line does not match a known instruction format or is
            self-contradictory.
    """
    if match := _AT_PATTERN.match(line):
        name, x_str, y_str = match.groups()
        equation = Equation.from_terms(((name, 1),), int(x_str), int(y_str))
    elif match := _FROM_PATTERN.match(line):
        dst, dx_str, dy_str, src = match.groups()
        equation = Equation.from_terms(
            ((dst, 1), (src, -1)),
            int(dx_str),
            int(dy_str),
        )
    elif match := _BETWEEN_PATTERN.match(line):
        mid, first, second = match.groups()
        equation = Equation.from_terms(((mid, 2), (first, -1), (second, -1)), 0, 0)
    else:
        raise ValueError(f"Unrecognised instruction: {line!r}")

    if not equation.coeffs and (equation.rhs_x != 0 or equation.rhs_y != 0):
        raise ValueError(f"Contradictory instruction: {line!r}")
    return equation


def _parse_equations(text: str) -> list[Equation]:
    """Parse all non-empty instruction lines into linear equations.

    Args:
        text: Raw puzzle input containing location instructions.

    Returns:
        List of parsed Equation objects in input order.

    Raises:
        ValueError: If any non-empty line is malformed or self-contradictory.
    """
    return [
        _parse_equation(line)
        for raw_line in text.splitlines()
        if (line := raw_line.strip())
    ]


def _extract_component(
    equations: Sequence[Equation],
    target: str,
) -> list[Equation]:
    """Return equations in the undirected connected component of target.

    Scoping to the target's connected component ignores unrelated instructions
    without letting them affect solving.

    Args:
        equations: All parsed location equations.
        target: Location name whose component should be extracted.

    Returns:
        Equations reachable from target, preserved in input order.
    """
    incident: dict[str, list[int]] = defaultdict(list)
    for idx, equation in enumerate(equations):
        for name in equation.coeffs:
            incident[name].append(idx)

    if target not in incident:
        return []

    visited_vars: set[str] = {target}
    visited_eqs: set[int] = set()
    queue: deque[str] = deque([target])
    while queue:
        current = queue.popleft()
        for eq_idx in incident[current]:
            if eq_idx in visited_eqs:
                continue
            visited_eqs.add(eq_idx)
            for neighbour in equations[eq_idx].coeffs:
                if neighbour not in visited_vars:
                    visited_vars.add(neighbour)
                    queue.append(neighbour)

    return [equations[idx] for idx in sorted(visited_eqs)]


def _solve_location(text: str, target: str) -> str:
    """Solve for a target location's integer coordinates and format as 'x,y'.

    Args:
        text: Raw puzzle input text.
        target: Location name to resolve.

    Returns:
        Resolved coordinates formatted as 'x,y'.

    Raises:
        ValueError: If input is invalid, constraints are inconsistent, or
            target cannot be uniquely resolved to integer coordinates.
    """
    equations = _parse_equations(text)
    component = _extract_component(equations, target)
    if not component:
        raise ValueError(f"Could not determine coordinates for {target}")

    system = SparseLinearSystem()
    for equation in component:
        system.add_equation(equation)

    x, y = system.resolve_point(target)
    return f"{x},{y}"


def part_one(text: str) -> str:
    """Find the 2D coordinates of SHOVEL from the location instructions.

    Args:
        text: Raw puzzle input text.

    Returns:
        The coordinates of SHOVEL formatted as 'x,y'.

    Raises:
        ValueError: If SHOVEL coordinates cannot be determined.
    """
    return _solve_location(text, "SHOVEL")


def part_two(text: str) -> str:
    """Find the 2D coordinates of X from the location instructions.

    Args:
        text: Raw puzzle input text.

    Returns:
        The coordinates of X formatted as 'x,y'.

    Raises:
        ValueError: If X coordinates cannot be determined.
    """
    return _solve_location(text, "X")


def main() -> None:
    """Run Parts 1 and 2 on the Day 7 puzzle input and print the results."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
