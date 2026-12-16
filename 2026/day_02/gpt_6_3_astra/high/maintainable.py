"""Solve Advent of Code 2026 Day 2, Fulminating Farmland."""

import sys
from collections import Counter

COLOURS = "roygbv"


def part_one(text: str) -> int:
    """Return the distance travelled from red in the given instruction order."""
    distance = 0
    current = 0
    for colour in text.strip():
        target = COLOURS.index(colour)
        step = target - current
        if step <= 0:
            # Reach the next occurrence, even when the colour is unchanged.
            step += len(COLOURS)
        distance += step
        current = target
    return distance


def part_two(text: str) -> int:
    """Return the distance travelled by taking the longest available move."""
    counts = Counter(text.strip())

    # Use every repeat for a full lap. The next longest move goes to the
    # first remaining colour backwards around the cycle, starting from red.
    greedy_order = (COLOURS[0], *reversed(COLOURS[1:]))
    program = "".join(colour * counts[colour] for colour in greedy_order)
    return part_one(program)


if __name__ == "__main__":
    program = sys.stdin.read()
    print(part_one(program))
    print(part_two(program))
