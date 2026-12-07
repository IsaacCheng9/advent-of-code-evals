"""Advent of Code 2026 Day 2: Fulminating Farmland."""

from pathlib import Path

COLORS = "roygbv"
COLOR_INDEX = {color: idx for idx, color in enumerate(COLORS)}
CYCLE_LEN = len(COLORS)
# Reverse visit order ends on the earliest present color in this sequence,
# whose 1-based position is its forward distance from red (1..6).
LAST_COLOR_ORDER = "oygbvr"


def part_one(text: str) -> int:
    """Compute the total distance traveled following the waypoint program.

    Args:
        text: Puzzle input containing the sequence of color waypoints.

    Returns:
        Total distance traveled starting from a red waypoint.
    """
    program = text.strip()
    if not program:
        return 0

    # Each step from pos to target moves (target - pos), plus one full cycle
    # whenever target <= pos. Across the whole program, the (target - pos)
    # terms telescope to the final position minus the starting position (0).
    pos = COLOR_INDEX["r"]
    wraps = 0
    for color in program:
        target = COLOR_INDEX[color]
        if target <= pos:
            wraps += 1
        pos = target
    return pos + wraps * CYCLE_LEN


def part_two(text: str) -> int:
    """Compute the maximum distance traveled by greedily reordering waypoints.

    Args:
        text: Puzzle input containing the sequence of color waypoints.

    Returns:
        Total distance traveled when always picking the furthest remaining
        color waypoint.
    """
    program = text.strip()
    if not program:
        return 0

    # Starting at red, greedily picking the furthest remaining waypoint always
    # exhausts colors in reverse cyclic order (r, v, b, g, y, o). Every step
    # except the first move off red wraps around the cycle, so the distance
    # telescopes to (len - 1) full cycles plus the final color's offset from r
    # (or CYCLE_LEN if only red waypoints exist).
    final_offset = next(
        offset
        for offset, color in enumerate(LAST_COLOR_ORDER, start=1)
        if color in program
    )
    return (len(program) - 1) * CYCLE_LEN + final_offset


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
