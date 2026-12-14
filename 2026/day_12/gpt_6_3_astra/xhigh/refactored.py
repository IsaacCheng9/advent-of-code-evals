"""Find the shortest crossing of the recursively expanded workshop.

Place each door halfway between neighbouring tiles so adjacent rooms share
one vertex. Double the coordinates to keep these midpoints integral. Crossing
a floor tile via its centre costs two half steps, whatever the entry and exit.
"""

import sys
from collections import defaultdict
from heapq import heappop, heappush
from itertools import combinations
from math import inf

type Point = tuple[int, int]
type Routes = list[tuple[Point, Point, int]]
type Graph = dict[int, list[tuple[int, int]]]


def _door_routes(graph: Graph, doors: dict[int, Point]) -> Routes:
    """Find the shortest distance for each reachable pair of outer doors.

    Args:
        graph: Undirected paths through the child rooms.
        doors: Map from outer vertex IDs to positions, consumed by the search.

    Returns:
        One route per unordered pair, omitting isolated doors.
    """
    routes: Routes = []
    while len(doors) > 1:
        # Search only for pairs not covered by earlier Dijkstra runs.
        start, entrance = doors.popitem()
        remaining = len(doors)
        best = [inf] * len(graph)
        best[start] = 0
        queue = [(0, start)]
        while queue and remaining:
            distance, vertex = heappop(queue)
            if distance != best[vertex]:
                continue
            if vertex in doors:
                routes.append((entrance, doors[vertex], distance))
                remaining -= 1
            for neighbour, cost in graph[vertex]:
                candidate = distance + cost
                if candidate < best[neighbour]:
                    best[neighbour] = candidate
                    heappush(queue, (candidate, neighbour))
    return routes


def _compose(layout: list[str], rooms: dict[str, Routes], size: int) -> Routes:
    """Combine child routes at matching door coordinates.

    Args:
        layout: Grid of child room names.
        rooms: Routes through each child room type.
        size: Side length of a child room in doubled coordinates.

    Returns:
        Shortest routes between the outer doors of the combined room.
    """
    # Give coincident doors the same dense index for the distance table.
    indices: dict[Point, int] = {}
    graph: Graph = defaultdict(list)
    for row, names in enumerate(layout):
        top = row * size
        for col, name in enumerate(names):
            left = col * size
            for (r1, c1), (r2, c2), cost in rooms[name]:
                a = indices.setdefault((top + r1, left + c1), len(indices))
                b = indices.setdefault((top + r2, left + c2), len(indices))
                graph[a].append((b, cost))
                graph[b].append((a, cost))

    side = len(layout) * size
    doors = {i: p for p, i in indices.items() if 0 in p or side in p}
    return _door_routes(graph, doors)


def _solve(text: str, expansions: int) -> int:
    """Summarise each room type once per level, starting with floor tiles.

    Args:
        text: Workshop schematic.
        expansions: Number of expansions after deploying room T.

    Returns:
        Minimum crossing distance in whole steps.
    """
    templates = {}
    floors = {}
    for block in text.split('Room "')[1:]:
        title, template, floor = block.strip().split("\n\n")
        templates[title[0]] = template.splitlines()
        floors[title[0]] = floor.splitlines()

    tile_doors = ((0, 1), (1, 0), (1, 2), (2, 1))
    tile = [(a, b, 1) for a, b in combinations(tile_doors, 2)]
    rooms: dict[str, Routes] = {".": tile, "#": []}
    size = 2
    for level in range(expansions + 1):
        layouts = floors if level == 0 else templates
        rooms = {name: _compose(grid, rooms, size) for name, grid in layouts.items()}
        size *= len(layouts["T"])

    # Wrap the expanded rooms in the initial recursive deployment of T.
    workshop = _compose(templates["T"], rooms, size)
    width = size * len(templates["T"])
    # Start and finish at tile centres, trimming half a step at each end.
    return min(
        cost - 1
        for (_, col1), (_, col2), cost in workshop
        if {col1, col2} == {0, width}
    )


def part_one(text: str) -> int:
    """Find the shortest crossing after eight recursive expansions.

    Args:
        text: Workshop schematic with both diagrams for each room type.

    Returns:
        The fewest steps from the left edge to the right edge.
    """
    return _solve(text, 8)


def part_two(text: str) -> None:
    """Return None because the finale has only one part.

    Args:
        text: Unused workshop schematic.
    """


if __name__ == "__main__":
    print(part_one(sys.stdin.read()))
