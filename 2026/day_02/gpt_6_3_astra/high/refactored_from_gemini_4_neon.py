"""Solve Advent of Code 2026 Day 2, Fulminating Farmland."""

from pathlib import Path

COLOURS = "roygbv"
CYCLE = len(COLOURS)
OFFSETS = {colour: index for index, colour in enumerate(COLOURS)}


def part_one(text: str) -> int:
    """Return the distance travelled from red in the given instruction order."""
    cycles = 0
    position = 0
    for colour in text.strip():
        target = OFFSETS[colour]
        # Count a crossing of red even when the same colour repeats.
        if target <= position:
            cycles += 1
        position = target
    return cycles * CYCLE + position


def part_two(text: str) -> int:
    """Return the distance travelled by taking the furthest available colour."""
    program = text.strip()
    # Use all reds first, then exhaust each other colour in reverse order.
    # Only the first non-red move avoids crossing red. The last move ends
    # at the earliest non-red colour present in the forward cycle.
    for offset, colour in enumerate(COLOURS[1:], start=1):
        if colour in program:
            return (len(program) - 1) * CYCLE + offset
    return len(program) * CYCLE


if __name__ == "__main__":
    puzzle_input = Path(__file__).with_name("input.txt").read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
