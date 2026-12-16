"""Advent of Code 2026 Day 7: Lava Flows.

Every instruction is a linear equation over location coordinates, and the
x and y axes never interact. Each axis is therefore solved independently as
a sparse linear system using exact rational arithmetic, which also handles
cyclic instructions that simple forward propagation cannot resolve.
"""

import re
import sys
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

type Point = tuple[Fraction, Fraction]
type Coefficients = dict[str, Fraction]

FIXED_RE = re.compile(r"(\w+) is at (-?\d+),(-?\d+)")
OFFSET_RE = re.compile(r"(\w+) is ([+-]\d+),([+-]\d+) from (\w+)")
MIDPOINT_RE = re.compile(r"(\w+) is between (\w+) and (\w+)")


@dataclass(frozen=True)
class Fixed:
    """`name is at x,y`."""

    name: str
    point: Point


@dataclass(frozen=True)
class Offset:
    """`name is dx,dy from base`."""

    name: str
    base: str
    delta: Point


@dataclass(frozen=True)
class Midpoint:
    """`name is between first and second`."""

    name: str
    first: str
    second: str


type Rule = Fixed | Offset | Midpoint


def parse_point(x: str, y: str) -> Point:
    """Convert a pair of signed integer strings into an exact point."""
    return Fraction(x), Fraction(y)


def parse_rule(line: str) -> Rule:
    """Parse one instruction line.

    Raises:
        ValueError: If the line matches no known instruction form.
    """
    if m := FIXED_RE.fullmatch(line):
        return Fixed(m[1], parse_point(m[2], m[3]))
    if m := OFFSET_RE.fullmatch(line):
        return Offset(m[1], m[4], parse_point(m[2], m[3]))
    if m := MIDPOINT_RE.fullmatch(line):
        return Midpoint(m[1], m[2], m[3])
    raise ValueError(f"Unrecognised instruction: {line!r}")


def parse(text: str) -> list[Rule]:
    """Parse every non-blank instruction line."""
    return [parse_rule(line) for line in map(str.strip, text.splitlines()) if line]


def collect_terms(*terms: tuple[str, int]) -> Coefficients:
    """Sum coefficients per variable, dropping any that cancel to zero."""
    totals: dict[str, int] = {}
    for var, coefficient in terms:
        totals[var] = totals.get(var, 0) + coefficient
    return {var: Fraction(total) for var, total in totals.items() if total}


def add_scaled(target: Coefficients, factor: Fraction, source: Coefficients) -> None:
    """Add `factor * source` into `target` in place, dropping zero terms."""
    for var, coefficient in source.items():
        total = target.get(var, 0) + factor * coefficient
        if total:
            target[var] = total
        else:
            target.pop(var, None)


def to_equation(rule: Rule, axis: int) -> tuple[Coefficients, Fraction]:
    """Express a rule as `sum(coefficient * var) = rhs` along one axis."""
    match rule:
        case Fixed(name, point):
            return collect_terms((name, 1)), point[axis]
        case Offset(name, base, delta):
            # name - base = delta
            return collect_terms((name, 1), (base, -1)), delta[axis]
        case Midpoint(name, first, second):
            # 2 * name - first - second = 0
            terms = (name, 2), (first, -1), (second, -1)
            return collect_terms(*terms), Fraction(0)


class LinearSystem:
    """Incrementally maintain a sparse system in reduced row echelon form.

    Each pivot row `pivots[p] = (free, rhs)` encodes
    `p + sum(free[v] * v) = rhs`, where every `v` in `free` is a non-pivot
    variable. A pivot is fully determined once its `free` map is empty.
    """

    def __init__(self) -> None:
        self.pivots: dict[str, tuple[Coefficients, Fraction]] = {}

    def add(self, coefficients: Coefficients, rhs: Fraction) -> None:
        """Add one equation, keeping the system fully reduced.

        Raises:
            ValueError: If the equation contradicts earlier ones.
        """
        row = dict(coefficients)

        # Rewrite the row purely in terms of non-pivot variables.
        for var in [var for var in row if var in self.pivots]:
            factor = row.pop(var)
            pivot_free, pivot_rhs = self.pivots[var]
            add_scaled(row, -factor, pivot_free)
            rhs -= factor * pivot_rhs

        if not row:
            if rhs:
                raise ValueError("Instructions are inconsistent")
            return  # Redundant equation.

        # Normalise the first remaining variable to become the new pivot.
        pivot, scale = next(iter(row.items()))
        del row[pivot]
        row = {var: coefficient / scale for var, coefficient in row.items()}
        rhs /= scale

        # Eliminate the new pivot from every existing row.
        for var, (free, free_rhs) in self.pivots.items():
            if factor := free.pop(pivot, 0):
                add_scaled(free, -factor, row)
                self.pivots[var] = (free, free_rhs - factor * rhs)

        self.pivots[pivot] = (row, rhs)

    def solved(self) -> dict[str, Fraction]:
        """Return every variable whose value is uniquely determined."""
        return {var: rhs for var, (free, rhs) in self.pivots.items() if not free}


def solve_axis(rules: list[Rule], axis: int) -> dict[str, Fraction]:
    """Solve every determinable coordinate along a single axis."""
    system = LinearSystem()
    for rule in rules:
        system.add(*to_equation(rule, axis))
    return system.solved()


def locate_all(text: str) -> dict[str, Point]:
    """Return every location whose coordinates are uniquely determined."""
    rules = parse(text)
    xs, ys = solve_axis(rules, 0), solve_axis(rules, 1)
    return {name: (xs[name], ys[name]) for name in xs.keys() & ys.keys()}


def format_point(point: Point) -> str:
    """Format a point as `x,y` (non-integers render as fractions)."""
    return ",".join(map(str, point))


def part_one(text: str) -> str:
    """Return the coordinates of the SHOVEL."""
    return format_point(locate_all(text)["SHOVEL"])


def part_two(text: str) -> str:
    """Return the coordinates of the giant X."""
    return format_point(locate_all(text)["X"])


if __name__ == "__main__":
    data = Path(sys.argv[1] if len(sys.argv) > 1 else "input.txt").read_text()
    print(part_one(data))
    print(part_two(data))
