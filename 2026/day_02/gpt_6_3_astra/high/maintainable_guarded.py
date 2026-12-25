"""Solve Advent of Code 2026 Day 2, Fulminating Farmland."""

import sys

COLOURS = "roygbv"
LAP_LENGTH = len(COLOURS)


def part_one(text: str) -> int:
    """Return the distance travelled from red in the given instruction order."""
    current = 0
    distance = 0
    for colour in text.strip():
        target = COLOURS.index(colour)
        step = target - current
        # Wrap to the next lap even for a repeat of the current colour.
        if step <= 0:
            step += LAP_LENGTH
        distance += step
        current = target
    return distance


def part_two(text: str) -> int:
    """Return the distance when each move uses the furthest available colour."""
    # Exhaust each colour because repeats give a full lap. The furthest
    # remaining waypoint is then the first available colour looking backwards.
    red, *others = COLOURS
    order = (red, *reversed(others))
    program = "".join(colour * text.count(colour) for colour in order)
    return part_one(program)


if __name__ == "__main__":
    program = sys.stdin.read()
    print(part_one(program))
    print(part_two(program))
