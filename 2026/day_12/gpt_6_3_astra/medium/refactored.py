from collections import deque
from collections.abc import Iterator
from heapq import heappop, heappush
from math import inf

NORTH, EAST, SOUTH, WEST = range(4)
DIRECTIONS = ((-1, 0), (0, 1), (1, 0), (0, -1))
OPPOSITE = (SOUTH, WEST, NORTH, EAST)

type Door = tuple[int, int, int]  # Row, column and side.
# Index by entrance side and map reachable exits to their internal costs.
type Routes = list[dict[int, int]]


def _mundane(grid: list[str]) -> Routes:
    """Measure door-to-door distances by breadth-first search on the floor."""
    n = len(grid)
    mid = n // 2
    doors = ((0, mid), (mid, n - 1), (n - 1, mid), (mid, 0))
    routes: Routes = [{} for _ in doors]
    for entrance, start in enumerate(doors):
        distance = {start: 0}
        queue = deque([start])
        while queue:
            row, col = queue.popleft()
            for dr, dc in DIRECTIONS:
                r, c = row + dr, col + dc
                if not (0 <= r < n and 0 <= c < n):
                    continue
                if grid[r][c] == "." and (r, c) not in distance:
                    distance[r, c] = distance[row, col] + 1
                    queue.append((r, c))
        for exit_side, end in enumerate(doors):
            if end in distance and end != start:
                routes[entrance][exit_side] = distance[end]
    return routes


def _boundary_paths(
    grid: list[str], rooms: dict[str, Routes], start: Door
) -> Iterator[tuple[Door, int]]:
    """Use Dijkstra to yield candidate paths to other boundary doors."""
    n = len(grid)
    distance = {start: 0}
    queue = [(0, start)]
    while queue:
        cost, state = heappop(queue)
        if cost != distance[state]:
            continue
        row, col, side = state
        for exit_side, steps in rooms[grid[row][col]][side].items():
            dr, dc = DIRECTIONS[exit_side]
            r, c = row + dr, col + dc
            if not (0 <= r < n and 0 <= c < n):
                door = (row, col, exit_side)
                if door != start:
                    yield door, cost + steps
                continue

            # Charge the crossing step only between adjacent children.
            neighbour = (r, c, OPPOSITE[exit_side])
            candidate = cost + steps + 1
            if candidate < distance.get(neighbour, inf):
                distance[neighbour] = candidate
                heappush(queue, (candidate, neighbour))


def _recursive(grid: list[str], rooms: dict[str, Routes]) -> Routes:
    """Compress a template to distances between its four central doors.

    Check every boundary opening. An off-centre opening must lead only
    to a dead end for the four-door summary to remain exact.
    """
    n = len(grid)
    mid = n // 2
    routes: Routes = [{} for _ in DIRECTIONS]
    for offset in range(n):
        starts = ((0, offset), (offset, n - 1), (n - 1, offset), (offset, 0))
        for entrance, (row, col) in enumerate(starts):
            start = (row, col, entrance)
            for (r, c, exit_side), cost in _boundary_paths(grid, rooms, start):
                if offset != mid or mid not in (r, c):
                    raise ValueError("Found a path through an off-centre door")
                exits = routes[entrance]
                if cost < exits.get(exit_side, inf):
                    exits[exit_side] = cost
    return routes


def _solve(text: str, expansions: int) -> int:
    """Build room summaries from the mundane floor plans up to room T."""
    templates = {}
    rooms = {}
    for block in text.strip().split('Room "')[1:]:
        header, template, mundane = block.strip().split("\n\n")
        name = header[0]
        templates[name] = template.splitlines()
        rooms[name] = _mundane(mundane.splitlines())

    for _ in range(expansions):
        rooms = {name: _recursive(grid, rooms) for name, grid in templates.items()}
    return _recursive(templates["T"], rooms)[WEST][EAST]


def part_one(text: str) -> int:
    """Return the fewest steps across the workshop after eight expansions."""
    return _solve(text, 8)


def part_two(text: str) -> None:
    """Return None because the finale has only one part."""
