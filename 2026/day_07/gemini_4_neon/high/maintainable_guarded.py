"""Advent of Code 2026 Day 7: Lava Flows."""

from collections import defaultdict, deque
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

type Point = tuple[int, int]

_ZERO = Fraction(0)
_ONE = Fraction(1)


@dataclass(frozen=True, slots=True)
class _Constraint:
    """Integer linear constraint sum(coeffs[loc] * loc) = (rhs_x, rhs_y)."""

    coeffs: dict[str, int]
    rhs_x: int
    rhs_y: int


@dataclass(slots=True)
class _LinearRow:
    """Mutable rational equation row used during Gaussian elimination."""

    coeffs: dict[str, Fraction]
    rhs_x: Fraction
    rhs_y: Fraction

    @classmethod
    def from_constraint(cls, constraint: _Constraint) -> _LinearRow:
        """Promote an integer constraint to an exact rational working row."""
        return cls(
            coeffs={loc: Fraction(weight) for loc, weight in constraint.coeffs.items()},
            rhs_x=Fraction(constraint.rhs_x),
            rhs_y=Fraction(constraint.rhs_y),
        )

    def scale(self, factor: Fraction) -> None:
        """Multiply all coefficients and right-hand values by factor."""
        if factor == _ONE:
            return
        for loc in self.coeffs:
            self.coeffs[loc] *= factor
        self.rhs_x *= factor
        self.rhs_y *= factor

    def subtract_multiple(self, other: _LinearRow, factor: Fraction) -> None:
        """Subtract factor * other from this row in place."""
        for loc, coeff in other.coeffs.items():
            updated = self.coeffs.get(loc, _ZERO) - factor * coeff
            if updated:
                self.coeffs[loc] = updated
            else:
                self.coeffs.pop(loc, None)
        self.rhs_x -= factor * other.rhs_x
        self.rhs_y -= factor * other.rhs_y


def _parse_coords(token: str) -> Point:
    """Parse a comma-separated integer coordinate pair."""
    parts = token.split(",")
    if len(parts) != 2:
        raise ValueError(f"Invalid coordinate pair: {token!r}")
    return int(parts[0]), int(parts[1])


def _build_constraint(
    terms: tuple[tuple[str, int], ...],
    rhs_x: int = 0,
    rhs_y: int = 0,
) -> _Constraint:
    """Combine like location terms into a sparse integer constraint."""
    coeffs: dict[str, int] = {}
    for loc, weight in terms:
        updated = coeffs.get(loc, 0) + weight
        if updated:
            coeffs[loc] = updated
        else:
            coeffs.pop(loc, None)
    return _Constraint(coeffs, rhs_x, rhs_y)


def _parse_constraints(text: str) -> list[_Constraint]:
    """Parse location instructions into integer linear constraints.

    Each instruction induces the same linear combination on x and y:
    - 'A is at x,y'          -> A = (x, y)
    - 'B is dx,dy from A'    -> B - A = (dx, dy)
    - 'C is between A and B' -> 2*C - A - B = (0, 0)

    Args:
        text: Raw puzzle input containing location instructions.

    Returns:
        A list of parsed linear constraints, one per non-empty line.

    Raises:
        ValueError: If any non-empty line does not match a known instruction.
    """
    constraints: list[_Constraint] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match line.split():
            case [name, "is", "at", coords]:
                x, y = _parse_coords(coords)
                constraints.append(_build_constraint(((name, 1),), x, y))
            case [dst, "is", offset, "from", src]:
                dx, dy = _parse_coords(offset)
                constraints.append(_build_constraint(((dst, 1), (src, -1)), dx, dy))
            case [mid, "is", "between", first, "and", second]:
                constraints.append(
                    _build_constraint(((mid, 2), (first, -1), (second, -1)))
                )
            case _:
                raise ValueError(f"Unrecognised instruction: {line!r}")
    return constraints


