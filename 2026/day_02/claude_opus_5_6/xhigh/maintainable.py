"""Solve Advent of Code 2026 Day 2: Fulminating Farmland."""

from itertools import pairwise
from pathlib import Path

COLOURS = "roygbv"
START_COLOUR = "r"


def move_distance(current: str, target: str) -> int:
    """Return the distance from one waypoint to the next of a given colour.

    Args:
        current: Colour of the waypoint the robot is on.
        target: Colour of the waypoint to move to.

    Returns:
        Distance from 1 to 6, where staying on the same colour takes a full
        cycle because the robot always moves forwards.
    """
    offset = COLOURS.index(target) - COLOURS.index(current)
    return offset % len(COLOURS) or len(COLOURS)


def total_distance(program: str) -> int:
    """Return the distance a program moves the robot from the start colour."""
    return sum(
        move_distance(current, target)
        for current, target in pairwise(START_COLOUR + program)
    )


def rearrange_for_distance(program: str) -> str:
    """Reorder a program so that each move in turn is the furthest available.

    Repeating the current colour is always the furthest move, so each colour is
    used up before the robot leaves it. The next furthest move is then to the
    nearest remaining colour behind it in the cycle. The robot therefore steps
    backwards through the cycle once, which visits the colours in descending
    order of their distance from the start.

    Args:
        program: Waypoint colours in any order.

    Returns:
        The same colours in greedy furthest-first order.
    """
    return "".join(
        sorted(
            program,
            key=lambda colour: move_distance(START_COLOUR, colour),
            reverse=True,
        )
    )


def part_one(text: str) -> int:
    """Return the total distance travelled by the robot's program.

    Args:
        text: Program of waypoint colours to visit in order.

    Returns:
        Total distance travelled from the initial red waypoint.
    """
    return total_distance(text.strip())


def part_two(text: str) -> int:
    """Return the total distance after greedily rearranging the program.

    Args:
        text: Program of waypoint colours to rearrange.

    Returns:
        Total distance travelled by the rearranged program.
    """
    return total_distance(rearrange_for_distance(text.strip()))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
