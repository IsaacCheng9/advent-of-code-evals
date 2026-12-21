"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict, deque
from itertools import product
from pathlib import Path

type Graph = dict[int, set[int]]
type Point = tuple[int, int]

ANCHORS: dict[int, Point] = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
TARGET_LIGHT = 2026


def parse_graph(text: str) -> Graph:
    """Build an undirected adjacency map from the instruction manual."""
    graph: Graph = defaultdict(set)
    for line in text.split():
        light, neighbours = line.split("-")
        for neighbour in neighbours.split(","):
            graph[int(light)].add(int(neighbour))
            graph[int(neighbour)].add(int(light))
    return dict(graph)


def distances_from(graph: Graph, start: int) -> dict[int, int]:
    """Return the number of wires from the start to every reachable light."""
    distances = {start: 0}
    queue = deque([start])
    while queue:
        light = queue.popleft()
        for neighbour in graph[light]:
            if neighbour not in distances:
                distances[neighbour] = distances[light] + 1
                queue.append(neighbour)
    return distances


def find_corners(graph: Graph) -> list[int]:
    """Return the four corners, which are the only lights with two wires."""
    corners = [light for light, wires in graph.items() if len(wires) == 2]
    if len(corners) != 4:
        raise ValueError(f"Expected 4 corners, found {len(corners)}")
    return corners


def lay_out_grid(graph: Graph) -> dict[int, Point]:
    """Place every light on a square grid in an arbitrary orientation.

    Put one corner at (0, 0) and an adjacent corner at (side, 0). A light at
    (x, y) is then x + y wires from the first and (side - x) + y wires from
    the second, so the two distances determine both coordinates.
    """
    origin, *others = find_corners(graph)
    from_origin = distances_from(graph, origin)
    adjacent = min(others, key=from_origin.__getitem__)
    from_adjacent = distances_from(graph, adjacent)
    side = from_origin[adjacent]

    layout = {}
    for light, distance in from_origin.items():
        x = (distance - from_adjacent[light] + side) // 2
        layout[light] = (x, distance - x)
    return layout


def orient_grid(
    layout: dict[int, Point], anchors: dict[int, Point]
) -> dict[int, Point]:
    """Flip, rotate, and shift the layout so every anchor light lines up.

    The eight symmetries of a square are an optional axis swap combined with
    an optional negation of each axis. For each one, the first anchor fixes
    the shift and the remaining anchors confirm or reject the orientation.
    """
    first, (first_x, first_y) = next(iter(anchors.items()))
    for swap, sign_x, sign_y in product((False, True), (1, -1), (1, -1)):
        turned = {
            light: (sign_x * y, sign_y * x) if swap else (sign_x * x, sign_y * y)
            for light, (x, y) in layout.items()
        }
        shift_x = first_x - turned[first][0]
        shift_y = first_y - turned[first][1]
        placed = {light: (x + shift_x, y + shift_y) for light, (x, y) in turned.items()}
        if all(placed[light] == point for light, point in anchors.items()):
            return placed
    raise ValueError("No orientation matches the anchor coordinates")


def part_one(text: str) -> int | str:
    """Return the ID of the light in the middle of the grid.

    Wire distance in a full grid equals Manhattan distance, so the middle is
    the only light that is equidistant from all four corners.
    """
    graph = parse_graph(text)
    from_corners = [distances_from(graph, corner) for corner in find_corners(graph)]
    middles = [
        light
        for light in graph
        if len({distances[light] for distances in from_corners}) == 1
    ]
    if len(middles) != 1:
        raise ValueError(f"Expected 1 middle light, found {len(middles)}")
    return middles[0]


def part_two(text: str) -> int | str:
    """Return the "x,y" coordinates of light 2026 in the oriented grid."""
    placed = orient_grid(lay_out_grid(parse_graph(text)), ANCHORS)
    x, y = placed[TARGET_LIGHT]
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
