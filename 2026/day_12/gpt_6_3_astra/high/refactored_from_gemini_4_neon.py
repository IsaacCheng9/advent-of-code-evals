"""Solve Advent of Code 2026 Day 12: Unfathomable Workshop."""

import re
from collections import deque
from heapq import heappop, heappush
from itertools import batched
from pathlib import Path

NORTH, SOUTH, WEST, EAST = range(4)
STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))
OPPOSITE = (SOUTH, NORTH, EAST, WEST)

type Grid = list[str]
type Door = tuple[int, int, int]  # Row, column and side.
# Index by entry side, then exit side. Omit unreachable exits.
type Routes = list[dict[int, int]]


def _parse(text: str) -> tuple[dict[str, Grid], dict[str, Grid]]:
    """Split each room definition into its template and floor plan."""
    templates = {}
    floors = {}
    blocks = re.split(r"\n\s*\n", text.strip())
    for header, template, floor in batched(blocks, 3, strict=True):
        match = re.fullmatch(r'Room "(.)":', header)
        if not match:
            raise ValueError(f"Invalid room header: {header!r}")
        name = match[1]
        templates[name] = template.splitlines()
        floors[name] = floor.splitlines()
    return templates, floors


def _sides(grid: Grid) -> tuple[list[tuple[int, int]], ...]:
    """List boundary cells in north, south, west, east order."""
    n = len(grid)
    return (
        [(0, i) for i in range(n)],
        [(n - 1, i) for i in range(n)],
        [(i, 0) for i in range(n)],
        [(i, n - 1) for i in range(n)],
    )


def _mundane_routes(grid: Grid) -> Routes:
    """Find shortest paths between the four doorways by breadth-first search."""
    doors = []
    for side in _sides(grid):
        (door,) = [(r, c) for r, c in side if grid[r][c] == "."]
        doors.append(door)

    routes: Routes = [{} for _ in doors]
    n = len(grid)
    for entry, start in enumerate(doors[:-1]):
        queue = deque([start])
        distance = {start: 0}
        while queue:
            r, c = queue.popleft()
            for dr, dc in STEPS:
                nr, nc = r + dr, c + dc
                if not (0 <= nr < n and 0 <= nc < n):
                    continue
                if grid[nr][nc] == "." and (nr, nc) not in distance:
                    distance[nr, nc] = distance[r, c] + 1
                    queue.append((nr, nc))

        for end in range(entry + 1, len(doors)):
            if doors[end] in distance:
                routes[entry][end] = routes[end][entry] = distance[doors[end]]
    return routes


def _crossings(rooms: list[list[Routes]], start: Door) -> dict[Door, int]:
    """Find the shortest path from one boundary door to each reachable exit.

    Treat each child entry as a Dijkstra node. An edge crosses the child
    and steps into its neighbour. Stop at the outer wall without charging
    that last step.
    """
    n = len(rooms)
    exits: dict[Door, int] = {}
    distance = {start: 0}
    heap = [(0, start)]
    while heap:
        cost, door = heappop(heap)
        if cost != distance[door]:
            continue
        r, c, incoming = door
        for outgoing, length in rooms[r][c][incoming].items():
            dr, dc = STEPS[outgoing]
            nr, nc = r + dr, c + dc
            total = cost + length
            if not (0 <= nr < n and 0 <= nc < n):
                end = (r, c, outgoing)
                if end != start and (end not in exits or total < exits[end]):
                    exits[end] = total
                continue

            neighbour = (nr, nc, OPPOSITE[outgoing])
            total += 1
            if neighbour not in distance or total < distance[neighbour]:
                distance[neighbour] = total
                heappush(heap, (total, neighbour))
    return exits


def _expand(grid: Grid, children: dict[str, Routes]) -> Routes:
    """Summarise a template and check that only central doors connect.

    Every other boundary door must be a dead end. Otherwise a path could
    cross this room through a door missing from the next level's summary.
    """
    rooms = [[children[name] for name in row] for row in grid]
    sides = _sides(grid)
    mid = len(grid) // 2
    centres = {(*cells[mid], side) for side, cells in enumerate(sides)}
    routes: Routes = [{} for _ in sides]
    for entry, cells in enumerate(sides):
        for r, c in cells:
            if not rooms[r][c][entry]:
                continue
            start = (r, c, entry)
            # Reach the last central door in reverse from the other three.
            if entry == EAST and start in centres:
                continue
            for end, length in _crossings(rooms, start).items():
                if start not in centres or end not in centres:
                    raise ValueError(f"Non-central connection from {start} to {end}")
                outgoing = end[2]
                routes[entry][outgoing] = routes[outgoing][entry] = length
    return routes


def solve(text: str, expansions: int = 8) -> int:
    """Find the shortest crossing of the workshop.

    Args:
        text: Workshop schematic.
        expansions: Number of expansions after the initial deployment of T.

    Returns:
        Fewest steps from the left edge to the right edge.
    """
    templates, floors = _parse(text)
    routes = {name: _mundane_routes(grid) for name, grid in floors.items()}
    for _ in range(expansions):
        routes = {name: _expand(grid, routes) for name, grid in templates.items()}
    return _expand(templates["T"], routes)[WEST][EAST]


def part_one(text: str) -> int:
    """Solve the puzzle for the fully expanded workshop.

    Args:
        text: Workshop schematic.

    Returns:
        Fewest steps across the workshop after eight expansions.
    """
    return solve(text)


def part_two(text: str) -> None:
    """Return None because Day 12 has no second puzzle.

    Args:
        text: Unused workshop schematic.
    """
    return


if __name__ == "__main__":
    print(part_one(Path(__file__).with_name("input.txt").read_text()))
