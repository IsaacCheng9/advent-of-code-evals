"""Solve Advent of Code 2026 Day 2: Fulminating Farmland."""

from pathlib import Path

COLOURS = "roygbv"
CYCLE_LENGTH = len(COLOURS)
COLOUR_INDEX = {colour: index for index, colour in enumerate(COLOURS)}
# In Part 2, the greedy order drains r, v, b, g, y, o, so the final colour is
# the first colour in o, y, g, b, v, r that appears in the program.
PART_TWO_FINAL_COLOURS = COLOURS[1:] + COLOURS[0]


def part_one(text: str) -> int:
    """Compute the distance travelled by following the program in order.

    Track the robot's position along the infinite repeating six-colour strip
    from index 0 (red). Moving to an index at or before the current index
    advances into the next six-waypoint cycle, so the total distance equals
    ``wraps * 6 + current`` in O(n) time and O(1) extra space.

    Args:
        text: Puzzle input containing the sequence of waypoint colours.

    Returns:
        Total distance travelled after executing all instructions.
    """
    program = text.strip()
    if not program:
        return 0

    wraps = 0
    current = 0
    for colour in program:
        target = COLOUR_INDEX[colour]
        if target <= current:
            wraps += 1
        current = target

    return wraps * CYCLE_LENGTH + current


def part_two(text: str) -> int:
    """Compute the distance travelled after greedily rearranging the program.

    From any colour, repeating it moves the furthest (distance 6) and stepping
    one colour backwards moves next furthest (distances 5, 4, ...). Starting at
    red, the greedy rearrangement therefore groups all copies in the order
    r, v, b, g, y, o. Every step wraps into the next cycle except the single
    step leaving red for the first non-red colour, so a non-empty program of
    length n travels ``(n - 1) * 6 + offset``, where ``offset`` is 1 to 5 for
    the last remaining non-red colour (o to v) or 6 if only red appears.

    Args:
        text: Puzzle input containing the sequence of waypoint colours.

    Returns:
        Total distance travelled after executing the rearranged program.

    Raises:
        ValueError: If a non-empty program contains no valid waypoint colours.
    """
    program = text.strip()
    if not program:
        return 0

    for offset, colour in enumerate(PART_TWO_FINAL_COLOURS, start=1):
        if colour in program:
            return (len(program) - 1) * CYCLE_LENGTH + offset

    raise ValueError("Program contains no valid waypoint colours")


def _find_input_path() -> Path:
    """Locate input.txt beside this script or in a nearby parent directory."""
    for directory in Path(__file__).resolve().parents[:3]:
        candidate = directory / "input.txt"
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("Could not locate input.txt")


if __name__ == "__main__":
    puzzle_input = _find_input_path().read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
