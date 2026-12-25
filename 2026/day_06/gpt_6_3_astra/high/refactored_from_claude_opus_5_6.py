"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict, deque
from collections.abc import Iterable
from itertools import product
from pathlib import Path

type Graph = dict[int, set[int]]
type Point = tuple[int, int]


def _parse_graph(text: str) -> Graph:
    """Build an undirected adjacency map, counting each wire only once."""
    graph: Graph = defaultdict(set)
    for line in text.split():
        source, neighbours = line.split("-")
        light = int(source)
        for neighbour in map(int, neighbours.split(",")):
            graph[light].add(neighbour)
            graph[neighbour].add(light)
    return graph


def _distances(graph: Graph, sources: Iterable[int]) -> dict[int, int]:
    """Find each light's shortest wire distance to any source."""
    queue = deque(sources)
    distances = dict.fromkeys(queue, 0)
    while queue:
        light = queue.popleft()
        distance = distances[light] + 1
        for neighbour in graph[light]:
            if neighbour not in distances:
                distances[neighbour] = distance
                queue.append(neighbour)
    return distances


def part_one(text: str) -> int:
    """Return the only light furthest from the boundary of the odd square."""
    graph = _parse_graph(text)
    boundary = (light for light, neighbours in graph.items() if len(neighbours) < 4)
    distances = _distances(graph, boundary)
    return max(distances, key=distances.__getitem__)


def _offsets(graph: Graph, reference: int, lights: Iterable[int]) -> dict[int, Point]:
    """Find offsets from the reference in an arbitrary grid orientation.

    Treat two adjacent corners as (0, 0) and (s, 0). Their distances to
    (x, y) are x + y and s - x + y. Relative to the reference, the changes
    in those distances are dx + dy and -dx + dy respectively.
    """
    corners = [light for light, neighbours in graph.items() if len(neighbours) == 2]
    first = _distances(graph, [corners.pop()])
    # The opposite corner is twice as far away as either adjacent corner.
    adjacent = min(corners, key=first.__getitem__)
    second = _distances(graph, [adjacent])

    offsets = {}
    for light in lights:
        a = first[light] - first[reference]
        b = second[light] - second[reference]
        offsets[light] = ((a - b) // 2, (a + b) // 2)
    return offsets


def locate_light(text: str, anchors: dict[int, Point], target: int) -> Point:
    """Locate the target using the known positions of the anchors.

    Args:
        text: Instruction manual describing the wires.
        anchors: Coordinates by light ID that uniquely fix the orientation.
        target: ID of the light to locate.

    Returns:
        The target's (x, y) coordinates.

    Raises:
        ValueError: If no orientation matches all anchors.
    """
    reference, (x0, y0) = next(iter(anchors.items()))
    offsets = _offsets(_parse_graph(text), reference, anchors.keys() | {target})

    # Swap the axes and choose their signs to try all eight orientations.
    for swap, sx, sy in product((False, True), (1, -1), (1, -1)):
        placed = {}
        for light, (dx, dy) in offsets.items():
            if swap:
                dx, dy = dy, dx
            placed[light] = (x0 + sx * dx, y0 + sy * dy)
        if all(placed[light] == point for light, point in anchors.items()):
            return placed[target]
    raise ValueError("No grid orientation matches the anchor coordinates.")


def part_two(text: str) -> str:
    """Return the coordinates of light 2026 in the correctly oriented grid."""
    anchors = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
    x, y = locate_light(text, anchors, 2026)
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = Path(__file__).with_name("input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
