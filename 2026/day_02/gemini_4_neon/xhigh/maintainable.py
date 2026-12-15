"""Advent of Code 2026 Day 2: Fulminating Farmland."""

from collections import Counter
from itertools import pairwise
from pathlib import Path

WAYPOINT_CYCLE = "roygbv"
CYCLE_LENGTH = len(WAYPOINT_CYCLE)
COLOR_TO_POSITION = {color: position for position, color in enumerate(WAYPOINT_CYCLE)}
START_POSITION = COLOR_TO_POSITION["r"]


def _parse_program(text: str) -> tuple[int, ...]:
    """Parse a color program into cyclic waypoint positions.

    Args:
        text: Puzzle input containing the robot's color program.

    Returns:
        Tuple of waypoint positions in WAYPOINT_CYCLE order.

    Raises:
        ValueError: If the program contains any unknown color character.
    """
    program = text.strip()
    if unknown := set(program) - COLOR_TO_POSITION.keys():
        raise ValueError(f"Unknown color(s) in program: {sorted(unknown)}")
    return tuple(COLOR_TO_POSITION[color] for color in program)


def _step_distance(current: int, target: int) -> int:
    """Return the strictly forward distance from current to target.

    Moving to the same color wraps around the entire waypoint cycle.
    """
    offset = (target - current) % CYCLE_LENGTH
    return CYCLE_LENGTH if offset == 0 else offset


def part_one(text: str) -> int:
    """Compute the total distance traveled by the robot along waypoints.

    The waypoints repeat in the six-color cycle 'r', 'o', 'y', 'g', 'b', 'v',
    starting at 'r'. Each instruction advances strictly forward to the next
    waypoint of that color.

    Args:
        text: Puzzle input containing the robot's color program.

    Returns:
        Total distance traveled across all instructions.

    Raises:
        ValueError: If the program contains any unknown color character.
    """
    positions = _parse_program(text)
    path = (START_POSITION, *positions)
    return sum(_step_distance(current, target) for current, target in pairwise(path))


def part_two(text: str) -> int:
    """Compute the total distance after greedily rearranging the program.

    At each decision point, choose the remaining color that moves the robot
    furthest. Once on a color, repeating it gives the maximum possible step
    (CYCLE_LENGTH), so all remaining copies of that color are exhausted
    consecutively.

    Args:
        text: Puzzle input containing the robot's color program.

    Returns:
        Total distance traveled by the rearranged program.

    Raises:
        ValueError: If the program contains any unknown color character.
    """
    remaining = Counter(_parse_program(text))
    current = START_POSITION
    total_distance = 0

    while remaining:
        # Pick the furthest remaining color (cyclic distances never tie).
        first_step, target = max(
            (_step_distance(current, candidate), candidate) for candidate in remaining
        )
        count = remaining.pop(target)
        # Exhaust remaining copies of target; each repeat travels a full cycle.
        total_distance += first_step + (count - 1) * CYCLE_LENGTH
        current = target

    return total_distance


def main() -> None:
    """Run both puzzle parts against the local puzzle input."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
