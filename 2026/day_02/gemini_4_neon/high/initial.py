"""Advent of Code 2026 Day 2: Fulminating Farmland."""

from pathlib import Path

COLORS = "roygbv"
COLOR_INDEX = {color: idx for idx, color in enumerate(COLORS)}
CYCLE_LEN = len(COLORS)


def part_one(text: str) -> int | str:
    """Compute total distance traveled following the waypoint color program.

    Starts at a red waypoint ('r') and moves forward to the next waypoint of
    each specified color in the repeating 6-color cycle 'roygbv'.

    Args:
        text: Puzzle input containing the sequence of waypoint color codes.

    Returns:
        Total distance traveled across all instructions.
    """
    pos = COLOR_INDEX["r"]
    total = 0
    for ch in text.strip():
        target = COLOR_INDEX[ch]
        total += (target - pos - 1) % CYCLE_LEN + 1
        pos = target
    return total


def part_two(text: str) -> int | str:
    """Compute total distance under the Elves' greedy rearrangement rule.

    At each step, picks the remaining color that maximizes travel distance
    from the current waypoint. Once a color is chosen, all remaining copies of
    that color are used consecutively at maximum distance before selecting the
    next furthest available color.

    Args:
        text: Puzzle input containing the sequence of waypoint color codes.

    Returns:
        Total distance traveled across the rearranged instructions.
    """
    counts = [0] * CYCLE_LEN
    for ch in text.strip():
        counts[COLOR_INDEX[ch]] += 1

    pos = COLOR_INDEX["r"]
    total = 0
    while True:
        for dist in range(CYCLE_LEN, 0, -1):
            target = (pos + dist) % CYCLE_LEN
            if counts[target]:
                total += dist + CYCLE_LEN * (counts[target] - 1)
                counts[target] = 0
                pos = target
                break
        else:
            break
    return total


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
