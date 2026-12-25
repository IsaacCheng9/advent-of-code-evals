"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

type Graph = dict[int, set[int]]

# Represent each point (x, y) as the complex number x + yj.
ANCHORS = {1: 47 + 30j, 2: 29 + 59j, 3: 56 + 35j}
TARGET = 2026


def parse_graph(text: str) -> Graph:
    """Parse the manual into an undirected adjacency mapping."""
    graph: Graph = defaultdict(set)
    for line in text.split():
        left, right = line.split("-")
        light = int(left)
        for neighbour in map(int, right.split(",")):
            graph[light].add(neighbour)
            graph[neighbour].add(light)
    return dict(graph)


def bfs_distances(graph: Graph, sources: Iterable[int]) -> dict[int, int]:
    """Map each light to its wire distance from the nearest source.

    Lights are inserted in visiting order, so the furthest light is last.
    """
    distances = dict.fromkeys(sources, 0)
    queue = list(distances)
    # Extend the queue during iteration to visit lights in distance order.
    for light in queue:
        next_distance = distances[light] + 1
        for neighbour in graph[light]:
            if neighbour not in distances:
                distances[neighbour] = next_distance
                queue.append(neighbour)
    return distances


def locate_light(text: str, anchors: dict[int, complex], target: int) -> str:
    """Orient the grid using anchor lights and locate the target light.

    Args:
        text: Puzzle input describing wire connections.
        anchors: Required position of each light that fixes the orientation.
        target: ID of the light to locate.

    Returns:
        Coordinates of the target light formatted as 'x,y'.

    Raises:
        ValueError: If no rotation or reflection satisfies the anchors.
    """
    graph = parse_graph(text)
    corner, *other_corners = (
        light for light, neighbours in graph.items() if len(neighbours) == 2
    )
    from_left = bfs_distances(graph, [corner])
    # The two adjacent corners are nearer than the diagonally opposite one.
    adjacent_corner = min(other_corners, key=from_left.__getitem__)
    from_right = bfs_distances(graph, [adjacent_corner])
    span = from_left[adjacent_corner]

    def grid_position(light: int) -> complex:
        # Wire distances in a full grid are Manhattan distances. With corners
        # at (0, 0) and (span, 0), left = x + y and right = span - x + y.
        left, right = from_left[light], from_right[light]
        return complex((left - right + span) // 2, (left + right - span) // 2)

    sources = [grid_position(light) for light in anchors]
    destinations = list(anchors.values())
    position = grid_position(target)

    # Try the grid and its mirror image under each quarter-turn rotation.
    for reflect in (False, True):
        if reflect:
            sources = [source.conjugate() for source in sources]
            position = position.conjugate()
        for rotation in (1, 1j, -1, -1j):
            shift = destinations[0] - rotation * sources[0]
            if [rotation * source + shift for source in sources] == destinations:
                result = rotation * position + shift
                return f"{int(result.real)},{int(result.imag)}"
    raise ValueError("No grid orientation satisfies the anchor positions.")


def part_one(text: str) -> int:
    """Find the ID of the light in the middle of the grid."""
    graph = parse_graph(text)
    boundary = (light for light, neighbours in graph.items() if len(neighbours) < 4)
    # The middle light is uniquely furthest from the boundary.
    return next(reversed(bfs_distances(graph, boundary)))


def part_two(text: str) -> str:
    """Find the coordinates of light 2026 in the oriented grid."""
    return locate_light(text, ANCHORS, TARGET)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
