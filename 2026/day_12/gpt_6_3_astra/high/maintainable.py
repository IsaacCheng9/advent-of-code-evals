"""Solve Day 12 by keeping only shortest paths between room openings."""

import re
from collections import defaultdict
from collections.abc import Iterator
from heapq import heappop, heappush
from itertools import batched, combinations
from pathlib import Path
from typing import NamedTuple

type Grid = list[str]
type Point = tuple[int, int]
type Graph = dict[Point, list[tuple[Point, int]]]


class Room(NamedTuple):
    """Describe a square by its side length and reachable opening pairs."""

    size: int
    paths: list[tuple[Point, Point, int]]


# Double coordinates so neighbouring cells share integer edge midpoints.
# Crossing a floor cell between any two sides costs one visited cell.
SIDES = ((0, 1), (1, 0), (1, 2), (2, 1))
CELLS = {
    "#": Room(2, []),
    ".": Room(2, [(a, b, 1) for a, b in combinations(SIDES, 2)]),
}


def _parse(text: str) -> tuple[dict[str, Grid], dict[str, Grid]]:
    """Read the recursive templates and mundane floor plans by room name."""
    templates = {}
    floor_plans = {}
    blocks = re.split(r"\n\s*\n", text.strip())
    for header, template, floor_plan in batched(blocks, 3, strict=True):
        name = header.split('"')[1]
        templates[name] = template.splitlines()
        floor_plans[name] = floor_plan.splitlines()
    return templates, floor_plans


def _distances(graph: Graph, start: Point) -> Iterator[tuple[Point, int]]:
    """Yield each reachable point and its shortest distance using Dijkstra."""
    queue = [(0, start)]
    visited = set()
    while queue:
        distance, point = heappop(queue)
        if point in visited:
            continue
        visited.add(point)
        yield point, distance
        for neighbour, cost in graph[point]:
            if neighbour not in visited:
                heappush(queue, (distance + cost, neighbour))


def _compose(grid: Grid, tiles: dict[str, Room]) -> Room:
    """Combine equal-sized tiles and retain only paths usable from outside.

    Adjacent openings coincide after translation, so crossing a tile boundary
    costs nothing extra. A component with just one outer opening is a dead end.
    """
    tile_size = tiles[grid[0][0]].size
    graph: Graph = defaultdict(list)
    for row, line in enumerate(grid):
        for col, name in enumerate(line):
            top, left = row * tile_size, col * tile_size
            for (r1, c1), (r2, c2), cost in tiles[name].paths:
                a = (top + r1, left + c1)
                b = (top + r2, left + c2)
                graph[a].append((b, cost))
                graph[b].append((a, cost))

    size = len(grid) * tile_size
    openings = {point for point in graph if 0 in point or size in point}
    # Keep each undirected path once, regardless of which end we visit first.
    paths = [
        (start, end, distance)
        for start in openings
        for end, distance in _distances(graph, start)
        if end in openings and start < end
    ]
    return Room(size, paths)


def _solve(text: str, expansions: int) -> int:
    """Build the workshop from the floor plans up to the initial T template."""
    templates, floor_plans = _parse(text)
    rooms = {name: _compose(plan, CELLS) for name, plan in floor_plans.items()}
    for _ in range(expansions):
        rooms = {name: _compose(grid, rooms) for name, grid in templates.items()}

    # The initial deployment of T is separate from the requested expansions.
    workshop = _compose(templates["T"], rooms)
    cells = min(
        cost
        for (_, col_a), (_, col_b), cost in workshop.paths
        if {col_a, col_b} == {0, workshop.size}
    )
    # Exclude the starting cell to convert the number of cells to steps.
    return cells - 1


def part_one(text: str) -> int:
    """Return the fewest steps across the workshop after eight expansions.

    Args:
        text: The workshop schematic.
    """
    return _solve(text, 8)


def part_two(text: str) -> None:
    """Return None because Day 12 has no second calculation.

    Args:
        text: The unused workshop schematic.
    """


if __name__ == "__main__":
    print(part_one((Path(__file__).resolve().parents[2] / "input.txt").read_text()))
