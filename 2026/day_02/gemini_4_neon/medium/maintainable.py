"""Advent of Code 2026 Day 2: Fulminating Farmland."""

from pathlib import Path

WAYPOINT_COLORS = "roygbv"
START_COLOR = "r"
COLOR_INDEX: dict[str, int] = {
    color: index for index, color in enumerate(WAYPOINT_COLORS)
}
CYCLE_LENGTH = len(WAYPOINT_COLORS)
START_INDEX = COLOR_INDEX[START_COLOR]


def _parse_waypoints(text: str) -> list[int]:
    """Parse a waypoint program into cyclic color indices.

    Args:
        text: Raw puzzle input containing waypoint color characters.

    Returns:
        List of color indices in the order they appear in the program.

    Raises:
        ValueError: If the input contains an unrecognized waypoint color.
    """
    program = text.strip()
    waypoints: list[int] = []
    for char in program:
        index = COLOR_INDEX.get(char)
        if index is None:
            raise ValueError(f"Unknown waypoint color: {char!r}")
        waypoints.append(index)
    return waypoints


def _step_distance(current: int, target: int) -> int:
    """Return the forward distance from current to the next target color.

    Args:
        current: Index of the robot's current waypoint color.
        target: Index of the destination waypoint color.

    Returns:
        Positive forward distance in the range 1..CYCLE_LENGTH.
    """
    delta = (target - current) % CYCLE_LENGTH
    return delta if delta > 0 else CYCLE_LENGTH


def _furthest_available(current: int, counts: list[int]) -> tuple[int, int] | None:
    """Find the remaining color furthest ahead of the current waypoint.

    Args:
        current: Index of the robot's current waypoint color.
        counts: Remaining instruction count for each color index.

    Returns:
        Tuple of (target_index, distance) for the furthest remaining color,
        or None if no instructions remain.
    """
    for distance in range(CYCLE_LENGTH, 0, -1):
        target = (current + distance) % CYCLE_LENGTH
        if counts[target] > 0:
            return target, distance
    return None


def part_one(text: str) -> int:
    """Compute the total distance traveled following the waypoint program.

    Args:
        text: Puzzle input containing the sequence of color waypoints.

    Returns:
        Total distance traveled starting from a red waypoint.
    """
    current = START_INDEX
    total = 0
    for target in _parse_waypoints(text):
        total += _step_distance(current, target)
        current = target
    return total


def part_two(text: str) -> int:
    """Compute the total distance under the greedy furthest-color ordering.

    Args:
        text: Puzzle input containing the sequence of color waypoints.

    Returns:
        Total distance traveled when always picking the furthest remaining
        color waypoint, starting from a red waypoint.
    """
    counts = [0] * CYCLE_LENGTH
    for color_index in _parse_waypoints(text):
        counts[color_index] += 1

    current = START_INDEX
    total = 0
    while (choice := _furthest_available(current, counts)) is not None:
        target, first_step = choice
        # Repeating the current color yields the maximum step (CYCLE_LENGTH),
        # so the greedy rule exhausts all remaining copies of target in a row.
        total += first_step + (counts[target] - 1) * CYCLE_LENGTH
        counts[target] = 0
        current = target
    return total


def main() -> None:
    """Run both parts against the Day 2 puzzle input."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
