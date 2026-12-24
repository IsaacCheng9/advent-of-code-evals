"""Solve Advent of Code 2026 Day 2, Fulminating Farmland."""

import sys

COLOURS = "roygbv"
LAP = len(COLOURS)
OFFSETS = {colour: offset for offset, colour in enumerate(COLOURS)}


def part_one(text: str) -> int:
    """Return the distance travelled by following the program from red."""
    laps = 0
    current = 0
    for colour in text.strip():
        target = OFFSETS[colour]
        # Count a crossing of red even when the same colour repeats.
        if target <= current:
            laps += 1
        current = target
    return laps * LAP + current


def part_two(text: str) -> int:
    """Return the distance travelled by always taking the furthest move."""
    program = text.strip()
    # Exhaust red first, then each remaining colour in reverse order.
    # Only the first move away from red avoids crossing red. Finish at
    # the smallest non-zero offset in the program.
    for offset, colour in enumerate(COLOURS[1:], start=1):
        if colour in program:
            return (len(program) - 1) * LAP + offset
    return len(program) * LAP


if __name__ == "__main__":
    program = sys.stdin.read()
    print(part_one(program))
    print(part_two(program))