def _component_constraints(
    constraints: list[_Constraint], target: str
) -> list[_Constraint]:
    """Return constraints in the undirected connected component of target.

    Restricting to target's component discards unrelated instructions before
    running elimination.
    """
    incident: dict[str, list[int]] = defaultdict(list)
    for idx, constraint in enumerate(constraints):
        for loc in constraint.coeffs:
            incident[loc].append(idx)

    if target not in incident:
        return []

    visited_locs: set[str] = {target}
    visited_ids: set[int] = set()
    component: list[_Constraint] = []
    queue: deque[str] = deque([target])

    while queue:
        loc = queue.popleft()
        for idx in incident[loc]:
            if idx in visited_ids:
                continue
            visited_ids.add(idx)
            constraint = constraints[idx]
            component.append(constraint)
            for neighbour in constraint.coeffs:
                if neighbour not in visited_locs:
                    visited_locs.add(neighbour)
                    queue.append(neighbour)

    return component


def _solve_location(constraints: list[_Constraint], target: str) -> Point:
    """Solve the exact integer coordinates of target via sparse elimination.

    Uses forward Gaussian elimination with exact rational arithmetic, never
    choosing target as a pivot while any other variable remains in a row.
    Because target is pivoted last, target is uniquely determined if and only
    if elimination produces a pivot row containing only target. This resolves
    cyclic dependencies and cancelling underdetermined variables without a
    back-elimination pass.

    Args:
        constraints: All parsed linear location constraints.
        target: The location name to solve for.

    Returns:
        The resolved integer (x, y) coordinates of target.

    Raises:
        ValueError: If target is absent, constraints are inconsistent, or
            target is not uniquely determined as integer coordinates.
    """
    component = _component_constraints(constraints, target)
    if not component:
        raise ValueError(f"Could not determine coordinates for {target}")

    # Map each pivot variable to its creation rank and normalised pivot row.
    # Every stored row has already eliminated all lower-ranked pivots.
    pivots: dict[str, tuple[int, _LinearRow]] = {}

    # Eliminate from outer BFS layers back toward target so known leaf
    # coordinates resolve early and keep intermediate rows sparse.
    for constraint in reversed(component):
        row = _LinearRow.from_constraint(constraint)

        # Eliminate existing pivots in increasing rank order so no earlier
        # pivot can be reintroduced by a later row.
        while True:
            pivot_var = min(
                (var for var in row.coeffs if var in pivots),
                key=lambda var: pivots[var][0],
                default=None,
            )
            if pivot_var is None:
                break
            _, pivot_row = pivots[pivot_var]
            row.subtract_multiple(pivot_row, row.coeffs[pivot_var])

        if not row.coeffs:
            if row.rhs_x or row.rhs_y:
                raise ValueError("Inconsistent location constraints")
            continue

        # Defer pivoting on target until it is the sole remaining variable.
        pivot_var = next((var for var in row.coeffs if var != target), target)
        row.scale(_ONE / row.coeffs[pivot_var])
        pivots[pivot_var] = (len(pivots), row)

    if target not in pivots:
        raise ValueError(f"Could not determine coordinates for {target}")

    _, target_row = pivots[target]
    if len(target_row.coeffs) != 1:
        raise ValueError(f"Could not determine coordinates for {target}")
    if target_row.rhs_x.denominator != 1 or target_row.rhs_y.denominator != 1:
        raise ValueError(
            f"Non-integer coordinates for {target}: "
            f"({target_row.rhs_x}, {target_row.rhs_y})"
        )
    return (target_row.rhs_x.numerator, target_row.rhs_y.numerator)


def part_one(text: str) -> str:
    """Find the 2D coordinates of SHOVEL from the location instructions.

    Args:
        text: Raw puzzle input text.

    Returns:
        The coordinates of SHOVEL formatted as 'x,y'.

    Raises:
        ValueError: If SHOVEL coordinates cannot be determined.
    """
    constraints = _parse_constraints(text)
    x, y = _solve_location(constraints, "SHOVEL")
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
    constraints = _parse_constraints(text)
    x, y = _solve_location(constraints, "X")
    return f"{x},{y}"


def main() -> None:
    """Run Parts 1 and 2 on the Day 7 puzzle input and print the results."""
    input_path = Path(__file__).resolve().parent / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
