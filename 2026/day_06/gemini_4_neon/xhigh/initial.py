"""Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict, deque
from collections.abc import Mapping
from pathlib import Path

DEFAULT_ANCHORS: dict[int, tuple[int, int]] = {
    1: (47, 30),
    2: (29, 59),
    3: (56, 35),
}
DEFAULT_TARGET_ID = 2026

# All 8 symmetries of the square: (sign_x, sign_y, swap_axes).
_DIHEDRAL_SYMMETRIES: tuple[tuple[int, int, bool], ...] = (
    (1, 1, False),
    (1, -1, False),
    (-1, 1, False),
    (-1, -1, False),
    (1, 1, True),
    (1, -1, True),
    (-1, 1, True),
    (-1, -1, True),
)


def _parse_graph(text: str) -> dict[int, set[int]]:
    """Parse undirected light connections into an adjacency mapping.

    Args:
        text: Puzzle input with lines formatted as ``id-nbr1,nbr2,...``.

    Returns:
        Mapping from each light ID to the set of orthogonally connected
        light IDs.
    """
    graph: dict[int, set[int]] = defaultdict(set)
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        node_str, neighbors_str = line.split("-")
        node = int(node_str)
        for neighbor_str in neighbors_str.split(","):
            neighbor = int(neighbor_str)
            graph[node].add(neighbor)
            graph[neighbor].add(node)
    return dict(graph)


def part_one(text: str) -> int | str:
    """Find the ID of the light at the exact center of the square grid.

    Boundary lights have degree strictly less than 4. Running a single
    multi-source BFS inward from the boundary computes each light's
    Manhattan distance to the perimeter, which is uniquely maximized at
    the center of an odd-sided square grid in O(V + E) time.

    Args:
        text: Raw puzzle input text.

    Returns:
        ID of the center light.

    Raises:
        ValueError: If the graph is empty, disconnected, or has no unique
            center light.
    """
    graph = _parse_graph(text)
    if not graph:
        raise ValueError("Input graph is empty.")

    boundary = [node for node, neighbors in graph.items() if len(neighbors) < 4]
    distances: dict[int, int] = dict.fromkeys(boundary, 0)
    queue: deque[int] = deque(boundary)

    while queue:
        node = queue.popleft()
        next_dist = distances[node] + 1
        for neighbor in graph[node]:
            if neighbor not in distances:
                distances[neighbor] = next_dist
                queue.append(neighbor)

    if len(distances) != len(graph):
        raise ValueError("Graph is disconnected or lacks a boundary.")

    max_dist = max(distances.values())
    centers = [node for node, dist in distances.items() if dist == max_dist]
    if len(centers) != 1:
        raise ValueError(f"Expected a unique center light, found {len(centers)}.")
    return centers[0]


def _bfs_distances(graph: dict[int, set[int]], start: int) -> dict[int, int]:
    """Compute shortest-path distances from a single start light."""
    distances: dict[int, int] = {start: 0}
    queue: deque[int] = deque([start])
    while queue:
        node = queue.popleft()
        next_dist = distances[node] + 1
        for neighbor in graph[node]:
            if neighbor not in distances:
                distances[neighbor] = next_dist
                queue.append(neighbor)
    return distances


def _unfold_grid(graph: dict[int, set[int]]) -> dict[int, tuple[int, int]]:
    """Assign canonical integer (row, col) coordinates to a grid graph.

    Using two adjacent corners A = (0, 0) and B = (0, W - 1), every node
    at (r, c) satisfies d_A = r + c and d_B = r + (W - 1 - c), yielding
    exact coordinates in O(V + E) time from two BFS traversals.

    Args:
        graph: Undirected adjacency mapping for the light grid.

    Returns:
        Mapping from each light ID to its canonical (row, col) position.

    Raises:
        ValueError: If the graph is not a valid connected orthogonal grid.
    """
    corners = [node for node, neighbors in graph.items() if len(neighbors) == 2]
    if len(corners) != 4:
        raise ValueError(f"Expected 4 corner lights, found {len(corners)}.")

    corner_a = corners[0]
    dist_a = _bfs_distances(graph, corner_a)
    if len(dist_a) != len(graph):
        raise ValueError("Graph is disconnected.")

    # Pick an adjacent corner (closer to corner_a than the opposite corner).
    span, corner_b = min((dist_a[c], c) for c in corners if c != corner_a)
    dist_b = _bfs_distances(graph, corner_b)

    coords: dict[int, tuple[int, int]] = {}
    by_pos: dict[tuple[int, int], int] = {}
    for node in graph:
        row_double = dist_a[node] + dist_b[node] - span
        col_double = dist_a[node] - dist_b[node] + span
        if (
            row_double < 0
            or col_double < 0
            or row_double % 2 != 0
            or col_double % 2 != 0
        ):
            raise ValueError(f"Node {node} does not fit on an integer grid.")
        pos = (row_double // 2, col_double // 2)
        if pos in by_pos:
            raise ValueError(f"Duplicate grid coordinate {pos}.")
        coords[node] = pos
        by_pos[pos] = node

    # Verify the unfolded grid matches every graph connection exactly.
    for node, (row, col) in coords.items():
        expected = {
            by_pos[nbr]
            for nbr in (
                (row - 1, col),
                (row + 1, col),
                (row, col - 1),
                (row, col + 1),
            )
            if nbr in by_pos
        }
        if graph[node] != expected:
            raise ValueError(f"Grid adjacency mismatch at light {node}.")

    return coords


def _apply_symmetry(
    row: int, col: int, symmetry: tuple[int, int, bool]
) -> tuple[int, int]:
    """Apply a dihedral grid symmetry to canonical (row, col) coordinates."""
    sign_x, sign_y, swap_axes = symmetry
    if swap_axes:
        return sign_x * col, sign_y * row
    return sign_x * row, sign_y * col


def part_two(
    text: str,
    *,
    anchors: Mapping[int, tuple[int, int]] | None = None,
    target_id: int = DEFAULT_TARGET_ID,
) -> str:
    """Find the oriented coordinates of the target light as ``x,y``.

    Unfolds the graph into canonical grid coordinates, then identifies
    the unique dihedral symmetry (rotation/reflection) and translation
    that maps every anchor light to its specified coordinates.

    Args:
        text: Raw puzzle input text.
        anchors: Optional mapping from light ID to known target (x, y)
            coordinates. Defaults to the Part 2 puzzle anchors.
        target_id: ID of the light to locate. Defaults to 2026.

    Returns:
        Oriented coordinates of ``target_id`` formatted as ``x,y``.

    Raises:
        ValueError: If the graph is invalid, a required light is missing,
            or the anchors do not determine a unique grid orientation.
    """
    graph = _parse_graph(text)
    if not graph:
        raise ValueError("Input graph is empty.")

    anchor_map = DEFAULT_ANCHORS if anchors is None else anchors
    if not anchor_map:
        raise ValueError("At least one anchor coordinate is required.")

    coords = _unfold_grid(graph)
    missing = [node for node in (*anchor_map, target_id) if node not in coords]
    if missing:
        raise ValueError(f"Missing light IDs in graph: {missing}.")

    matches: list[tuple[tuple[int, int, bool], int, int]] = []
    for symmetry in _DIHEDRAL_SYMMETRIES:
        offsets = set()
        for node, (target_x, target_y) in anchor_map.items():
            rot_x, rot_y = _apply_symmetry(*coords[node], symmetry)
            offsets.add((target_x - rot_x, target_y - rot_y))
        if len(offsets) == 1:
            offset_x, offset_y = next(iter(offsets))
            matches.append((symmetry, offset_x, offset_y))

    if len(matches) != 1:
        raise ValueError(f"Expected a unique grid orientation, found {len(matches)}.")

    symmetry, offset_x, offset_y = matches[0]
    rot_x, rot_y = _apply_symmetry(*coords[target_id], symmetry)
    return f"{rot_x + offset_x},{rot_y + offset_y}"


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
