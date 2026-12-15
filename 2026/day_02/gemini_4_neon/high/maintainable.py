"""Advent of Code 2026 Day 2: Fulminating Farmland."""

from collections import Counter
from pathlib import Path

WAYPOINT_COLORS = "roygbv"
COLOR_TO_INDEX = {color: idx for idx, color in enumerate(WAYPOINT_COLORS)}
CYCLE_LENGTH = len(WAYPOINT_COLORS)
START_POSITION = COLOR_TO_INDEX["r"]


def _parse_program(text: str) -> list[int]:
    """Parse waypoint color codes into their 0-based cycle indices.

    Args:
        text: Puzzle input containing waypoint color characters from 'roygbv'.

    Returns:
        List of color indices in the order they appear in the program.

    Raises:
        ValueError: If the input contains an unrecognized color character.
    """
    program: list[int] = []
    for char in text.strip():
        index = COLOR_TO_INDEX.get(char)
        if index is None:
            raise ValueError(f"Unknown waypoint color: {char!r}")
        program.append(index)
    return program


def _step_distance(current: int, target: int) -> int:
    """Return forward travel distance from current to target color.

    The robot always moves forward to the next matching waypoint, so moving
    to the same color travels a full cycle rather than zero steps.

    Args:
        current: 0-based index of the robot's current waypoint color.
        target: 0-based index of the next instruction's waypoint color.

    Returns:
        Forward step distance in the range 1..CYCLE_LENGTH.
    """
    distance = (target - current) % CYCLE_LENGTH
    return CYCLE_LENGTH if distance == 0 else distance


def part_one(text: str) -> int:
    """Compute total distance traveled following the waypoint color program.

    Starts at a red waypoint ('r') and advances to the next waypoint of each
    color specified in the repeating 6-color cycle 'roygbv'.

    Args:
        text: Puzzle input containing the sequence of waypoint color codes.

    Returns:
        Total distance traveled across all instructions.
    """
    position = START_POSITION
    total_distance = 0

    for target in _parse_program(text):
        total_distance += _step_distance(position, target)
        position = target

    return total_distance


def part_two(text: str) -> int:
    """Compute total distance under the Elves' greedy rearrangement rule.

    At each decision point, selects the remaining color that maximizes travel
    distance from the current waypoint. Once a color is chosen, every
    remaining copy of that color maximizes the next step at a full cycle, so
    all copies are consumed together.

    Args:
        text: Puzzle input containing the sequence of waypoint color codes.

    Returns:
        Total distance traveled across the rearranged instructions.
    """
    counts = Counter(_parse_program(text))
    position = START_POSITION
    total_distance = 0

    while counts:
        distance, target = max(
            (_step_distance(position, color), color) for color in counts
        )
        remaining = counts.pop(target)
        # Repeat moves to the same color each cover a full cycle.
        total_distance += distance + CYCLE_LENGTH * (remaining - 1)
        position = target

    return total_distance


def main() -> None:
    """Load the puzzle input and print both part solutions."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
