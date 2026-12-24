"""Advent of Code 2026 Day 2: Fulminating Farmland."""

from operator import ge
from pathlib import Path

COLORS = "roygbv"
CYCLE_LEN = len(COLORS)
COLOR_TO_INDEX = bytes.maketrans(
    COLORS.encode("ascii"),
    bytes(range(CYCLE_LEN)),
)
# Order colors by ascending forward distance (1 to 6) from the red start.
COLORS_BY_DISTANCE = COLORS[1:] + COLORS[0]


def part_one(text: str) -> int:
    """Compute total distance traveled following the waypoint color program.

    Moving from cycle index a to b travels (b - a) steps if a < b, or
    (b - a + 6) steps when wrapping around the cycle (a >= b). Summing over
    all moves from start index 0 telescopes to final_index + 6 * wraps.

    Args:
        text: Puzzle input containing the sequence of waypoint color codes.

    Returns:
        Total distance traveled across all instructions.
    """
    program = text.strip()
    if not program:
        return 0
    # Prepend index 0 for the initial red ('r') waypoint, then count wraps.
    positions = b"\x00" + program.encode("ascii").translate(COLOR_TO_INDEX)
    wraps = sum(map(ge, positions, positions[1:]))
    return positions[-1] + CYCLE_LEN * wraps


def part_two(text: str) -> int:
    """Compute total distance under the Elves' greedy rearrangement rule.

    From any waypoint, descending forward distances (6 down to 1) visit colors
    backwards around the cycle. Starting at 'r', the greedy rule exhausts all
    copies of each present color in the fixed order r, v, b, g, y, o. Every
    move wraps except the single step from 'r' to the first non-red color (if
    any), reducing the telescoping total to 6 * (n - 1) + last_dist, where
    last_dist is the forward distance (1 to 6) from 'r' to the final color.

    Args:
        text: Puzzle input containing the sequence of waypoint color codes.

    Returns:
        Total distance traveled across the rearranged instructions.

    Raises:
        ValueError: If a non-empty program contains no valid waypoint colors.
    """
    program = text.strip()
    if not program:
        return 0
    for dist, color in enumerate(COLORS_BY_DISTANCE, start=1):
        if color in program:
            return CYCLE_LEN * (len(program) - 1) + dist
    raise ValueError("Program contains no valid waypoint colors.")


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
