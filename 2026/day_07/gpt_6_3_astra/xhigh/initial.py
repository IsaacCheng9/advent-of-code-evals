"""Solve Advent of Code 2026 Day 7."""

from collections import defaultdict
from fractions import Fraction


def _locate(text: str, target: str) -> str:
    """Solve the location equations for both coordinates of the target."""
    pivots = {}
    for line in text.splitlines():
        if not line.strip():
            continue

        # Keep every equation, even when several describe the same location.
        name, _, *rule = line.split()
        row = defaultdict(Fraction)
        row[name] = Fraction(1)
        match rule:
            case ["at", pair]:
                x, y = map(Fraction, pair.split(","))
            case [offset, "from", origin]:
                row[origin] -= 1
                x, y = map(Fraction, offset.split(","))
            case ["between", left, "and", right]:
                # Write the midpoint as 2 * name - left - right = 0.
                row[name] = Fraction(2)
                row[left] -= 1
                row[right] -= 1
                x = y = Fraction(0)
            case _:
                raise ValueError(f"Invalid instruction for {name}")

        # Eliminate names in a fixed order with the target last. This can
        # isolate the target even when other locations remain unknown.
        while row:
            pivot = min(row.keys() - {target}, default=target)
            coefficient = row.pop(pivot)
            if not coefficient:
                continue
            if pivot == target:
                return f"{x / coefficient},{y / coefficient}"
            if pivot not in pivots:
                pivots[pivot] = coefficient, row, x, y
                break

            divisor, known, dx, dy = pivots[pivot]
            scale = coefficient / divisor
            for location, weight in known.items():
                row[location] -= scale * weight
            x -= scale * dx
            y -= scale * dy

    raise ValueError(f"Cannot determine coordinates of {target}")


def part_one(text: str) -> int | str:
    """Return the shovel coordinates as a comma-separated pair."""
    return _locate(text, "SHOVEL")


def part_two(text: str) -> int | str:
    """Return the coordinates of X as a comma-separated pair."""
    return _locate(text, "X")
