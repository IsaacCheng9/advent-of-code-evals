"""Solve Advent of Code 2026 Day 7: Lava Flows."""

import re
from fractions import Fraction
from pathlib import Path

type Point = tuple[int, int]
# Target name, offset, and the names whose average the offset is added to.
type Rule = tuple[str, Point, tuple[str, ...]]
# Coefficient of each name, and the x and y totals they must sum to.
type Equation = tuple[dict[str, Fraction], tuple[Fraction, Fraction]]

AT_PATTERN = re.compile(r"(\w+) is at (-?\d+),(-?\d+)")
FROM_PATTERN = re.compile(r"(\w+) is ([+-]\d+),([+-]\d+) from (\w+)")
BETWEEN_PATTERN = re.compile(r"(\w+) is between (\w+) and (\w+)")


def parse_rules(text: str) -> list[Rule]:
    """Parse each instruction into a target, offset, and dependencies.

    Raises:
        ValueError: If a line matches none of the instruction formats.
    """
    rules: list[Rule] = []
    for line in text.strip().splitlines():
        line = line.strip()
        if match := AT_PATTERN.fullmatch(line):
            name, x, y = match.groups()
            rules.append((name, (int(x), int(y)), ()))
        elif match := FROM_PATTERN.fullmatch(line):
            name, dx, dy, source = match.groups()
            rules.append((name, (int(dx), int(dy)), (source,)))
        elif match := BETWEEN_PATTERN.fullmatch(line):
            name, first, second = match.groups()
            rules.append((name, (0, 0), (first, second)))
        else:
            raise ValueError(f"Unrecognised instruction: {line!r}")
    return rules


def locate(rules: list[Rule]) -> dict[str, Point]:
    """Return the coordinates of every location that can be determined.

    A name may have several rules, some of which depend on names that are
    never defined. Sweep the unresolved rules repeatedly, applying any whose
    dependencies are all known, until a sweep makes no progress.
    """
    known: dict[str, Point] = {}
    pending = rules
    while pending:
        blocked: list[Rule] = []
        for rule in pending:
            name, (x, y), sources = rule
            if name in known:
                continue
            if any(source not in known for source in sources):
                blocked.append(rule)
                continue
            if sources:
                x += sum(known[source][0] for source in sources) // len(sources)
                y += sum(known[source][1] for source in sources) // len(sources)
            known[name] = (x, y)
        if len(blocked) == len(pending):
            break
        pending = blocked
    return known


def part_one(text: str) -> int | str:
    """Return the coordinates of the shovel as `x,y`."""
    x, y = locate(parse_rules(text))["SHOVEL"]
    return f"{x},{y}"


def subtract(equation: Equation, other: Equation, name: str) -> Equation:
    """Eliminate a name from an equation using another where it has weight 1."""
    coefficients, (x, y) = equation
    other_coefficients, (other_x, other_y) = other
    scale = coefficients[name]
    combined = dict(coefficients)
    for key, value in other_coefficients.items():
        combined[key] = combined.get(key, Fraction(0)) - scale * value
        if not combined[key]:
            del combined[key]
    return combined, (x - scale * other_x, y - scale * other_y)


def solve(rules: list[Rule]) -> dict[str, tuple[Fraction, Fraction]]:
    """Return every location uniquely determined by the rules taken together.

    Treat each rule as the linear equation `name - average(sources) = offset`
    and run sparse Gauss-Jordan elimination. A name is determined exactly when
    its reduced equation contains no other names.

    Raises:
        ValueError: If the rules contradict each other.
    """
    reduced: dict[str, Equation] = {}
    for name, (dx, dy), sources in rules:
        coefficients = {name: Fraction(1)}
        for source in sources:
            coefficients[source] = coefficients.get(source, Fraction(0)) - (
                Fraction(1, len(sources))
            )
        equation: Equation = (coefficients, (Fraction(dx), Fraction(dy)))

        # Reduced equations never mention each other's pivots, so one pass
        # over the original names removes every existing pivot.
        for key in coefficients:
            if key in reduced:
                equation = subtract(equation, reduced[key], key)

        remaining, (x, y) = equation
        if not remaining:
            if x or y:
                raise ValueError(f"Contradictory instruction for {name}")
            continue
        pivot, scale = next(iter(remaining.items()))
        equation = (
            {key: value / scale for key, value in remaining.items()},
            (x / scale, y / scale),
        )
        for key, other in reduced.items():
            if pivot in other[0]:
                reduced[key] = subtract(other, equation, pivot)
        reduced[pivot] = equation
    return {
        name: position
        for name, (coefficients, position) in reduced.items()
        if len(coefficients) == 1
    }


def part_two(text: str) -> int | str:
    """Return the coordinates of location `X` as `x,y`."""
    x, y = solve(parse_rules(text))["X"]
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
