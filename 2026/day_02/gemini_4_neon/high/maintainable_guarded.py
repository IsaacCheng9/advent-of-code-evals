"""Advent of Code 2026 Day 2: Fulminating Farmland."""

from pathlib import Path

WAYPOINT_COLORS = "roygbv"
START_COLOR = "r"
CYCLE_LENGTH = len(WAYPOINT_COLORS)


def _build_step_distances(colors: str) -> dict[str, dict[str, int]]:
    """Build a lookup table of forward step distances between waypoint colors.

    Moving from a color to the same color requires a full cycle of
    len(colors) steps rather than zero.

    Args:
        colors: Ordered waypoint colors forming one repeating cycle.

    Returns:
        Nested mapping where table[current][target] is the forward distance
        in 1..len(colors) from current to target.
    """
    cycle_len = len(colors)
    return {
        current: {
            target: (target_idx - current_idx) % cycle_len or cycle_len
            for target_idx, target in enumerate(colors)
        }
        for current_idx, current in enumerate(colors)
    }


STEP_DISTANCES = _build_step_distances(WAYPOINT_COLORS)


def _count_waypoints(program: str) -> dict[str, int]:
    """Count occurrences of each waypoint color present in the program.

    Args:
        program: Sequence of waypoint color codes with whitespace stripped.

    Returns:
        Mapping from each present color code to its positive count.

    Raises:
        ValueError: If the program contains any unknown color code.
    """
    counts = {
        color: count for color in WAYPOINT_COLORS if (count := program.count(color)) > 0
    }
    if sum(counts.values()) != len(program):
        unknown = sorted(set(program) - set(WAYPOINT_COLORS))
        raise ValueError(f"Unknown waypoint color(s): {', '.join(unknown)}")
    return counts


def part_one(text: str) -> int:
    """Compute total distance traveled following the waypoint color program.

    Starts at a red waypoint ('r') and moves forward to the next waypoint of
    each specified color in the repeating 6-color cycle 'roygbv'.

    Args:
        text: Puzzle input containing the sequence of waypoint color codes.

    Returns:
        Total distance traveled across all instructions.
    """
    current = START_COLOR
    total = 0
    for target in text.strip():
        total += STEP_DISTANCES[current][target]
        current = target
    return total


def part_two(text: str) -> int:
    """Compute total distance under the Elves' greedy rearrangement rule.

    At each step, picks the remaining color with the largest forward distance
    from the current waypoint. Once the robot moves to that color, every
    remaining copy of it travels a full cycle (the maximum possible distance),
    so all copies of the chosen color are consumed immediately.

    Args:
        text: Puzzle input containing the sequence of waypoint color codes.

    Returns:
        Total distance traveled across the rearranged instructions.
    """
    remaining = _count_waypoints(text.strip())
    current = START_COLOR
    total = 0
    while remaining:
        distances = STEP_DISTANCES[current]
        target = max(remaining, key=lambda color: distances[color])
        count = remaining.pop(target)
        # Travel to target once, then exhaust remaining copies at full cycle
        # distance.
        total += distances[target] + CYCLE_LENGTH * (count - 1)
        current = target
    return total


def main() -> None:
    """Run both puzzle parts against the adjacent input.txt file."""
    input_path = Path(__file__).resolve().parent / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
