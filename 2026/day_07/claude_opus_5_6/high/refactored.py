"""Solve Advent of Code 2026 Day 7: Lava Flows.

Every instruction is a linear equation over the location names, so both parts
solve the same system of equations for a different name.
"""

import re
from collections import defaultdict
from fractions import Fraction
from math import gcd
from pathlib import Path
from typing import NamedTuple

AT_PATTERN = re.compile(r"(\w+) is at (-?\d+),(-?\d+)")
FROM_PATTERN = re.compile(r"(\w+) is ([+-]\d+),([+-]\d+) from (\w+)")
BETWEEN_PATTERN = re.compile(r"(\w+) is between (\w+) and (\w+)")


class Equation(NamedTuple):
    """Equate a weighted sum of locations to the point `x,y`."""

    weights: dict[str, int]
    x: int
    y: int

    def eliminate(self, name: str, pivot: Equation) -> Equation:
        """Cancel a name by subtracting a multiple of the pivot equation.

        Scale both equations to keep the weights as integers, then divide out
        any common factor to keep them small.
        """
        scale = pivot.weights[name]
        pivot_scale = self.weights[name]

        weights = {key: scale * value for key, value in self.weights.items()}
        for key, value in pivot.weights.items():
            weights[key] = weights.get(key, 0) - pivot_scale * value
        x = scale * self.x - pivot_scale * pivot.x
        y = scale * self.y - pivot_scale * pivot.y

        divisor = gcd(x, y, *weights.values()) or 1
        return Equation(
            {key: value // divisor for key, value in weights.items() if value},
            x // divisor,
            y // divisor,
        )


def parse_equation(line: str) -> Equation:
    """Convert an instruction into an equation with integer weights.

    Raises:
        ValueError: If the line matches none of the instruction formats.
    """
    if match := AT_PATTERN.fullmatch(line):
        name, x, y = match.groups()
        return Equation({name: 1}, int(x), int(y))
    if match := FROM_PATTERN.fullmatch(line):
        name, dx, dy, source = match.groups()
        return Equation({name: 1, source: -1}, int(dx), int(dy))
    if match := BETWEEN_PATTERN.fullmatch(line):
        name, first, second = match.groups()
        return Equation({name: 2, first: -1, second: -1}, 0, 0)
    raise ValueError(f"Unrecognised instruction: {line!r}")


def locate(target: str, equations: list[Equation]) -> tuple[Fraction, Fraction]:
    """Return the target's coordinates by eliminating every other name.

    To eliminate a name, use one equation containing it to cancel it from the
    others, then discard that equation. Any equation left at the end can only
    contain the target.

    Raises:
        ValueError: If the equations do not determine the target.
    """
    active = dict(enumerate(equations))
    ids_by_name: defaultdict[str, set[int]] = defaultdict(set)
    for equation_id, equation in active.items():
        for name in equation.weights:
            ids_by_name[name].add(equation_id)

    # Start with the rarest names and use the shortest equation for each, so
    # that cancelling adds few new names to the remaining equations.
    for name in sorted(ids_by_name, key=lambda name: len(ids_by_name[name])):
        if name == target or not ids_by_name[name]:
            continue
        pivot_id = min(ids_by_name[name], key=lambda key: len(active[key].weights))
        pivot = active.pop(pivot_id)
        for key in pivot.weights:
            ids_by_name[key].remove(pivot_id)

        for equation_id in tuple(ids_by_name[name]):
            before = active[equation_id]
            after = before.eliminate(name, pivot)
            active[equation_id] = after
            for key in before.weights.keys() - after.weights.keys():
                ids_by_name[key].remove(equation_id)
            for key in after.weights.keys() - before.weights.keys():
                ids_by_name[key].add(equation_id)

    for weights, x, y in active.values():
        if weights:
            return Fraction(x, weights[target]), Fraction(y, weights[target])
    raise ValueError(f"The instructions do not determine {target}")


def solve(text: str, target: str) -> str:
    """Return the target's coordinates as `x,y`."""
    equations = [parse_equation(line) for line in text.strip().splitlines()]
    x, y = locate(target, equations)
    return f"{x},{y}"


def part_one(text: str) -> int | str:
    """Return the coordinates of the shovel as `x,y`."""
    return solve(text, "SHOVEL")


def part_two(text: str) -> int | str:
    """Return the coordinates of location `X` as `x,y`."""
    return solve(text, "X")


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
