"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict, deque
from collections.abc import Iterable
from itertools import product
from pathlib import Path

type Graph = dict[int, set[int]]
type Point = tuple[int, int]

ANCHORS = {1: (47, 30), 2: (29, 59), 3: (56, 35)}


def _parse(text: str) -> Graph:
    """Record each wire at both ends, counting repeated wires only once."""
    graph: Graph = defaultdict(set)
    for line in text.splitlines():
        if not line.strip():
            continue
        source, neighbours = line.split("-")
        light = int(source)
        for neighbour in map(int, neighbours.split(",")):
            graph[light].add(neighbour)
            graph[neighbour].add(light)
    return graph


def _distances(graph: Graph, starts: Iterable[int]) -> dict[int, int]:
    """Find each light's shortest distance to any starting light by BFS."""
    distance = dict.fromkeys(starts, 0)
    queue = deque(distance)
    while queue:
        light = queue.popleft()
        next_distance = distance[light] + 1
        for neighbour in graph[light]:
            if neighbour not in distance:
                distance[neighbour] = next_distance
                queue.append(neighbour)
    return distance


def part_one(text: str) -> int:
    """Find the unique light furthest from the boundary.

    Args:
        text: Wire connections for an odd-sided square grid.

    Returns:
        The ID of the centre light.

    Raises:
        ValueError: If the grid has no unique centre.
    """
    graph = _parse(text)
    boundary = [light for light, neighbours in graph.items() if len(neighbours) < 4]
    depth = _distances(graph, boundary)
    if not depth or len(depth) != len(graph):
        raise ValueError("Some lights cannot reach the boundary.")
    deepest = max(depth.values())
    centres = [light for light, d in depth.items() if d == deepest]
    if len(centres) != 1:
        raise ValueError("Expected a unique centre light.")
    return centres[0]


def _grid_axes(
    graph: Graph, lights: Iterable[int]
) -> tuple[dict[int, int], dict[int, int]]:
    """Find local coordinates for selected lights using two adjacent corners.

    Args:
        graph: Undirected connections in the square grid.
        lights: IDs of the lights to locate.

    Returns:
        Two mappings from light ID to position along each grid axis.
    """
    corners = [light for light, neighbours in graph.items() if len(neighbours) == 2]
    if len(corners) != 4:
        raise ValueError("Expected four grid corners.")

    origin, *others = corners
    left = _distances(graph, [origin])
    adjacent = min(others, key=lambda corner: left[corner])
    right = _distances(graph, [adjacent])
    span = left[adjacent]

    # Solve left = x + y and right = (span - x) + y.
    x: dict[int, int] = {}
    y: dict[int, int] = {}
    for light in lights:
        if light not in left:
            raise ValueError(f"Cannot reach light {light} from the grid corner.")
        x[light] = (left[light] - right[light] + span) // 2
        y[light] = left[light] - x[light]
    return x, y


def _locate(text: str, anchors: dict[int, Point], target: int) -> str:
    """Match the grid axes and their directions to the known coordinates.

    Args:
        text: Wire connections for the square grid.
        anchors: Known coordinates by light ID.
        target: ID of the light to locate.

    Returns:
        The target coordinates formatted as 'x,y'.

    Raises:
        ValueError: If the anchors do not fix a unique orientation.
    """
    a, b = _grid_axes(_parse(text), [*anchors, target])
    reference = next(iter(anchors))
    x0, y0 = anchors[reference]
    matches = []
    for x, y in ((a, b), (b, a)):
        for sx, sy in product((1, -1), repeat=2):
            # Translate the reference light into place, then check the rest.
            dx = x0 - sx * x[reference]
            dy = y0 - sy * y[reference]
            if all(
                (sx * x[light] + dx, sy * y[light] + dy) == point
                for light, point in anchors.items()
            ):
                matches.append((sx * x[target] + dx, sy * y[target] + dy))

    if len(matches) != 1:
        raise ValueError("Expected a unique grid orientation.")
    x_target, y_target = matches[0]
    return f"{x_target},{y_target}"


def part_two(text: str) -> str:
    """Locate light 2026 after orienting the grid.

    Args:
        text: Wire connections for the square grid.

    Returns:
        The coordinates of light 2026 formatted as 'x,y'.
    """
    return _locate(text, ANCHORS, 2026)


if __name__ == "__main__":
    puzzle_input = Path(__file__).with_name("input.txt").read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
