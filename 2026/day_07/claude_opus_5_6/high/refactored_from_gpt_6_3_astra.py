"""Advent of Code 2026 Day 7: Lava Flows."""

from collections import defaultdict
from fractions import Fraction
from math import gcd
from pathlib import Path

# Map each location name to its non-zero integer coefficient.
type Row = dict[str, int]
# Equate a weighted sum of locations to an x and a y constant.
type Equation = tuple[Row, int, int]

# Sort after every capitalised location so that it is never eliminated.
ANSWER = "answer"


def _parse_rule(line: str) -> Equation:
    """Express a rule as a linear equation shared by both coordinates."""
    row = defaultdict(int)
    x = y = 0
    match line.split():
        case [name, "is", "at", position]:
            row[name] = 1
            x, y = map(int, position.split(","))
        case [name, "is", offset, "from", base]:
            row[name] = 1
            row[base] -= 1
            x, y = map(int, offset.split(","))
        case [name, "is", "between", start, "and", end]:
            row[name] = 2
            row[start] -= 1
            row[end] -= 1
        case _:
            raise ValueError(f"Invalid instruction: {line}")
    return {name: value for name, value in row.items() if value}, x, y


def _reduce(equation: Equation, pivots: dict[str, Equation]) -> Equation:
    """Eliminate leading locations until one has no pivot equation.

    Cross-multiply by the smallest possible factors, which keeps the
    arithmetic exact without needing fractions.
    """
    row, x, y = equation
    while row and (lead := min(row)) in pivots:
        pivot_row, pivot_x, pivot_y = pivots[lead]
        divisor = gcd(row[lead], pivot_row[lead])
        scale = pivot_row[lead] // divisor
        factor = row[lead] // divisor

        if scale != 1:
            row = {name: scale * value for name, value in row.items()}
        for name, value in pivot_row.items():
            if difference := row.get(name, 0) - factor * value:
                row[name] = difference
            else:
                del row[name]
        x = scale * x - factor * pivot_x
        y = scale * y - factor * pivot_y
    return row, x, y


def _locate(text: str, target: str) -> str:
    """Find a location's coordinates using Gaussian elimination.

    Locations can depend on each other in cycles, so following the rules one
    at a time is not enough. Unrelated locations may stay undetermined.

    Args:
        text: The location instructions, one per line.
        target: The name of the location to find.

    Returns:
        The coordinates formatted as `x,y`.

    Raises:
        ValueError: If a rule is malformed, the rules contradict each other,
            or they do not determine the target.
    """
    pivots: dict[str, Equation] = {}
    for line in filter(str.strip, text.splitlines()):
        row, x, y = _reduce(_parse_rule(line), pivots)
        if row:
            pivots[min(row)] = row, x, y
        elif x or y:
            raise ValueError("Inconsistent instructions")

    # Alias the target, so that reducing the alias leaves only its own value.
    alias = _parse_rule(f"{ANSWER} is +0,+0 from {target}")
    row, x, y = _reduce(alias, pivots)
    if row.keys() != {ANSWER}:
        raise ValueError(f"Cannot resolve {target}")
    scale = row[ANSWER]
    return f"{Fraction(x, scale)},{Fraction(y, scale)}"


def part_one(text: str) -> str:
    """Find the shovel's coordinates."""
    return _locate(text, "SHOVEL")


def part_two(text: str) -> str:
    """Find the coordinates of the giant X."""
    return _locate(text, "X")


if __name__ == "__main__":
    text = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
