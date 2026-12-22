"""Solve Advent of Code 2026 Day 7."""

import re
from fractions import Fraction
from pathlib import Path

type Point = tuple[int, int]

LINE_PATTERN = re.compile(
    r"(?P<name>[A-Z]+) is (?:"
    r"at (?P<at_x>-?\d+),(?P<at_y>-?\d+)"
    r"|(?P<dx>[+-]\d+),(?P<dy>[+-]\d+) from (?P<base>[A-Z]+)"
    r"|between (?P<left>[A-Z]+) and (?P<right>[A-Z]+))"
)


def locate(text: str) -> dict[str, Point]:
    """Resolve every location reachable from the absolute coordinates.

    A location may have several descriptions, so repeatedly sweep the
    unresolved instructions until a sweep makes no further progress.

    Args:
        text: Location instructions, one per line.

    Returns:
        Coordinates of each resolvable location by name.

    Raises:
        ValueError: If an instruction is malformed, descriptions conflict, or
            a midpoint is not on integer coordinates.
    """
    pending = []
    for line in text.strip().splitlines():
        match = LINE_PATTERN.fullmatch(line.strip())
        if match is None:
            raise ValueError(f"Malformed instruction: {line!r}")
        pending.append(match)

    known: dict[str, Point] = {}
    while True:
        unresolved = []
        for match in pending:
            if match["at_x"]:
                point = int(match["at_x"]), int(match["at_y"])
            elif match["base"] in known:
                x, y = known[match["base"]]
                point = x + int(match["dx"]), y + int(match["dy"])
            elif match["left"] in known and match["right"] in known:
                x1, y1 = known[match["left"]]
                x2, y2 = known[match["right"]]
                if (x1 + x2) % 2 or (y1 + y2) % 2:
                    raise ValueError(f"Fractional midpoint: {match[0]!r}")
                point = (x1 + x2) // 2, (y1 + y2) // 2
            else:
                unresolved.append(match)
                continue
            if known.setdefault(match["name"], point) != point:
                raise ValueError(f"Conflicting description: {match[0]!r}")
        if len(unresolved) == len(pending):
            return known
        pending = unresolved


def part_one(text: str) -> int | str:
    """Return the coordinates of the shovel as `x,y`."""
    x, y = locate(text)["SHOVEL"]
    return f"{x},{y}"


def solve_for(text: str, target: str) -> tuple[Fraction, Fraction]:
    """Locate a target by treating the instructions as linear equations.

    Unlike `locate`, this also uses descriptions backwards, such as finding an
    endpoint from its midpoint, and handles mutually dependent locations.

    Each equation maps names to coefficients that sum with the constant terms
    to zero. Gaussian elimination pivots on the target only as a last resort,
    so an equation left with the target alone gives its coordinates.

    Args:
        text: Location instructions, one per line.
        target: Name of the location to find.

    Returns:
        Exact coordinates of the target.

    Raises:
        ValueError: If an instruction is malformed, the instructions are
            inconsistent, or they do not determine the target.
    """
    # Use lowercase keys for constants, as location names are all uppercase.
    constants = {"x", "y"}
    pivots: dict[str, dict[str, Fraction]] = {}
    for line in text.strip().splitlines():
        match = LINE_PATTERN.fullmatch(line.strip())
        if match is None:
            raise ValueError(f"Malformed instruction: {line!r}")
        if match["at_x"]:
            terms = [("x", int(match["at_x"])), ("y", int(match["at_y"]))]
        elif match["base"]:
            terms = [
                (match["base"], 1),
                ("x", int(match["dx"])),
                ("y", int(match["dy"])),
            ]
        else:
            half = Fraction(1, 2)
            terms = [(match["left"], half), (match["right"], half)]

        row: dict[str, Fraction] = {}
        for name, value in [(match["name"], -1), *terms]:
            row[name] = row.get(name, Fraction(0)) + value
        row = {name: value for name, value in row.items() if value}

        # Stored rows contain no earlier pivots, so substitution terminates.
        while pivot := next((name for name in row if name in pivots), None):
            scale = row[pivot]
            for name, value in pivots[pivot].items():
                total = row.get(name, Fraction(0)) - scale * value
                if total:
                    row[name] = total
                else:
                    row.pop(name, None)

        names = row.keys() - constants
        if not names:
            if row:
                raise ValueError(f"Conflicting description: {line!r}")
            continue
        pivot = min(names, key=lambda name: (name == target, name))
        scale = row[pivot]
        pivots[pivot] = {name: value / scale for name, value in row.items()}

    solution = pivots.get(target)
    if solution is None:
        raise ValueError(f"Undetermined location: {target}")
    zero = Fraction(0)
    return -solution.get("x", zero), -solution.get("y", zero)


def part_two(text: str) -> int | str:
    """Return the coordinates of the giant X as `x,y`."""
    x, y = solve_for(text, "X")
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
