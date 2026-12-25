"""Solve Advent of Code 2026 Day 2, Fulminating Farmland."""

import sys
from operator import le

COLOURS = "roygbv"
CYCLE = len(COLOURS)
TO_POSITIONS = bytes.maketrans(COLOURS.encode(), bytes(range(CYCLE)))


def part_one(text: str) -> int:
    """Return the distance travelled from red through the given waypoints."""
    # Prepend the starting red waypoint, which is at position 0.
    route = b"\0" + text.strip().encode().translate(TO_POSITIONS)
    # Each move enters a new cycle unless it advances to a later position, so
    # the distance is the full cycles entered plus the final position.
    cycles = sum(map(le, route[1:], route))
    return CYCLE * cycles + route[-1]


def part_two(text: str) -> int:
    """Return the distance when each move uses the furthest available colour."""
    program = text.strip()
    # The trick uses up each colour in turn, stepping backwards from red
    # (r, v, b, g, y, o). Repeats travel a full cycle, and switching colour
    # falls short of one by the positions stepped back. The total shortfall is
    # therefore the steps back from red to the last colour reached.
    shortfall = next(
        (
            CYCLE - position
            for position, colour in enumerate(COLOURS)
            if position > 0 and colour in program
        ),
        0,
    )
    return CYCLE * len(program) - shortfall


if __name__ == "__main__":
    program = sys.stdin.read()
    print(part_one(program))
    print(part_two(program))
