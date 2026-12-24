"""Solve Advent of Code 2026 Day 2: Fulminating Farmland."""

from itertools import pairwise
from pathlib import Path

COLOURS = "roygbv"
START = "r"
# Map each (current, target) pair to a distance of 1-6, as moving to the same
# colour takes a full cycle.
DISTANCES = {
    (current, target): (j - i - 1) % len(COLOURS) + 1
    for i, current in enumerate(COLOURS)
    for j, target in enumerate(COLOURS)
}
# The furthest move repeats the current colour, and the next furthest goes to
# the colour just before it. The greedy trick therefore uses up each colour in
# turn while stepping backwards through the cycle from the start.
GREEDY_ORDER = "rvbgyo"


def total_distance(program: str) -> int:
    """Return the distance a program moves the robot from the start colour."""
    return sum(map(DISTANCES.__getitem__, pairwise(START + program)))


def part_one(text: str) -> int:
    """Return the distance travelled by the original program."""
    return total_distance(text.strip())


def part_two(text: str) -> int:
    """Return the distance travelled by the greedily rearranged program."""
    return total_distance(
        "".join(colour * text.count(colour) for colour in GREEDY_ORDER)
    )


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
