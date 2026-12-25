"""Solve Advent of Code 2026 Day 2: Fulminating Farmland."""

from itertools import pairwise
from pathlib import Path

COLOURS = "roygbv"
START_COLOUR = "r"
# Repeating the current colour is the furthest move, and the colour just before
# it in the cycle is the next furthest. The greedy trick therefore uses up each
# colour in turn while stepping backwards through the cycle from red.
GREEDY_ORDER = "rvbgyo"


def total_distance(program: str) -> int:
    """Return the distance a program moves the robot from the start colour."""
    cycle_length = len(COLOURS)
    positions = [COLOURS.index(colour) for colour in START_COLOUR + program]
    # An offset of zero means the same colour, which is a full cycle away.
    return sum(
        (target - current) % cycle_length or cycle_length
        for current, target in pairwise(positions)
    )


def part_one(text: str) -> int:
    """Return the distance travelled by the program as written."""
    return total_distance(text.strip())


def part_two(text: str) -> int:
    """Return the distance travelled after greedily rearranging the program."""
    rearranged = sorted(text.strip(), key=GREEDY_ORDER.index)
    return total_distance("".join(rearranged))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
