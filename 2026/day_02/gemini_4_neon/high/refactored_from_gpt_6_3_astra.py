"""Solve Advent of Code 2026 Day 2, Fulminating Farmland."""

import sys
from itertools import pairwise

COLOURS = "roygbv"
CYCLE_LENGTH = len(COLOURS)
START_COLOUR = COLOURS[0]
# Exhaust red, then walk backwards around the cycle so each transition moves
# to the furthest remaining colour.
GREEDY_ORDER = "rvbgyo"

# Precompute the forward distance (1 to 6) between every pair of waypoint
# colours, taking a full cycle when consecutive colours match.
STEP_DISTANCES: dict[tuple[str, str], int] = {
    (start, end): (end_index - start_index) % CYCLE_LENGTH or CYCLE_LENGTH
    for start_index, start in enumerate(COLOURS)
    for end_index, end in enumerate(COLOURS)
}


def part_one(text: str) -> int:
    """Calculate total distance travelled following the waypoint program.

    Args:
        text: Puzzle input containing a sequence of colour codes from
            ``roygbv``.

    Returns:
        Total distance travelled starting from a red waypoint.
    """
    program = text.strip()
    return sum(map(STEP_DISTANCES.__getitem__, pairwise(START_COLOUR + program)))


def part_two(text: str) -> int:
    """Calculate maximum distance by greedily choosing the furthest colour.

    Args:
        text: Puzzle input containing a sequence of colour codes from
            ``roygbv``.

    Returns:
        Total distance travelled after rearranging instructions greedily.
    """
    program = text.strip()
    distance = 0
    current = START_COLOUR
    for colour in GREEDY_ORDER:
        count = program.count(colour)
        if count:
            # First move transitions to the colour; repeats take full laps.
            distance += STEP_DISTANCES[current, colour] + (count - 1) * CYCLE_LENGTH
            current = colour
    return distance


def main() -> None:
    """Read the puzzle input from stdin and print both part answers."""
    program = sys.stdin.read()
    print(part_one(program))
    print(part_two(program))


if __name__ == "__main__":
    main()
