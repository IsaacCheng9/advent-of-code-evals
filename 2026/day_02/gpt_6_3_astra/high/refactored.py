"""Solve Advent of Code 2026 Day 2, Fulminating Farmland."""

import sys

COLOURS = "roygbv"
CYCLE_LENGTH = len(COLOURS)
POSITIONS = {colour: index for index, colour in enumerate(COLOURS)}


def part_one(text: str) -> int:
    """Return the distance travelled by following the program from red."""
    laps = 0
    current = 0
    for colour in text.strip():
        target = POSITIONS[colour]
        # Count a new lap even on a tie, since we must move forwards.
        if target <= current:
            laps += 1
        current = target
    return laps * CYCLE_LENGTH + current


def part_two(text: str) -> int:
    """Return the distance when each move takes the furthest available colour."""
    program = text.strip()
    # Exhaust red, then visit the other colours in descending position order.
    # Only the first non-red move stays in the same lap. The smallest
    # non-red position present is where the final lap ends.
    for colour in COLOURS[1:]:
        if colour in program:
            return (len(program) - 1) * CYCLE_LENGTH + POSITIONS[colour]
    return len(program) * CYCLE_LENGTH


if __name__ == "__main__":
    program = sys.stdin.read()
    print(part_one(program))
    print(part_two(program))
