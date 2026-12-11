"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
import sys

LINE_RE = re.compile(
    r"acc = (?:acc \+ (?P<add>-?\d+)|(?P<sub>-?\d+) - acc)"
    r"(?: if acc (?P<op>[<>]) (?P<y>-?\d+))?"
)


def run(text: str, acc: int) -> int:
    """Execute the program on the given starting accumulator value."""
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = LINE_RE.fullmatch(line)
        if m is None:
            raise ValueError(f"Unparsed line: {line!r}")
        if m["op"] is not None:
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


def part_two(text: str) -> int | str:
    """Count starting values whose program output is 2026.

    Walk the program backwards, tracking the set of accumulator values
    that lead to 2026 as a sorted list of disjoint closed integer
    intervals. Each instruction maps values through either the identity
    (condition false) or a slope +/-1 affine function (condition true), so
    the preimage of an interval is at most two intervals.
    """
    inf = float("inf")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    intervals = [(2026, 2026)]
    for line in reversed(lines):
        m = LINE_RE.fullmatch(line)
        if m is None:
            raise ValueError(f"Unparsed line: {line!r}")
        # Values of acc for which the instruction runs.
        if m["op"] is None:
            run_lo, run_hi = -inf, inf
        elif m["op"] == "<":
            run_lo, run_hi = -inf, int(m["y"]) - 1
        else:
            run_lo, run_hi = int(m["y"]) + 1, inf
        out = []
        for lo, hi in intervals:
            # Preimage through the executed instruction.
            if m["add"] is not None:
                x = int(m["add"])
                plo, phi = lo - x, hi - x
            else:
                x = int(m["sub"])
                plo, phi = x - hi, x - lo
            a, b = max(plo, run_lo), min(phi, run_hi)
            if a <= b:
                out.append((a, b))
            # Values where the instruction is skipped pass through unchanged.
            if m["op"] == "<":
                a, b = max(lo, run_hi + 1), hi
            elif m["op"] == ">":
                a, b = lo, min(hi, run_lo - 1)
            else:
                a, b = 1, 0
            if a <= b:
                out.append((a, b))
        out.sort()
        intervals = []
        for a, b in out:
            if intervals and a <= intervals[-1][1] + 1:
                intervals[-1] = (intervals[-1][0], max(intervals[-1][1], b))
            else:
                intervals.append((a, b))
    total = sum(b - a + 1 for a, b in intervals)
    if total == inf:
        raise ValueError("Infinitely many solutions")
    return int(total)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
