import sys


def _count_squares(text: str, *, include_rotated: bool) -> int:
    """Count squares by matching parallel edges across the entire map.

    Args:
        text: Forest map with one row per line.
        include_rotated: Allow edges at any angle to the grid.

    Returns:
        The number of distinct squares with trees at all four corners.
    """
    rows = text.splitlines()
    if len(rows) < 2 or len(rows[0]) < 2:
        return 0

    width = len(rows[0])
    max_span = min(width, len(rows)) - 1

    # Pad rows with empty cells so horizontal shifts cannot wrap between rows.
    stride = width + max_span
    cells = ("." * max_span).join(rows)
    trees = int(cells.replace(".", "0").replace("#", "1"), 2)

    # Choose the unique clockwise edge (dx, dy) with dx > 0 and dy >= 0.
    # The bounding box spans dx + dy grid steps along each axis.
    total = 0
    for dy in range(max_span if include_rotated else 1):
        for dx in range(1, max_span - dy + 1):
            # Rotate (dx, dy) to (-dy, dx) to find the perpendicular sides.
            edge = dy * stride + dx
            perpendicular = dx * stride - dy
            sides = trees & (trees >> perpendicular)
            total += (sides & (sides >> edge)).bit_count()
    return total


def part_one(text: str) -> int:
    """Count grid-aligned squares.

    Args:
        text: Forest map with one row per line.

    Returns:
        The number of grid-aligned squares with trees at all four corners.
    """
    return _count_squares(text, include_rotated=False)


def part_two(text: str) -> int:
    """Count squares at any rotation.

    Args:
        text: Forest map with one row per line.

    Returns:
        The number of squares with trees at all four corners, including
        grid-aligned squares.
    """
    return _count_squares(text, include_rotated=True)


if __name__ == "__main__":
    text = sys.stdin.read()
    print(part_one(text))
    print(part_two(text))
