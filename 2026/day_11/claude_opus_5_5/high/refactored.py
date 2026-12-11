"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
import sys
from bisect import bisect_left, bisect_right

TARGET = 2026

LINE_RE = re.compile(
    r"acc = (?:acc \+ (?P<add>-?\d+)|(?P<sub>-?\d+) - acc)"
    r"(?: if acc (?P<op>[<>]) (?P<y>-?\d+))?"
)

# (sign, const, op, y): when the optional guard `acc <op> y` holds, the
# instruction maps acc -> sign * acc + const; otherwise acc is unchanged.
type Instruction = tuple[int, int, str | None, int]
# Sorted, disjoint, non-adjacent closed integer intervals.
type Intervals = list[tuple[int, int]]


def parse(text: str) -> list[Instruction]:
    """Parse each non-blank program line into an instruction.

    Raises:
        ValueError: If a line does not match the instruction grammar.
    """
    program = []
    for line in filter(None, map(str.strip, text.splitlines())):
        m = LINE_RE.fullmatch(line)
        if m is None:
            raise ValueError(f"Unparsed line: {line!r}")
        if m["add"] is not None:
            sign, const = 1, int(m["add"])
        else:
            sign, const = -1, int(m["sub"])
        program.append((sign, const, m["op"], int(m["y"] or 0)))
    return program


def part_one(text: str) -> int:
    """Run the program forwards from the target item number."""
    acc = TARGET
    for sign, const, op, y in parse(text):
        if op is None or (acc < y if op == "<" else acc > y):
            acc = sign * acc + const
    return acc


def at_most(intervals: Intervals, hi: int) -> Intervals:
    """Clip intervals to values <= hi."""
    kept = intervals[: bisect_right(intervals, hi, key=lambda iv: iv[0])]
    if kept and kept[-1][1] > hi:
        kept[-1] = (kept[-1][0], hi)
    return kept


def at_least(intervals: Intervals, lo: int) -> Intervals:
    """Clip intervals to values >= lo."""
    kept = intervals[bisect_left(intervals, lo, key=lambda iv: iv[1]) :]
    if kept and kept[0][0] < lo:
        kept[0] = (lo, kept[0][1])
    return kept


def join(left: Intervals, right: Intervals) -> Intervals:
    """Concatenate intervals where left lies entirely below right.

    Only the boundary pair can touch, so merge that pair if needed.
    """
    if left and right and left[-1][1] + 1 == right[0][0]:
        return left[:-1] + [(left[-1][0], right[0][1])] + right[1:]
    return left + right


def part_two(text: str) -> int:
    """Count starting values whose program output is the target.

    Walk the program backwards, tracking the set of accumulator values that
    reach the target. Each instruction is a bijection (slope +/-1) on its
    guard half-line and the identity elsewhere, so the preimage of the
    current set is:

    - the set mapped through the inverse bijection, clipped to the guard, and
    - the set itself, clipped to the complementary half-line.

    Both parts stay sorted and internally disjoint, and they lie on opposite
    sides of the guard threshold, so they concatenate without a sort; only
    the two intervals meeting at the threshold may need merging. The set is
    always finite because every piece is a bijection.
    """
    intervals: Intervals = [(TARGET, TARGET)]
    for sign, const, op, y in reversed(parse(text)):
        if sign == 1:
            mapped = [(a - const, b - const) for a, b in intervals]
        else:
            mapped = [(const - b, const - a) for a, b in reversed(intervals)]
        match op:
            case None:
                intervals = mapped
            case "<":
                intervals = join(at_most(mapped, y - 1), at_least(intervals, y))
            case _:
                intervals = join(at_most(intervals, y), at_least(mapped, y + 1))
    return sum(b - a + 1 for a, b in intervals)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
