"""Solve Advent of Code 2026 Day 7: Lava Flows."""

import re
from collections import defaultdict, deque
from collections.abc import Iterator
from math import gcd
from pathlib import Path

type Rule = tuple[tuple[str, ...], int, int]
type Row = tuple[dict[int, int], int, int]

AT = re.compile(r"([A-Z]+) is at ([+-]?\d+),([+-]?\d+)")
FROM = re.compile(r"([A-Z]+) is ([+-]?\d+),([+-]?\d+) from ([A-Z]+)")
BETWEEN = re.compile(r"([A-Z]+) is between ([A-Z]+) and ([A-Z]+)")


def _parse(line: str) -> Rule:
    """Return the destination followed by its sources, and the offset."""
    if match := AT.fullmatch(line):
        name, x, y = match.groups()
        return (name,), int(x), int(y)
    if match := FROM.fullmatch(line):
        name, dx, dy, source = match.groups()
        return (name, source), int(dx), int(dy)
    if match := BETWEEN.fullmatch(line):
        name, first, second = match.groups()
        return (name, first, second), 0, 0
    raise ValueError(f"Unrecognised instruction: {line!r}")


def _equations(text: str, target: str) -> Iterator[Row]:
    """Yield equations connected to the target in breadth-first order.

    Number the target first so eliminating high columns first keeps it last.
    Follow rules in both directions since a source can also be an unknown.
    """
    incident: dict[str, list[Rule]] = defaultdict(list)
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        rule = _parse(line)
        for name in rule[0]:
            incident[name].append(rule)

    columns = {target: 0}
    pending = deque([target])
    seen: set[Rule] = set()
    while pending:
        for rule in incident[pending.popleft()]:
            if rule in seen:
                continue
            seen.add(rule)
            names, x, y = rule
            for name in names:
                if name not in columns:
                    columns[name] = len(columns)
                    pending.append(name)

            # Encode A = p, A - B = p, or 2A - B - C = 0.
            dest, *sources = names
            terms = {columns[dest]: 2 if len(sources) == 2 else 1}
            for source in sources:
                col = columns[source]
                terms[col] = terms.get(col, 0) - 1
                if not terms[col]:
                    del terms[col]
            yield terms, x, y


def _solve(text: str, target: str) -> str:
    """Eliminate other locations using integer arithmetic on both axes.

    Each pivot row contains only its pivot and lower columns. A unique
    target therefore requires a pivot at column zero, which directly gives
    its coordinates even when other locations remain undetermined.
    """
    pivots: dict[int, Row] = {}
    for terms, x, y in _equations(text, target):
        while terms:
            col = max(terms)
            if col not in pivots:
                pivots[col] = terms, x, y
                break

            # Cancel this column using the smallest integer multipliers.
            row, px, py = pivots[col]
            common = gcd(row[col], terms[col])
            scale = row[col] // common
            factor = terms[col] // common
            if scale != 1:
                terms = {c: scale * v for c, v in terms.items()}
            for c, value in row.items():
                terms[c] = terms.get(c, 0) - factor * value
                if not terms[c]:
                    del terms[c]
            x = scale * x - factor * px
            y = scale * y - factor * py
        else:
            if x or y:
                raise ValueError("Inconsistent location constraints")

    if 0 not in pivots:
        raise ValueError(f"Could not determine coordinates for {target}")
    terms, x, y = pivots[0]
    divisor = terms[0]
    if x % divisor or y % divisor:
        raise ValueError(f"Non-integer coordinates for {target}")
    return f"{x // divisor},{y // divisor}"


def part_one(text: str) -> str:
    """Find the shovel.

    Args:
        text: The location instructions.

    Returns:
        The shovel coordinates as 'x,y'.

    Raises:
        ValueError: If the instructions fail to specify a unique integer point.
    """
    return _solve(text, "SHOVEL")


def part_two(text: str) -> str:
    """Find the giant X.

    Args:
        text: The location instructions.

    Returns:
        The coordinates of X as 'x,y'.

    Raises:
        ValueError: If the instructions fail to specify a unique integer point.
    """
    return _solve(text, "X")


if __name__ == "__main__":
    puzzle = Path(__file__).with_name("input.txt").read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")
