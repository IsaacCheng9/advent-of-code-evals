"""Solve Advent of Code 2026 Day 2: Fulminating Farmland."""

from itertools import pairwise
from pathlib import Path

COLOURS = "roygbv"
START = "r"
CYCLE_LENGTH = len(COLOURS)

# Map each (current, target) pair to its distance. Staying on the same colour
# takes a full cycle, as the robot always moves forwards.
DISTANCES: dict[tuple[str, str], int] = {
    (current, target): (j - i) % CYCLE_LENGTH or CYCLE_LENGTH
    for i, current in enumerate(COLOURS)
    for j, target in enumerate(COLOURS)
}


def part_one(text: str) -> int:
    """Return the total distance travelled by the robot's program.

    Args:
        text: Program of waypoint colours to visit in order.

    Returns:
        Total distance travelled from the initial red waypoint.
    """
    return sum(DISTANCES[move] for move in pairwise(START + text.strip()))


def part_two(text: str) -> int:
    """Return the distance after greedily rearranging the program.

    Repeating the current colour travels a full cycle, and stepping back to an
    earlier colour falls short of a full cycle by the size of that step. The
    greedy order uses up each colour before stepping back to the nearest one
    left, so it never laps the cycle backwards. The total shortfall is
    therefore how far back from the start the furthest colour lies.

    Args:
        text: Program of waypoint colours to rearrange.

    Returns:
        Total distance travelled by the rearranged program.
    """
    program = text.strip()
    shortfall = max(
        -COLOURS.index(colour) % CYCLE_LENGTH for colour in {START, *program}
    )
    return CYCLE_LENGTH * len(program) - shortfall


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
