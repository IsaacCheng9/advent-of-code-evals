"""Solve Advent of Code 2026 Day 7.

Every instruction is a linear equation over locations, so both parts reduce to
solving for one location. This matters in part two, where instructions must be
combined simultaneously rather than followed from known points.
"""

import re
from collections import defaultdict
from collections.abc import Iterator
from math import gcd
from pathlib import Path

# Map names to integer coefficients of a sum that equals zero. The constant
# terms use the keys "x" and "y", which cannot clash with uppercase names.
type Equation = dict[str, int]

CONSTANTS = frozenset({"x", "y"})
INSTRUCTION = re.compile(
    r"(?P<name>[A-Z]+) is (?:"
    r"(?:at )?(?P<x>[+-]?\d+),(?P<y>[+-]?\d+)(?: from (?P<base>[A-Z]+))?"
    r"|between (?P<left>[A-Z]+) and (?P<right>[A-Z]+))"
)


def parse_equation(line: str) -> Equation:
    """Convert an instruction to an equation, such as `2Z - X - Y = 0`."""
    match = INSTRUCTION.fullmatch(line)
    if match is None:
        raise ValueError(f"Malformed instruction: {line!r}")
    name, x, y, base, left, right = match.groups()
    if left:
        terms = [(name, 2), (left, -1), (right, -1)]
    else:
        terms = [(name, 1), ("x", -int(x)), ("y", -int(y))]
        if base:
            terms.append((base, -1))

    # Sum the coefficients, as a name may appear twice in one instruction.
    equation: Equation = defaultdict(int)
    for key, coefficient in terms:
        equation[key] += coefficient
    return {key: value for key, value in equation.items() if value}


def nearest_first(equations: list[Equation], target: str) -> Iterator[Equation]:
    """Yield equations connected to the target in breadth-first order."""
    by_name: dict[str, list[int]] = defaultdict(list)
    for index, equation in enumerate(equations):
        for name in equation.keys() - CONSTANTS:
            by_name[name].append(index)

    names = [target]
    seen_names = {target}
    seen_equations: set[int] = set()
    # Extend the list during iteration so that it doubles as the queue.
    for name in names:
        for index in by_name[name]:
            if index in seen_equations:
                continue
            seen_equations.add(index)
            yield equations[index]
            new_names = equations[index].keys() - CONSTANTS - seen_names
            seen_names |= new_names
            names.extend(sorted(new_names))


def eliminate(equation: Equation, name: str, pivot: Equation) -> Equation:
    """Cancel a name by combining an equation with a pivot equation.

    Cross-multiply and then divide by the common factor, which keeps every
    coefficient a small exact integer.
    """
    scale, pivot_scale = pivot[name], equation[name]
    combined = {key: value * scale for key, value in equation.items()}
    for key, value in pivot.items():
        combined[key] = combined.get(key, 0) - value * pivot_scale
    divisor = gcd(*combined.values()) or 1
    return {key: value // divisor for key, value in combined.items() if value}


def locate(text: str, target: str) -> str:
    """Find a location by Gaussian elimination.

    Work outwards from the target and stop once its value is determined, so
    unrelated instructions are never solved.

    Args:
        text: Location instructions, one per line.
        target: Name of the location to find.

    Returns:
        Coordinates of the target as `x,y`.

    Raises:
        ValueError: If an instruction is malformed, or the target is
            contradictory, undetermined, or not at integer coordinates.
    """
    equations = [parse_equation(line) for line in text.split("\n") if line]
    pivots: dict[str, Equation] = {}
    for equation in nearest_first(equations, target):
        # A pivot excludes all earlier pivot names, so this terminates.
        while name := next((key for key in equation if key in pivots), None):
            equation = eliminate(equation, name, pivots[name])

        names = equation.keys() - CONSTANTS
        if names == {target}:
            scale = -equation[target]
            x, x_remainder = divmod(equation.get("x", 0), scale)
            y, y_remainder = divmod(equation.get("y", 0), scale)
            if x_remainder or y_remainder:
                raise ValueError(f"Fractional coordinates: {target}")
            return f"{x},{y}"
        if names:
            # Keep the target in play, as only its value is needed.
            pivots[min(names - {target})] = equation
        elif equation:
            raise ValueError("Contradictory instructions")
    raise ValueError(f"Undetermined location: {target}")


def part_one(text: str) -> int | str:
    """Return the coordinates of the shovel as `x,y`."""
    return locate(text, "SHOVEL")


def part_two(text: str) -> int | str:
    """Return the coordinates of the giant X as `x,y`."""
    return locate(text, "X")


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
