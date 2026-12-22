"""Solve Advent of Code 2026 Day 7.

Every instruction is a linear equation over 2D locations, so both parts solve
the same system of equations for a different target location.
"""

import re
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

INSTRUCTION_PATTERN = re.compile(
    r"(?P<name>[A-Z]+) is (?:"
    r"at (?P<x>-?\d+),(?P<y>-?\d+)"
    r"|(?P<dx>[+-]\d+),(?P<dy>[+-]\d+) from (?P<base>[A-Z]+)"
    r"|between (?P<left>[A-Z]+) and (?P<right>[A-Z]+))"
)


@dataclass(frozen=True)
class Equation:
    """Equate a weighted sum of locations to the point `(x, y)`.

    Attributes:
        weights: Non-zero weight of each location by name.
        x: Horizontal coordinate of the weighted sum.
        y: Vertical coordinate of the weighted sum.
    """

    weights: dict[str, Fraction]
    x: Fraction
    y: Fraction

    def scale(self, factor: Fraction) -> Equation:
        """Multiply both sides by a non-zero factor."""
        weights = {name: weight * factor for name, weight in self.weights.items()}
        return Equation(weights, self.x * factor, self.y * factor)

    def add(self, other: Equation) -> Equation:
        """Add another equation, dropping locations that cancel out."""
        weights = self.weights.copy()
        for name, weight in other.weights.items():
            weights[name] = weights.get(name, Fraction(0)) + weight
        weights = {name: weight for name, weight in weights.items() if weight}
        return Equation(weights, self.x + other.x, self.y + other.y)


def parse_instruction(line: str) -> Equation:
    """Convert an instruction to an equation.

    Raises:
        ValueError: If the instruction is malformed.
    """
    match = INSTRUCTION_PATTERN.fullmatch(line.strip())
    if match is None:
        raise ValueError(f"Malformed instruction: {line!r}")

    if match["x"]:
        references = []
        x, y = match["x"], match["y"]
    elif match["base"]:
        references = [(match["base"], Fraction(-1))]
        x, y = match["dx"], match["dy"]
    else:
        references = [
            (match["left"], Fraction(-1, 2)),
            (match["right"], Fraction(-1, 2)),
        ]
        x, y = 0, 0

    equation = Equation({match["name"]: Fraction(1)}, Fraction(x), Fraction(y))
    # Add references one at a time, as an instruction may repeat a name.
    for name, weight in references:
        equation = equation.add(Equation({name: weight}, Fraction(0), Fraction(0)))
    return equation


def locate(text: str, target: str) -> tuple[Fraction, Fraction]:
    """Find a location's coordinates using Gaussian elimination.

    Solving equations rather than following references also handles a target
    that is only described indirectly, such as an endpoint whose midpoint is
    known.

    Args:
        text: Location instructions, one per line.
        target: Name of the location to find.

    Returns:
        Exact coordinates of the target.

    Raises:
        ValueError: If an instruction is malformed, the instructions conflict,
            or they do not determine the target.
    """
    # Map each eliminated location to an equation where its weight is one.
    pivots: dict[str, Equation] = {}
    for line in text.strip().splitlines():
        equation = parse_instruction(line)

        # Each pivot equation contains no earlier pivots, so substituting one
        # never reintroduces them and the loop terminates.
        while name := next((n for n in equation.weights if n in pivots), None):
            factor = -equation.weights[name]
            equation = equation.add(pivots[name].scale(factor))

        if not equation.weights:
            if equation.x or equation.y:
                raise ValueError(f"Conflicting instruction: {line!r}")
            continue

        # Eliminate the target only when it is the sole location left, so its
        # pivot equation directly gives its coordinates.
        pivot = next((n for n in equation.weights if n != target), target)
        pivots[pivot] = equation.scale(1 / equation.weights[pivot])

    if target not in pivots:
        raise ValueError(f"Undetermined location: {target}")
    return pivots[target].x, pivots[target].y


def part_one(text: str) -> str:
    """Return the coordinates of the shovel as `x,y`."""
    x, y = locate(text, "SHOVEL")
    return f"{x},{y}"


def part_two(text: str) -> str:
    """Return the coordinates of the giant X as `x,y`."""
    x, y = locate(text, "X")
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
