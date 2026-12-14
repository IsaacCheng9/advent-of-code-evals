from pathlib import Path

TREE_BITS = str.maketrans(".#", "01")


def part_one(text: str) -> int:
    """Count grid-aligned squares with a tree at every corner."""
    rows = [int(line.translate(TREE_BITS), 2) for line in text.splitlines()]
    total = 0
    for bottom, row in enumerate(rows):
        for top in range(bottom):
            side = bottom - top
            common = rows[top] & row
            total += (common & (common >> side)).bit_count()
    return total


def part_two(text: str) -> int:
    """Count squares at every rotation with a tree at every corner."""
    rows = text.splitlines()
    if not rows:
        return 0

    # Pack the top-left cell into the highest bit. Pad each row so a shift
    # of up to width - 1 columns cannot wrap into the next row.
    width = len(rows[0])
    stride = 2 * width - 1
    padding = "0" * (width - 1)
    trees = int(padding.join(rows).translate(TREE_BITS), 2)

    # Choose the unique side pointing right and level or downhill. Its
    # clockwise rotation is (-dy, dx), so the bounding box spans dx + dy.
    limit = min(width, len(rows))
    total = 0
    for dx in range(1, limit):
        for dy in range(limit - dx):
            edge = dy * stride + dx
            perpendicular = dx * stride - dy
            # Match the endpoints of every parallel side in one shift,
            # then pair opposite sides to count each square once.
            sides = trees & (trees >> edge)
            total += (sides & (sides >> perpendicular)).bit_count()
    return total


if __name__ == "__main__":
    text = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
