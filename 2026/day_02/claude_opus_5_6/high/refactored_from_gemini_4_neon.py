"""Advent of Code 2026 Day 2: Fulminating Farmland."""

from operator import ge
from pathlib import Path

COLORS = b"roygbv"
CYCLE_LEN = len(COLORS)

# Map each color's byte to its index in the cycle.
COLOR_TO_INDEX = bytes.maketrans(COLORS, bytes(range(CYCLE_LEN)))

# Order the colors by how many waypoints they sit behind red.
COLORS_BEHIND_RED = "rvbgyo"


def part_one(text: str) -> int:
    """Compute the distance traveled by following the program as written.

    The final position is the distance traveled, so count the completed laps
    of the color cycle and add the index of the last color. A move enters a
    new lap whenever its target index is not ahead of the current one.

    Args:
        text: Puzzle input containing the sequence of color codes.

    Returns:
        Total distance traveled from the starting red waypoint.
    """
    # Prepend the starting red waypoint so that every move has an origin.
    indices = f"r{text.strip()}".encode().translate(COLOR_TO_INDEX)
    laps = sum(map(ge, indices, indices[1:]))
    return laps * CYCLE_LEN + indices[-1]


def part_two(text: str) -> int:
    """Compute the distance traveled after greedily rearranging the program.

    The furthest move targets the current color, then the color one behind it,
    and so on. The greedy order therefore steps backward through the cycle
    once, using up each color in turn. Stepping back by k colors costs k from
    the maximum move of a full cycle, so the total shortfall is how far behind
    red the last color used sits.

    Args:
        text: Puzzle input containing the sequence of color codes.

    Returns:
        Total distance traveled from the starting red waypoint.
    """
    program = text.strip()
    shortfall = max(
        (
            steps
            for steps, color in enumerate(COLORS_BEHIND_RED)
            if color in program
        ),
        default=0,
    )
    return len(program) * CYCLE_LEN - shortfall


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
