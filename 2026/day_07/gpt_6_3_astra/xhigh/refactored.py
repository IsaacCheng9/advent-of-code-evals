"""Solve Advent of Code 2026 Day 7: Lava Flows."""

from collections import defaultdict
from collections.abc import Iterator
from fractions import Fraction
from math import gcd


def _equations(text: str) -> Iterator[tuple[defaultdict[str, int], int, int]]:
    """Yield the location weights and (x, y) sum for each instruction."""
    for line in text.splitlines():
        row = defaultdict(int)
        match line.split():
            case [name, "is", "between", left, "and", right]:
                # Double the midpoint to keep all coefficients integral.
                row[name] = 2
                row[left] -= 1
                row[right] -= 1
                yield row, 0, 0
                continue
            case [name, "is", "at", pair]:
                row[name] = 1
            case [name, "is", pair, "from", origin]:
                row[name] = 1
                row[origin] -= 1
            case []:
                continue
            case _:
                raise ValueError(f"Invalid instruction: {line}")

        x, y = map(int, pair.split(","))
        yield row, x, y


def _locate(text: str, target: str) -> str:
    """Isolate the target by sparse Gaussian elimination on both axes."""
    pivots = {}
    for row, x, y in _equations(text):
        while row:
            # Eliminate names in a fixed order, keeping the target last so
            # unrelated locations can remain undetermined.
            if target in row and len(row) > 1:
                pivot = min(row.keys() - {target})
            else:
                pivot = min(row)
            coefficient = row.pop(pivot)
            if not coefficient:
                continue
            if pivot == target:
                return f"{Fraction(x, coefficient)},{Fraction(y, coefficient)}"
            if pivot not in pivots:
                pivots[pivot] = coefficient, row, x, y
                break

            # Use the smallest integer multipliers that cancel the pivot.
            other_coefficient, other, dx, dy = pivots[pivot]
            common = gcd(other_coefficient, coefficient)
            scale = other_coefficient // common
            other_scale = coefficient // common
            for name in row:
                row[name] *= scale
            for name, weight in other.items():
                row[name] -= other_scale * weight
            x = scale * x - other_scale * dx
            y = scale * y - other_scale * dy

    raise ValueError(f"Cannot determine coordinates of {target}")


def part_one(text: str) -> str:
    """Return the coordinates of the shovel."""
    return _locate(text, "SHOVEL")


def part_two(text: str) -> str:
    """Return the coordinates of the buried barrel."""
    return _locate(text, "X")
