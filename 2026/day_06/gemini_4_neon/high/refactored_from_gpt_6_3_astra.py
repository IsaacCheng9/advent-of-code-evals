"""Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict
from pathlib import Path

type Graph = dict[int, set[int]]
type Point = tuple[int, int]

# Eight rigid symmetries (rotations and reflections) of a square grid as
# (a, b, c, d) matrices mapping (row, col) -> (a*row + b*col, c*row + d*col).
_ORIENTATIONS: tuple[tuple[int, int, int, int], ...] = (
    (1, 0, 0, 1),
    (1, 0, 0, -1),
    (-1, 0, 0, 1),
    (-1, 0, 0, -1),
    (0, 1, 1, 0),
    (0, 1, -1, 0),
    (0, -1, 1, 0),
    (0, -1, -1, 0),
)

_PART_TWO_ANCHORS: dict[int, Point] = {
    1: (47, 30),
    2: (29, 59),
    3: (56, 35),
}
_PART_TWO_TARGET = 2026


def _parse_graph(text: str) -> Graph:
    """Parse wire connection lines into an undirected adjacency map."""
    neighbours: Graph = defaultdict(set)
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        source, _, targets = line.partition("-")
        light = int(source)
        others = [int(token) for token in targets.split(",")]
        neighbours[light].update(others)
        for other in others:
            neighbours[other].add(light)
    return neighbours


def _find_corner(neighbours: Graph) -> int:
    """Return any corner light (a node with exactly two neighbours)."""
    for light, links in neighbours.items():
        if len(links) == 2:
            return light
    raise ValueError("Grid has no corner light with degree 2")


def _walk_line(neighbours: Graph, start: int, first: int) -> list[int]:
    """Walk straight across the grid from start through first to an edge.

    In a square grid, the perpendicular neighbours of curr each share a
    4-cycle neighbour with prev, whereas the straight-ahead neighbour only
    shares curr.

    Args:
        neighbours: Undirected adjacency mapping of light IDs.
        start: Starting light ID.
        first: Adjacent light ID fixing the walk direction.

    Returns:
        Ordered light IDs along the straight line from start to the boundary.
    """
    path = [start, first]
    prev, curr = start, first
    while True:
        prev_others = neighbours[prev] - {curr}
        for nxt in neighbours[curr]:
            if nxt != prev and neighbours[nxt].isdisjoint(prev_others):
                path.append(nxt)
                prev, curr = curr, nxt
                break
        else:
            return path


def part_one(text: str) -> int:
    """Find the ID of the light at the exact centre of the square grid.

    Walks one grid edge to measure the side length and midpoint, then walks
    straight inward to the centre in O(N) time after parsing.

    Args:
        text: Puzzle input describing undirected wire connections.

    Returns:
        The light ID at the centre of the grid.
    """
    neighbours = _parse_graph(text)
    corner = _find_corner(neighbours)
    edge = _walk_line(neighbours, corner, next(iter(neighbours[corner])))
    mid = len(edge) // 2
    edge_mid = edge[mid]
    inward = next(
        nb for nb in neighbours[edge_mid] if nb != edge[mid - 1] and nb != edge[mid + 1]
    )
    return _walk_line(neighbours, edge_mid, inward)[mid]


def _boundary_coords(neighbours: Graph) -> tuple[dict[int, Point], int]:
    """Assign local (row, col) coordinates to every boundary light.

    Args:
        neighbours: Undirected adjacency mapping of light IDs.

    Returns:
        A tuple of (boundary_coords, span), where boundary_coords maps each
        perimeter light to its local (row, col) position and span is side - 1.
    """
    origin = _find_corner(neighbours)
    first_right, first_down = neighbours[origin]
    top = _walk_line(neighbours, origin, first_right)
    left = _walk_line(neighbours, origin, first_down)
    span = len(top) - 1

    top_right = top[-1]
    right_first = next(nb for nb in neighbours[top_right] if nb != top[-2])
    right = _walk_line(neighbours, top_right, right_first)

    bottom_left = left[-1]
    bottom_first = next(nb for nb in neighbours[bottom_left] if nb != left[-2])
    bottom = _walk_line(neighbours, bottom_left, bottom_first)

    coords: dict[int, Point] = {}
    for idx, light in enumerate(top):
        coords[light] = (0, idx)
    for idx, light in enumerate(bottom):
        coords[light] = (span, idx)
    for idx, light in enumerate(left):
        coords[light] = (idx, 0)
    for idx, light in enumerate(right):
        coords[light] = (idx, span)
    return coords, span


def _local_coord(
    neighbours: Graph,
    boundary: dict[int, Point],
    span: int,
    light: int,
) -> Point:
    """Find a light's local (row, col) coordinate using at most one ray.

    Every strictly interior light reaches a non-corner boundary light along any
    straight ray, so the boundary edge hit identifies both the walk direction
    and the light's exact coordinates.

    Args:
        neighbours: Undirected adjacency mapping of light IDs.
        boundary: Mapping from boundary light IDs to local (row, col) coords.
        span: Grid side length minus one.
        light: Light ID to locate.

    Returns:
        The light's local (row, col) coordinate.
    """
    if light in boundary:
        return boundary[light]

    ray = _walk_line(neighbours, light, next(iter(neighbours[light])))
    steps = len(ray) - 1
    row, col = boundary[ray[-1]]
    if row == 0:
        return (steps, col)
    if row == span:
        return (span - steps, col)
    if col == 0:
        return (row, steps)
    return (row, span - steps)


def _locate(text: str, anchors: dict[int, Point], target: int) -> str:
    """Recover a target light's coordinates from oriented anchor lights.

    Traces the four boundary edges, casts one straight ray per required light
    to compute local coordinates in O(N) time after parsing, and matches the
    anchors against the eight rigid grid symmetries.

    Args:
        text: Puzzle input describing undirected wire connections.
        anchors: Mapping from known light IDs to their world (x, y) positions.
        target: Light ID whose world coordinates should be found.

    Returns:
        World coordinates formatted as "x,y".

    Raises:
        ValueError: If no grid orientation matches the provided anchors.
    """
    neighbours = _parse_graph(text)
    boundary, span = _boundary_coords(neighbours)
    anchor_pairs = [
        (_local_coord(neighbours, boundary, span, light), world)
        for light, world in anchors.items()
    ]
    target_row, target_col = _local_coord(neighbours, boundary, span, target)

    for a, b, c, d in _ORIENTATIONS:
        offsets = {
            (wx - (a * r + b * col), wy - (c * r + d * col))
            for (r, col), (wx, wy) in anchor_pairs
        }
        if len(offsets) == 1:
            dx, dy = offsets.pop()
            x = a * target_row + b * target_col + dx
            y = c * target_row + d * target_col + dy
            return f"{x},{y}"

    raise ValueError("No grid orientation matches the given anchor coordinates")


def part_two(text: str) -> str:
    """Find the coordinates of light 2026 in the oriented grid.

    Args:
        text: Puzzle input describing undirected wire connections.

    Returns:
        Coordinates of light 2026 formatted as "x,y".
    """
    return _locate(text, _PART_TWO_ANCHORS, _PART_TWO_TARGET)


if __name__ == "__main__":
    base = Path(__file__).resolve()
    input_path = base.parent / "input.txt"
    if not input_path.exists():
        input_path = base.parents[2] / "input.txt"
    puzzle = input_path.read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
