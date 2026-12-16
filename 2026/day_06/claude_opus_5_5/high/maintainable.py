"""Advent of Code 2026 Day 6: Obscured Airfield.

The manual describes a square grid of lights as an undirected graph. The
four corners are the only lights with exactly two neighbours, so breadth-
first distances from two adjacent corners pin down every light's grid
coordinates (Manhattan distances in a grid with no holes).
"""

import sys
from collections import deque
from collections.abc import Callable, Iterator
from pathlib import Path

type Graph = dict[int, set[int]]
type Point = tuple[int, int]
type Symmetry = Callable[[Point], Point]

ANCHORS: dict[int, Point] = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
TARGET_LIGHT = 2026


def parse(text: str) -> Graph:
    """Build an undirected adjacency map from the instruction manual.

    Each line has the form 'id-neighbour,neighbour,...'; the neighbour list
    may be empty.
    """
    graph: Graph = {}
    for line in text.split():
        light, _, neighbours = line.partition("-")
        source = int(light)
        graph.setdefault(source, set())
        for neighbour in map(int, filter(None, neighbours.split(","))):
            graph[source].add(neighbour)
            graph.setdefault(neighbour, set()).add(source)
    return graph


def distances_from(graph: Graph, start: int) -> dict[int, int]:
    """Return the shortest-path distance from start to every light."""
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
    """Return the four corner lights, the only ones with two neighbours."""
    corners = [light for light, adjacent in graph.items() if len(adjacent) == 2]
    if len(corners) != 4:
        raise ValueError(f"Expected 4 corners, found {len(corners)}")
    return corners


def grid_positions(graph: Graph) -> dict[int, Point]:
    """Assign unit grid coordinates to every light.

    Place a corner A at (0, 0) and an adjacent corner B at (side, 0). For a
    light at (x, y), dist(A) = x + y and dist(B) = (side - x) + y, so
    x = (dist(A) - dist(B) + side) / 2 and y = (dist(A) + dist(B) - side) / 2.
    The nearest other corner to A is adjacent to it (the opposite corner is
    twice as far).
    """
    first, *others = find_corners(graph)
    from_first = distances_from(graph, first)
    second = min(others, key=from_first.__getitem__)
    side = from_first[second]
    from_second = distances_from(graph, second)
    return {
        light: (
            (from_first[light] - from_second[light] + side) // 2,
            (from_first[light] + from_second[light] - side) // 2,
        )
        for light in graph
    }


def part_one(text: str) -> int | str:
    """Return the light in the middle of the grid.

    The centre is the only light equidistant from all four corners.
    """
    graph = parse(text)
    corner_distances = [distances_from(graph, corner) for corner in find_corners(graph)]
    centres = [
        light
        for light in graph
        if len({distances[light] for distances in corner_distances}) == 1
    ]
    if len(centres) != 1:
        raise ValueError(f"Expected one centre light, found {centres}")
    return centres[0]


def symmetries() -> Iterator[Symmetry]:
    """Yield the 8 rotations and reflections of the square about the origin."""
    for swap in (False, True):
        for sign_x in (1, -1):
            for sign_y in (1, -1):
                yield (
                    lambda p, swap=swap, sx=sign_x, sy=sign_y: (
                        (sx * p[1], sy * p[0]) if swap else (sx * p[0], sy * p[1])
                    )
                )


def fit_scale(grid_offset: Point, world_offset: Point) -> int | None:
    """Return the positive integer k with k * grid_offset == world_offset.

    Return None when no such k exists.
    """
    (gx, gy), (wx, wy) = grid_offset, world_offset
    grid_step, world_step = (gx, wx) if gx else (gy, wy)
    if grid_step == 0 or world_step % grid_step:
        return None
    scale = world_step // grid_step
    if scale <= 0 or (scale * gx, scale * gy) != world_offset:
        return None
    return scale


def place_light(
    positions: dict[int, Point], anchors: dict[int, Point], target: int
) -> Point:
    """Map a light's grid position into world coordinates.

    The world placement is grid position -> symmetry -> uniform scale ->
    translation. Use the first anchor as the origin, fix the scale from the
    second, and accept a symmetry only if every anchor then lands exactly
    where required.

    Raises:
        ValueError: If the anchors are not matched by exactly one placement.
    """
    (origin, (wx, wy)), (reference, reference_world), *_ = anchors.items()
    ox, oy = positions[origin]
    lights = [*anchors, target]
    grid_offsets = {
        light: (positions[light][0] - ox, positions[light][1] - oy) for light in lights
    }
    reference_offset = (reference_world[0] - wx, reference_world[1] - wy)

    placements = []
    for symmetry in symmetries():
        offsets = {light: symmetry(grid_offsets[light]) for light in lights}
        scale = fit_scale(offsets[reference], reference_offset)
        if scale is None:
            continue
        world = {
            light: (wx + scale * dx, wy + scale * dy)
            for light, (dx, dy) in offsets.items()
        }
        if all(world[light] == point for light, point in anchors.items()):
            placements.append(world[target])

    if len(placements) != 1:
        raise ValueError(f"Expected one placement, found {placements}")
    return placements[0]


def part_two(text: str) -> int | str:
    """Return the 'x,y' coordinates of light 2026 once the grid is oriented."""
    positions = grid_positions(parse(text))
    x, y = place_light(positions, ANCHORS, TARGET_LIGHT)
    return f"{x},{y}"


if __name__ == "__main__":
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "input.txt")
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
