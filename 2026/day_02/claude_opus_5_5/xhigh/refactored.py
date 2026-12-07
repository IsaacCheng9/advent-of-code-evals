"""Advent of Code 2026 Day 2: Fulminating Farmland."""

import operator
import sys
from pathlib import Path

# Map each colour to its index in the repeating roygbv waypoint cycle.
COLOUR_DIGITS = str.maketrans("roygbv", "012345")

# Order in which the greedy robot visits colours, starting from red.
GREEDY_SWEEP = "rvbgyo"


def part_one(text: str) -> int:
    """Return the total distance travelled by the robot.

    A move from colour index ``p`` to ``t`` costs ``(t - p) mod 6``, or a
    full lap of 6 when ``t == p``. Both cases equal ``t - p + 6 * [t <= p]``.
    The ``t - p`` terms telescope to the final colour's index, so the total
    is that index plus 6 for every move that wraps around (``t <= p``).

    Args:
        text: The robot's program as a string of colour letters.

    Returns:
        The total distance travelled.
    """
    digits = text.strip().translate(COLOUR_DIGITS)
    # Single-digit strings compare like their integer values; pair each
    # digit with its predecessor, starting from red ("0").
    wraps = sum(map(operator.le, digits, "0" + digits))
    return int(digits[-1]) + 6 * wraps


def part_two(text: str) -> int:
    """Return the distance travelled by the greedily rearranged program.

    From colour ``p`` the greedy preference is ``p`` itself (distance 6),
    then ``p - 1`` (5), down to ``p + 1`` (1). The robot therefore uses up
    its current colour before stepping back to the nearest colour that
    still has instructions, and the colours it skips are already empty. It
    sweeps backwards through ``GREEDY_SWEEP`` exactly once, and each
    instruction costs 6 minus the backward step taken before it. Those
    steps sum to the final colour's position in the sweep.

    Args:
        text: The robot's program as a string of colour letters.

    Returns:
        The total distance travelled.
    """
    program = text.strip()
    shortfall = max(map(GREEDY_SWEEP.index, set(program)), default=0)
    return 6 * len(program) - shortfall


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
