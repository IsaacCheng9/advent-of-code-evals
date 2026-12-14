"""Find the shortest crossing of the recursively expanded workshop."""

import sys
from heapq import heappop, heappush

type Point = tuple[int, int]
type Graph = dict[Point, dict[Point, int]]


def _distances(graph: Graph, start: Point, doors: set[Point]) -> dict[Point, int]:
    """Use Dijkstra's algorithm to find the distance to each other door."""
    queue = [(0, start)]
    visited = set()
    result = {}
    while queue:
        distance, point = heappop(queue)
        if point in visited:
            continue
        visited.add(point)
        if point in doors and point != start:
            result[point] = distance
        for neighbour, cost in graph[point].items():
            if neighbour not in visited:
                heappush(queue, (distance + cost, neighbour))
    return result


def _compose(layout: list[str], rooms: dict[str, Graph], size: int) -> Graph:
    """Replace a grid of rooms with shortest paths between its outer doors.

    Args:
        layout: Room names in each row.
        rooms: Boundary distances for each type of child room.
        size: Side length of one child room in floor tiles.

    Returns:
        Distances between reachable pairs of doors in the combined room.
    """
    graph: Graph = {}
    for i, row in enumerate(layout):
        for j, name in enumerate(row):
            top, left = i * size, j * size
            for (r, c), paths in rooms[name].items():
                graph[top + r, left + c] = {
                    (top + y, left + x): cost for (y, x), cost in paths.items()
                }

    # Join adjacent floor tiles across seams, counting each step once.
    for (r, c), paths in graph.items():
        for neighbour in ((r - 1, c), (r, c - 1)):
            if neighbour in graph:
                paths[neighbour] = 1
                graph[neighbour][r, c] = 1

    last = len(layout) * size - 1
    doors = {p for p in graph if 0 in p or last in p}
    summary = {}
    for door in doors:
        # Discard dead ends. A crossing must leave by a different door.
        if paths := _distances(graph, door, doors):
            summary[door] = paths
    return summary


def _solve(text: str, expansions: int) -> int:
    """Build room summaries from floor tiles up to the entire workshop."""
    recursive = {}
    mundane = {}
    for block in text.split('Room "')[1:]:
        title, template, floor = block.strip().split("\n\n")
        recursive[title[0]] = template.splitlines()
        mundane[title[0]] = floor.splitlines()

    tiles: dict[str, Graph] = {".": {(0, 0): {}}, "#": {}}
    rooms = {name: _compose(grid, tiles, 1) for name, grid in mundane.items()}
    size = len(mundane["T"])

    for _ in range(expansions):
        rooms = {name: _compose(grid, rooms, size) for name, grid in recursive.items()}
        size *= len(recursive["T"])

    # Deploy the initial T template around the expanded rooms.
    workshop = _compose(recursive["T"], rooms, size)
    last = size * len(recursive["T"]) - 1
    return min(
        distance
        for (_, col), paths in workshop.items()
        if col == 0
        for (_, end_col), distance in paths.items()
        if end_col == last
    )


def part_one(text: str) -> int | str:
    """Find the shortest crossing after eight recursive expansions.

    Args:
        text: Workshop schematic with both diagrams for each room type.

    Returns:
        The fewest steps from the left edge to the right edge.
    """
    return _solve(text, 8)


def part_two(text: str) -> int | str | None:
    """Return None because the finale has only one part.

    Args:
        text: Unused workshop schematic.
    """
    return None


if __name__ == "__main__":
    print(part_one(sys.stdin.read()))
