"""Solve Advent of Code 2026 Day 7: Lava Flows.

Every instruction is a linear equation relating named locations, so both parts
solve the same system of equations and look up a different name.
"""

import re
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

type Point = tuple[Fraction, Fraction]

AT_PATTERN = re.compile(r"(\w+) is at (-?\d+),(-?\d+)")
FROM_PATTERN = re.compile(r"(\w+) is ([+-]\d+),([+-]\d+) from (\w+)")
BETWEEN_PATTERN = re.compile(r"(\w+) is between (\w+) and (\w+)")


@dataclass(frozen=True)
class Equation:
    """State that a weighted sum of locations equals the point `(x, y)`.

    Names with a weight of zero are never stored in `weights`.
    """

    weights: dict[str, Fraction]
    x: Fraction
    y: Fraction

    def scaled(self, factor: Fraction) -> Equation:
        """Multiply both sides by a non-zero factor."""
        weights = {name: w * factor for name, w in self.weights.items()}
        return Equation(weights, self.x * factor, self.y * factor)

    def eliminate(self, name: str, definition: Equation) -> Equation:
        """Remove a name by subtracting a multiple of its definition.

        Args:
            name: Location to remove, which may be absent from this equation.
            definition: Equation in which `name` has a weight of one.
        """
        factor = self.weights.get(name)
        if factor is None:
            return self

        weights = defaultdict(Fraction, self.weights)
        for other, weight in definition.weights.items():
            weights[other] -= factor * weight
        return Equation(
            {other: weight for other, weight in weights.items() if weight},
            self.x - factor * definition.x,
            self.y - factor * definition.y,
        )


def offset_from_average(name: str, sources: list[str], dx: str, dy: str) -> Equation:
    """Build the equation `name - average(sources) = (dx, dy)`.

    With no sources, the offset is the absolute position of `name`.
    """
    weights = defaultdict(Fraction, {name: Fraction(1)})
    for source in sources:
        weights[source] -= Fraction(1, len(sources))
    return Equation(
        {other: weight for other, weight in weights.items() if weight},
        Fraction(dx),
        Fraction(dy),
    )


def parse_instruction(line: str) -> Equation:
    """Convert one instruction into an equation.

    Raises:
        ValueError: If the line matches none of the instruction formats.
    """
    if match := AT_PATTERN.fullmatch(line):
        name, x, y = match.groups()
        return offset_from_average(name, [], x, y)
    if match := FROM_PATTERN.fullmatch(line):
        name, dx, dy, source = match.groups()
        return offset_from_average(name, [source], dx, dy)
    if match := BETWEEN_PATTERN.fullmatch(line):
        name, first, second = match.groups()
        return offset_from_average(name, [first, second], "0", "0")
    raise ValueError(f"Unrecognised instruction: {line!r}")


def solve(equations: list[Equation]) -> dict[str, Point]:
    """Return every location that the equations determine uniquely.

    Use Gauss-Jordan elimination. Each entry in `definitions` gives its name a
    weight of one, and no other entry mentions that name. A location is
    therefore determined exactly when its definition mentions no other names.

    Raises:
        ValueError: If the equations contradict each other.
    """
    definitions: dict[str, Equation] = {}
    for equation in equations:
        # Definitions never mention each other's names, so substituting one
        # cannot reintroduce a name that has already been eliminated.
        for name in equation.weights:
            if name in definitions:
                equation = equation.eliminate(name, definitions[name])

        if not equation.weights:
            if equation.x or equation.y:
                raise ValueError("Instructions contradict each other")
            continue

        # Define any remaining name, then remove it from earlier definitions.
        new_name, weight = next(iter(equation.weights.items()))
        new_definition = equation.scaled(1 / weight)
        for name, definition in definitions.items():
            definitions[name] = definition.eliminate(new_name, new_definition)
        definitions[new_name] = new_definition

    return {
        name: (definition.x, definition.y)
        for name, definition in definitions.items()
        if len(definition.weights) == 1
    }


def find_location(text: str, name: str) -> str:
    """Return the coordinates of a named location as `x,y`."""
    equations = [parse_instruction(line) for line in text.strip().splitlines()]
    x, y = solve(equations)[name]
    return f"{x},{y}"


def part_one(text: str) -> str:
    """Return the coordinates of the shovel as `x,y`."""
    return find_location(text, "SHOVEL")


def part_two(text: str) -> str:
    """Return the coordinates of the barrel, buried under `X`, as `x,y`."""
    return find_location(text, "X")


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
