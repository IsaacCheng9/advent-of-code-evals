"""Solve Advent of Code 2026 Day 2, Fulminating Farmland."""

import sys

WAYPOINTS = "roygbv"


def part_one(text: str) -> int:
    """Return the distance travelled from red through the given program."""
    current = 0
    distance = 0
    for colour in text.strip():
        target = WAYPOINTS.index(colour)
        step = (target - current) % len(WAYPOINTS)
        # Travel a full cycle when the next instruction repeats the colour.
        distance += step or len(WAYPOINTS)
        current = target
    return distance


def part_two(text: str) -> int | str:
    """Return the distance when always taking the longest available move."""
    program = text.strip()
    cycle = len(WAYPOINTS)
    # Work backwards from red, exhausting each colour before changing.
    # Each change falls short of a full lap by the backward gap, so the
    # total shortfall is the last colour's backward offset from red.
    offsets = (-WAYPOINTS.index(colour) % cycle for colour in program)
    return len(program) * cycle - max(offsets, default=0)


if __name__ == "__main__":
    program = sys.stdin.read()
    print(part_one(program))
    print(part_two(program))
