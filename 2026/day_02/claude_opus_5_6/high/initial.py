"""Solve Advent of Code 2026 Day 2: Fulminating Farmland."""

from itertools import pairwise
from pathlib import Path

COLOURS = "roygbv"


def part_one(text: str) -> int | str:
    """Return the total distance the robot travels from a red waypoint."""
    positions = [COLOURS.index(colour) for colour in "r" + text.strip()]
    # Map each forward offset to 1-6, as repeating a colour takes a full cycle.
    return sum(
        (target - current - 1) % len(COLOURS) + 1
        for current, target in pairwise(positions)
    )


def part_two(text: str) -> int | str:
    """Return the distance after greedily rearranging the program."""
    # The furthest move repeats the current colour, and the next furthest goes
    # to the colour just before it. From red, the greedy order therefore uses
    # up each colour in turn while stepping backwards: r, v, b, g, y, o.
    greedy_order = "r" + COLOURS[:0:-1]
    return part_one("".join(sorted(text.strip(), key=greedy_order.index)))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
