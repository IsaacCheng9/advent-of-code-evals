"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict
from pathlib import Path

# Orthogonal 2x2 matrices of the dihedral group D4: 4 rotations, 4 reflections.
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
        text: Puzzle input containing lines formatted as 'id-n1,n2,...'.

    Returns:
        Mapping from each light ID to the set of orthogonally adjacent light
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
        for neighbor_text in right.split(","):
            neighbor = int(neighbor_text)
            neighbors.add(neighbor)
            adjacency[neighbor].add(node)
    return dict(adjacency)


def _common_neighbor(
    adjacency: dict[int, set[int]],
    above: int,
    left: int,
    diag: int,
) -> int:
    """Return the unique shared neighbor of above and left other than diag.

    In a grid graph, (r - 1, c) and (r, c - 1) share exactly two neighbors:
    (r - 1, c - 1) and (r, c). Inspecting the at-most-4 neighbors of above
    finds (r, c) in O(1) time without allocating intermediate sets.

    Args:
        adjacency: Mapping from each light ID to its orthogonal neighbors.
        above: Light ID at (r - 1, c).
        left: Light ID at (r, c - 1).
        diag: Already-placed light ID at (r - 1, c - 1).

    Returns:
        Light ID at (r, c).

    Raises:
        ValueError: If there is not a unique matching neighbor.
    """
    left_neighbors = adjacency[left]
    match: int | None = None
    for candidate in adjacency[above]:
        if candidate != diag and candidate in left_neighbors:
            if match is not None:
                raise ValueError(f"Ambiguous common neighbor for {above} and {left}.")
            match = candidate
    if match is None:
        raise ValueError(f"Missing common neighbor for {above} and {left}.")
    return match


def _next_edge_neighbor(
    adjacency: dict[int, set[int]],
    node: int,
    known_a: int,
    known_b: int,
) -> int | None:
    """Return the next light along a grid edge, or None at a corner.

    Args:
        adjacency: Mapping from each light ID to its orthogonal neighbors.
        node: Current boundary light with two neighbors already placed.
        known_a: First already-placed neighbor of node.
        known_b: Second already-placed neighbor of node.

    Returns:
        The unique remaining neighbor along the edge, or None if node has
        degree 2 (a corner).

    Raises:
        ValueError: If node has more than one unplaced neighbor.
    """
    match: int | None = None
    for candidate in adjacency[node]:
        if candidate != known_a and candidate != known_b:
            if match is not None:
                raise ValueError(f"Ambiguous edge continuation from {node}.")
            match = candidate
    return match


