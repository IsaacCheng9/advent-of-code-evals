"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict
from pathlib import Path

type Point = tuple[int, int]
type Isometry = tuple[int, int, int, int, int, int]

# All 8 orthogonal 2x2 integer matrices (rotations and reflections of a grid).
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

PART_TWO_ANCHORS: tuple[tuple[int, Point], ...] = (
    (1, (47, 30)),
    (2, (29, 59)),
    (3, (56, 35)),
)
PART_TWO_TARGET = 2026


def parse_graph(text: str) -> dict[int, list[int]]:
    """Parse undirected wire connections into an adjacency list mapping.

    Args:
        text: Puzzle input containing lines formatted as 'id-n1,n2,...'.

    Returns:
        Mapping from each light ID to its deduplicated list of orthogonally
        adjacent light IDs.

    Raises:
        ValueError: If a non-empty line is malformed or contains a self-loop.
    """
    adjacency: dict[int, list[int]] = defaultdict(list)
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        left, sep, right = line.partition("-")
        if not sep:
            raise ValueError(f"Malformed connection line: {line!r}.")
        node = int(left)
        node_nbrs = adjacency[node]
        for neighbor_str in right.split(","):
            neighbor = int(neighbor_str)
            if neighbor == node:
                raise ValueError(f"Self-loop detected on light {node}.")
            if neighbor not in node_nbrs:
                node_nbrs.append(neighbor)
                adjacency[neighbor].append(node)
    return dict(adjacency)


def _complete_square(
    adjacency: dict[int, list[int]],
    first: int,
    second: int,
    diagonal: int,
) -> int:
    """Find the fourth corner of a 2x2 cell from three known corners.

    In a grid graph, two diagonally adjacent corners share exactly two
    neighbors: the already placed diagonal corner and the remaining corner.
    """
    second_nbrs = adjacency[second]
    for candidate in adjacency[first]:
        if candidate != diagonal and candidate in second_nbrs:
            return candidate
    raise ValueError(
        f"Cannot complete 2x2 cell from lights ({first}, {second}, {diagonal})."
    )


def _next_edge_light(
    adjacency: dict[int, list[int]],
    current: int,
    previous: int,
    inward: int,
) -> int:
    """Return the unplaced boundary neighbor of a degree-3 edge light."""
    for candidate in adjacency[current]:
        if candidate != previous and candidate != inward:
            return candidate
    raise ValueError(f"Cannot advance along boundary from light {current}.")


def build_grid(adjacency: dict[int, list[int]]) -> list[list[int]]:
    """Unfold an undirected grid graph into a 2D array of light IDs.

    Picks an arbitrary degree-2 corner as (0, 0), walks rows 0 and 1 together
    across to the adjacent corner to determine the width, and fills each
    subsequent row by completing 2x2 cells. Runs in O(V) time.

    Args:
        adjacency: Mapping from each light ID to its orthogonal neighbors.

    Returns:
        Row-major 2D list of light IDs representing one valid orientation of
        the grid.

    Raises:
        ValueError: If the adjacency mapping does not form a rectangular grid.
    """
    node_count = len(adjacency)
    if node_count == 0:
        raise ValueError("Input graph is empty.")
    if node_count == 1:
        return [[next(iter(adjacency))]]

    start = next(
        (node for node, nbrs in adjacency.items() if len(nbrs) == 2),
        None,
    )
    if start is None:
        raise ValueError("No degree-2 corner light found.")

    n1, n2 = adjacency[start]
    row0 = [start, n1]
    row1 = [n2, _complete_square(adjacency, n1, n2, start)]

    # Advance across rows 0 and 1 together until reaching the top-right corner.
    while len(adjacency[row0[-1]]) == 3:
        if len(row0) * 2 >= node_count:
            raise ValueError("Top boundary did not terminate at a corner.")
        top_next = _next_edge_light(adjacency, row0[-1], row0[-2], row1[-1])
        below_next = _complete_square(adjacency, top_next, row1[-1], row0[-1])
        row0.append(top_next)
        row1.append(below_next)

    rows = [row0, row1]
    width = len(row0)

    # Fill remaining rows downward from the left edge using 2x2 completions.
    while len(adjacency[rows[-1][0]]) == 3:
        if len(rows) * width >= node_count:
            raise ValueError("Left boundary did not terminate at a corner.")
        prev_row = rows[-1]
        left_next = _next_edge_light(adjacency, prev_row[0], rows[-2][0], prev_row[1])
        row = [left_next]
        curr = left_next
        for col in range(1, width):
            curr = _complete_square(adjacency, curr, prev_row[col], prev_row[col - 1])
            row.append(curr)
        rows.append(row)

    if (
        len(rows) * width != node_count
        or len({light_id for row in rows for light_id in row}) != node_count
    ):
        raise ValueError(
            f"Unfolded {len(rows)}x{width} grid does not match {node_count} lights."
        )

    return rows


