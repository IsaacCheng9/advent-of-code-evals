"""Solve Advent of Code 2026 Day 2, Fulminating Farmland."""

import sys

WAYPOINTS = "roygbv"
LAP_LENGTH = len(WAYPOINTS)
POSITION = {colour: index for index, colour in enumerate(WAYPOINTS)}


def part_one(text: str) -> int:
    """Return the distance travelled from red in program order."""
    laps = 0
    current = 0
    for colour in text.strip():
        target = POSITION[colour]
        # Start a new lap if the target is behind us or repeats our colour.
        if target <= current:
            laps += 1
        current = target
    return laps * LAP_LENGTH + current


def part_two(text: str) -> int:
    """Return the distance travelled by taking the longest available moves."""
    program = text.strip()
    # Exhaust each colour before moving backwards through r, v, b, g, y, o.
    # Only the first non-red move stays in the same lap. Find the final
    # colour by looking forwards from orange.
    for colour in WAYPOINTS[1:]:
        if colour in program:
            return (len(program) - 1) * LAP_LENGTH + POSITION[colour]
    return len(program) * LAP_LENGTH


if __name__ == "__main__":
    program = sys.stdin.read()
    print(part_one(program))
    print(part_two(program))
