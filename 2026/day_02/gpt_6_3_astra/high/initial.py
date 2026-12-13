"""Solve Advent of Code 2026 Day 2, Fulminating Farmland."""

import sys

COLOURS = "roygbv"


def part_one(text: str) -> int:
    """Return the distance travelled from red through the given waypoints."""
    distance = 0
    current = 0
    for colour in text.strip():
        target = COLOURS.index(colour)
        # Move a full cycle when the next instruction repeats the current colour.
        distance += (target - current) % len(COLOURS) or len(COLOURS)
        current = target
    return distance


def part_two(text: str) -> int:
    """Return the distance when each move uses the furthest available colour."""
    # Exhaust each colour for full laps, then take the nearest remaining
    # colour backwards around the cycle to maximise the forward distance.
    return part_one("".join(colour * text.count(colour) for colour in "rvbgyo"))


if __name__ == "__main__":
    program = sys.stdin.read()
    print(part_one(program))
    print(part_two(program))
