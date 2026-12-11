"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import sys
from bisect import bisect_left, bisect_right
from itertools import batched
from pathlib import Path
from typing import NamedTuple

ITEM_NUMBER = 2026


class Instruction(NamedTuple):
    """One instruction, normalised to `acc = sign * acc + value`.

    A conditional instruction runs only on one side of `cut`: for
    `acc < cut` when `runs_below` is set, otherwise for `acc >= cut`. An
    unconditional instruction has no cut and always runs.
    """

    sign: int
    value: int
    cut: int | None
    runs_below: bool


def parse(text: str) -> list[Instruction]:
    """Parse the program, rewriting `acc > Y` as `acc >= Y + 1`.

    Raises:
        ValueError: If a condition does not match `if acc < Y` or
            `if acc > Y`.
    """
    program = []
    for line in text.strip().splitlines():
        expr, _, condition = line.removeprefix("acc = ").partition(" if acc ")
        if expr.startswith("acc + "):
            sign, value = 1, int(expr.removeprefix("acc + "))
        else:
            sign, value = -1, int(expr.removesuffix(" - acc"))
        match condition.split():
            case []:
                cut, runs_below = None, True
            case ["<", bound]:
                cut, runs_below = int(bound), True
            case [">", bound]:
                cut, runs_below = int(bound) + 1, False
            case _:
                raise ValueError(f"Bad condition: {line!r}")
        program.append(Instruction(sign, value, cut, runs_below))
    return program


def part_one(text: str) -> int:
    acc = ITEM_NUMBER
    for sign, value, cut, runs_below in parse(text):
        if cut is None or (acc < cut) == runs_below:
            acc = sign * acc + value
    return acc


# Part two works backwards from {ITEM_NUMBER}, tracking every accumulator
# value that still reaches it. Each set is a sorted breakpoint list
# [s0, e0, s1, e1, ...] meaning the union of half-open ranges [s_i, e_i), so
# x is in the set exactly when bisect_right(points, x) is odd.


def below(points: list[int], cut: int) -> list[int]:
    """Return the part of the set strictly below cut."""
    # An odd count of breakpoints < cut means a range covers cut - 1 and
    # ends at or after cut, so close it at cut.
    i = bisect_left(points, cut)
    return points[:i] + [cut] if i % 2 else points[:i]


def at_or_above(points: list[int], cut: int) -> list[int]:
    """Return the part of the set at or above cut."""
    # An odd count of breakpoints <= cut means a range covers cut, so
    # reopen it at cut.
    i = bisect_right(points, cut)
    return [cut, *points[i:]] if i % 2 else points[i:]


def concat(lower: list[int], upper: list[int]) -> list[int]:
    """Join two sets where every value in lower is below every value in upper.

    Ranges that touch at the seam are fused by dropping the shared endpoint,
    which keeps the breakpoint list strictly increasing.
    """
    if lower and upper and lower[-1] == upper[0]:
        return lower[:-1] + upper[1:]
    return lower + upper


def preimage(points: list[int], instr: Instruction) -> list[int]:
    """Return the set of accumulators that instr maps into points.

    A value on the running side of the cut lands in the set when its image
    does, and a value on the other side lands in it when it already is.
    Both halves are half-lines split at the same cut, so the result is the
    two clipped pieces laid end to end, with no sorting needed.
    """
    sign, value, cut, runs_below = instr
    # Invert acc -> sign * acc + value breakpoint by breakpoint. Negation
    # reverses the order and maps [s, e) to [value + 1 - e, value + 1 - s).
    if sign == 1:
        fired = [x - value for x in points]
    else:
        fired = [value + 1 - x for x in reversed(points)]
    if cut is None:
        return fired
    if runs_below:
        return concat(below(fired, cut), at_or_above(points, cut))
    return concat(below(points, cut), at_or_above(fired, cut))


def part_two(text: str) -> int:
    points = [ITEM_NUMBER, ITEM_NUMBER + 1]
    for instr in reversed(parse(text)):
        points = preimage(points, instr)
    return sum(end - start for start, end in batched(points, 2))


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).parents[2] / "input.txt"
    )
    data = path.read_text()
    print("Part 1:", part_one(data))
    print("Part 2:", part_two(data))
