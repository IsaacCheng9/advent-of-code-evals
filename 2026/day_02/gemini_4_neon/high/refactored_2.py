"""Advent of Code 2026 Day 2: Fulminating Farmland."""

from operator import ge
from pathlib import Path

COLORS = "roygbv"
CYCLE_LEN = len(COLORS)
_START_RANK = b"\x00"
_COLOR_TO_RANK = bytes.maketrans(
    COLORS.encode("ascii"),
    bytes(range(CYCLE_LEN)),
)


def part_one(text: str) -> int:
    """Compute total distance travelled following the waypoint color program.

    Maps each color to its rank in the 6-color cycle 'roygbv' starting from
    red (rank 0). A step wraps into the next cycle whenever the target rank is
    at or behind the current rank, so total distance equals
    CYCLE_LEN * wraps + final_rank in O(n) time.

    Args:
        text: Puzzle input containing the sequence of waypoint color codes.

    Returns:
        Total distance travelled across all instructions.
    """
    program = text.strip()
    if not program:
        return 0
    ranks = _START_RANK + program.encode("ascii").translate(_COLOR_TO_RANK)
    wraps = sum(map(ge, ranks, ranks[1:]))
    return CYCLE_LEN * wraps + ranks[-1]


def part_two(text: str) -> int:
    """Compute total distance under the Elves' greedy rearrangement rule.

    From red (rank 0), the greedy rule exhausts all red instructions at
    distance 6 each, then visits every remaining present color in strictly
    descending rank order (v, b, g, y, o), exhausting all copies of each color
    before stepping back. Every step wraps into a new cycle except the single
    move from red into the highest present non-red color, so the robot ends on
    the lowest present non-red rank after len(program) - 1 wraps (or on red
    after len(program) wraps if only red is present). Runs in O(n) time.

    Args:
        text: Puzzle input containing the sequence of waypoint color codes.

    Returns:
        Total distance travelled across the rearranged instructions.
    """
    program = text.strip()
    if not program:
        return 0
    for rank, color in enumerate(COLORS[1:], start=1):
        if color in program:
            return CYCLE_LEN * (len(program) - 1) + rank
    return CYCLE_LEN * len(program)


def main() -> None:
    """Solve both parts for the local Day 2 puzzle input and print results."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
