"""Advent of Code 2026 Day 7: Lava Flows."""

import re
import sys
from collections import defaultdict, deque
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Self

type Point = tuple[Fraction, Fraction]

AT_PATTERN = re.compile(r"([A-Z]+) is at ([+-]?\d+),([+-]?\d+)")
FROM_PATTERN = re.compile(r"([A-Z]+) is ([+-]?\d+),([+-]?\d+) from ([A-Z]+)")
BETWEEN_PATTERN = re.compile(r"([A-Z]+) is between ([A-Z]+) and ([A-Z]+)")


@dataclass(frozen=True, slots=True)
class Constraint:
    """Linear constraint sum(coeff * location) = (rhs_x, rhs_y).

    Both coordinate axes share identical variable coefficients. The locations
    tuple retains every referenced name in appearance order even when
    self-references cancel coefficients to zero, so component filtering still
    validates contradictory self-constraints.
    """

    coeffs: dict[str, int]
    rhs_x: int
    rhs_y: int
    locations: tuple[str, ...]

    @classmethod
    def from_terms(
        cls,
        terms: Iterable[tuple[str, int]],
        rhs_x: int,
        rhs_y: int,
    ) -> Self:
        """Build a constraint by merging repeated location coefficients."""
        locations: dict[str, None] = {}
        coeffs: dict[str, int] = {}
        for name, coeff in terms:
            locations[name] = None
            updated = coeffs.get(name, 0) + coeff
            if updated == 0:
                coeffs.pop(name, None)
            else:
                coeffs[name] = updated
        return cls(coeffs, rhs_x, rhs_y, tuple(locations))


@dataclass(slots=True)
class SparseRow:
    """Sparse row of an augmented linear system shared across x and y axes."""

    coeffs: dict[int, Fraction]
    rhs_x: Fraction
    rhs_y: Fraction

    @classmethod
    def from_constraint(
        cls,
        constraint: Constraint,
        var_index: Mapping[str, int],
    ) -> Self:
        """Lift an integer Constraint into an indexed rational SparseRow."""
        return cls(
            coeffs={
                var_index[name]: Fraction(coeff)
                for name, coeff in constraint.coeffs.items()
            },
            rhs_x=Fraction(constraint.rhs_x),
            rhs_y=Fraction(constraint.rhs_y),
        )

    def subtract_scaled(self, other: Self, factor: Fraction) -> None:
        """Subtract factor * other from this row in place, pruning zeros."""
        for col, coeff in other.coeffs.items():
            updated = self.coeffs.get(col, Fraction(0)) - factor * coeff
            if updated == 0:
                self.coeffs.pop(col, None)
            else:
                self.coeffs[col] = updated
        self.rhs_x -= factor * other.rhs_x
        self.rhs_y -= factor * other.rhs_y

    def normalise(self, pivot_col: int) -> None:
        """Scale this row in place so pivot_col has coefficient 1."""
        scale = self.coeffs[pivot_col]
        if scale == 1:
            return
        for col, coeff in self.coeffs.items():
            self.coeffs[col] = coeff / scale
        self.rhs_x /= scale
        self.rhs_y /= scale


def _parse_constraint(line: str) -> Constraint:
    """Parse one non-empty location instruction into a linear constraint."""
    if match := AT_PATTERN.fullmatch(line):
        target, x, y = match.groups()
        # Encode: target = (x, y).
        return Constraint.from_terms(((target, 1),), int(x), int(y))
    if match := FROM_PATTERN.fullmatch(line):
        target, dx, dy, source = match.groups()
        # Encode: target - source = (dx, dy).
        return Constraint.from_terms(
            ((target, 1), (source, -1)),
            int(dx),
            int(dy),
        )
    if match := BETWEEN_PATTERN.fullmatch(line):
        target, first, second = match.groups()
        # Encode: 2 * target - first - second = (0, 0).
        return Constraint.from_terms(
            ((target, 2), (first, -1), (second, -1)),
            0,
            0,
        )
    raise ValueError(f"Unrecognised instruction: {line!r}")


def _parse_constraints(text: str) -> list[Constraint]:
    """Parse all non-empty location instructions from puzzle input."""
    return [
        _parse_constraint(line)
        for raw_line in text.splitlines()
        if (line := raw_line.strip())
    ]


