"""Solve Advent of Code 2026 Day 2: Fulminating Farmland."""

from itertools import pairwise
from pathlib import Path

COLOURS = "roygbv"
START_COLOUR = "r"


def move_distance(current: str, target: str) -> int:
    """Return the distance from one colour to the next waypoint of another.

    The robot always moves, so a repeated colour takes a full cycle.
    """
    offset = COLOURS.index(target) - COLOURS.index(current)
    return offset % len(COLOURS) or len(COLOURS)


def program_distance(program: str) -> int:
    """Return the total distance a program moves the robot from the start."""
    return sum(
        move_distance(current, target)
        for current, target in pairwise(START_COLOUR + program)
    )


def rearrange_furthest_first(program: str) -> str:
    """Rearrange a program so that every move is the furthest available.

    Repeating the current colour is always furthest, so the robot uses up one
    colour before changing to another. The next furthest is then the closest
    remaining colour behind it in the cycle. The robot therefore steps
    backwards through the colours once, which is the same as sorting them by
    descending distance from the start.
    """
    return "".join(
        sorted(
            program,
            key=lambda colour: move_distance(START_COLOUR, colour),
            reverse=True,
        )
    )


def part_one(text: str) -> int:
    """Return the distance travelled by the original program."""
    return program_distance(text.strip())


def part_two(text: str) -> int:
    """Return the distance travelled by the rearranged program."""
    return program_distance(rearrange_furthest_first(text.strip()))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
