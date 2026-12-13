"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
import sys
from pathlib import Path

LINE_RE = re.compile(
    r"acc = (?:acc \+ (?P<add>-?\d+)|(?P<sub>-?\d+) - acc)"
    r"(?: if acc (?P<op>[<>]) (?P<y>-?\d+))?$"
)


def run(text: str, acc: int) -> int:
    """Execute the logistics program on an initial accumulator value."""
    for line in text.strip().splitlines():
        m = LINE_RE.fullmatch(line.strip())
        if m is None:
            raise ValueError(f"Unparsable line: {line!r}")
        if m["op"]:
            y = int(m["y"])
            if m["op"] == "<" and not acc < y:
                continue
            if m["op"] == ">" and not acc > y:
                continue
        if m["add"] is not None:
            acc += int(m["add"])
        else:
            acc = int(m["sub"]) - acc
    return acc


def part_one(text: str) -> int | str:
    return run(text, 2026)


def merge(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Sort inclusive intervals and coalesce overlapping or adjacent ones."""
    out: list[tuple[int, int]] = []
    for lo, hi in sorted(intervals):
        if out and lo <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(out[-1][1], hi))
        else:
            out.append((lo, hi))
    return out


def clip(intervals: list[tuple[int, int]], lo: int, hi: int) -> list[tuple[int, int]]:
    """Intersect each interval with the inclusive range [lo, hi]."""
    return [(max(a, lo), min(b, hi)) for a, b in intervals if a <= hi and b >= lo]


def preimages(text: str, target: int) -> list[tuple[int, int]]:
    """Find every starting accumulator value that ends at target.

    Walk the program backwards, keeping the set of accumulator values that
    lead to target as sorted disjoint inclusive intervals. Before a
    conditional instruction, a value v reaches the following set S if either
    the condition fails and v is in S, or the condition holds and f(v) is in
    S; the latter is f^-1(S) restricted to the condition range.
    """
    inf = 10**40
    current = [(target, target)]
    for line in reversed(text.strip().splitlines()):
        m = LINE_RE.fullmatch(line.strip())
        if m is None:
            raise ValueError(f"Unparsable line: {line!r}")
        if m["add"] is not None:
            x = int(m["add"])
            inverse = [(a - x, b - x) for a, b in current]
        else:
            x = int(m["sub"])
            inverse = [(x - b, x - a) for a, b in current]
        if not m["op"]:
            current = merge(inverse)
            continue
        y = int(m["y"])
        if m["op"] == "<":
            ran = clip(inverse, -inf, y - 1)
            skipped = clip(current, y, inf)
        else:
            ran = clip(inverse, y + 1, inf)
            skipped = clip(current, -inf, y)
        current = merge(ran + skipped)
    return current


def part_two(text: str) -> int | str | None:
    return sum(hi - lo + 1 for lo, hi in preimages(text, 2026))


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parents[2] / "input.txt"
    data = Path(path).read_text()
    print(part_one(data))
    print(part_two(data))
