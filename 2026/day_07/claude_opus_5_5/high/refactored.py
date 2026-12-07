"""Advent of Code 2026 Day 7: Lava Flows."""

import sys
from collections.abc import Iterator
from fractions import Fraction
from functools import cache
from pathlib import Path

type Point = tuple[Fraction, Fraction]
type Row = dict[str, Fraction]

ORIGIN: Point = (Fraction(0), Fraction(0))


def parse_point(text: str) -> Point:
    """Parse an 'x,y' pair, where each part may carry a sign."""
    x, y = text.split(",")
    return Fraction(int(x)), Fraction(int(y))


def equations(text: str) -> Iterator[tuple[Row, Point]]:
    """Yield each instruction as a linear equation `sum(c * name) = rhs`.

    The same coefficients apply to both axes, so one row with a 2D
    right-hand side encodes the x and y equations together:

    - `A is at p` gives `A = p`.
    - `A is d from B` gives `A - B = d`.
    - `A is between B and C` gives `2A - B - C = 0`.
    """
    for line in text.splitlines():
        match line.split():
            case [a, "is", "at", p]:
                terms, rhs = [(a, 1)], parse_point(p)
            case [a, "is", d, "from", b]:
                terms, rhs = [(a, 1), (b, -1)], parse_point(d)
            case [a, "is", "between", b, "and", c]:
                terms, rhs = [(a, 2), (b, -1), (c, -1)], ORIGIN
            case []:
                continue
            case _:
                raise ValueError(f"Unparsed line: {line!r}")
        # Accumulate so a name repeated within one instruction still works.
        row: Row = {}
        for name, coef in terms:
            row[name] = row.get(name, Fraction(0)) + coef
        yield row, rhs


@cache
def solve(text: str) -> dict[str, Point]:
    """Return the position of every location the instructions pin down.

    Run incremental Gauss-Jordan elimination over the sparse system. Each
    pivot row expresses its variable as `rhs - sum(c * free)`, and every
    pivot row is kept free of all other pivot variables. A location is
    determined once its pivot row has no free variables left. This handles
    cyclic constraints that simple forward propagation cannot resolve.
    Cache the result so both parts share a single elimination pass.

    Raises:
        ValueError: If an instruction contradicts the earlier ones.
    """
    pivots: dict[str, tuple[Row, Point]] = {}
    for row, (rx, ry) in equations(text):
        # Substitute known pivots so the row only mentions free variables.
        for var in [v for v in row if v in pivots]:
            coef = row.pop(var)
            prow, (px, py) = pivots[var]
            for k, c in prow.items():
                row[k] = row.get(k, Fraction(0)) - coef * c
            rx, ry = rx - coef * px, ry - coef * py
        row = {k: c for k, c in row.items() if c}
        if not row:
            if rx or ry:
                raise ValueError("Inconsistent instructions")
            continue

        # Normalise on the first free variable to make it a new pivot.
        pivot, coef = row.popitem()
        row = {k: c / coef for k, c in row.items()}
        rx, ry = rx / coef, ry / coef

        # Eliminate the new pivot from every existing pivot row.
        for var, (prow, (px, py)) in pivots.items():
            if (f := prow.pop(pivot, None)) is None:
                continue
            for k, c in row.items():
                if new := prow.get(k, Fraction(0)) - f * c:
                    prow[k] = new
                else:
                    prow.pop(k, None)
            pivots[var] = prow, (px - f * rx, py - f * ry)
        pivots[pivot] = row, (rx, ry)

    return {var: rhs for var, (row, rhs) in pivots.items() if not row}


def format_point(point: Point) -> str:
    """Format a point as 'x,y', keeping fractional parts if present."""
    return ",".join(str(v) for v in point)


def part_one(text: str) -> str:
    """Return the coordinates of the SHOVEL."""
    return format_point(solve(text)["SHOVEL"])


def part_two(text: str) -> str:
    """Return the coordinates of the X."""
    return format_point(solve(text)["X"])


if __name__ == "__main__":
    data = Path(sys.argv[1] if len(sys.argv) > 1 else "input.txt").read_text()
    print(part_one(data))
    print(part_two(data))
