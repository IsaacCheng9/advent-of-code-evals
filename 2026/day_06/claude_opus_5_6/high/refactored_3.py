"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict
from math import isqrt
from pathlib import Path

type Graph = dict[int, set[int]]
type Point = tuple[int, int]

ANCHORS = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
TARGET_LIGHT = 2026


def parse_graph(text: str) -> Graph:
    """Build an undirected adjacency map from the instruction manual."""
    graph: defaultdict[int, set[int]] = defaultdict(set)
    for line in text.split():
        source, targets = line.split("-")
        light = int(source)
        for neighbour in map(int, targets.split(",")):
            graph[light].add(neighbour)
            graph[neighbour].add(light)
    return graph


def distances_from(graph: Graph, start: int) -> dict[int, int]:
    """Return the shortest wire distance from start to every light."""
    distances = {start: 0}
    queue = [start]
    # The loop also visits the lights appended while it runs.
    for light in queue:
        next_distance = distances[light] + 1
        for neighbour in graph[light]:
            if neighbour not in distances:
                distances[neighbour] = next_distance
                queue.append(neighbour)
    return distances


def lay_out_grid(graph: Graph) -> dict[int, Point]:
    """Return coordinates for every light in an arbitrary orientation.

    Put one corner at (0, 0) and a neighbouring corner at (side, 0), where side
    is the number of wires along an edge. A light at (x, y) is then x + y wires
    from the first corner and side - x + y from the second, which gives two
    equations to solve for x and y.
    """
    side = isqrt(len(graph)) - 1
    corners = [light for light, adjacent in graph.items() if len(adjacent) == 2]
    from_origin = distances_from(graph, corners[0])
    # The opposite corner is 2 * side wires away, so this skips it.
    second_corner = next(c for c in corners if from_origin[c] == side)
    from_second = distances_from(graph, second_corner)
    return {
        light: (
            (distance - from_second[light] + side) // 2,
            (distance + from_second[light] - side) // 2,
        )
        for light, distance in from_origin.items()
    }


def locate_light(
    layout: dict[int, Point], anchors: dict[int, Point], target: int
) -> Point:
    """Return the target's coordinates once the grid is moved onto the anchors.

    Write the target's offset from the first anchor as a combination of the
    offsets to the other two. Rotating, flipping, and translating the grid all
    preserve that combination, so it also holds for the final coordinates.

    Args:
        layout: Coordinates of every light in any orientation.
        anchors: Final coordinates of three lights that are not in a line.
        target: ID of the light to locate.

    Returns:
        The final (x, y) coordinates of the target light.
    """
    (ax, ay), (bx, by), (cx, cy) = (layout[light] for light in anchors)
    tx, ty = layout[target]
    # Solve target - a = (m * (b - a) + n * (c - a)) / scale by Cramer's rule.
    scale = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    m = (tx - ax) * (cy - ay) - (ty - ay) * (cx - ax)
    n = (bx - ax) * (ty - ay) - (by - ay) * (tx - ax)

    (ax, ay), (bx, by), (cx, cy) = anchors.values()
    return (
        ax + (m * (bx - ax) + n * (cx - ax)) // scale,
        ay + (m * (by - ay) + n * (cy - ay)) // scale,
    )


def part_one(text: str) -> int:
    """Return the ID of the light in the middle of the grid."""
    layout = lay_out_grid(parse_graph(text))
    centre = isqrt(len(layout)) // 2
    return next(light for light, point in layout.items() if point == (centre, centre))


def part_two(text: str) -> str:
    """Return the target light's coordinates in the correctly oriented grid."""
    x, y = locate_light(lay_out_grid(parse_graph(text)), ANCHORS, TARGET_LIGHT)
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
