"""Advent of Code 2026 Day 2: Fulminating Farmland."""

from pathlib import Path

COLOR_INDEX = {color: idx for idx, color in enumerate("roygbv")}
CYCLE_LEN = len(COLOR_INDEX)


def part_one(text: str) -> int | str:
    """Compute the total distance traveled following the waypoint program.

    Args:
        text: Puzzle input containing the sequence of color waypoints.

    Returns:
        Total distance traveled starting from a red waypoint.
    """
    pos = COLOR_INDEX["r"]
    total = 0
    for ch in text.strip():
        target = COLOR_INDEX[ch]
        total += (target - pos) % CYCLE_LEN or CYCLE_LEN
        pos = target
    return total


def part_two(text: str) -> int | str:
    """Compute the maximum distance traveled by greedily reordering waypoints.

    Args:
        text: Puzzle input containing the sequence of color waypoints.

    Returns:
        Total distance traveled when always picking the furthest remaining
        color waypoint.
    """
    counts = [0] * CYCLE_LEN
    for ch in text.strip():
        counts[COLOR_INDEX[ch]] += 1

    pos = COLOR_INDEX["r"]
    total = 0
    while any(counts):
        for dist in range(CYCLE_LEN, 0, -1):
            target = (pos + dist) % CYCLE_LEN
            if counts[target]:
                total += dist + (counts[target] - 1) * CYCLE_LEN
                counts[target] = 0
                pos = target
                break
    return total


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
