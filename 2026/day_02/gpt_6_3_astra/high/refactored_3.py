"""Solve Advent of Code 2026 Day 2, Fulminating Farmland."""

import sys

COLOURS = "roygbv"
LAP = len(COLOURS)
POSITION = {colour: index for index, colour in enumerate(COLOURS)}


def part_one(text: str) -> int:
    """Return the distance travelled from red in the given order."""
    laps = 0
    current = 0
    for colour in text.strip():
        target = POSITION[colour]
        # Count each pass through red, including a full lap for a repeat.
        if target <= current:
            laps += 1
        current = target
    return laps * LAP + current


def part_two(text: str) -> int:
    """Return the distance when each move uses the furthest available colour."""
    program = text.strip()
    # Exhaust red, then visit the other colours in reverse order. Every
    # move passes through red except the first move away from red. The final
    # position is the first available non-red colour in forward order.
    for colour in COLOURS[1:]:
        if colour in program:
            return (len(program) - 1) * LAP + POSITION[colour]
    return len(program) * LAP


if __name__ == "__main__":
    program = sys.stdin.read()
    print(part_one(program))
    print(part_two(program))
