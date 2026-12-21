"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict, deque
from itertools import product
from math import isqrt
from pathlib import Path


def parse_graph(text: str) -> dict[int, set[int]]:
    """Build an undirected adjacency map from the instruction manual."""
    graph: defaultdict[int, set[int]] = defaultdict(set)
    for line in text.split():
        light, neighbours = line.split("-")
        for neighbour in neighbours.split(","):
            graph[int(light)].add(int(neighbour))
            graph[int(neighbour)].add(int(light))
    return dict(graph)


def distances_from(graph: dict[int, set[int]], start: int) -> dict[int, int]:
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


def part_one(text: str) -> int | str:
    """Return the ID of the light in the middle of the grid.

    Corners are the only lights with two connections. In an n x n grid, being
    n - 1 steps from two opposite corners places a light on the diagonal
    between the other two, so only the middle is n - 1 steps from all four.
    """
    graph = parse_graph(text)
    steps = isqrt(len(graph)) - 1
    corners = [light for light, adjacent in graph.items() if len(adjacent) == 2]
    corner_distances = [distances_from(graph, corner) for corner in corners]
    (middle,) = (
        light
        for light in graph
        if all(distances[light] == steps for distances in corner_distances)
    )
    return middle


def lay_out_grid(graph: dict[int, set[int]]) -> dict[int, tuple[int, int]]:
    """Return coordinates for every light in an arbitrary orientation.

    With corners at (0, 0) and (steps, 0), a light at (x, y) is x + y steps
    from the first and steps - x + y from the second. Solve these for x and y.
    """
    steps = isqrt(len(graph)) - 1
    corners = [light for light, adjacent in graph.items() if len(adjacent) == 2]
    from_origin = distances_from(graph, corners[0])
    # The opposite corner is 2 * steps away, so this picks an adjacent one.
    adjacent_corner = next(c for c in corners if from_origin[c] == steps)
    from_adjacent = distances_from(graph, adjacent_corner)
    return {
        light: (
            (from_origin[light] - from_adjacent[light] + steps) // 2,
            (from_origin[light] + from_adjacent[light] - steps) // 2,
        )
        for light in graph
    }


def locate_light(
    text: str, anchors: dict[int, tuple[int, int]], target: int
) -> tuple[int, int]:
    """Return the target's coordinates once the grid matches the anchors.

    Args:
        text: Instruction manual describing the wires.
        anchors: Required coordinates by light ID. At least three lights that
            are not in a straight line are needed to fix the orientation.
        target: ID of the light to locate.

    Returns:
        The (x, y) coordinates of the target light.

    Raises:
        ValueError: If no orientation of the grid matches the anchors.
    """
    layout = lay_out_grid(parse_graph(text))
    reference, (reference_x, reference_y) = next(iter(anchors.items()))
    for swap, flip_x, flip_y in product((False, True), (1, -1), (1, -1)):
        oriented = {
            light: (flip_x * y, flip_y * x) if swap else (flip_x * x, flip_y * y)
            for light, (x, y) in layout.items()
        }
        # Translate the grid so that the reference light is in position.
        offset_x = reference_x - oriented[reference][0]
        offset_y = reference_y - oriented[reference][1]
        placed = {
            light: (x + offset_x, y + offset_y) for light, (x, y) in oriented.items()
        }
        if all(placed[light] == position for light, position in anchors.items()):
            return placed[target]
    raise ValueError("No grid orientation matches the anchor coordinates.")


def part_two(text: str) -> int | str | None:
    """Return the coordinates of light 2026 in the correctly oriented grid."""
    x, y = locate_light(text, {1: (47, 30), 2: (29, 59), 3: (56, 35)}, 2026)
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
