"""Advent of Code 2026 Day 4: Perilous Pier."""

from pathlib import Path

UNKNOWN_COLOR = "?"
DEFAULT_INPUT_PATH = Path(__file__).resolve().parents[2] / "input.txt"


def _is_valid_period(
    known_positions: list[tuple[int, str]],
    period: int,
) -> bool:
    """Return whether all known barcode positions agree modulo period.

    Each residue class modulo period maps to one slot in the repeating
    instruction sequence, so every known character in the same slot must have
    the same color.

    Args:
        known_positions: Pairs of (index, color) for legible barcode positions.
        period: Candidate instruction sequence length (must be positive).

    Returns:
        True if no two known positions conflict at the same slot modulo period.
    """
    slot_colors: dict[int, str] = {}
    for index, color in known_positions:
        slot = index % period
        existing = slot_colors.get(slot)
        if existing is None:
            slot_colors[slot] = color
        elif existing != color:
            return False
    return True


def min_instructions(barcode: str) -> int:
    """Return the minimum repeating instruction length for a barcode.

    Args:
        barcode: Damaged barcode string containing color codes and '?'.

    Returns:
        Shortest instruction sequence length that reproduces all known
        positions when repeated, or 0 for an empty barcode.
    """
    length = len(barcode)
    if length == 0:
        return 0

    known_positions = [
        (index, color) for index, color in enumerate(barcode) if color != UNKNOWN_COLOR
    ]
    # A period equal to length always succeeds because every index maps to a
    # distinct slot, so only strictly shorter periods need checking.
    for period in range(1, length):
        if _is_valid_period(known_positions, period):
            return period
    return length


def part_one(text: str) -> int:
    """Compute the total minimum instructions required for all barcodes.

    Args:
        text: Puzzle input containing one barcode per line.

    Returns:
        Sum of minimum instruction lengths across all non-empty lines.
    """
    return sum(
        min_instructions(line)
        for raw_line in text.splitlines()
        if (line := raw_line.strip())
    )


def part_two(text: str) -> int:
    """Compute the minimum instructions for the single concatenated barcode.

    Args:
        text: Puzzle input with whitespace splitting a single barcode.

    Returns:
        Minimum instruction length after removing all whitespace.
    """
    return min_instructions("".join(text.split()))


def main(input_path: Path = DEFAULT_INPUT_PATH) -> None:
    """Run Parts 1 and 2 on the puzzle input and print the results.

    Args:
        input_path: Path to the puzzle input file.
    """
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
