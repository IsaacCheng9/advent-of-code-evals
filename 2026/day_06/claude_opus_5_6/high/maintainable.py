"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict, deque
from collections.abc import Iterator
from math import isqrt
from pathlib import Path

type Graph = dict[int, set[int]]
type Point = tuple[int, int]
type Layout = dict[int, Point]

ANCHORS: Layout = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
TARGET_LIGHT = 2026


def parse_graph(text: str) -> Graph:
    """Build an undirected adjacency map from the instruction manual."""
    graph: defaultdict[int, set[int]] = defaultdict(set)
    for line in text.splitlines():
        light_id, neighbour_ids = line.split("-")
        light = int(light_id)
        for neighbour in map(int, neighbour_ids.split(",")):
            graph[light].add(neighbour)
            graph[neighbour].add(light)
    return dict(graph)


def distances_from(graph: Graph, start: int) -> dict[int, int]:
    """Return the fewest wires between the start and every light."""
    distances = {start: 0}
    queue = deque([start])
    while queue:
        light = queue.popleft()
        for neighbour in graph[light]:
            if neighbour not in distances:
                distances[neighbour] = distances[light] + 1
                queue.append(neighbour)
    return distances


def lay_out_grid(graph: Graph) -> Layout:
    """Assign coordinates from (0, 0) upwards, in an arbitrary orientation.

    Place one corner at (0, 0) and an adjacent corner at (width, 0), where
    width is the number of wires along a side. A light at (x, y) is then
    x + y wires from the first corner and width - x + y from the second, so
    adding and subtracting the two distances isolates y and x.
    """
    width = isqrt(len(graph)) - 1
    # Corners are the only lights with exactly two connections.
    corners = [light for light, neighbours in graph.items() if len(neighbours) == 2]
    from_origin = distances_from(graph, corners[0])
    # The diagonally opposite corner is 2 * width away, so it never matches.
    adjacent_corner = next(corner for corner in corners if from_origin[corner] == width)
    from_adjacent = distances_from(graph, adjacent_corner)
    return {
        light: (
            (from_origin[light] - from_adjacent[light] + width) // 2,
            (from_origin[light] + from_adjacent[light] - width) // 2,
        )
        for light in graph
    }


def orientations(layout: Layout) -> Iterator[Layout]:
    """Yield the four rotations of the layout and their mirror images."""
    for _ in range(4):
        layout = {light: (-y, x) for light, (x, y) in layout.items()}
        yield layout
        yield {light: (-x, y) for light, (x, y) in layout.items()}


def translate_to(layout: Layout, light: int, position: Point) -> Layout:
    """Shift the whole layout so that the light lands on the position."""
    old_x, old_y = layout[light]
    new_x, new_y = position
    offset_x, offset_y = new_x - old_x, new_y - old_y
    return {other: (x + offset_x, y + offset_y) for other, (x, y) in layout.items()}


def align_to_anchors(layout: Layout, anchors: Layout) -> Layout:
    """Rotate, flip, and shift the layout to match the anchors.

    Args:
        layout: Coordinates of every light in an arbitrary orientation.
        anchors: Required coordinates by light ID. At least three lights that
            are not in a straight line are needed to fix the orientation.

    Returns:
        The coordinates of every light in the matching orientation.

    Raises:
        ValueError: If no orientation matches the anchors.
    """
    reference_light, reference_position = next(iter(anchors.items()))
    for oriented in orientations(layout):
        placed = translate_to(oriented, reference_light, reference_position)
        if all(placed[light] == position for light, position in anchors.items()):
            return placed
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
    layout = lay_out_grid(parse_graph(text))
    x, y = align_to_anchors(layout, ANCHORS)[TARGET_LIGHT]
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
