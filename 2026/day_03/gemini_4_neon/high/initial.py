"""Advent of Code 2026 Day 3: Foggy Forest."""

from pathlib import Path

_TREE_TO_BIT = str.maketrans("#.", "10")


def _parse_row_masks(text: str) -> tuple[list[int], int]:
    """Parse grid lines into per-row bitmasks and grid width.

    Args:
        text: Raw puzzle input containing '#' trees and '.' ground.

    Returns:
        A tuple of (row_masks, width) where each bitmask represents trees in
        the corresponding row aligned to the same width.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return [], 0
    width = max(len(line) for line in lines)
    masks = [int(line.ljust(width, ".").translate(_TREE_TO_BIT), 2) for line in lines]
    return masks, width


def part_one(text: str) -> int:
    """Count grid-aligned squares formed by four trees at their corners.

    Args:
        text: Raw puzzle input grid.

    Returns:
        The total number of axis-aligned squares with '#' at all four corners.
    """
    masks, width = _parse_row_masks(text)
    height = len(masks)
    max_side = min(height, width) - 1
    total = 0

    for side in range(1, max_side + 1):
        for row in range(height - side):
            vertical_pairs = masks[row] & masks[row + side]
            if vertical_pairs:
                total += (vertical_pairs & (vertical_pairs >> side)).bit_count()

    return total


def part_two(text: str) -> int:
    """Count squares at any rotation formed by four trees at their corners.

    Each lattice square has a unique canonical orientation with edge vector
    (a, b) where a > 0 and b >= 0. Anchoring at the rightmost column c gives
    four corners at (r, c - b), (r + a, c), (r + b, c - a - b), and
    (r + a + b, c - a) within an (a + b + 1) x (a + b + 1) bounding box.

    Args:
        text: Raw puzzle input grid.

    Returns:
        The total number of squares (axis-aligned or rotated) with '#' at all
        four corners.
    """
    masks, width = _parse_row_masks(text)
    height = len(masks)
    max_span = min(height, width) - 1
    total = 0

    for a in range(1, max_span + 1):
        for b in range(max_span - a + 1):
            span = a + b
            for row in range(height - span):
                right_pair = masks[row + a] & (masks[row] >> b)
                if right_pair:
                    left_pair = (masks[row + span] >> a) & (masks[row + b] >> span)
                    total += (right_pair & left_pair).bit_count()

    return total


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
