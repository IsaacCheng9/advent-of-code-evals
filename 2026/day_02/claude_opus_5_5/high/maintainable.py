"""Advent of Code 2026 Day 2: Fulminating Farmland.

Waypoints repeat in the cycle 'roygbv', and the robot starts on red. Each
instruction names a colour, and the robot moves forward to the next waypoint
of that colour, which is always between 1 and 6 waypoints ahead.
"""

import sys
from collections import Counter
from pathlib import Path

COLOURS = "roygbv"
CYCLE_LENGTH = len(COLOURS)
START_COLOUR = "r"


def parse_program(text: str) -> str:
    """Return the program with surrounding whitespace removed.

    Raises:
        ValueError: If the program contains a character that is not a colour.
    """
    program = text.strip()
    unknown = set(program) - set(COLOURS)
    if unknown:
        raise ValueError(f"Unknown colours in program: {sorted(unknown)}")
    return program


def step_distance(current: str, target: str) -> int:
    """Return how far the robot moves from `current` to the next `target`.

    Moving to the same colour needs a full lap, so the distance is in the
    range 1 to CYCLE_LENGTH, never 0.
    """
    offset = (COLOURS.index(target) - COLOURS.index(current)) % CYCLE_LENGTH
    return offset or CYCLE_LENGTH


def total_distance(program: str) -> int:
    """Return the total distance travelled by following `program` in order."""
    position = START_COLOUR
    total = 0
    for colour in program:
        total += step_distance(position, colour)
        position = colour
    return total


def colours_by_distance(current: str) -> list[str]:
    """Return every colour ordered from furthest to nearest from `current`.

    The furthest colour is `current` itself (a full lap), followed by the
    colours behind it in the cycle, ending with the colour directly ahead.
    """
    start = COLOURS.index(current)
    return [COLOURS[(start - back) % CYCLE_LENGTH] for back in range(CYCLE_LENGTH)]


def greedy_reorder(program: str) -> str:
    """Return `program` rearranged so every step moves as far as possible.

    At each step, use the remaining colour that gives the longest move from
    the robot's current position.
    """
    remaining = Counter(program)
    position = START_COLOUR
    reordered = []
    for _ in range(len(program)):
        position = next(c for c in colours_by_distance(position) if remaining[c])
        remaining[position] -= 1
        reordered.append(position)
    return "".join(reordered)


def part_one(text: str) -> int:
    """Return the distance travelled by the program as written."""
    return total_distance(parse_program(text))


def part_two(text: str) -> int:
    """Return the distance travelled by the greedily reordered program."""
    return total_distance(greedy_reorder(parse_program(text)))


if __name__ == "__main__":
    default_input = Path(__file__).parents[2] / "input.txt"
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_input
    data = input_path.read_text()
    print(part_one(data))
    print(part_two(data))
