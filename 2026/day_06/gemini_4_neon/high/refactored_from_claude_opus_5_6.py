"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict
from collections.abc import Collection
from itertools import product
from math import isqrt
from pathlib import Path

type Graph = dict[int, set[int]]
type Point = tuple[int, int]
type Orientation = tuple[bool, int, int]

PART_TWO_ANCHORS: dict[int, Point] = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
PART_TWO_TARGET = 2026


def parse_graph(text: str) -> Graph:
    """Build an undirected adjacency map from the instruction manual.

    Args:
        text: Puzzle input with lines formatted as ``id-nbr1,nbr2,...``.

    Returns:
        Mapping from each light ID to its set of orthogonally adjacent IDs.
    """
    graph: defaultdict[int, set[int]] = defaultdict(set)
    for line in text.split():
        left, right = line.split("-")
        light = int(left)
        adjacent = graph[light]
        for token in right.split(","):
            neighbour = int(token)
            adjacent.add(neighbour)
            graph[neighbour].add(light)
    return dict(graph)


def _step_straight(graph: Graph, prev: int, curr: int) -> int:
    """Return the light directly ahead when stepping from prev to curr.

    In a rectangular grid graph, a straight continuation shares only curr as a
    common neighbour with prev, whereas a perpendicular turn forms a 2x2 cell
    with prev and therefore shares two common neighbours.

    Args:
        graph: Undirected grid adjacency map.
        prev: Previous light ID.
        curr: Current light ID adjacent to prev.

    Returns:
        Light ID one step further in the same straight direction.

    Raises:
        ValueError: If no straight continuation exists from prev through curr.
    """
    prev_adj = graph[prev]
    for neighbour in graph[curr]:
        if neighbour != prev and len(graph[neighbour] & prev_adj) == 1:
            return neighbour
    raise ValueError(f"No straight step from {prev} through {curr}.")


def _walk_straight(graph: Graph, prev: int, curr: int, steps: int) -> tuple[int, int]:
    """Advance straight across the grid for a fixed number of steps.

    Args:
        graph: Undirected grid adjacency map.
        prev: Light ID immediately behind curr.
        curr: Starting light ID.
        steps: Number of additional straight steps to take.

    Returns:
        Pair of ``(prev, curr)`` after taking the requested steps.
    """
    for _ in range(steps):
        prev, curr = curr, _step_straight(graph, prev, curr)
    return prev, curr


def distances_from(
    graph: Graph, start: int, targets: Collection[int] | None = None
) -> dict[int, int]:
    """Compute shortest wire distances from start via level-order BFS.

    Runs in O(V + E) worst-case time, stopping early at the first level where
    every light in targets has been reached.

    Args:
        graph: Undirected grid adjacency map.
        start: Source light ID.
        targets: Optional collection of light IDs that trigger early exit once
            all are discovered.

    Returns:
        Mapping from visited light IDs to their shortest distance from start.
    """
    distances = {start: 0}
    if targets is not None and all(t in distances for t in targets):
        return distances

    frontier = [start]
    dist = 0
    while frontier:
        dist += 1
        next_frontier: list[int] = []
        for light in frontier:
            for neighbour in graph[light]:
                if neighbour not in distances:
                    distances[neighbour] = dist
                    next_frontier.append(neighbour)
        if targets is not None and all(t in distances for t in targets):
            return distances
        frontier = next_frontier
    return distances


def part_one(text: str) -> int:
    """Return the ID of the light in the middle of the grid.

    Walk halfway along one outer edge from any corner, turn inward, and walk
    the same distance to the centre in O(n) steps after parsing.

    Args:
        text: Puzzle input describing the wire connections.

    Returns:
        ID of the centre light.
    """
    graph = parse_graph(text)
    half = (isqrt(len(graph)) - 1) // 2
    corner = next(light for light, adj in graph.items() if len(adj) == 2)
    first_step = next(iter(graph[corner]))
    prev, curr = _walk_straight(graph, corner, first_step, half - 1)
    # Turn 90 degrees inward: the interior neighbour completes a 2x2 cell with
    # prev and curr, so it shares two neighbours with prev.
    prev_adj = graph[prev]
    inward = next(
        nbr for nbr in graph[curr] if nbr != prev and len(graph[nbr] & prev_adj) == 2
    )
    _, middle = _walk_straight(graph, curr, inward, half - 1)
    return middle


def grid_coordinates(graph: Graph, lights: Collection[int]) -> dict[int, Point]:
    """Return arbitrary-orientation coordinates for the requested lights.

    Place one corner at (0, 0) and an adjacent corner at (steps, 0). A light
    at (x, y) is d0 = x + y steps from the origin corner and
    d1 = steps - x + y steps from the adjacent corner, so:
        x = (d0 - d1 + steps) // 2
        y = (d0 + d1 - steps) // 2

    Args:
        graph: Undirected grid adjacency map.
        lights: Light IDs whose coordinates are needed.

    Returns:
        Mapping from each requested light ID to its (x, y) grid coordinates.
    """
    steps = isqrt(len(graph)) - 1
    origin = next(light for light, adj in graph.items() if len(adj) == 2)
    first_step = next(iter(graph[origin]))
    _, adjacent = _walk_straight(graph, origin, first_step, steps - 1)
    from_origin = distances_from(graph, origin, lights)
    from_adjacent = distances_from(graph, adjacent, lights)
    return {
        light: (
            (from_origin[light] - from_adjacent[light] + steps) // 2,
            (from_origin[light] + from_adjacent[light] - steps) // 2,
        )
        for light in lights
    }


def _transform(point: Point, orientation: Orientation, offset: Point = (0, 0)) -> Point:
    """Apply a dihedral orientation and translation to a 2D point."""
    x, y = point
    swap, flip_x, flip_y = orientation
    dx, dy = offset
    if swap:
        return flip_x * y + dx, flip_y * x + dy
    return flip_x * x + dx, flip_y * y + dy


def locate_light(text: str, anchors: dict[int, Point], target: int) -> Point:
    """Return the target's coordinates once the grid matches the anchors.

    Args:
        text: Instruction manual describing the wires.
        anchors: Required coordinates by light ID. At least three non-collinear
            lights are needed to fix the orientation uniquely.
        target: ID of the light to locate.

    Returns:
        The (x, y) coordinates of the target light.

    Raises:
        ValueError: If anchors is empty or no orientation matches the anchors.
    """
    if not anchors:
        raise ValueError("At least one anchor light is required.")
    graph = parse_graph(text)
    coords = grid_coordinates(graph, (*anchors, target))
    ref_light, (ref_x, ref_y) = next(iter(anchors.items()))
    ref_coord = coords[ref_light]
    for orientation in product((False, True), (1, -1), (1, -1)):
        rx, ry = _transform(ref_coord, orientation)
        offset = (ref_x - rx, ref_y - ry)
        if all(
            _transform(coords[light], orientation, offset) == expected
            for light, expected in anchors.items()
        ):
            return _transform(coords[target], orientation, offset)
    raise ValueError("No grid orientation matches the anchor coordinates.")


def part_two(text: str) -> str:
    """Return the coordinates of light 2026 in the correctly oriented grid.

    Args:
        text: Puzzle input describing the wire connections.

    Returns:
        Comma-separated ``x,y`` coordinates of light 2026.
    """
    x, y = locate_light(text, PART_TWO_ANCHORS, PART_TWO_TARGET)
    return f"{x},{y}"


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input.txt")
    if not input_path.exists():
        input_path = Path(__file__).parents[2] / "input.txt"
    puzzle_input = input_path.read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