def _build_adjacency(
    constraints: Sequence[Constraint],
) -> dict[str, list[str]]:
    """Build an undirected graph linking locations that share a constraint."""
    adjacency: dict[str, list[str]] = defaultdict(list)
    for constraint in constraints:
        if not constraint.locations:
            continue
        # Connect the first location to the rest as a star; this preserves
        # component connectivity without quadratic edges.
        anchor, *others = constraint.locations
        for other in others:
            adjacency[anchor].append(other)
            adjacency[other].append(anchor)
    return adjacency


def _elimination_order(
    constraints: Sequence[Constraint],
    target: str,
) -> list[str]:
    """Order the target's connected component for sparse elimination.

    Explore the undirected constraint graph with BFS from target and reverse
    the visit order so distant leaves are eliminated first and target occupies
    the final column.

    Args:
        constraints: All parsed linear constraints.
        target: Target location name to place last.

    Returns:
        Location names in elimination order, ending with target.
    """
    adjacency = _build_adjacency(constraints)
    bfs_order: list[str] = [target]
    visited: set[str] = {target}
    queue: deque[str] = deque([target])

    while queue:
        name = queue.popleft()
        for neighbour in adjacency.get(name, ()):
            if neighbour not in visited:
                visited.add(neighbour)
                bfs_order.append(neighbour)
                queue.append(neighbour)

    bfs_order.reverse()
    return bfs_order


def _insert_row(pivots: dict[int, SparseRow], row: SparseRow) -> None:
    """Reduce a row against existing pivots and insert it into echelon form.

    Args:
        pivots: Current row-echelon basis indexed by leading column.
        row: Sparse row to reduce and insert.

    Raises:
        ValueError: If the reduced row represents a contradiction.
    """
    while row.coeffs:
        lead_col = min(row.coeffs)
        pivot = pivots.get(lead_col)
        if pivot is None:
            row.normalise(lead_col)
            pivots[lead_col] = row
            return
        row.subtract_scaled(pivot, row.coeffs[lead_col])

    if row.rhs_x != 0 or row.rhs_y != 0:
        raise ValueError(f"Conflicting constraints: 0 = ({row.rhs_x}, {row.rhs_y})")


def _resolve_location(
    constraints: Sequence[Constraint],
    target: str,
) -> Point:
    """Resolve exact coordinates for a target via sparse Gaussian elimination.

    Place target in the final column of its connected component's row-echelon
    form. Because no columns lie to the right of the final column, target is
    uniquely determined if and only if that column receives a pivot, whose
    right-hand side directly yields (x, y) without back-substitution, even
    when other variables in the component remain underdetermined.

    Args:
        constraints: All parsed linear constraints.
        target: Location name to resolve.

    Returns:
        Exact rational (x, y) coordinates of the requested location.

    Raises:
        ValueError: If constraints conflict or target is underdetermined.
    """
    var_order = _elimination_order(constraints, target)
    var_index = {name: idx for idx, name in enumerate(var_order)}
    pivots: dict[int, SparseRow] = {}

    for constraint in constraints:
        if not any(name in var_index for name in constraint.locations):
            continue
        _insert_row(pivots, SparseRow.from_constraint(constraint, var_index))

    pivot = pivots.get(var_index[target])
    if pivot is None:
        raise ValueError(f"Could not resolve coordinates for {target!r}")
    return (pivot.rhs_x, pivot.rhs_y)


def _solve_target(text: str, target: str) -> str:
    """Resolve a target location and format its exact integer coordinates."""
    constraints = _parse_constraints(text)
    x, y = _resolve_location(constraints, target)
    if x.denominator != 1 or y.denominator != 1:
        raise ValueError(f"Expected integer coordinates for {target!r}, got {x},{y}")
    return f"{x.numerator},{y.numerator}"


def part_one(text: str) -> str:
    """Find the coordinates of the SHOVEL location.

    Args:
        text: Raw puzzle input text.

    Returns:
        The SHOVEL coordinates formatted as 'x,y'.
    """
    return _solve_target(text, "SHOVEL")


def part_two(text: str) -> str:
    """Find the coordinates of the X location.

    Args:
        text: Raw puzzle input text.

    Returns:
        The X coordinates formatted as 'x,y'.
    """
    return _solve_target(text, "X")


def main() -> None:
    """Run both parts against a given file or the day's default input."""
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
