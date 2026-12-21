"""Solve Advent of Code 2026 Day 7: Lava Flows.

Following instructions one at a time cannot always reach a location, because
some are only pinned down by several instructions together. Treat every
instruction as a linear equation and solve them simultaneously instead.
"""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path


@dataclass(frozen=True)
class Equation:
    """Equate a weighted sum of locations to the point `x,y`.

    The weights apply to both coordinates and are never zero.
    """

    weights: dict[str, Fraction]
    x: Fraction
    y: Fraction

    def eliminate(self, name: str, pivot: Equation) -> Equation:
        """Cancel a location by subtracting a multiple of another equation.

        Args:
            name: Location to cancel.
            pivot: Equation that contains the location.

        Returns:
            An equivalent equation without the location.
        """
        if name not in self.weights:
            return self
        factor = self.weights[name] / pivot.weights[name]
        subtracted_terms = [
            (location, -factor * weight) for location, weight in pivot.weights.items()
        ]
        return Equation(
            collect_terms([*self.weights.items(), *subtracted_terms]),
            self.x - factor * pivot.x,
            self.y - factor * pivot.y,
        )


def collect_terms(
    terms: Iterable[tuple[str, int | Fraction]],
) -> dict[str, Fraction]:
    """Sum the weights for each location and drop those that cancel out."""
    weights: defaultdict[str, Fraction] = defaultdict(Fraction)
    for location, weight in terms:
        weights[location] += weight
    return {location: weight for location, weight in weights.items() if weight}


def parse_equation(line: str) -> Equation:
    """Rewrite an instruction with its locations on one side.

    Args:
        line: Instruction describing a single location.

    Returns:
        The equation that the instruction represents.

    Raises:
        ValueError: If the instruction is not in a known format.
    """
    match line.replace(",", " ").split():
        case [name, "is", "at", x, y]:
            terms = [(name, 1)]
        case [name, "is", x, y, "from", base]:
            terms = [(name, 1), (base, -1)]
        case [name, "is", "between", left, "and", right]:
            # Double the midpoint, so that 2 * name - left - right = 0.
            terms = [(name, 2), (left, -1), (right, -1)]
            x = y = "0"
        case _:
            raise ValueError(f"Unrecognised instruction: {line!r}")
    return Equation(collect_terms(terms), Fraction(x), Fraction(y))


def solve(equations: Iterable[Equation], target: str) -> tuple[Fraction, Fraction]:
    """Find a location using exact Gaussian elimination.

    Args:
        equations: Equations relating the locations.
        target: Name of the location to find.

    Returns:
        Exact coordinates of the target.

    Raises:
        ValueError: If the equations do not determine the target.
    """
    pivots: dict[str, Equation] = {}
    for equation in equations:
        # A pivot equation never contains the locations of earlier pivots, so
        # one pass in insertion order eliminates them all.
        reduced = equation
        for name, pivot in pivots.items():
            reduced = reduced.eliminate(name, pivot)

        # Never pivot on the target, so that it is the last location left.
        others = [name for name in reduced.weights if name != target]
        if others:
            pivots[others[0]] = reduced
        elif target in reduced.weights:
            weight = reduced.weights[target]
            return reduced.x / weight, reduced.y / weight
    raise ValueError(f"Instructions do not determine {target}.")


def locate(text: str, target: str) -> str:
    """Return the coordinates of a named location formatted as `x,y`."""
    equations = [parse_equation(line) for line in text.strip().splitlines()]
    x, y = solve(equations, target)
    return f"{x},{y}"


def part_one(text: str) -> str:
    """Return the coordinates of the shovel."""
    return locate(text, "SHOVEL")


def part_two(text: str) -> str:
    """Return the coordinates of the barrel, which is buried under `X`."""
    return locate(text, "X")


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
