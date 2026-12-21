"""Solve Advent of Code 2026 Day 2: Fulminating Farmland."""

from itertools import pairwise
from pathlib import Path

COLOURS = "roygbv"
CYCLE = len(COLOURS)


def part_one(text: str) -> int:
    """Return the total distance the robot travels from a red waypoint."""
    positions = [COLOURS.index(colour) for colour in "r" + text.strip()]
    # A move covers a full cycle, less the steps back from the current colour
    # to the target. Repeating a colour takes no steps back, so it covers 6.
    return sum(
        CYCLE - (current - target) % CYCLE for current, target in pairwise(positions)
    )


def part_two(text: str) -> int:
    """Return the distance after greedily rearranging the program."""
    program = text.strip()
    # The furthest move always takes the fewest steps back, so the robot uses
    # up each colour in the order r, v, b, g, y, o. It never returns to red
    # after leaving it, so its steps back total those from red to the last
    # colour used.
    steps_back = max(
        (-COLOURS.index(colour) % CYCLE for colour in set(program)), default=0
    )
    return CYCLE * len(program) - steps_back


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
