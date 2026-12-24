"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict
from pathlib import Path

# All 8 rigid symmetries (rotations and reflections) of the square grid, stored
# as 2x2 matrix entries (rx, cx, ry, cy) mapping (row, col) to
# (rx * row + cx * col, ry * row + cy * col).
DIHEDRAL_TRANSFORMS: tuple[tuple[int, int, int, int], ...] = (
    (1, 0, 0, 1),
    (0, -1, 1, 0),
    (-1, 0, 0, -1),
    (0, 1, -1, 0),
    (1, 0, 0, -1),
    (-1, 0, 0, 1),
    (0, 1, 1, 0),
    (0, -1, -1, 0),
)

PART_TWO_ANCHORS: tuple[tuple[int, tuple[int, int]], ...] = (
    (1, (47, 30)),
    (2, (29, 59)),
    (3, (56, 35)),
)
PART_TWO_TARGET = 2026


def parse_graph(text: str) -> dict[int, set[int]]:
    """Parse undirected wire connections into an adjacency mapping.

    Args:
        text: Puzzle input with lines formatted as 'id-n1,n2,...'.

    Returns:
        Mapping from each light ID to its set of orthogonally adjacent light
        IDs.
    """
    adjacency: dict[int, set[int]] = defaultdict(set)
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        left, right = line.split("-", maxsplit=1)
        node = int(left)
        neighbors = adjacency[node]
        for neighbor_str in right.split(","):
            neighbor = int(neighbor_str)
            neighbors.add(neighbor)
            adjacency[neighbor].add(node)
    return dict(adjacency)


def _common_neighbor(
    adjacency: dict[int, set[int]], a: int, b: int, exclude: int
) -> int:
    """Return the common neighbor of a and b other than exclude."""
    neighbors_b = adjacency[b]
    for node in adjacency[a]:
        if node != exclude and node in neighbors_b:
            return node
    raise ValueError(f"No common neighbor for {a} and {b} excluding {exclude}.")


def _other_neighbor(
    adjacency: dict[int, set[int]], node: int, known_a: int, known_b: int
) -> int:
    """Return the neighbor of node distinct from known_a and known_b."""
    for neighbor in adjacency[node]:
        if neighbor != known_a and neighbor != known_b:
            return neighbor
    raise ValueError(f"No neighbor of {node} distinct from {known_a} and {known_b}.")


def reconstruct_grid(adjacency: dict[int, set[int]]) -> list[list[int]]:
    """Reconstruct a 2D grid layout from its orthogonal adjacency graph.

    Starts from the lowest-ID corner (degree 2) and builds the grid row by row
    in O(V) time: each interior cell (r, c) is the unique common neighbor of
    (r - 1, c) and (r, c - 1) other than (r - 1, c - 1).

    Args:
        adjacency: Mapping from each light ID to its orthogonal neighbors.

    Returns:
        2D list of light IDs arranged in canonical (row, col) order.

    Raises:
        ValueError: If the adjacency mapping does not form a valid grid.
    """
    if not adjacency:
        raise ValueError("Input graph is empty.")
    if len(adjacency) == 1:
        return [[next(iter(adjacency))]]

    corners = [node for node, nbrs in adjacency.items() if len(nbrs) == 2]
    if len(corners) != 4:
        raise ValueError(f"Expected 4 grid corners, found {len(corners)}.")

    start = min(corners)
    n1, n2 = sorted(adjacency[start])
    row0 = [start, n1]
    row1 = [n2, _common_neighbor(adjacency, n1, n2, exclude=start)]

    # Trace the top two rows simultaneously until the top-right corner.
    while len(adjacency[row0[-1]]) == 3:
        top_next = _other_neighbor(adjacency, row0[-1], row0[-2], row1[-1])
        below_next = _common_neighbor(adjacency, top_next, row1[-1], exclude=row0[-1])
        row0.append(top_next)
        row1.append(below_next)

    if len(adjacency[row0[-1]]) != 2:
        raise ValueError(f"Expected corner at top-right, got light {row0[-1]}.")

    width = len(row0)
    rows = [row0, row1]

    # Build each remaining row from the left boundary across to the right edge.
    while len(adjacency[rows[-1][0]]) == 3:
        prev_row = rows[-1]
        left_next = _other_neighbor(adjacency, prev_row[0], rows[-2][0], prev_row[1])
        curr_row = [left_next]
        for col in range(1, width):
            curr_row.append(
                _common_neighbor(
                    adjacency,
                    prev_row[col],
                    curr_row[col - 1],
                    exclude=prev_row[col - 1],
                )
            )
        rows.append(curr_row)

    if len(adjacency[rows[-1][0]]) != 2:
        raise ValueError(f"Expected corner at bottom-left, got light {rows[-1][0]}.")

    placed = {light_id for row in rows for light_id in row}
    if len(placed) != len(adjacency) or len(rows) * width != len(adjacency):
        raise ValueError(
            f"Reconstructed {len(placed)} unique lights out of {len(adjacency)}."
        )
    return rows


