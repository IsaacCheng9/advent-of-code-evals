"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict
from pathlib import Path

type Graph = dict[int, list[int]]
type Point = tuple[int, int]

ANCHORS = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
TARGET_LIGHT = 2026


def parse_graph(raw_input: str) -> Graph:
    """Build an undirected adjacency map from the instruction manual.

    A connection listed from both ends must count once, as corners are
    identified by their number of neighbours.
    """
    graph: defaultdict[int, set[int]] = defaultdict(set)
    for line in raw_input.split():
        light_id, neighbour_ids = line.split("-")
        light = int(light_id)
        for neighbour in map(int, neighbour_ids.split(",")):
            graph[light].add(neighbour)
            graph[neighbour].add(light)
    return {light: list(neighbours) for light, neighbours in graph.items()}


def measure_distances(graph: Graph, start: int) -> dict[int, int]:
    """Return the wire distance from the start to every light."""
    distances = {start: 0}
    queue = [start]
    # Appending while iterating makes the list act as a FIFO queue.
    for light in queue:
        next_distance = distances[light] + 1
        for neighbour in graph[light]:
            if neighbour not in distances:
                distances[neighbour] = next_distance
                queue.append(neighbour)
    return distances


def lay_out_grid(graph: Graph) -> tuple[dict[int, Point], int]:
    """Assign each light a position in an arbitrary orientation.

    Place one corner at (0, 0) and an adjacent corner at (side, 0). The wire
    distances to them are x + y and (side - x) + y, so their difference gives
    x and their sum gives y.

    Returns:
        The position of each light, and the side length in wires.
    """
    origin, *other_corners = (
        light for light, neighbours in graph.items() if len(neighbours) == 2
    )
    from_origin = measure_distances(graph, origin)
    # The opposite corner is twice as far away as the two adjacent corners.
    adjacent = min(other_corners, key=from_origin.__getitem__)
    from_adjacent = measure_distances(graph, adjacent)
    side = from_origin[adjacent]
    positions = {
        light: (
            (side + distance - from_adjacent[light]) // 2,
            (distance + from_adjacent[light] - side) // 2,
        )
        for light, distance in from_origin.items()
    }
    return positions, side


def cross(a: Point, b: Point) -> int:
    """Return the 2D cross product of two vectors."""
    return a[0] * b[1] - a[1] * b[0]


def locate_light(
    positions: dict[int, Point], anchors: dict[int, Point], target: int
) -> Point:
    """Return the target's coordinates once the three anchors are in place.

    Express the target's offset from the first anchor as a combination of the
    other two anchors' offsets. Flips, rotations, and translations preserve
    the weights, so apply them to the anchors' final offsets. The anchors must
    not be collinear.
    """
    first, second, third = anchors
    origin_x, origin_y = positions[first]
    to_second, to_third, to_target = (
        (positions[light][0] - origin_x, positions[light][1] - origin_y)
        for light in (second, third, target)
    )

    # Solve for the weights with Cramer's rule, deferring the division by the
    # shared determinant to keep the arithmetic in exact integers.
    determinant = cross(to_second, to_third)
    second_weight = cross(to_target, to_third)
    third_weight = cross(to_second, to_target)
    x, y = (
        start
        + (second_weight * (second_end - start) + third_weight * (third_end - start))
        // determinant
        for start, second_end, third_end in zip(*anchors.values(), strict=True)
    )
    return x, y


def part_one(raw_input: str) -> int | str:
    """Return the ID of the light in the middle of the grid."""
    positions, side = lay_out_grid(parse_graph(raw_input))
    middle = (side // 2, side // 2)
    return next(light for light, spot in positions.items() if spot == middle)


def part_two(raw_input: str) -> int | str:
    """Return the target light's coordinates in the oriented grid as 'x,y'."""
    positions, _ = lay_out_grid(parse_graph(raw_input))
    x, y = locate_light(positions, ANCHORS, TARGET_LIGHT)
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
