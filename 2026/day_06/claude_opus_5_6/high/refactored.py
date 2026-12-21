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
    graph: Graph = defaultdict(set)
    for line in text.splitlines():
        light_id, neighbour_ids = line.split("-")
        light = int(light_id)
        for neighbour in map(int, neighbour_ids.split(",")):
            graph[light].add(neighbour)
            graph[neighbour].add(light)
    return graph


def distances_from(graph: Graph, start: int) -> dict[int, int]:
    """Return the fewest wires between start and every light."""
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
    """Return coordinates for every light, in an arbitrary orientation.

    Place one corner at (0, 0) and a neighbouring corner at (width, 0). A light
    at (x, y) is then x + y wires from the first and width - x + y from the
    second, which gives two equations to solve for x and y.
    """
    # Corners are the only lights with exactly two connections.
    origin, *other_corners = (
        light for light, neighbours in graph.items() if len(neighbours) == 2
    )
    from_origin = distances_from(graph, origin)
    # The diagonally opposite corner is twice as far away as the other two.
    second_corner = min(other_corners, key=from_origin.__getitem__)
    from_second = distances_from(graph, second_corner)
    width = from_origin[second_corner]
    return {
        light: (
            (from_origin[light] - from_second[light] + width) // 2,
            (from_origin[light] + from_second[light] - width) // 2,
        )
        for light in graph
    }


def locate_light(
    layout: dict[int, Point], anchors: dict[int, Point], target: int
) -> Point:
    """Return the target's coordinates once the grid matches the anchors.

    Measure positions relative to one anchor so that only the grid's eight
    flips and rotations need checking, without a separate translation.

    Args:
        layout: Coordinates of every light in an arbitrary orientation.
        anchors: Required coordinates by light ID. Include at least three
            lights that are not in a straight line to fix the orientation.
        target: ID of the light to locate.

    Raises:
        ValueError: If no orientation of the grid matches the anchors.
    """
    pivot, (anchor_x, anchor_y) = next(iter(anchors.items()))
    pivot_x, pivot_y = layout[pivot]
    offsets = {
        light: (layout[light][0] - pivot_x, layout[light][1] - pivot_y)
        for light in (*anchors, target)
    }
    for swap_axes, sign_x, sign_y in product((False, True), (1, -1), (1, -1)):
        placed = {
            light: (
                anchor_x + sign_x * (dy if swap_axes else dx),
                anchor_y + sign_y * (dx if swap_axes else dy),
            )
            for light, (dx, dy) in offsets.items()
        }
        if all(placed[light] == position for light, position in anchors.items()):
            return placed[target]
    raise ValueError("No grid orientation matches the anchor coordinates.")


def part_one(text: str) -> int:
    """Return the ID of the light in the middle of the grid."""
    layout = lay_out_grid(parse_graph(text))
    middle = isqrt(len(layout)) // 2
    return next(
        light for light, position in layout.items() if position == (middle, middle)
    )


def part_two(text: str) -> str:
    """Return the target light's coordinates in the correctly oriented grid."""
    x, y = locate_light(lay_out_grid(parse_graph(text)), ANCHORS, TARGET_LIGHT)
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