def unfold_grid(adjacency: dict[int, set[int]]) -> list[list[int]]:
    """Unfold a grid graph into a 2D row-major list of light IDs.

    Places an arbitrary corner (degree 2) at (0, 0), walks the first two rows
    across to the top-right corner, then fills each remaining row downward in
    O(V) time using only local neighbor checks.

    Args:
        adjacency: Mapping from each light ID to its orthogonal neighbors.

    Returns:
        Row-major grid where grid[row][col] is the light ID at (row, col).

    Raises:
        ValueError: If the adjacency mapping does not form a valid grid.
    """
    total_nodes = len(adjacency)
    if total_nodes == 0:
        raise ValueError("Input graph is empty.")
    if total_nodes == 1:
        return [[next(iter(adjacency))]]

    start = next(
        (node for node, nbrs in adjacency.items() if len(nbrs) == 2),
        None,
    )
    if start is None:
        raise ValueError("No corner light (degree 2) found in graph.")

    n1, n2 = adjacency[start]
    row0 = [start, n1]
    row1 = [n2, _common_neighbor(adjacency, n1, n2, start)]

    # Extend rows 0 and 1 rightward until the top-right corner.
    while True:
        cur_top = row0[-1]
        below = row1[-1]
        next_top = _next_edge_neighbor(adjacency, cur_top, row0[-2], below)
        if next_top is None:
            break
        if (len(row0) + 1) * 2 > total_nodes:
            raise ValueError("Top edge exceeded total light count.")
        row0.append(next_top)
        row1.append(_common_neighbor(adjacency, next_top, below, cur_top))

    width = len(row0)
    rows = [row0, row1]

    # Build remaining rows downward from the left edge.
    while True:
        prev_row = rows[-1]
        cur_left = prev_row[0]
        next_left = _next_edge_neighbor(adjacency, cur_left, rows[-2][0], prev_row[1])
        if next_left is None:
            break
        if (len(rows) + 1) * width > total_nodes:
            raise ValueError("Grid dimensions exceeded total light count.")

        curr_row = [next_left]
        left = next_left
        diag = cur_left
        for col in range(1, width):
            above = prev_row[col]
            left = _common_neighbor(adjacency, above, left, diag)
            curr_row.append(left)
            diag = above
        rows.append(curr_row)

    height = len(rows)
    # All grid edges exist in adjacency by construction; checking distinctness
    # and the exact total degree sum guarantees exact grid isomorphism.
    if (
        height * width != total_nodes
        or len({node for row in rows for node in row}) != total_nodes
    ):
        raise ValueError(
            f"Embedded {height}x{width} grid does not cover all {total_nodes}"
            " lights uniquely."
        )
    expected_degree_sum = 2 * (height * (width - 1) + (height - 1) * width)
    actual_degree_sum = sum(len(nbrs) for nbrs in adjacency.values())
    if actual_degree_sum != expected_degree_sum:
        raise ValueError(
            f"Expected degree sum {expected_degree_sum} for {height}x{width}"
            f" grid, got {actual_degree_sum}."
        )

    return rows


def part_one(text: str) -> int:
    """Find the ID of the light in the exact center of the square grid.

    Args:
        text: Puzzle input describing wire connections.

    Returns:
        The ID of the center light.

    Raises:
        ValueError: If the grid is not an odd-sized square.
    """
    grid = unfold_grid(parse_graph(text))
    height = len(grid)
    width = len(grid[0])
    if height != width or height % 2 == 0:
        raise ValueError(f"Expected an odd-sized square grid, got {height}x{width}.")
    return grid[height // 2][width // 2]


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
        ValueError: If anchors are empty, do not uniquely determine a rigid
            grid isometry, or reference a light ID missing from the grid.
    """
    if not anchors:
        raise ValueError("At least one anchor light is required.")

    grid = unfold_grid(parse_graph(text))
    wanted = {target_id, *(light_id for light_id, _ in anchors)}
    coords: dict[int, tuple[int, int]] = {}
    for row_idx, row in enumerate(grid):
        for col_idx, light_id in enumerate(row):
            if light_id in wanted:
                coords[light_id] = (row_idx, col_idx)
                if len(coords) == len(wanted):
                    break
        if len(coords) == len(wanted):
            break

    missing = wanted - coords.keys()
    if missing:
        raise ValueError(f"Light IDs not found in grid: {sorted(missing)!r}.")

    anchor_pairs = [(coords[light_id], xy) for light_id, xy in anchors]
    (row0, col0), (x0, y0) = anchor_pairs[0]

    matches: list[tuple[int, int, int, int, int, int]] = []
    for a, b, c, d in DIHEDRAL_TRANSFORMS:
        tx = x0 - (a * row0 + b * col0)
        ty = y0 - (c * row0 + d * col0)
        if all(
            (a * row + b * col + tx, c * row + d * col + ty) == target_xy
            for (row, col), target_xy in anchor_pairs[1:]
        ):
            matches.append((a, b, c, d, tx, ty))

    if len(matches) != 1:
        raise ValueError(
            f"Expected unique orientation matching anchors, found {len(matches)}."
        )

    a, b, c, d, tx, ty = matches[0]
    target_row, target_col = coords[target_id]
    x = a * target_row + b * target_col + tx
    y = c * target_row + d * target_col + ty
    return f"{x},{y}"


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
