"""Solve Advent of Code 2026 Day 2: Fulminating Farmland."""

from pathlib import Path

COLOURS = "roygbv"
CYCLE = len(COLOURS)
POSITIONS = {colour: index for index, colour in enumerate(COLOURS)}


def part_one(text: str) -> int:
    """Return the distance travelled from red in the given order."""
    cycles = 0
    current = 0
    for colour in text.strip():
        target = POSITIONS[colour]
        # Enter the next cycle even on a tie, as each move must go forward.
        if target <= current:
            cycles += 1
        current = target
    return cycles * CYCLE + current


def part_two(text: str) -> int:
    """Return the distance travelled when always taking the furthest move."""
    program = text.strip()
    # Exhaust each colour in reverse order from red (r, v, b, g, y, o).
    # Every move reaches the next cycle except the first move away from red.
    # The first non-red colour in forward order is therefore the final stop.
    for position, colour in enumerate(COLOURS[1:], start=1):
        if colour in program:
            return (len(program) - 1) * CYCLE + position
    return len(program) * CYCLE


if __name__ == "__main__":
    puzzle_input = Path(__file__).with_name("input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
