"""Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict, deque
from math import isqrt
from pathlib import Path
from typing import NamedTuple

type Coord = tuple[int, int]
type Graph = dict[int, set[int]]

PART_TWO_ANCHORS: dict[int, Coord] = {
    1: (47, 30),
    2: (29, 59),
    3: (56, 35),
}
PART_TWO_TARGET_ID = 2026


class _Alignment(NamedTuple):
    """Affine dihedral transform mapping canonical (row, col) to (x, y)."""

    sign_x: int
    sign_y: int
    swap_axes: bool
    offset_x: int
    offset_y: int

    def apply(self, coord: Coord) -> Coord:
        """Map a canonical grid coordinate into the oriented plane."""
        row, col = coord
        base_x, base_y = (col, row) if self.swap_axes else (row, col)
        return (
            self.sign_x * base_x + self.offset_x,
            self.sign_y * base_y + self.offset_y,
        )


def _parse_graph(text: str) -> Graph:
    """Parse undirected wire connections into an adjacency map.

    Args:
        text: Raw puzzle input where each non-empty line has the form
            ``<id>-<neighbour1>,<neighbour2>,...``.

    Returns:
        Mapping from each light ID to the set of directly connected light IDs.
    """
    graph: dict[int, set[int]] = defaultdict(set)
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        left, right = line.split("-")
        light_id = int(left)
        for token in right.split(","):
            neighbour_id = int(token)
            graph[light_id].add(neighbour_id)
            graph[neighbour_id].add(light_id)
    return dict(graph)


def _bfs_distances(graph: Graph, start: int) -> dict[int, int]:
    """Compute shortest-path distances from ``start`` to all reachable lights.

    Args:
        graph: Undirected adjacency map of the light grid.
        start: Light ID to measure distances from.

    Returns:
        Mapping from each reachable light ID to its hop count from ``start``.
    """
    distances = {start: 0}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        next_dist = distances[node] + 1
        for neighbour in graph[node]:
            if neighbour not in distances:
                distances[neighbour] = next_dist
                queue.append(neighbour)
    return distances


def _build_grid_coords(graph: Graph) -> tuple[dict[int, Coord], int]:
    """Assign canonical 2D ``(row, col)`` coordinates to every light.

    Args:
        graph: Undirected adjacency map of a square orthogonal grid of lights.

    Returns:
        A tuple ``(coords, side)`` where ``coords`` maps each light ID to its
        canonical ``(row, col)`` position in ``0..side - 1``, and ``side`` is
        the grid side length.

    Raises:
        ValueError: If the graph does not form a valid connected square grid.
    """
    node_count = len(graph)
    if node_count == 0:
        raise ValueError("Input contains no lights")
    if node_count == 1:
        return ({next(iter(graph)): (0, 0)}, 1)

    side = isqrt(node_count)
    if side * side != node_count:
        raise ValueError(f"Expected a square grid, got {node_count} nodes")

    corners = [node for node, neighbours in graph.items() if len(neighbours) == 2]
    if len(corners) != 4:
        raise ValueError(f"Expected 4 corners, found {len(corners)}")

    # Anchor one corner at (0, 0) and an adjacent corner at (0, side - 1).
    # For any light at (row, col), Manhattan distances from those two corners
    # satisfy d0 = row + col and d1 = row + (side - 1 - col), which invert to
    # row = (d0 + d1 - (side - 1)) / 2 and col = (d0 - d1 + (side - 1)) / 2.
    origin_corner = corners[0]
    dist_origin = _bfs_distances(graph, origin_corner)
    if len(dist_origin) != node_count:
        raise ValueError("Light graph is not connected")

    adjacent_corners = [corner for corner in corners if dist_origin[corner] == side - 1]
    if len(adjacent_corners) != 2:
        raise ValueError(
            f"Expected 2 corners adjacent to {origin_corner}, "
            f"found {len(adjacent_corners)}"
        )

    dist_top_right = _bfs_distances(graph, adjacent_corners[0])
    max_index = side - 1
    coords: dict[int, Coord] = {}

    for node in graph:
        sum_d = dist_origin[node] + dist_top_right[node] - max_index
        diff_d = dist_origin[node] - dist_top_right[node] + max_index
        if sum_d % 2 != 0 or diff_d % 2 != 0:
            raise ValueError(f"Invalid grid distances for node {node}")
        row, col = sum_d // 2, diff_d // 2
        if not (0 <= row < side and 0 <= col < side):
            raise ValueError(f"Coordinates out of bounds for node {node}: {(row, col)}")
        coords[node] = (row, col)

    _validate_grid_embedding(graph, coords)
    return coords, side


def _validate_grid_embedding(graph: Graph, coords: dict[int, Coord]) -> None:
    """Verify that canonical coordinates are unique and preserve all edges.

    Args:
        graph: Undirected adjacency map of the light grid.
        coords: Candidate mapping from light ID to ``(row, col)``.

    Raises:
        ValueError: If two lights share a cell or an edge is non-orthogonal.
    """
    if len(set(coords.values())) != len(graph):
        raise ValueError("Duplicate grid coordinates assigned")

    for light_id, neighbours in graph.items():
        row_u, col_u = coords[light_id]
        for neighbour_id in neighbours:
            row_v, col_v = coords[neighbour_id]
            if abs(row_u - row_v) + abs(col_u - col_v) != 1:
                raise ValueError(
                    f"Non-adjacent edge between {light_id} and {neighbour_id}"
                )


def _find_alignment(
    coords: dict[int, Coord],
    anchors: dict[int, Coord],
) -> _Alignment:
    """Find the unique dihedral alignment matching all anchor coordinates.

    Args:
        coords: Canonical ``(row, col)`` coordinates for every light.
        anchors: Known target ``(x, y)`` positions for specific light IDs.

    Returns:
        The unique ``_Alignment`` that maps every anchor to its target.

    Raises:
        ValueError: If ``anchors`` is empty or does not determine a unique
            orientation.
    """
    if not anchors:
        raise ValueError("At least one anchor coordinate is required")

    anchor_items = list(anchors.items())
    first_id, (first_x, first_y) = anchor_items[0]
    first_row, first_col = coords[first_id]

    matches: list[_Alignment] = []
    for swap_axes in (False, True):
        base_x, base_y = (first_col, first_row) if swap_axes else (first_row, first_col)
        for sign_x in (-1, 1):
            for sign_y in (-1, 1):
                alignment = _Alignment(
                    sign_x=sign_x,
                    sign_y=sign_y,
                    swap_axes=swap_axes,
                    offset_x=first_x - sign_x * base_x,
                    offset_y=first_y - sign_y * base_y,
                )
                if all(
                    alignment.apply(coords[light_id]) == expected
                    for light_id, expected in anchor_items
                ):
                    matches.append(alignment)

    if len(matches) != 1:
        raise ValueError(f"Expected 1 valid orientation, found {len(matches)}")
    return matches[0]


def _locate_light(
    text: str,
    anchors: dict[int, Coord],
    target_id: int,
) -> str:
    """Orient the unfolded grid with ``anchors`` and format ``target_id``'s x,y.

    Args:
        text: Raw puzzle input describing wire connections.
        anchors: Known target ``(x, y)`` coordinates for reference lights.
        target_id: ID of the light whose oriented coordinates to return.

    Returns:
        Oriented coordinates formatted as ``"x,y"``.
    """
    graph = _parse_graph(text)
    coords, _ = _build_grid_coords(graph)
    alignment = _find_alignment(coords, anchors)
    x, y = alignment.apply(coords[target_id])
    return f"{x},{y}"


def part_one(text: str) -> int:
    """Return the ID of the light at the exact centre of the square grid.

    Args:
        text: Raw puzzle input describing wire connections.

    Returns:
        Light ID located at the centre cell ``(side // 2, side // 2)``.

    Raises:
        ValueError: If the grid does not have an odd side length.
    """
    graph = _parse_graph(text)
    coords, side = _build_grid_coords(graph)
    if side % 2 == 0:
        raise ValueError(f"Expected an odd-sided square grid, got {side}x{side}")

    centre = (side // 2, side // 2)
    for light_id, coord in coords.items():
        if coord == centre:
            return light_id
    raise ValueError(f"Centre coordinate {centre} not found in grid")


def part_two(text: str) -> str:
    """Return the oriented ``x,y`` coordinates of light 2026.

    Args:
        text: Raw puzzle input describing wire connections.

    Returns:
        Oriented coordinates of light 2026 formatted as ``"x,y"``.
    """
    return _locate_light(
        text,
        anchors=PART_TWO_ANCHORS,
        target_id=PART_TWO_TARGET_ID,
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
