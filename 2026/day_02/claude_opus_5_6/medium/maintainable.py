"""Solve Advent of Code 2026 Day 2: Fulminating Farmland."""

from itertools import pairwise
from pathlib import Path

WAYPOINT_CYCLE = "roygbv"
START_COLOUR = "r"


def move_distance(current: str, target: str) -> int:
    """Return the distance from one colour to the next waypoint of another."""
    offset = WAYPOINT_CYCLE.index(target) - WAYPOINT_CYCLE.index(current)
    # Travel a full cycle when the colours match, as the robot always moves.
    return offset % len(WAYPOINT_CYCLE) or len(WAYPOINT_CYCLE)


def total_distance(program: str) -> int:
    """Return the distance a program moves the robot from the start colour."""
    return sum(
        move_distance(current, target)
        for current, target in pairwise(START_COLOUR + program)
    )


def rearrange_program(program: str) -> str:
    """Reorder a program so that each instruction moves the robot furthest.

    Repeating the current colour is always the furthest move, so the robot uses
    up each colour before leaving it. The next furthest move is to the closest
    preceding colour in the cycle that still has instructions. The colours are
    therefore used in descending order of distance from the start.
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
    return total_distance(text.strip())


def part_two(text: str) -> int:
    """Return the distance travelled by the greedily rearranged program."""
    return total_distance(rearrange_program(text.strip()))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
