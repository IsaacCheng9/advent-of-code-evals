"""Solve Advent of Code 2026 Day 2: Fulminating Farmland."""

from itertools import pairwise
from pathlib import Path

COLOURS = "roygbv"


def part_one(text: str) -> int | str:
    """Return the total distance travelled by the robot's program."""
    positions = [COLOURS.index(colour) for colour in "r" + text.strip()]
    # Map a zero offset to a full cycle, as the robot must always move.
    return sum(
        (target - current - 1) % len(COLOURS) + 1
        for current, target in pairwise(positions)
    )


def part_two(text: str) -> int | str | None:
    """Return the distance travelled after greedily rearranging the program."""
    # The furthest move is to the same colour, then to each preceding colour in
    # turn, so the greedy order visits colours backwards starting from red.
    greedy_order = "r" + COLOURS[:0:-1]
    return part_one("".join(sorted(text.strip(), key=greedy_order.index)))


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")
