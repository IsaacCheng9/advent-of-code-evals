"""Advent of Code 2026 Day 2: Fulminating Farmland."""

import sys
from pathlib import Path

COLOURS = "roygbv"
COLOUR_INDEX = {c: i for i, c in enumerate(COLOURS)}


def part_one(text: str) -> int | str:
    """Return the total distance travelled by the robot.

    The waypoints repeat every six positions, so only the robot's colour
    index matters. Moving to the next waypoint of colour ``t`` from colour
    ``c`` costs ``(t - c) mod 6``, or a full lap of 6 when that is zero.

    Args:
        text: The robot's program as a string of colour letters.

    Returns:
        The total distance travelled.
    """
    position = 0
    total = 0
    for ch in text.strip():
        target = COLOUR_INDEX[ch]
        total += (target - position - 1) % 6 + 1
        position = target
    return total


def part_two(text: str) -> int | str:
    """Return the distance travelled by the greedily rearranged program.

    At each step the robot takes the remaining colour that moves it
    furthest. From colour ``p`` the preference order is ``p`` itself
    (distance 6), then ``p - 1`` (5), down to ``p + 1`` (1), so only the
    per-colour counts matter and each step checks at most six colours.

    Args:
        text: The robot's program as a string of colour letters.

    Returns:
        The total distance travelled.
    """
    counts = [0] * 6
    for ch in text.strip():
        counts[COLOUR_INDEX[ch]] += 1
    position = 0
    total = 0
    for _ in range(sum(counts)):
        for distance in range(6, 0, -1):
            target = (position + distance) % 6
            if counts[target]:
                counts[target] -= 1
                total += distance
                position = target
                break
    return total


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
