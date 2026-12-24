"""Solve Advent of Code 2026 Day 7: Lava Flows."""

from fractions import Fraction
from pathlib import Path

# Weights of names and constants that sum to zero. The lowercase keys "x" and
# "y" hold the constant for each axis, so they never clash with a name.
type Equation = dict[str, int]

CONSTANTS = {"x", "y"}


def parse_equation(line: str) -> Equation:
    """Convert an instruction into an equation over the names it mentions.

    The names within an instruction must be distinct.

    Raises:
        ValueError: If the line matches none of the instruction formats.
    """
    match line.split():
        case [name, "is", "at", position]:
            x, y = map(int, position.split(","))
            return {name: 1, "x": -x, "y": -y}
        case [name, "is", offset, "from", source]:
            x, y = map(int, offset.split(","))
            return {name: 1, source: -1, "x": -x, "y": -y}
        case [name, "is", "between", first, "and", second]:
            return {name: 2, first: -1, second: -1}
        case _:
            raise ValueError(f"Unrecognised instruction: {line!r}")


def eliminate(equation: Equation, pivot: str, other: Equation) -> Equation:
    """Cancel the pivot by combining two equations that both contain it."""
    scale, other_scale = other[pivot], equation[pivot]
    combined = {key: weight * scale for key, weight in equation.items()}
    for key, weight in other.items():
        combined[key] = combined.get(key, 0) - weight * other_scale
    return {key: weight for key, weight in combined.items() if weight}


def locate(text: str, target: str) -> str:
    """Return the coordinates of the target as `x,y`.

    Run sparse Gaussian elimination over all the instructions, never pivoting
    on the target. If the instructions determine the target, some equation
    must therefore reduce to the target alone.

    Raises:
        ValueError: If the instructions do not determine the target.
    """
    equations = [parse_equation(line) for line in text.splitlines()]
    # Start with the fewest names, as they add the fewest terms elsewhere.
    equations.sort(key=lambda equation: len(equation.keys() - CONSTANTS))

    pivots: dict[str, Equation] = {}
    for equation in equations:
        # A pivot's equation contains no older pivots, so eliminating it can
        # only introduce newer ones and the loop terminates.
        while known := equation.keys() & pivots.keys():
            pivot = known.pop()
            equation = eliminate(equation, pivot, pivots[pivot])

        unknowns = equation.keys() - CONSTANTS
        if unknowns == {target}:
            x, y = (
                Fraction(-equation.get(axis, 0), equation[target])
                for axis in ("x", "y")
            )
            return f"{x},{y}"
        # Skip redundant instructions, which cancel out completely.
        if unknowns:
            pivots[min(unknowns - {target})] = equation
    raise ValueError(f"Instructions do not determine {target}")


def part_one(text: str) -> int | str:
    """Return the coordinates of the shovel as `x,y`."""
    return locate(text, "SHOVEL")


def part_two(text: str) -> int | str:
    """Return the coordinates of location `X` as `x,y`."""
    return locate(text, "X")


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
