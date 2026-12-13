"""Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict
from collections.abc import Mapping
from pathlib import Path

type Graph = dict[int, set[int]]
type Point = tuple[int, int]
type Symmetry = tuple[int, int, bool]

DEFAULT_ANCHORS: dict[int, Point] = {
    1: (47, 30),
    2: (29, 59),
    3: (56, 35),
}
DEFAULT_TARGET_ID = 2026

# Represent all 8 symmetries of the square as (sign_x, sign_y, swap_axes).
_DIHEDRAL_SYMMETRIES: tuple[Symmetry, ...] = (
    (1, 1, False),
    (1, -1, False),
    (-1, 1, False),
    (-1, -1, False),
    (1, 1, True),
    (1, -1, True),
    (-1, 1, True),
    (-1, -1, True),
)


def _parse_graph(text: str) -> Graph:
    """Parse undirected ``id-nbr1,nbr2,...`` lines into an adjacency dict."""
    graph: defaultdict[int, set[int]] = defaultdict(set)
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        node_str, sep, neighbors_str = line.partition("-")
        if not sep or not neighbors_str.strip():
            raise ValueError(f"Invalid connection line: {line!r}.")
        node = int(node_str)
        adj = graph[node]
        for neighbor_str in neighbors_str.split(","):
            neighbor = int(neighbor_str)
            adj.add(neighbor)
            graph[neighbor].add(node)
    # Disable auto-insertion in O(1) without copying the underlying dict.
    graph.default_factory = None
    return graph


def _step_straight(graph: Graph, prev: int, curr: int) -> int | None:
    """Step one light straight ahead from ``prev`` through ``curr``.

    In an orthogonal grid, 90-degree turns from ``curr`` share a 4-cycle
    with ``prev`` (2 common neighbors: ``curr`` and the diagonal corner),
    whereas continuing straight shares only ``curr`` with ``prev``.
    Returns ``None`` when ``curr`` lies on the grid boundary ahead.
    """
    prev_neighbors = graph[prev]
    for candidate in graph[curr]:
        if candidate != prev and len(graph[candidate] & prev_neighbors) == 1:
            return candidate
    return None


def _walk_ray(graph: Graph, start: int, first: int, max_steps: int) -> list[int]:
    """Trace a straight ray from ``start`` through ``first`` to a boundary."""
    path = [start, first]
    prev, curr = start, first
    while (nxt := _step_straight(graph, prev, curr)) is not None:
        if len(path) > max_steps:
            raise ValueError("Cycle detected while tracing grid ray.")
        path.append(nxt)
        prev, curr = curr, nxt
    return path


def _extract_axes(graph: Graph) -> tuple[list[int], list[int]]:
    """Trace ``(top_edge, left_edge)`` from an arbitrary degree-2 corner.

    Walks straight along both incident edges of one corner in O(sqrt(V))
    time and verifies that both rays terminate at distinct corners with
    ``len(top_edge) * len(left_edge) == len(graph)``.
    """
    corners = [node for node, neighbors in graph.items() if len(neighbors) == 2]
    if len(corners) != 4:
        raise ValueError(f"Expected 4 corner lights, found {len(corners)}.")

    corner = corners[0]
    first_right, first_down = graph[corner]
    max_steps = len(graph) - 1
    top_edge = _walk_ray(graph, corner, first_right, max_steps)
    left_edge = _walk_ray(graph, corner, first_down, max_steps)

    corner_set = set(corners)
    if (
        top_edge[-1] not in corner_set
        or left_edge[-1] not in corner_set
        or top_edge[-1] == left_edge[-1]
        or len(top_edge) * len(left_edge) != len(graph)
    ):
        raise ValueError("Graph is not a valid rectangular grid.")
    return top_edge, left_edge


def part_one(text: str) -> int:
    """Find the ID of the light at the exact center of the grid.

    Traces the grid axes from a corner, steps inward from the midpoint of
    the top edge, and walks straight to ``(height // 2, width // 2)`` in
    O(sqrt(V)) time after parsing.

    Args:
        text: Raw puzzle input text.

    Returns:
        ID of the center light.

    Raises:
        ValueError: If the graph is empty, not a valid grid, or has an
            even side length with no unique center light.
    """
    graph = _parse_graph(text)
    if not graph:
        raise ValueError("Input graph is empty.")

    top_edge, left_edge = _extract_axes(graph)
    height, width = len(left_edge), len(top_edge)
    if width % 2 == 0 or height % 2 == 0:
        raise ValueError(f"Grid of size {height}x{width} has no unique center light.")

    mid_row, mid_col = height // 2, width // 2
    prev = top_edge[mid_col]
    inward = [
        nbr
        for nbr in graph[prev]
        if nbr != top_edge[mid_col - 1] and nbr != top_edge[mid_col + 1]
    ]
    if len(inward) != 1:
        raise ValueError(f"Expected a unique inward neighbor from light {prev}.")

    curr = inward[0]
    for _ in range(mid_row - 1):
        nxt = _step_straight(graph, prev, curr)
        if nxt is None:
            raise ValueError("Grid boundary reached before center.")
        prev, curr = curr, nxt
    return curr


def _locate_light(
    graph: Graph,
    node: int,
    top_index: Mapping[int, int],
    left_index: Mapping[int, int],
    max_steps: int,
) -> Point:
    """Find canonical ``(row, col)`` coordinates of a single light.

    Casts a straight ray from ``node`` along an arbitrary incident edge.
    If the ray hits ``top_index`` or ``left_index``, the hit index and
    step count give ``(row, col)`` directly. Otherwise the ray went toward
    the opposite boundary, so reversing through ``node`` is guaranteed to
    hit ``top_index`` or ``left_index`` in O(sqrt(V)) total steps.
    """
    if node in top_index:
        return 0, top_index[node]
    if node in left_index:
        return left_index[node], 0

    direction: int | None = next(iter(graph[node]))
    for _ in range(2):
        if direction is None:
            break
        ray = _walk_ray(graph, node, direction, max_steps)
        end, steps = ray[-1], len(ray) - 1
        if end in top_index:
            return steps, top_index[end]
        if end in left_index:
            return left_index[end], steps
        direction = _step_straight(graph, direction, node)

    raise ValueError(f"Could not locate light {node} on the grid.")


def _apply_symmetry(row: int, col: int, symmetry: Symmetry) -> Point:
    """Apply a dihedral symmetry to canonical ``(row, col)`` coordinates."""
    sign_x, sign_y, swap_axes = symmetry
    if swap_axes:
        return sign_x * col, sign_y * row
    return sign_x * row, sign_y * col


def _find_transform(
    coords: Mapping[int, Point],
    anchors: Mapping[int, Point],
) -> tuple[Symmetry, int, int]:
    """Find the unique dihedral symmetry and translation matching anchors."""
    anchor_items = list(anchors.items())
    first_node, (first_tx, first_ty) = anchor_items[0]
    first_row, first_col = coords[first_node]

    matches: list[tuple[Symmetry, int, int]] = []
    for symmetry in _DIHEDRAL_SYMMETRIES:
        rot_x, rot_y = _apply_symmetry(first_row, first_col, symmetry)
        offset_x = first_tx - rot_x
        offset_y = first_ty - rot_y
        if all(
            _apply_symmetry(*coords[node], symmetry)
            == (target_x - offset_x, target_y - offset_y)
            for node, (target_x, target_y) in anchor_items[1:]
        ):
            matches.append((symmetry, offset_x, offset_y))

    if len(matches) != 1:
        raise ValueError(f"Expected a unique grid orientation, found {len(matches)}.")
    return matches[0]


def part_two(
    text: str,
    *,
    anchors: Mapping[int, Point] | None = None,
    target_id: int = DEFAULT_TARGET_ID,
) -> str:
    """Find the oriented coordinates of the target light as ``x,y``.

    Traces the grid's top and left reference edges, locates only the
    anchor lights and ``target_id`` via ray casting in O(sqrt(V)) time
    per light, and solves the unique dihedral symmetry and translation
    aligning all anchors.

    Args:
        text: Raw puzzle input text.
        anchors: Optional mapping from light ID to known target ``(x, y)``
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

    needed = dict.fromkeys((*anchor_map, target_id))
    missing = [node for node in needed if node not in graph]
    if missing:
        raise ValueError(f"Missing light IDs in graph: {missing}.")

    top_edge, left_edge = _extract_axes(graph)
    top_index = {node: col for col, node in enumerate(top_edge)}
    left_index = {node: row for row, node in enumerate(left_edge)}
    max_steps = max(len(top_edge), len(left_edge)) - 1

    coords = {
        node: _locate_light(graph, node, top_index, left_index, max_steps)
        for node in needed
    }
    symmetry, offset_x, offset_y = _find_transform(coords, anchor_map)
    rot_x, rot_y = _apply_symmetry(*coords[target_id], symmetry)
    return f"{rot_x + offset_x},{rot_y + offset_y}"


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
