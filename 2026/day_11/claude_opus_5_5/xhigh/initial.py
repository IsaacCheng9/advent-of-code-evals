"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
import sys
from pathlib import Path

LINE_RE = re.compile(
    r"^acc = (?:acc \+ (?P<add>-?\d+)|(?P<sub>-?\d+) - acc)"
    r"(?: if acc (?P<op>[<>]) (?P<bound>-?\d+))?$"
)

ITEM_NUMBER = 2026


def parse(text: str) -> list[tuple[str, int, str | None, int | None]]:
    """Parse each instruction into (kind, value, cond_op, cond_bound).

    Args:
        text: The raw program text.

    Returns:
        A list of tuples where kind is 'add' or 'sub' and the condition
        fields are None when the instruction is unconditional.

    Raises:
        ValueError: If a line does not match the instruction grammar.
    """
    program = []
    for line in text.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        m = LINE_RE.match(line)
        if m is None:
            raise ValueError(f"Bad instruction: {line!r}")
        if m["add"] is not None:
            kind, value = "add", int(m["add"])
        else:
            kind, value = "sub", int(m["sub"])
        bound = int(m["bound"]) if m["bound"] is not None else None
        program.append((kind, value, m["op"], bound))
    return program


def run(program: list[tuple[str, int, str | None, int | None]], acc: int) -> int:
    """Execute the program top to bottom from the given accumulator."""
    for kind, value, op, bound in program:
        if op == "<" and not acc < bound:
            continue
        if op == ">" and not acc > bound:
            continue
        acc = acc + value if kind == "add" else value - acc
    return acc


def part_one(text: str) -> int | str:
    return run(parse(text), ITEM_NUMBER)


def preimage(
    instr: tuple[str, int, str | None, int | None],
    intervals: list[tuple[int, int]],
) -> list[tuple[int, int]]:
    """Return the merged set of accumulators that one instruction maps into.

    The target set and result are sorted, disjoint, inclusive integer
    intervals. An accumulator a lands in the target either because the
    condition holds and f(a) is in the target, or because the condition fails
    and a itself is in the target. f is a slope +1 or -1 bijection, so the
    preimage of an interval under f is another interval; intersecting it with
    the half-line where the condition holds (or fails) keeps it an interval.

    Args:
        instr: A parsed (kind, value, cond_op, cond_bound) instruction.
        intervals: The target set as inclusive (lo, hi) intervals.

    Returns:
        The preimage set as sorted, merged, inclusive (lo, hi) intervals.
    """
    kind, value, op, bound = instr
    # Half-lines (lo, hi) where the condition holds and fails; None is
    # unbounded. An unconditional instruction always fires.
    if op == "<":
        fire, skip = (None, bound - 1), (bound, None)
    elif op == ">":
        fire, skip = (bound + 1, None), (None, bound)
    else:
        fire, skip = (None, None), None

    def clip(lo: int, hi: int, region: tuple[int | None, int | None]):
        rlo, rhi = region
        if rlo is not None:
            lo = max(lo, rlo)
        if rhi is not None:
            hi = min(hi, rhi)
        return (lo, hi) if lo <= hi else None

    pieces = []
    for lo, hi in intervals:
        if kind == "add":
            pre = (lo - value, hi - value)
        else:
            pre = (value - hi, value - lo)
        if (piece := clip(*pre, fire)) is not None:
            pieces.append(piece)
        if skip is not None and (piece := clip(lo, hi, skip)) is not None:
            pieces.append(piece)

    # Distinct targets have disjoint preimages, but merge adjacent pieces so
    # the interval count stays small.
    pieces.sort()
    merged: list[tuple[int, int]] = []
    for lo, hi in pieces:
        if merged and lo <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged


def location_ids(text: str) -> list[tuple[int, int]]:
    """Return all inputs producing ITEM_NUMBER as inclusive intervals."""
    intervals = [(ITEM_NUMBER, ITEM_NUMBER)]
    for instr in reversed(parse(text)):
        intervals = preimage(instr, intervals)
    return intervals


def part_two(text: str) -> int | str:
    return sum(hi - lo + 1 for lo, hi in location_ids(text))


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).parents[2] / "input.txt"
    )
    data = path.read_text()
    print("Part 1:", part_one(data))
    print("Part 2:", part_two(data))
