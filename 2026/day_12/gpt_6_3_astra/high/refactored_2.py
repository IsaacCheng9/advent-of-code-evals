"""Solve Day 12 by summarising each room with its shortest doorway paths."""

import re
from collections import defaultdict
from heapq import heappop, heappush
from itertools import batched, combinations
from pathlib import Path

type Point = tuple[int, int]
type Graph = dict[Point, list[tuple[Point, int]]]
type Paths = list[tuple[Point, Point, int]]

# Double the coordinates so adjacent cells share an edge midpoint. Count
# one cell per crossing, regardless of which two sides the path connects.
SIDES = ((0, 1), (1, 0), (1, 2), (2, 1))
CELLS: dict[str, Paths] = {"#": [], ".": [(a, b, 1) for a, b in combinations(SIDES, 2)]}


def _distances(graph: Graph, start: Point) -> dict[Point, int]:
    """Find the shortest distance to every reachable doorway with Dijkstra."""
    distances = {}
    queue = [(0, start)]
    while queue:
        distance, point = heappop(queue)
        if point in distances:
            continue
        distances[point] = distance
        for neighbour, cost in graph[point]:
            if neighbour not in distances:
                heappush(queue, (distance + cost, neighbour))
    return distances


def _compose(grid: list[str], rooms: dict[str, Paths], size: int) -> Paths:
    """Join neighbouring rooms and retain only paths between outer doors."""
    graph: Graph = defaultdict(list)
    for row, line in enumerate(grid):
        for col, name in enumerate(line):
            y, x = row * size, col * size
            for (r1, c1), (r2, c2), cost in rooms[name]:
                a = (y + r1, x + c1)
                b = (y + r2, x + c2)
                graph[a].append((b, cost))
                graph[b].append((a, cost))

    width = size * len(grid)
    doors = {p for p in graph if 0 in p or width in p}
    paths = []
    while len(doors) > 1:
        start = doors.pop()
        distances = _distances(graph, start)
        # The first search identifies every other door in this component.
        # Each subsequent search only needs to report pairs still unseen.
        connected = doors.intersection(distances)
        doors -= connected
        while connected:
            paths.extend((start, end, distances[end]) for end in connected)
            if len(connected) == 1:
                break
            start = connected.pop()
            distances = _distances(graph, start)
    return paths


def _solve(text: str, expansions: int) -> int:
    """Build room summaries from mundane cells up to the initial T template."""
    templates = {}
    floors = {}
    blocks = re.split(r"\n\s*\n", text.strip())
    for header, recursive, mundane in batched(blocks, 3):
        name = header.split('"')[1]
        templates[name] = recursive.splitlines()
        floors[name] = mundane.splitlines()

    root = templates["T"]
    rooms = {name: _compose(grid, CELLS, 2) for name, grid in floors.items()}
    size = 2 * len(floors["T"])
    for _ in range(expansions):
        rooms = {name: _compose(grid, rooms, size) for name, grid in templates.items()}
        size *= len(root)

    # Count the initial T deployment separately from the expansions.
    paths = _compose(root, rooms, size)
    width = size * len(root)
    cells = min(cost for (_, x1), (_, x2), cost in paths if abs(x1 - x2) == width)
    return cells - 1  # Exclude the starting cell from the step count.


def part_one(text: str) -> int:
    """Return the shortest crossing after eight recursive expansions."""
    return _solve(text, 8)


def part_two(text: str) -> None:
    """Return None because the finale has no second puzzle."""


if __name__ == "__main__":
    print(part_one((Path(__file__).resolve().parents[2] / "input.txt").read_text()))
