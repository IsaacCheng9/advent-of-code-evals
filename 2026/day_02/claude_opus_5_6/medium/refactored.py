"""Solve Advent of Code 2026 Day 2: Fulminating Farmland."""

from itertools import pairwise, product
from pathlib import Path

COLOURS = "roygbv"
START = "r"
CYCLE = len(COLOURS)

# Map each (current, target) colour pair to the distance between them. Shifting
# by one around the modulo turns a zero offset into a full cycle, as the robot
# must always move.
DISTANCES = {
    (current, target): (COLOURS.index(target) - COLOURS.index(current) - 1) % CYCLE + 1
    for current, target in product(COLOURS, repeat=2)
}


def part_one(text: str) -> int:
    """Return the total distance travelled by the robot's program."""
    return sum(map(DISTANCES.__getitem__, pairwise(START + text.strip())))


def part_two(text: str) -> int:
    """Return the distance travelled after greedily rearranging the program.

    The greedy robot uses up its current colour at a full cycle per move, then
    switches to the nearest preceding colour that remains. Stepping back by k
    colours costs k off a full cycle, so the total shortfall is the number of
    steps back from the start to the last colour visited.
    """
    program = text.strip()
    start = COLOURS.index(START)
    shortfall = max(
        ((start - COLOURS.index(colour)) % CYCLE for colour in set(program)),
        default=0,
    )
    return CYCLE * len(program) - shortfall


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")
