"""Solve Advent of Code 2026 Day 2: Fulminating Farmland."""

from itertools import pairwise
from pathlib import Path

COLOURS = "roygbv"


def part_one(text: str) -> int | str:
    """Return the total distance travelled by the robot's program.

    Args:
        text: Program of waypoint colours to visit in order.

    Returns:
        Total distance travelled from the initial red waypoint.
    """
    positions = [COLOURS.index(colour) for colour in "r" + text.strip()]
    # Map a zero offset to a full cycle, as the robot always moves forwards.
    return sum(
        (target - current - 1) % len(COLOURS) + 1
        for current, target in pairwise(positions)
    )


def part_two(text: str) -> int | str:
    """Return the distance after greedily rearranging the program.

    The furthest move is always to the current colour, then to each colour
    behind it in turn. Every colour is therefore exhausted before stepping back
    to the next one, so the greedy order is the reverse cycle from red.

    Args:
        text: Program of waypoint colours to rearrange.

    Returns:
        Total distance travelled by the rearranged program.
    """
    rearranged = sorted(
        text.strip(),
        key=lambda colour: -COLOURS.index(colour) % len(COLOURS),
    )
    return part_one("".join(rearranged))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
