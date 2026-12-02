"""Advent of Code 2026 Day 2: Fulminating Farmland."""

import sys
from pathlib import Path

COLOURS = "roygbv"


def part_one(text: str) -> int | str:
    """Return the total distance travelled by the robot's program."""
    pos = 0
    total = 0
    for ch in text.strip():
        target = COLOURS.index(ch)
        # Step forward to the next waypoint of this colour (never zero).
        step = (target - pos) % 6 or 6
        total += step
        pos = target
    return total


def part_two(text: str) -> int | str:
    """Return the distance travelled after greedily reordering the program.

    At each step, pick the remaining colour with the longest step: the
    current colour (6), then the one before it (5), and so on backwards
    around the cycle.
    """
    counts = [0] * 6
    for ch in text.strip():
        counts[COLOURS.index(ch)] += 1
    pos = 0
    total = 0
    for _ in range(sum(counts)):
        for back in range(6):
            target = (pos - back) % 6
            if counts[target]:
                counts[target] -= 1
                total += 6 - back
                pos = target
                break
    return total


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parents[2] / "input.txt"
    data = Path(path).read_text()
    print(part_one(data))
    print(part_two(data))