def part_one(text: str) -> int:
    """Find the ID of the light in the exact center of the grid.

    Args:
        text: Puzzle input describing wire connections.

    Returns:
        The ID of the center light.

    Raises:
        ValueError: If the grid does not have odd dimensions.
    """
    grid = build_grid(parse_graph(text))
    height, width = len(grid), len(grid[0])
    if height % 2 == 0 or width % 2 == 0:
        raise ValueError(f"Grid of size {height}x{width} has no unique center.")
    return grid[height // 2][width // 2]


def _find_positions(
    grid: list[list[int]],
    targets: set[int],
) -> dict[int, Point]:
    """Locate the (row, col) positions of specific light IDs in the grid."""
    remaining = set(targets)
    positions: dict[int, Point] = {}
    for row_idx, row in enumerate(grid):
        for target in tuple(remaining):
            if target in row:
                positions[target] = (row_idx, row.index(target))
                remaining.remove(target)
        if not remaining:
            break
    return positions


def _find_isometry(
    positions: dict[int, Point],
    anchors: tuple[tuple[int, Point], ...],
) -> Isometry:
    """Find the unique rigid grid transform matching all anchor coordinates."""
    if not anchors:
        raise ValueError("At least one anchor is required.")

    first_id, (target_x0, target_y0) = anchors[0]
    row0, col0 = positions[first_id]

    matches: list[Isometry] = []
    for m00, m01, m10, m11 in DIHEDRAL_TRANSFORMS:
        dx = target_x0 - (m00 * row0 + m01 * col0)
        dy = target_y0 - (m10 * row0 + m11 * col0)
        if all(
            (
                m00 * positions[light_id][0] + m01 * positions[light_id][1] + dx,
                m10 * positions[light_id][0] + m11 * positions[light_id][1] + dy,
            )
            == expected_xy
            for light_id, expected_xy in anchors[1:]
        ):
            matches.append((m00, m01, m10, m11, dx, dy))

    if len(matches) != 1:
        raise ValueError(
            f"Expected unique orientation matching anchors, found {len(matches)}."
        )
    return matches[0]


def locate_light(
    text: str,
    anchors: tuple[tuple[int, Point], ...],
    target_id: int,
) -> str:
    """Orient the unfolded grid from anchor coordinates and locate a light.

    Args:
        text: Puzzle input describing wire connections.
        anchors: Sequence of (light_id, (x, y)) pairs fixing grid orientation.
        target_id: Light ID whose oriented coordinates should be returned.

    Returns:
        Oriented coordinates formatted as 'x,y'.

    Raises:
        ValueError: If an anchor or target light is missing, or if the anchors
            do not uniquely determine a rigid grid isometry.
    """
    grid = build_grid(parse_graph(text))
    needed = {light_id for light_id, _ in anchors} | {target_id}
    positions = _find_positions(grid, needed)

    if len(positions) != len(needed):
        missing = sorted(needed.difference(positions))
        raise ValueError(f"Lights not found in grid: {missing}.")

    m00, m01, m10, m11, dx, dy = _find_isometry(positions, anchors)
    row, col = positions[target_id]
    x = m00 * row + m01 * col + dx
    y = m10 * row + m11 * col + dy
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
