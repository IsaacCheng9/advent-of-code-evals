"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict, deque
from pathlib import Path
from typing import NamedTuple

type Graph = dict[int, set[int]]
type Layout = dict[int, Point]

TARGET_LIGHT = 2026


class Point(NamedTuple):
    """Represent a position, or an offset between two positions."""

    x: int
    y: int


ANCHORS = {1: Point(47, 30), 2: Point(29, 59), 3: Point(56, 35)}

# Each orientation (a, b, c, d) maps an offset (x, y) to
# (a * x + b * y, c * x + d * y).
ORIENTATIONS = (
    # Keep the axes, optionally flipping each one.
    (1, 0, 0, 1),
    (1, 0, 0, -1),
    (-1, 0, 0, 1),
    (-1, 0, 0, -1),
    # Swap the axes, optionally flipping each one.
    (0, 1, 1, 0),
    (0, 1, -1, 0),
    (0, -1, 1, 0),
    (0, -1, -1, 0),
)


def parse_graph(raw_input: str) -> Graph:
    """Build an undirected adjacency map from the instruction manual."""
    graph: defaultdict[int, set[int]] = defaultdict(set)
    for line in raw_input.splitlines():
        light_id, neighbour_ids = line.split("-")
        light = int(light_id)
        for neighbour in map(int, neighbour_ids.split(",")):
            graph[light].add(neighbour)
            graph[neighbour].add(light)
    return dict(graph)


def distances_from(graph: Graph, start: int) -> dict[int, int]:
    """Return the number of wires from the start to each light."""
    distances = {start: 0}
    queue = deque([start])
    while queue:
        light = queue.popleft()
        for neighbour in graph[light]:
            if neighbour not in distances:
                distances[neighbour] = distances[light] + 1
                queue.append(neighbour)
    return distances


def layout_grid(graph: Graph) -> Layout:
    """Assign grid coordinates to each light in an arbitrary orientation.

    Place one corner at (0, 0) and an adjacent corner at (side, 0). The wire
    distances from a light at (x, y) to these corners are x + y and
    (side - x) + y respectively, which can be solved for x and y.

    Args:
        graph: Adjacency map of a square grid of lights.

    Returns:
        The position of each light, with both axes running from 0 to side.
    """
    # Corners are the only lights with exactly two neighbours.
    origin, *other_corners = (
        light for light, neighbours in graph.items() if len(neighbours) == 2
    )
    from_origin = distances_from(graph, origin)
    # The diagonally opposite corner is twice as far as the adjacent ones.
    adjacent = min(other_corners, key=lambda corner: from_origin[corner])
    from_adjacent = distances_from(graph, adjacent)
    side = from_origin[adjacent]

    return {
        light: Point(
            x=(from_origin[light] - from_adjacent[light] + side) // 2,
            y=(from_origin[light] + from_adjacent[light] - side) // 2,
        )
        for light in graph
    }


def find_middle_light(layout: Layout) -> int:
    """Return the ID of the light at the centre of the grid."""
    middle = max(position.x for position in layout.values()) // 2
    return next(
        light for light, position in layout.items() if position == (middle, middle)
    )


def orient_layout(layout: Layout, anchors: Layout) -> Layout:
    """Flip, rotate, and translate the layout to line up with the anchors.

    Args:
        layout: Position of each light in an arbitrary orientation.
        anchors: Required positions of some lights, which must not all lie on
            one line for the orientation to be unique.

    Returns:
        The position of each light in the required orientation.

    Raises:
        ValueError: If no orientation satisfies every anchor.
    """
    # Pin one anchor in place so that only the orientation is unknown.
    pivot, pivot_target = next(iter(anchors.items()))
    pivot_source = layout[pivot]

    offsets = {
        light: Point(position.x - pivot_source.x, position.y - pivot_source.y)
        for light, position in layout.items()
    }

    for a, b, c, d in ORIENTATIONS:
        oriented = {
            light: Point(
                x=pivot_target.x + a * dx + b * dy,
                y=pivot_target.y + c * dx + d * dy,
            )
            for light, (dx, dy) in offsets.items()
        }
        if all(oriented[light] == anchors[light] for light in anchors):
            return oriented

    raise ValueError("No orientation satisfies every anchor.")


def part_one(raw_input: str) -> int:
    """Return the ID of the light in the middle of the grid."""
    return find_middle_light(layout_grid(parse_graph(raw_input)))


def part_two(raw_input: str) -> str:
    """Return the target light's coordinates in the oriented grid as 'x,y'."""
    layout = layout_grid(parse_graph(raw_input))
    position = orient_layout(layout, ANCHORS)[TARGET_LIGHT]
    return f"{position.x},{position.y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
