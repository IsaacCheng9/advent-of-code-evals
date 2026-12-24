import re
from collections.abc import Iterator
from heapq import heappop, heappush
from itertools import batched
from pathlib import Path

# Identify a door by its outward direction and offset along the wall.
NORTH, SOUTH, WEST, EAST = (-1, 0), (1, 0), (0, -1), (0, 1)
type Door = tuple[tuple[int, int], int]
type State = tuple[int, int, Door]
type Room = dict[Door, dict[Door, int]]
type Grid = list[list[Room]]


def _entrances(grid: Grid, size: int) -> Iterator[tuple[Door, State]]:
    """Pair each perimeter door with its entry point in a child room."""
    last = len(grid) - 1
    for i in range(len(grid)):
        for row, col, side in (
            (0, i, NORTH),
            (last, i, SOUTH),
            (i, 0, WEST),
            (i, last, EAST),
        ):
            for direction, offset in grid[row][col]:
                if direction == side:
                    yield (side, i * size + offset), (row, col, (side, offset))


def _distances(grid: Grid, size: int, start: State) -> dict[Door, int]:
    """Run Dijkstra from one entrance, visiting only reachable rooms.

    Count cells traversed inside each room. Crossing the shared wall
    adds no extra cost because the next room counts its own entry cell.
    """
    n = len(grid)
    queue = [(0, start)]
    visited = set()
    distances = {}
    while queue:
        distance, state = heappop(queue)
        if state in visited:
            continue
        visited.add(state)
        row, col, entry = state
        for ((dr, dc), offset), cost in grid[row][col][entry].items():
            r, c = row + dr, col + dc
            total = distance + cost
            if 0 <= r < n and 0 <= c < n:
                # Enter the neighbour through its opposite wall.
                door = ((-dr, -dc), offset)
                if door in grid[r][c]:
                    heappush(queue, (total, (r, c, door)))
            else:
                index = col if dr else row
                exit_door = ((dr, dc), index * size + offset)
                if exit_door not in distances or total < distances[exit_door]:
                    distances[exit_door] = total
    return distances


def _compose(layout: list[str], rooms: dict[str, Room], size: int) -> Room:
    """Keep only shortest paths between distinct exterior doors."""
    grid = [[rooms[name] for name in row] for row in layout]
    paths = {}
    for door, start in _entrances(grid, size):
        exits = _distances(grid, size, start)
        exits.pop(door, None)
        if exits:
            paths[door] = exits
    return paths


def _solve(text: str, expansions: int) -> int:
    """Compose the mundane rooms, then the expansions and the root."""
    sides = [(side, 0) for side in (NORTH, SOUTH, WEST, EAST)]
    floor = {a: {b: 1 for b in sides if b != a} for a in sides}
    cells = {"#": {}, ".": floor}
    templates = {}
    mundane_rooms = {}
    for header, recursive, mundane in batched(re.split(r"\n\s*\n", text.strip()), 3):
        name = header.split('"')[1]
        templates[name] = recursive.splitlines()
        mundane_rooms[name] = mundane.splitlines()

    rooms = {name: _compose(grid, cells, 1) for name, grid in mundane_rooms.items()}
    size = len(mundane_rooms["T"])
    root = templates["T"]
    for _ in range(expansions):
        rooms = {name: _compose(grid, rooms, size) for name, grid in templates.items()}
        size *= len(root)

    # Convert the number of cells visited to the number of steps.
    workshop = _compose(root, rooms, size)
    return min(
        cost - 1
        for (side, _), paths in workshop.items()
        if side == WEST
        for (end, _), cost in paths.items()
        if end == EAST
    )


def part_one(text: str) -> int:
    """Return the shortest crossing after eight recursive expansions."""
    return _solve(text, 8)


def part_two(text: str) -> None:
    """Return None because the finale has no second puzzle."""


if __name__ == "__main__":
    print(part_one((Path(__file__).resolve().parents[2] / "input.txt").read_text()))
