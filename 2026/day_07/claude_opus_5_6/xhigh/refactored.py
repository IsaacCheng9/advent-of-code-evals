"""Solve Advent of Code 2026 Day 7: Lava Flows."""

from fractions import Fraction
from math import gcd
from pathlib import Path

# Map each term to its coefficient in a sum that equals zero. Terms are
# location names plus the unit vectors "x" and "y", which cannot clash with the
# names because those are always capitalised. For example, "Y is -2,+8 from X"
# becomes Y - X + 2x - 8y = 0.
type Equation = dict[str, int]


def parse_equation(line: str) -> Equation:
    """Convert an instruction into an equation.

    Args:
        line: A single location instruction.

    Returns:
        The equivalent equation.

    Raises:
        ValueError: If the instruction format is not recognised.
    """
    match line.split():
        case [name, "is", "at", position]:
            x, y = map(int, position.split(","))
            return {name: 1, "x": -x, "y": -y}
        case [name, "is", offset, "from", base]:
            x, y = map(int, offset.split(","))
            return {name: 1, base: -1, "x": -x, "y": -y}
        case [name, "is", "between", left, "and", right]:
            return {name: 2, left: -1, right: -1}
        case _:
            raise ValueError(f"Unrecognised instruction: {line!r}")


def eliminate(name: str, equation: Equation, pivot: Equation) -> Equation:
    """Cancel a location from an equation by subtracting a multiple of a pivot.

    Cross-multiply to keep every coefficient an integer, then divide by the
    greatest common divisor to keep the coefficients small.

    Args:
        name: Location to cancel, which must appear in both equations.
        equation: Equation to remove the location from.
        pivot: Equation to subtract.

    Returns:
        The combined equation without any zero coefficients.
    """
    scale, factor = pivot[name], equation[name]
    combined = {
        term: scale * equation.get(term, 0) - factor * pivot.get(term, 0)
        for term in equation | pivot
    }
    divisor = gcd(*combined.values())
    return {term: value // divisor for term, value in combined.items() if value}


def locate(target: str, text: str) -> str:
    """Find a location by solving the instructions as simultaneous equations.

    An instruction can constrain the locations it refers to as well as the one
    it names, so following definitions is not always enough. Use Gaussian
    elimination instead, where each equation cancels one location from all
    later equations until only the target is left.

    Args:
        target: Name of the location to find.
        text: Raw puzzle input with one instruction per line.

    Returns:
        Coordinates of the target formatted as `x,y`.

    Raises:
        ValueError: If the instructions do not determine the target.
    """
    pivots: dict[str, Equation] = {}
    for line in text.strip().splitlines():
        equation = parse_equation(line)
        # Finish in finitely many steps, because a pivot equation only ever
        # contains locations that become pivots after it.
        while name := next((term for term in equation if term in pivots), None):
            equation = eliminate(name, equation, pivots[name])

        # Never pivot on the target, so that it is the last location left.
        unknowns = (term for term in equation if term not in (target, "x", "y"))
        if name := next(unknowns, None):
            pivots[name] = equation
        elif target in equation:
            x, y = (
                Fraction(-equation.get(axis, 0), equation[target])
                for axis in ("x", "y")
            )
            return f"{x},{y}"
    raise ValueError(f"Could not determine the location of {target}.")


def part_one(text: str) -> str:
    """Return the coordinates of the shovel formatted as `x,y`."""
    return locate("SHOVEL", text)


def part_two(text: str) -> str:
    """Return the coordinates of location `X` formatted as `x,y`."""
    return locate("X", text)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
