"""Advent of Code 2026 Day 3: Foggy Forest."""

from pathlib import Path

_GRID_TRANS = str.maketrans(".#", "01")


def _build_bitmask(text: str) -> tuple[int, int, int]:
    """Pack the tree grid into a single row-padded integer bitmask.

    Each row is padded to the maximum width `w` and separated by `w` zero
    bits, giving a row stride of `2 * w`. Because every valid square has
    column offsets strictly within `(-w, w)`, the zero padding guarantees
    that horizontal bit shifts never wrap into an adjacent row.

    Args:
        text: Puzzle input containing a grid of '#' (trees) and '.' (ground).

    Returns:
        Tuple of `(mask, max_span, stride)` where `mask` is the packed grid
        bitmask, `max_span` is `min(num_rows, num_cols)` (the strict upper
        bound on `dr + dc`), and `stride` is the bit distance between rows.
    """
    grid = [line.strip() for line in text.splitlines() if line.strip()]
    if not grid:
        return 0, 0, 0

    height = len(grid)
    width = max(len(row) for row in grid)
    stride = 2 * width
    padding = "0" * width
    bits = padding.join(row.ljust(width, ".").translate(_GRID_TRANS) for row in grid)
    return int(bits, 2), min(height, width), stride


def _count_squares(text: str, *, allow_rotated: bool) -> int:
    """Count squares with trees at all four corners using bitmask shifts.

    Each square has a unique top-most (then left-most) vertex A. Its two
    adjacent vertices are uniquely determined by an edge vector `(dr, dc)`
    with `dr >= 0`, `dc > 0`, and `dr + dc < min(height, width)`, together
    with its 90-degree rotation `(dc, -dr)`.

    For each valid `(dr, dc)`:
    1. `pair = mask & (shifted >> dc)` marks every A whose B = A + (dr, dc)
       is also a tree.
    2. `pair & (pair >> (dc * stride - dr))` further requires C = A +
       (dc, -dr) to be in `pair`, which checks both C and D = C + (dr, dc)
       in a single bitwise AND.

    Args:
        text: Puzzle input containing a grid of '#' (trees) and '.' (ground).
        allow_rotated: Whether to include non-axis-aligned squares (`dr > 0`).

    Returns:
        Total number of matching squares formed by four trees.
    """
    mask, max_span, stride = _build_bitmask(text)
    if not mask:
        return 0

    max_dr = max_span if allow_rotated else 1
    count = 0
    for dr in range(max_dr):
        shifted = mask >> (dr * stride)
        for dc in range(1, max_span - dr):
            pair = mask & (shifted >> dc)
            if pair:
                count += (pair & (pair >> (dc * stride - dr))).bit_count()

    return count


def part_one(text: str) -> int:
    """Count grid-aligned squares with trees at all four corners.

    Args:
        text: Puzzle input containing a grid of '#' (trees) and '.' (ground).

    Returns:
        Total number of grid-aligned squares formed by four trees.
    """
    return _count_squares(text, allow_rotated=False)


def part_two(text: str) -> int:
    """Count squares at any rotation with trees at all four corners.

    Args:
        text: Puzzle input containing a grid of '#' (trees) and '.' (ground).

    Returns:
        Total number of squares (at any rotation) formed by four trees.
    """
    return _count_squares(text, allow_rotated=True)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
