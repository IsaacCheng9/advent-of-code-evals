"""Solve Advent of Code 2026 Day 7: Lava Flows."""

from fractions import Fraction
from math import gcd
from pathlib import Path

# Use the same coefficients for the x and y equations.
type Equation = tuple[dict[str, int], int, int]


def _parse(line: str) -> Equation:
    """Express an instruction as a weighted sum of locations equal to (x, y)."""
    match line.split():
        case [name, "is", "at", point]:
            x, y = map(int, point.split(","))
            return {name: 1}, x, y
        case [name, "is", offset, "from", source]:
            x, y = map(int, offset.split(","))
            sources = (source,)
        case [name, "is", "between", left, "and", right]:
            # Write a midpoint as 2 * name - left - right = 0.
            x = y = 0
            sources = (left, right)
        case _:
            raise ValueError(f"Unrecognised instruction: {line!r}")

    # Combine repeated names, including references to the location itself.
    terms = {name: len(sources)}
    for source in sources:
        terms[source] = terms.get(source, 0) - 1
        if not terms[source]:
            del terms[source]
    return terms, x, y


def _eliminate(row: Equation, other: Equation, pivot: str) -> Equation:
    """Cancel the pivot by scaling both rows to the same integer coefficient."""
    terms, x, y = row
    known, other_x, other_y = other
    common = gcd(terms[pivot], known[pivot])
    scale = known[pivot] // common
    factor = terms[pivot] // common

    result = {name: scale * value for name, value in terms.items()}
    for name, value in known.items():
        result[name] = result.get(name, 0) - factor * value
        if not result[name]:
            del result[name]
    return result, scale * x - factor * other_x, scale * y - factor * other_y


def _locate(text: str, target: str) -> str:
    """Eliminate other names until one equation determines the target.

    Each stored equation starts with a different pivot and contains only
    later names. Put the target last so that when it becomes the pivot,
    both coordinates can be read directly without back-substitution.
    """

    def pivot_order(name: str) -> tuple[bool, str]:
        return name == target, name

    pivots: dict[str, Equation] = {}
    for line in text.strip().splitlines():
        terms, x, y = _parse(line)
        while terms:
            pivot = min(terms, key=pivot_order)
            if pivot == target:
                weight = terms[target]
                return f"{Fraction(x, weight)},{Fraction(y, weight)}"
            if pivot not in pivots:
                pivots[pivot] = terms, x, y
                break

            terms, x, y = _eliminate((terms, x, y), pivots[pivot], pivot)
        if not terms and (x or y):
            raise ValueError(f"Contradictory instruction: {line!r}")

    raise ValueError(f"Cannot determine {target}")


def part_one(text: str) -> str:
    """Return the shovel's coordinates as x,y."""
    return _locate(text, "SHOVEL")


def part_two(text: str) -> str:
    """Return the coordinates of X as x,y."""
    return _locate(text, "X")


if __name__ == "__main__":
    puzzle_input = Path(__file__).with_name("input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
