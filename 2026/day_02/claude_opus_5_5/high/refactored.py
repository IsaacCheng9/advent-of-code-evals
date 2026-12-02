"""Advent of Code 2026 Day 2: Fulminating Farmland."""

import sys
from pathlib import Path

COLOURS = "roygbv"
CYCLE = len(COLOURS)
INDEX = {colour: i for i, colour in enumerate(COLOURS)}


def step(start: int, target: int) -> int:
    """Return the distance from waypoint `start` to the next `target` one.

    The robot always moves forward, so a same-colour target costs a full
    cycle rather than zero.
    """
    return (target - start - 1) % CYCLE + 1


def part_one(text: str) -> int:
    """Return the total distance travelled by the robot's program."""
    total = 0
    pos = 0
    for colour in text.strip():
        target = INDEX[colour]
        total += step(pos, target)
        pos = target
    return total


def part_two(text: str) -> int:
    """Return the distance travelled after greedily reordering the program.

    The best move is always to the current colour (a full cycle), then the
    colour just behind it, and so on. Staying on the current colour never
    changes position, so once the greedy rule moves the robot to a colour it
    uses up every remaining instruction of that colour before leaving. Each
    colour is therefore entered exactly once, which lets us process colours
    in bulk rather than one instruction at a time.
    """
    program = text.strip()
    counts = [program.count(colour) for colour in COLOURS]
    total = 0
    pos = 0
    while any(counts):
        # Search backwards from the current colour for the farthest move.
        target = next(
            (pos - back) % CYCLE
            for back in range(CYCLE)
            if counts[(pos - back) % CYCLE]
        )
        # One move onto the colour, then the rest loop a full cycle each.
        total += step(pos, target) + CYCLE * (counts[target] - 1)
        counts[target] = 0
        pos = target
    return total


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).parents[2] / "input.txt"
    )
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
