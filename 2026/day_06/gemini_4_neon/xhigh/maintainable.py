"""Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict, deque
from collections.abc import Mapping
from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path
from typing import Final

type Point = tuple[int, int]

DEFAULT_ANCHORS: Final[dict[int, Point]] = {
    1: (47, 30),
    2: (29, 59),
    3: (56, 35),
}
DEFAULT_TARGET_ID: Final[int] = 2026

_ORTHOGONAL_OFFSETS: Final[tuple[Point, ...]] = (
    (-1, 0),
    (1, 0),
    (0, -1),
    (0, 1),
)


@dataclass(frozen=True, slots=True)
class LightGrid:
    """Unfolded 2D orthogonal grid of lights in canonical (row, col) space."""

    height: int
    width: int
    coords_by_id: dict[int, Point]
    id_by_coord: dict[Point, int]


@dataclass(frozen=True, slots=True)
class GridTransform:
    """Rigid lattice transform combining a dihedral symmetry and offset."""

    sign_x: int
    sign_y: int
    swap_axes: bool
    offset_x: int = 0
    offset_y: int = 0

    def apply(self, point: Point) -> Point:
        """Map a canonical (row, col) position to an oriented (x, y) point."""
        row, col = point
        x_axis, y_axis = (col, row) if self.swap_axes else (row, col)
        return (
            self.sign_x * x_axis + self.offset_x,
            self.sign_y * y_axis + self.offset_y,
        )


def _parse_graph(text: str) -> dict[int, set[int]]:
    """Parse undirected light connections into an adjacency mapping.

    Args:
        text: Puzzle input with lines formatted as ``id-nbr1,nbr2,...``.

    Returns:
        Mapping from each light ID to its set of connected light IDs.

    Raises:
        ValueError: If a non-empty line is malformed or contains a self-loop.
    """
    graph: dict[int, set[int]] = defaultdict(set)
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        node_str, sep, neighbors_str = line.partition("-")
        if not sep or not node_str.strip() or not neighbors_str.strip():
            raise ValueError(f"Malformed connection line: {line!r}.")
        node = int(node_str)
        for neighbor_str in neighbors_str.split(","):
            neighbor = int(neighbor_str)
            if neighbor == node:
                raise ValueError(f"Self-loop detected on light {node}.")
            graph[node].add(neighbor)
            graph[neighbor].add(node)
    return dict(graph)


def _bfs_distances(graph: Mapping[int, set[int]], start: int) -> dict[int, int]:
    """Compute shortest-path hop distances from a single start light."""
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


def _verify_grid_topology(
    graph: Mapping[int, set[int]],
    grid: LightGrid,
) -> None:
    """Verify that unfolded coordinates form a complete matching grid."""
    expected_count = grid.height * grid.width
    if len(grid.id_by_coord) != expected_count:
        raise ValueError(
            f"Incomplete {grid.height}x{grid.width} grid: "
            f"expected {expected_count} lights, found {len(grid.id_by_coord)}."
        )

    for light_id, (row, col) in grid.coords_by_id.items():
        expected_neighbors = {
            neighbor_id
            for d_row, d_col in _ORTHOGONAL_OFFSETS
            if (neighbor_id := grid.id_by_coord.get((row + d_row, col + d_col)))
            is not None
        }
        if graph[light_id] != expected_neighbors:
            raise ValueError(f"Grid adjacency mismatch at light {light_id}.")


def _unfold_grid(graph: Mapping[int, set[int]]) -> LightGrid:
    """Unfold a connected orthogonal grid graph into canonical coordinates.

    Assigns integer (row, col) coordinates in O(V + E) time using two BFS
    traversals from adjacent corners A = (0, 0) and B = (0, W - 1). Every
    grid light at (r, c) satisfies:
        dist_a = r + c
        dist_b = r + (W - 1 - c)
    Solving for (r, c) recovers the unique layout up to grid symmetry.

    Args:
        graph: Undirected adjacency mapping for the light grid.

    Returns:
        Verified LightGrid with canonical coordinates and reverse lookup.

    Raises:
        ValueError: If the graph is empty, disconnected, or not a complete
            orthogonal rectangular grid.
    """
    if not graph:
        raise ValueError("Input graph is empty.")

    corners = [light_id for light_id, neighbors in graph.items() if len(neighbors) == 2]
    if len(corners) != 4:
        raise ValueError(f"Expected 4 corner lights, found {len(corners)}.")

    # Anchor the coordinate frame at a deterministic corner A = (0, 0).
    corner_a = min(corners)
    dist_a = _bfs_distances(graph, corner_a)
    if len(dist_a) != len(graph):
        raise ValueError("Graph is disconnected.")

    # Pick an adjacent corner B = (0, max_col). For any grid with sides >= 2,
    # the opposite corner is strictly farther from A than adjacent corners.
    max_col, corner_b = min(
        (dist_a[corner], corner) for corner in corners if corner != corner_a
    )
    dist_b = _bfs_distances(graph, corner_b)

    coords_by_id: dict[int, Point] = {}
    id_by_coord: dict[Point, int] = {}
    for light_id in graph:
        row_double = dist_a[light_id] + dist_b[light_id] - max_col
        col_double = dist_a[light_id] - dist_b[light_id] + max_col
        if (
            row_double < 0
            or col_double < 0
            or row_double % 2 != 0
            or col_double % 2 != 0
        ):
            raise ValueError(f"Light {light_id} does not fit on an integer grid.")
        coord = (row_double // 2, col_double // 2)
        if coord in id_by_coord:
            raise ValueError(f"Duplicate grid coordinate {coord}.")
        coords_by_id[light_id] = coord
        id_by_coord[coord] = light_id

    height = max(row for row, _ in id_by_coord) + 1
    width = max_col + 1
    grid = LightGrid(
        height=height,
        width=width,
        coords_by_id=coords_by_id,
        id_by_coord=id_by_coord,
    )
    _verify_grid_topology(graph, grid)
    return grid


def _fit_transform(
    coords_by_id: Mapping[int, Point],
    anchors: Mapping[int, Point],
) -> GridTransform:
    """Find the unique rigid transform aligning anchor lights to coordinates.

    Checks all 8 dihedral symmetries of the square grid. Each symmetry plus
    one anchor determines a single candidate translation, which is then
    verified against every anchor light.

    Args:
        coords_by_id: Mapping from light ID to canonical (row, col) position.
        anchors: Non-empty mapping from anchor light ID to target (x, y)
            coordinates.

    Returns:
        The unique GridTransform mapping every anchor light to its target.

    Raises:
        ValueError: If no symmetry matches or multiple symmetries match.
    """
    anchor_id, (target_x, target_y) = next(iter(anchors.items()))
    anchor_point = coords_by_id[anchor_id]

    matches: list[GridTransform] = []
    for sign_x, sign_y, swap_axes in product((1, -1), (1, -1), (False, True)):
        base = GridTransform(sign_x, sign_y, swap_axes)
        rot_x, rot_y = base.apply(anchor_point)
        candidate = replace(
            base,
            offset_x=target_x - rot_x,
            offset_y=target_y - rot_y,
        )
        if all(
            candidate.apply(coords_by_id[light_id]) == expected
            for light_id, expected in anchors.items()
        ):
            matches.append(candidate)

    if len(matches) != 1:
        raise ValueError(f"Expected a unique grid orientation, found {len(matches)}.")
    return matches[0]


def part_one(text: str) -> int:
    """Find the ID of the light at the exact center of the square grid.

    Args:
        text: Raw puzzle input text.

    Returns:
        ID of the center light.

    Raises:
        ValueError: If the graph is not a valid odd-sized square grid.
    """
    grid = _unfold_grid(_parse_graph(text))
    if grid.height != grid.width or grid.height % 2 == 0:
        raise ValueError(
            f"Expected an odd-sized square grid, got {grid.height}x{grid.width}."
        )
    return grid.id_by_coord[(grid.height // 2, grid.width // 2)]


def part_two(
    text: str,
    *,
    anchors: Mapping[int, Point] | None = None,
    target_id: int = DEFAULT_TARGET_ID,
) -> str:
    """Find the oriented coordinates of the target light as ``x,y``.

    Unfolds the graph into canonical grid coordinates, then identifies the
    unique dihedral symmetry and translation that maps every anchor light to
    its specified coordinates.

    Args:
        text: Raw puzzle input text.
        anchors: Optional mapping from light ID to known target (x, y)
            coordinates. Defaults to the Part 2 puzzle anchors.
        target_id: ID of the light to locate. Defaults to 2026.

    Returns:
        Oriented coordinates of ``target_id`` formatted as ``x,y``.

    Raises:
        ValueError: If the graph is invalid, a required light is missing, or
            the anchors do not determine a unique grid orientation.
    """
    anchor_map = DEFAULT_ANCHORS if anchors is None else anchors
    if not anchor_map:
        raise ValueError("At least one anchor coordinate is required.")

    grid = _unfold_grid(_parse_graph(text))
    required_ids = {*anchor_map, target_id}
    missing = sorted(required_ids - grid.coords_by_id.keys())
    if missing:
        raise ValueError(f"Missing light IDs in graph: {missing}.")

    transform = _fit_transform(grid.coords_by_id, anchor_map)
    target_x, target_y = transform.apply(grid.coords_by_id[target_id])
    return f"{target_x},{target_y}"


def main() -> None:
    """Run both puzzle parts on the day's input file and print results."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
