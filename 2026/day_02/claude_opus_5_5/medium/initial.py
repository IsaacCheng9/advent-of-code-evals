"""Advent of Code 2026 Day 2: Fulminating Farmland."""

import sys

COLOURS = "roygbv"


def part_one(text: str) -> int | str:
    """Sum distances travelled to the next waypoint of each instructed colour.

    Waypoints cycle through six colours, so only the position modulo 6
    matters. The distance to the next waypoint of colour index t from
    index p is (t - p) mod 6, or 6 when that is 0.
    """
    pos = 0
    total = 0
    for ch in text.strip():
        target = COLOURS.index(ch)
        total += (target - pos) % 6 or 6
        pos = target
    return total


def part_two(text: str) -> int | str:
    """Greedily pick the remaining colour that moves the robot furthest.

    From colour index p, staying on the same colour moves 6, then p - 1
    moves 5, and so on, so scan offsets 0, -1, ..., -5 and take the first
    colour with instructions left.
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
    data = open(sys.argv[1] if len(sys.argv) > 1 else "input.txt").read()
    print(part_one(data))
    print(part_two(data))