def _find_positions(
    grid: list[list[int]], targets: set[int]
) -> dict[int, tuple[int, int]]:
    """Locate the (row, col) coordinates of the requested light IDs."""
    positions: dict[int, tuple[int, int]] = {}
    for row_idx, row in enumerate(grid):
        for col_idx, light_id in enumerate(row):
            if light_id in targets:
                positions[light_id] = (row_idx, col_idx)
                if len(positions) == len(targets):
                    return positions
    missing = sorted(targets - positions.keys())
    raise ValueError(f"Light IDs not found in grid: {missing}.")


def _find_orientation(
    positions: dict[int, tuple[int, int]],
    anchors: tuple[tuple[int, tuple[int, int]], ...],
) -> tuple[int, int, int, int, int, int]:
    """Find the unique dihedral isometry aligning all anchor lights."""
    if not anchors:
        raise ValueError("At least one anchor is required.")

    anchor_pairs = [(positions[light_id], target_xy) for light_id, target_xy in anchors]
    (r0, c0), (x0, y0) = anchor_pairs[0]
    remaining = anchor_pairs[1:]

    matches: list[tuple[int, int, int, int, int, int]] = []
    for rx, cx, ry, cy in DIHEDRAL_TRANSFORMS:
        tx = x0 - (rx * r0 + cx * c0)
        ty = y0 - (ry * r0 + cy * c0)
        if all(
            (rx * r + cx * col + tx, ry * r + cy * col + ty) == target_xy
            for (r, col), target_xy in remaining
        ):
            matches.append((rx, cx, ry, cy, tx, ty))

    if len(matches) != 1:
        raise ValueError(
            f"Expected unique orientation matching anchors, found {len(matches)}."
        )
    return matches[0]


def locate_light(
    text: str,
    anchors: tuple[tuple[int, tuple[int, int]], ...],
    target_id: int,
) -> str:
    """Orient the grid from anchor coordinates and locate a target light.

    Args:
        text: Puzzle input describing wire connections.
        anchors: Sequence of (light_id, (x, y)) pairs fixing grid orientation.
        target_id: Light ID whose oriented coordinates should be returned.

    Returns:
        Oriented coordinates formatted as 'x,y'.

    Raises:
        ValueError: If the grid is invalid, any requested light is missing, or
            anchors do not uniquely determine a rigid grid isometry.
    """
    grid = reconstruct_grid(parse_graph(text))
    needed = {target_id, *(light_id for light_id, _ in anchors)}
    positions = _find_positions(grid, needed)
    rx, cx, ry, cy, tx, ty = _find_orientation(positions, anchors)
    tr, tc = positions[target_id]
    return f"{rx * tr + cx * tc + tx},{ry * tr + cy * tc + ty}"


def part_one(text: str) -> int:
    """Find the ID of the light in the exact center of the square grid.

    Args:
        text: Puzzle input describing wire connections.

    Returns:
        The ID of the center light.

    Raises:
        ValueError: If the grid does not have odd dimensions.
    """
    grid = reconstruct_grid(parse_graph(text))
    height = len(grid)
    width = len(grid[0])
    if height % 2 == 0 or width % 2 == 0:
        raise ValueError(f"Grid of size {height}x{width} has no unique center.")
    return grid[height // 2][width // 2]


def part_two(text: str) -> str:
    """Find the oriented coordinates of light 2026.

    Args:
        text: Puzzle input describing wire connections.

    Returns:
        The coordinates of light 2026 formatted as 'x,y'.
    """
    return locate_light(text, PART_TWO_ANCHORS, PART_TWO_TARGET)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
