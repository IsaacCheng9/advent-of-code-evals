"""Advent of Code 2026 Day 2: Fulminating Farmland."""

from collections import Counter
from pathlib import Path

COLORS = "roygbv"
COLOR_INDEX = {color: index for index, color in enumerate(COLORS)}
CYCLE_LENGTH = len(COLORS)
GREEDY_ORDER = COLORS[0] + COLORS[:0:-1]


def _step_distance(position: int, target: int) -> int:
    """Return the forward step distance from position to target in the cycle."""
    return (target - position) % CYCLE_LENGTH or CYCLE_LENGTH


def part_one(text: str) -> int:
    """Compute the total distance traveled by the robot along waypoints.

    The waypoints repeat in the six-color cycle `r`, `o`, `y`, `g`, `b`, `v`,
    starting at `r`. Each instruction advances strictly forward to the very
    next waypoint of that color.

    Args:
        text: Puzzle input containing the robot's color program.

    Returns:
        Total distance traveled across all instructions.
    """
    program = text.strip()
    position = COLOR_INDEX["r"]
    total_distance = 0

    for color in program:
        target = COLOR_INDEX[color]
        total_distance += _step_distance(position, target)
        position = target

    return total_distance


def part_two(text: str) -> int:
    """Compute the total distance after greedily rearranging the program.

    Starting at `r`, always choosing the remaining color that moves the robot
    furthest exhausts each present color in reverse cyclic order from `r`
    (`r`, `v`, `b`, `g`, `y`, `o`).

    Args:
        text: Puzzle input containing the robot's color program.

    Returns:
        Total distance traveled by the rearranged program.
    """
    program = text.strip()
    counts = Counter(program)
    if unknown := set(counts) - COLOR_INDEX.keys():
        raise ValueError(f"Unknown color(s) in program: {sorted(unknown)}")

    position = COLOR_INDEX["r"]
    total_distance = 0

    for color in GREEDY_ORDER:
        count = counts[color]
        if not count:
            continue
        target = COLOR_INDEX[color]
        first_step = _step_distance(position, target)
        total_distance += first_step + (count - 1) * CYCLE_LENGTH
        position = target

    return total_distance


def main() -> None:
    """Run solutions against the local puzzle input."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
