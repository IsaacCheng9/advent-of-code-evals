"""Solve Advent of Code 2026 Day 7: Lava Flows."""

import re
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

type Point = tuple[int, int]
# Store a rule as (target, sources, offset). The target is the midpoint of its
# sources plus the offset, and an absolute location has no sources.
type Rule = tuple[str, tuple[str, ...], Point]

RULE_PATTERN = re.compile(
    r"(?P<name>[A-Z]+) is (?:"
    r"at (?P<at>-?\d+,-?\d+)"
    r"|(?P<offset>[+-]\d+,[+-]\d+) from (?P<base>[A-Z]+)"
    r"|between (?P<left>[A-Z]+) and (?P<right>[A-Z]+)"
    r")"
)


def parse_point(text: str) -> Point:
    """Parse a comma-separated pair of integers."""
    x, y = text.split(",")
    return int(x), int(y)


def parse_rules(text: str) -> list[Rule]:
    """Parse each instruction into a rule.

    Args:
        text: Raw puzzle input with one instruction per line.

    Returns:
        Rules in input order. A name can have more than one rule.

    Raises:
        ValueError: If a line does not match a known instruction format.
    """
    rules: list[Rule] = []
    for line in text.strip().splitlines():
        match = RULE_PATTERN.fullmatch(line.strip())
        if match is None:
            raise ValueError(f"Unrecognised instruction: {line!r}")
        name = match["name"]
        if match["at"]:
            rules.append((name, (), parse_point(match["at"])))
        elif match["offset"]:
            offset = parse_point(match["offset"])
            rules.append((name, (match["base"],), offset))
        else:
            rules.append((name, (match["left"], match["right"]), (0, 0)))
    return rules


def locate(rules: list[Rule], target: str) -> tuple[Fraction, Fraction]:
    """Find a location by solving the rules as simultaneous equations.

    A rule can constrain its sources as well as its target, so following
    definitions forwards is not always enough. Rewrite each rule as
    `n * name - sum(sources) = n * offset`, then use exact Gaussian elimination
    to remove every location except the target.

    Args:
        rules: Parsed instructions.
        target: Name of the location to find.

    Returns:
        Exact coordinates of the target.

    Raises:
        ValueError: If the rules do not determine the target.
    """
    pivots: dict[str, tuple[dict[str, Fraction], Fraction, Fraction]] = {}
    for name, sources, (dx, dy) in rules:
        scale = len(sources) or 1
        row = defaultdict(Fraction, {name: Fraction(scale)})
        for source in sources:
            row[source] -= 1
        x, y = Fraction(scale * dx), Fraction(scale * dy)

        # A pivot row never contains an earlier pivot, so one pass in insertion
        # order removes every pivot from the new row.
        for pivot, (pivot_row, pivot_x, pivot_y) in pivots.items():
            factor = row.get(pivot)
            if not factor:
                continue
            for key, coefficient in pivot_row.items():
                row[key] -= factor * coefficient
            x -= factor * pivot_x
            y -= factor * pivot_y

        remaining = {key: value for key, value in row.items() if value}
        # Never pivot on the target, so that it is the last unknown left.
        pivot = next((key for key in remaining if key != target), None)
        if pivot is not None:
            lead = remaining[pivot]
            normalised = {key: val / lead for key, val in remaining.items()}
            pivots[pivot] = (normalised, x / lead, y / lead)
        elif remaining:
            return x / remaining[target], y / remaining[target]
    raise ValueError(f"Could not resolve {target}.")


def part_one(text: str) -> int | str:
    """Return the shovel's coordinates formatted as `x,y`."""
    x, y = locate(parse_rules(text), "SHOVEL")
    return f"{x},{y}"


def part_two(text: str) -> int | str:
    """Return the coordinates of location `X` formatted as `x,y`."""
    x, y = locate(parse_rules(text), "X")
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
