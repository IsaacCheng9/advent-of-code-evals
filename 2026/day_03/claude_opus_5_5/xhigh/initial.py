"""Advent of Code 2026 Day 3: Foggy Forest."""

import sys


def _row_masks(text: str) -> list[int]:
    """Encode each row as an int with bit c set where column c is a tree."""
    masks = []
    for line in text.strip().splitlines():
        mask = 0
        for col, char in enumerate(line.strip()):
            if char == "#":
                mask |= 1 << col
        masks.append(mask)
    return masks


def part_one(text: str) -> int:
    """Count grid-aligned squares whose four corners are all trees.

    For each side length d, pairs[r] has bit c set when row r has trees at
    both c and c + d. A square of side d with top-left (r, c) exists exactly
    when bit c is set in both pairs[r] and pairs[r + d].
    """
    masks = _row_masks(text)
    total = 0
    for d in range(1, len(masks)):
        pairs = [mask & (mask >> d) for mask in masks]
        for r in range(len(masks) - d):
            total += (pairs[r] & pairs[r + d]).bit_count()
    return total


def part_two(text: str) -> int:
    """Count squares at any rotation whose four corners are all trees.

    Every square has exactly one side vector (dr, dc) with dc >= 1 and
    dr >= 0 when its sides are walked in a fixed rotational order, so each
    square is counted once by its corner (r, c) and that vector. The other
    corners are (r + dr, c + dc), (r + dr + dc, c + dc - dr), and
    (r + dc, c - dr). Shifting each row mask so the needed column lines up
    with bit c lets one AND test every anchor column of row r at once.
    """
    masks = _row_masks(text)
    height = len(masks)
    total = 0
    for dc in range(1, height):
        for dr in range(height - dc):
            span = dr + dc
            for r in range(height - span):
                a = masks[r]
                b = masks[r + dr] >> dc
                d = masks[r + dc] << dr
                c = masks[r + span]
                c = c >> (dc - dr) if dc >= dr else c << (dr - dc)
                total += (a & b & c & d).bit_count()
    return total


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
