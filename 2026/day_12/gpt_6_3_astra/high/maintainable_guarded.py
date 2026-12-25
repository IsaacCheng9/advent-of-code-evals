"""Solve Day 12 by keeping only the routes between each room's doorways."""

import re
from heapq import heappop, heappush
from itertools import batched, combinations
from pathlib import Path

type Point = tuple[int, int]
type Paths = list[tuple[Point, Point, int]]
type Graph = dict[Point, list[tuple[Point, int]]]

# Double coordinates so each cell has integer edge midpoints. Adjacent
# cells share a midpoint, and crossing an open cell costs one cell.
CELL_SIZE = 2
MIDPOINTS = ((0, 1), (1, 0), (1, 2), (2, 1))
CELLS: dict[str, Paths] = {
    "#": [],
    ".": [(a, b, 1) for a, b in combinations(MIDPOINTS, 2)],
}


def _join_rooms(grid: list[str], rooms: dict[str, Paths], size: int) -> Graph:
    """Translate each room's paths into the grid's coordinate system."""
    graph: Graph = {}
    for row, line in enumerate(grid):
        top = row * size
        for col, name in enumerate(line):
            left = col * size
            for (r1, c1), (r2, c2), cost in rooms[name]:
                a = (top + r1, left + c1)
                b = (top + r2, left + c2)
                graph.setdefault(a, []).append((b, cost))
                graph.setdefault(b, []).append((a, cost))
    return graph


def _boundary_paths(graph: Graph, width: int) -> Paths:
    """Use Dijkstra's algorithm to summarise a room for the next expansion.

    Only paths joining two outer doorways can contribute to a crossing.
    Count each pair once by searching from a doorway to those still pending.
    """
    pending = {point for point in graph if 0 in point or width in point}
    paths: Paths = []
    while len(pending) > 1:
        start = pending.pop()
        queue = [(0, start)]
        visited = set()
        while queue:
            distance, point = heappop(queue)
            if point in visited:
                continue
            visited.add(point)
            if point in pending:
                paths.append((start, point, distance))
            for neighbour, cost in graph[point]:
                if neighbour not in visited:
                    heappush(queue, (distance + cost, neighbour))
    return paths


def _compose(grid: list[str], rooms: dict[str, Paths], size: int) -> Paths:
    """Build one larger room from a square grid of rooms of the given size."""
    return _boundary_paths(_join_rooms(grid, rooms, size), size * len(grid))


def _solve(text: str, expansions: int) -> int:
    """Work upwards from mundane rooms, then deploy the root template once."""
    templates = {}
    mundane_grids = {}
    sections = re.split(r"\n\s*\n", text.strip())
    for header, recursive, mundane in batched(sections, 3):
        name = header.split('"')[1]
        templates[name] = recursive.splitlines()
        mundane_grids[name] = mundane.splitlines()

    rooms = {
        name: _compose(grid, CELLS, CELL_SIZE) for name, grid in mundane_grids.items()
    }
    size = CELL_SIZE * len(mundane_grids["T"])
    root = templates["T"]
    for _ in range(expansions):
        rooms = {name: _compose(grid, rooms, size) for name, grid in templates.items()}
        size *= len(root)

    # A path counts both endpoint cells. The first cell costs no step.
    width = size * len(root)
    return min(
        cells - 1
        for (_, col1), (_, col2), cells in _compose(root, rooms, size)
        if {col1, col2} == {0, width}
    )


def part_one(text: str) -> int:
    """Return the fewest steps across the workshop after eight expansions."""
    return _solve(text, 8)


def part_two(text: str) -> None:
    """Return None because Day 12 has no second puzzle."""


if __name__ == "__main__":
    print(part_one(Path(__file__).with_name("input.txt").read_text()))
