"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict, deque
from itertools import product
from pathlib import Path


def parse_graph(raw_input: str) -> dict[str, set[str]]:
    """Build an undirected adjacency map from the instruction manual."""
    graph: defaultdict[str, set[str]] = defaultdict(set)
    for line in raw_input.split():
        light, neighbours = line.split("-")
        for neighbour in neighbours.split(","):
            graph[light].add(neighbour)
            graph[neighbour].add(light)
    return dict(graph)


def distances_from(graph: dict[str, set[str]], start: str) -> dict[str, int]:
    """Return the wire distance from the start to every reachable light."""
    distances = {start: 0}
    queue = deque([start])
    while queue:
        light = queue.popleft()
        for neighbour in graph[light]:
            if neighbour not in distances:
                distances[neighbour] = distances[light] + 1
                queue.append(neighbour)
    return distances


def part_one(raw_input: str) -> int | str:
    """Return the ID of the light in the middle of the grid.

    Corners are the only lights with two neighbours, and the middle is the
    only light equidistant from all four of them.
    """
    graph = parse_graph(raw_input)
    corners = [light for light, adj in graph.items() if len(adj) == 2]
    corner_distances = [distances_from(graph, corner) for corner in corners]
    (middle,) = (
        light
        for light in graph
        if len({distances[light] for distances in corner_distances}) == 1
    )
    return int(middle)


def layout_grid(graph: dict[str, set[str]]) -> dict[str, tuple[int, int]]:
    """Assign each light its column and row in an arbitrary orientation.

    With the origin at one corner, the distances to it and to an adjacent
    corner are x + y and (side - x) + y, which solve directly for x and y.
    """
    corners = [light for light, adj in graph.items() if len(adj) == 2]
    from_origin = distances_from(graph, corners[0])
    # The opposite corner is twice as far away as the two adjacent ones.
    adjacent = min(corners[1:], key=from_origin.__getitem__)
    from_adjacent = distances_from(graph, adjacent)
    side = from_origin[adjacent]
    return {
        light: (
            (from_origin[light] - from_adjacent[light] + side) // 2,
            (from_origin[light] + from_adjacent[light] - side) // 2,
        )
        for light in graph
    }


def locate_light(
    raw_input: str, anchors: dict[str, tuple[int, int]], target: str
) -> tuple[int, int]:
    """Return the target's coordinates once the anchors are in position.

    Try all eight flips and rotations, translating each so that the first
    anchor lines up, and keep the one that also places the other anchors.
    """
    layout = layout_grid(parse_graph(raw_input))
    first, (first_x, first_y) = next(iter(anchors.items()))
    origin_x, origin_y = layout[first]
    offsets = {
        light: (layout[light][0] - origin_x, layout[light][1] - origin_y)
        for light in (*anchors, target)
    }
    matches = set()
    for swap, sign_x, sign_y in product((False, True), (1, -1), (1, -1)):
        placed = {
            light: (
                first_x + sign_x * (dy if swap else dx),
                first_y + sign_y * (dx if swap else dy),
            )
            for light, (dx, dy) in offsets.items()
        }
        if all(placed[light] == spot for light, spot in anchors.items()):
            matches.add(placed[target])
    (location,) = matches
    return location


def part_two(raw_input: str) -> int | str:
    """Return the coordinates of light 2026 in the oriented grid as 'x,y'."""
    anchors = {"1": (47, 30), "2": (29, 59), "3": (56, 35)}
    x, y = locate_light(raw_input, anchors, "2026")
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
