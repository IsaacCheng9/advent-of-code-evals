"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
import sys
from math import inf
from pathlib import Path

ITEM_NUMBER = 2026

LINE_RE = re.compile(
    r"acc = (?:acc \+ (?P<add>-?\d+)|(?P<sub>-?\d+) - acc)"
    r"(?: if acc (?P<op>[<>]) (?P<y>-?\d+))?"
)

type Interval = tuple[float, float]
# An instruction maps acc to sign * acc + offset when lo <= acc <= hi.
type Instruction = tuple[int, int, float, float]


def parse(text: str) -> list[Instruction]:
    """Parse each line into (sign, offset, lo, hi) with an inclusive guard."""
    program = []
    for line in text.strip().splitlines():
        m = LINE_RE.fullmatch(line.strip())
        if m is None:
            raise ValueError(f"Unparsable line: {line!r}")
        if m["add"] is not None:
            sign, offset = 1, int(m["add"])
        else:
            sign, offset = -1, int(m["sub"])
        lo, hi = -inf, inf
        if m["op"] == "<":
            hi = int(m["y"]) - 1
        elif m["op"] == ">":
            lo = int(m["y"]) + 1
        program.append((sign, offset, lo, hi))
    return program


def run(program: list[Instruction], acc: int) -> int:
    """Execute the program forwards from an initial accumulator value."""
    for sign, offset, lo, hi in program:
        if lo <= acc <= hi:
            acc = sign * acc + offset
    return acc


def clip(intervals: list[Interval], lo: float, hi: float) -> list[Interval]:
    """Intersect each interval with the inclusive range [lo, hi]."""
    return [(max(a, lo), min(b, hi)) for a, b in intervals if a <= hi and b >= lo]


def merge(intervals: list[Interval]) -> list[Interval]:
    """Sort inclusive integer intervals and coalesce overlapping or adjacent ones."""
    out: list[Interval] = []
    for lo, hi in sorted(intervals):
        if out and lo <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(out[-1][1], hi))
        else:
            out.append((lo, hi))
    return out


def preimages(program: list[Instruction], target: int) -> list[Interval]:
    """Find every starting accumulator value that ends at target.

    Walk the program backwards, keeping the set of values that reach target
    as disjoint inclusive intervals. Before an instruction guarded by [lo, hi],
    a value v reaches the following set S if either v is inside the guard and
    f(v) is in S (f^-1(S) clipped to the guard), or v is outside the guard and
    already in S. Since f is an affine bijection with slope +-1, f^-1 maps each
    interval to an interval.
    """
    current: list[Interval] = [(target, target)]
    for sign, offset, lo, hi in reversed(program):
        # Invert acc' = acc + offset or acc' = offset - acc; the latter
        # reverses each interval's endpoints.
        if sign == 1:
            inverse = [(a - offset, b - offset) for a, b in current]
        else:
            inverse = [(offset - b, offset - a) for a, b in current]
        ran = clip(inverse, lo, hi)
        skipped = clip(current, -inf, lo - 1) + clip(current, hi + 1, inf)
        current = merge(ran + skipped)
    return current


def part_one(text: str) -> int:
    return run(parse(text), ITEM_NUMBER)


def part_two(text: str) -> int:
    return sum(int(hi - lo) + 1 for lo, hi in preimages(parse(text), ITEM_NUMBER))


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parents[2] / "input.txt"
    data = Path(path).read_text()
    print(part_one(data))
    print(part_two(data))
