"""Solve Advent of Code 2026 Day 2: Fulminating Farmland."""

from itertools import pairwise
from pathlib import Path

COLOURS = "roygbv"
CYCLE = len(COLOURS)
START = COLOURS[0]

# Map each (current, target) colour pair to its forward distance of 1 to 6,
# where repeating a colour takes a full cycle.
DISTANCES = {
    (current, target): (j - i - 1) % CYCLE + 1
    for i, current in enumerate(COLOURS)
    for j, target in enumerate(COLOURS)
}


def part_one(text: str) -> int:
    """Return the total distance the robot travels from a red waypoint."""
    route = START + text.strip()
    return sum(map(DISTANCES.__getitem__, pairwise(route)))


def part_two(text: str) -> int:
    """Return the distance after greedily rearranging the program.

    The furthest move repeats the current colour, and each step backwards
    through the cycle shortens a move by one. The greedy order therefore uses
    up the colours in the order r, v, b, g, y, o without ever wrapping, so the
    total falls short of a full cycle per move only by the number of steps
    back from red to the last colour used.
    """
    program = text.strip()
    steps_back = max(-COLOURS.index(colour) % CYCLE for colour in set(program))
    return CYCLE * len(program) - steps_back


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
