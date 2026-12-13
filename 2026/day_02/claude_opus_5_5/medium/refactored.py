"""Advent of Code 2026 Day 2: Fulminating Farmland."""

import sys
from collections import Counter

COLOURS = "roygbv"
CYCLE = len(COLOURS)
INDEX = {colour: i for i, colour in enumerate(COLOURS)}


def part_one(text: str) -> int:
    """Sum distances travelled to the next waypoint of each instructed colour.

    Only the position modulo 6 matters, so moving from colour index p to t
    costs (t - p) mod 6, or a full cycle of 6 when the colours match.
    """
    pos = 0
    total = 0
    for target in map(INDEX.__getitem__, text.strip()):
        total += (target - pos) % CYCLE or CYCLE
        pos = target
    return total


def part_two(text: str) -> int:
    """Always take the remaining instruction that moves the robot furthest.

    Staying on the current colour moves a full 6, the colour one behind
    moves 5, and so on. Once the robot is on a colour it therefore spends
    every remaining instruction of that colour before leaving, so each
    colour is visited at most once and the walk takes at most six hops
    after counting the program.
    """
    letters = Counter(text.strip())
    counts = [letters[colour] for colour in COLOURS]
    remaining = sum(counts)
    pos = 0
    total = 0
    while remaining:
        # Spend every instruction for the current colour at 6 apiece.
        total += CYCLE * counts[pos]
        remaining -= counts[pos]
        counts[pos] = 0
        if not remaining:
            break
        # Hop backwards to the nearest colour that still has instructions.
        back = next(b for b in range(1, CYCLE) if counts[(pos - b) % CYCLE])
        pos = (pos - back) % CYCLE
        total += CYCLE - back
        counts[pos] -= 1
        remaining -= 1
    return total


if __name__ == "__main__":
    with open(sys.argv[1] if len(sys.argv) > 1 else "input.txt") as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
