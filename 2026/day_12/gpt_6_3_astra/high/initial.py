import re
from collections import defaultdict
from heapq import heappop, heappush
from itertools import batched, combinations
from pathlib import Path

type Point = tuple[int, int]
type Paths = list[tuple[Point, Point, int]]


def _compose(grid: list[str], rooms: dict[str, Paths], size: int) -> Paths:
    """Find the shortest paths between distinct openings on the perimeter.

    Use doubled coordinates so adjacent rooms share a vertex at the midpoint
    of each open cell edge. Count the cells traversed between two vertices.
    Discard components with only one opening since they are dead ends.
    """
    graph: dict[Point, list[tuple[Point, int]]] = defaultdict(list)
    for row, line in enumerate(grid):
        for col, name in enumerate(line):
            y, x = row * size, col * size
            for (r1, c1), (r2, c2), cost in rooms[name]:
                a, b = (y + r1, x + c1), (y + r2, x + c2)
                graph[a].append((b, cost))
                graph[b].append((a, cost))

    width = size * len(grid)
    boundary = {p for p in graph if 0 in p or width in p}
    paths = []
    for start in boundary:
        queue = [(0, start)]
        visited = set()
        while queue:
            distance, point = heappop(queue)
            if point in visited:
                continue
            visited.add(point)
            if point in boundary and start < point:
                paths.append((start, point, distance))
            for neighbour, cost in graph[point]:
                if neighbour not in visited:
                    heappush(queue, (distance + cost, neighbour))
    return paths


def _solve(text: str, expansions: int) -> int:
    """Compose the mundane rooms, the requested expansions and the root."""
    templates = {}
    mundane_rooms = {}
    sides = [(0, 1), (1, 0), (1, 2), (2, 1)]
    cells = {"#": [], ".": [(a, b, 1) for a, b in combinations(sides, 2)]}
    for header, recursive, mundane in batched(re.split(r"\n\s*\n", text.strip()), 3):
        name = header.split('"')[1]
        templates[name] = recursive.splitlines()
        mundane_rooms[name] = mundane.splitlines()

    rooms = {name: _compose(grid, cells, 2) for name, grid in mundane_rooms.items()}
    size = 2 * len(mundane_rooms["T"])

    root = templates["T"]
    for _ in range(expansions):
        rooms = {name: _compose(grid, rooms, size) for name, grid in templates.items()}
        size *= len(root)

    # Subtract the starting cell to convert the cell count to steps.
    width = size * len(root)
    return min(
        cost - 1
        for (_, left), (_, right), cost in _compose(root, rooms, size)
        if {left, right} == {0, width}
    )


def part_one(text: str) -> int | str:
    """Return the shortest crossing after eight recursive expansions."""
    return _solve(text, 8)


def part_two(text: str) -> int | str | None:
    """Reserve the second part for the next puzzle."""
    return None


if __name__ == "__main__":
    print(part_one((Path(__file__).resolve().parents[2] / "input.txt").read_text()))
