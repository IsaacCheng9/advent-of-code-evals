"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict, deque
from itertools import product
from math import isqrt
from pathlib import Path

type Graph = dict[int, set[int]]
type Point = tuple[int, int]

ANCHORS: dict[int, Point] = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
TARGET_LIGHT = 2026


def parse_graph(text: str) -> Graph:
    """Build an undirected adjacency map from the instruction manual."""
    graph: defaultdict[int, set[int]] = defaultdict(set)
    for line in text.split():
        light_id, neighbour_ids = line.split("-")
        light = int(light_id)
        for neighbour in map(int, neighbour_ids.split(",")):
            graph[light].add(neighbour)
            graph[neighbour].add(light)
    return dict(graph)


def distances_from(graph: Graph, start: int) -> dict[int, int]:
    """Return the shortest wire distance from start to every light."""
    distances = {start: 0}
    queue = deque([start])
    while queue:
        light = queue.popleft()
        for neighbour in graph[light]:
            if neighbour not in distances:
                distances[neighbour] = distances[light] + 1
                queue.append(neighbour)
    return distances


def lay_out_grid(graph: Graph) -> dict[int, Point]:
    """Return coordinates for every light in an arbitrary orientation.

    Put one corner at (0, 0) and an adjacent corner at (side, 0), where side is
    the number of wires along an edge. A light at (x, y) is then x + y wires
    from the first corner and side - x + y from the second. Solve these for x
    and y.
    """
    side = isqrt(len(graph)) - 1
    # Corners are the only lights with two connections.
    origin, *other_corners = (
        light for light, neighbours in graph.items() if len(neighbours) == 2
    )
    from_origin = distances_from(graph, origin)
    # The opposite corner is 2 * side away, so this picks an adjacent one.
    adjacent = next(c for c in other_corners if from_origin[c] == side)
    from_adjacent = distances_from(graph, adjacent)
    return {
        light: (
            (from_origin[light] - from_adjacent[light] + side) // 2,
            (from_origin[light] + from_adjacent[light] - side) // 2,
        )
        for light in graph
    }


def locate_light(
    layout: dict[int, Point], anchors: dict[int, Point], target: int
) -> Point:
    """Return the target's coordinates once the grid matches the anchors.

    Args:
        layout: Coordinates of every light in an arbitrary orientation.
        anchors: Required coordinates by light ID. At least three lights that
            are not in a straight line are needed to fix the orientation.
        target: ID of the light to locate.

    Returns:
        The (x, y) coordinates of the target light.

    Raises:
        ValueError: If no orientation of the grid matches the anchors.
    """
    reference, (reference_x, reference_y) = next(iter(anchors.items()))
    origin_x, origin_y = layout[reference]
    # Measure from the reference light, which stays put in every orientation.
    offsets = {
        light: (layout[light][0] - origin_x, layout[light][1] - origin_y)
        for light in (*anchors, target)
    }
    # Swapping and flipping the axes gives all eight orientations.
    for swap, flip_x, flip_y in product((False, True), (1, -1), (1, -1)):
        placed = {
            light: (
                reference_x + flip_x * (dy if swap else dx),
                reference_y + flip_y * (dx if swap else dy),
            )
            for light, (dx, dy) in offsets.items()
        }
        if all(placed[light] == point for light, point in anchors.items()):
            return placed[target]
    raise ValueError("No grid orientation matches the anchor coordinates.")


def part_one(text: str) -> int:
    """Return the ID of the light in the middle of the grid."""
    layout = lay_out_grid(parse_graph(text))
    middle = isqrt(len(layout)) // 2
    return next(light for light, point in layout.items() if point == (middle, middle))


def part_two(text: str) -> str:
    """Return the coordinates of light 2026 in the correctly oriented grid."""
    layout = lay_out_grid(parse_graph(text))
    x, y = locate_light(layout, ANCHORS, TARGET_LIGHT)
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
