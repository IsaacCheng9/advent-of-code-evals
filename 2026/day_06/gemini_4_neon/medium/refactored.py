"""Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict
from math import isqrt
from pathlib import Path

# The 8 orthogonal 2x2 integer matrices of the square dihedral group D4,
# representing all rotations and reflections as (a, b, c, d) where:
#   x = a * row + b * col + tx
#   y = c * row + d * col + ty
_D4_TRANSFORMS: tuple[tuple[int, int, int, int], ...] = (
    (1, 0, 0, 1),
    (1, 0, 0, -1),
    (-1, 0, 0, 1),
    (-1, 0, 0, -1),
    (0, 1, 1, 0),
    (0, 1, -1, 0),
    (0, -1, 1, 0),
    (0, -1, -1, 0),
)

_PART_TWO_ANCHORS: dict[int, tuple[int, int]] = {
    1: (47, 30),
    2: (29, 59),
    3: (56, 35),
}
_PART_TWO_TARGET_ID = 2026


def _parse_graph(text: str) -> dict[int, list[int]]:
    """Parse undirected wire connections into an adjacency list."""
    graph: dict[int, list[int]] = defaultdict(list)
    for line in text.split():
        left, right = line.split("-")
        u = int(left)
        adj_u = graph[u]
        for token in right.split(","):
            v = int(token)
            if v not in adj_u:
                adj_u.append(v)
                graph[v].append(u)
    return graph


def _bfs_distances(graph: dict[int, list[int]], start: int) -> dict[int, int]:
    """Compute shortest-path distances from start using level-order BFS."""
    distances = {start: 0}
    frontier = [start]
    dist = 0
    while frontier:
        dist += 1
        next_frontier: list[int] = []
        for node in frontier:
            for neighbour in graph[node]:
                if neighbour not in distances:
                    distances[neighbour] = dist
                    next_frontier.append(neighbour)
        frontier = next_frontier
    return distances


def _canonical_coords(
    graph: dict[int, list[int]],
    node_ids: set[int],
) -> dict[int, tuple[int, int]]:
    """Compute canonical (row, col) grid coordinates for selected nodes.

    Uses two BFS traversals from adjacent corners c0 = (0, 0) and
    c1 = (0, side - 1). Because d0 = r + c and d1 = r + (side - 1 - c),
    each node's coordinates follow directly from d0 and d1 in O(V) time.

    Args:
        graph: Undirected adjacency list of the square grid.
        node_ids: Light IDs whose coordinates are required.

    Returns:
        Mapping from each requested light ID to its (row, col) coordinate.

    Raises:
        ValueError: If the graph does not form a valid square grid.
    """
    node_count = len(graph)
    if node_count == 1:
        only = next(iter(graph))
        return {only: (0, 0)} if only in node_ids else {}

    side = isqrt(node_count)
    if side * side != node_count:
        raise ValueError(f"Expected a square grid, got {node_count} nodes")

    corners = [node for node, nbs in graph.items() if len(nbs) == 2]
    if len(corners) != 4:
        raise ValueError(f"Expected 4 corners, found {len(corners)}")

    max_idx = side - 1
    d0 = _bfs_distances(graph, corners[0])
    adj_corners = [c for c in corners if d0.get(c) == max_idx]
    if len(adj_corners) != 2:
        raise ValueError(
            f"Expected 2 corners adjacent to {corners[0]}, found {len(adj_corners)}"
        )
    d1 = _bfs_distances(graph, adj_corners[0])

    coords: dict[int, tuple[int, int]] = {}
    for node in node_ids:
        sum_d = d0[node] + d1[node] - max_idx
        diff_d = d0[node] - d1[node] + max_idx
        if sum_d % 2 != 0 or diff_d % 2 != 0:
            raise ValueError(f"Invalid grid distances for node {node}")
        row, col = sum_d // 2, diff_d // 2
        if not (0 <= row <= max_idx and 0 <= col <= max_idx):
            raise ValueError(f"Coordinates out of bounds for node {node}: {(row, col)}")
        coords[node] = (row, col)
    return coords


def _locate_light(
    text: str,
    anchors: dict[int, tuple[int, int]],
    target_id: int,
) -> str:
    """Orient the grid from anchor positions and return target_id's x,y.

    Args:
        text: Raw puzzle input describing wire connections.
        anchors: Mapping from light ID to known oriented (x, y) coordinates.
        target_id: Light ID whose oriented coordinates should be returned.

    Returns:
        Oriented coordinates of target_id formatted as 'x,y'.

    Raises:
        ValueError: If the anchors do not determine a unique orientation.
    """
    graph = _parse_graph(text)
    coords = _canonical_coords(graph, {*anchors, target_id})

    anchor_items = list(anchors.items())
    first_id, (first_x, first_y) = anchor_items[0]
    first_r, first_c = coords[first_id]
    rest_anchors = [
        (coords[node_id], expected) for node_id, expected in anchor_items[1:]
    ]
    target_r, target_c = coords[target_id]

    matches: list[tuple[int, int]] = []
    for a, b, c, d in _D4_TRANSFORMS:
        tx = first_x - (a * first_r + b * first_c)
        ty = first_y - (c * first_r + d * first_c)
        if all(
            (a * r + b * col + tx, c * r + d * col + ty) == expected
            for (r, col), expected in rest_anchors
        ):
            matches.append(
                (a * target_r + b * target_c + tx, c * target_r + d * target_c + ty)
            )

    if len(matches) != 1:
        raise ValueError(f"Expected 1 valid orientation, found {len(matches)}")

    x, y = matches[0]
    return f"{x},{y}"


def part_one(text: str) -> int:
    """Return the ID of the light at the exact centre of the square grid.

    Peels concentric rings inward from the perimeter (nodes with degree < 4)
    in a single multi-source BFS; for an odd square grid, the final layer
    contains only the centre light.

    Args:
        text: Raw puzzle input describing wire connections.

    Returns:
        The light ID at the exact centre of the grid.

    Raises:
        ValueError: If the graph does not form an odd-sized square grid.
    """
    graph = _parse_graph(text)
    node_count = len(graph)
    side = isqrt(node_count)
    if side * side != node_count or side % 2 == 0:
        raise ValueError(f"Expected an odd square grid, got {node_count} nodes")

    frontier = [node for node, nbs in graph.items() if len(nbs) < 4]
    visited = set(frontier)
    while True:
        next_frontier: list[int] = []
        for node in frontier:
            for neighbour in graph[node]:
                if neighbour not in visited:
                    visited.add(neighbour)
                    next_frontier.append(neighbour)
        if not next_frontier:
            break
        frontier = next_frontier

    if len(frontier) != 1 or len(visited) != node_count:
        raise ValueError(f"Expected 1 centre node, found {len(frontier)}")
    return frontier[0]


def part_two(text: str) -> str:
    """Return the oriented x,y coordinates of light 2026.

    Args:
        text: Raw puzzle input describing wire connections.

    Returns:
        Oriented coordinates of light 2026 formatted as 'x,y'.
    """
    return _locate_light(
        text,
        anchors=_PART_TWO_ANCHORS,
        target_id=_PART_TWO_TARGET_ID,
    )


if __name__ == "__main__":
    example = """\
7-8
6-9,8
1-4,6
5-7,6,2
9-2,4
3-1
8-3
"""
    assert part_one(example) == 6, f"Expected 6, got {part_one(example)}"
    example_part_two = _locate_light(
        example,
        anchors={1: (11, 20), 2: (10, 22), 3: (12, 20)},
        target_id=7,
    )
    assert example_part_two == "12,22", f"Expected 12,22, got {example_part_two}"
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print("Part 1:", part_one(puzzle_input))
    print("Part 2:", part_two(puzzle_input))
