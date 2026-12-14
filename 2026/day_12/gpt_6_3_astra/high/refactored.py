"""Find a workshop crossing by composing shortest routes between room doors."""

import re
from heapq import heappop, heappush
from itertools import batched
from pathlib import Path

NORTH, SOUTH, WEST, EAST = range(4)
# Record the move across each wall and the entry side in the next room.
MOVES = ((-1, 0, SOUTH), (1, 0, NORTH), (0, -1, EAST), (0, 1, WEST))

type Door = tuple[int, int]  # Side and offset from the top or left.
type State = tuple[int, int, Door]  # Row, column and entry door.
type Routes = dict[Door, dict[Door, int]]


def _crossings(
    grid: list[str], rooms: dict[str, Routes], size: int, start: State
) -> dict[Door, int]:
    """Count the fewest cells traversed from one entrance to each exit.

    Run Dijkstra on room entries. Each edge crosses a child room and lands
    at the matching door of its neighbour, or exits the whole grid.
    """
    exits: dict[Door, int] = {}
    visited: set[State] = set()
    queue = [(0, start)]
    while queue:
        distance, state = heappop(queue)
        if state in visited:
            continue
        visited.add(state)
        row, col, entry = state
        routes = rooms[grid[row][col]].get(entry)
        if not routes:
            continue
        for (side, offset), cost in routes.items():
            total = distance + cost
            dr, dc, opposite = MOVES[side]
            y, x = row + dr, col + dc
            if 0 <= y < len(grid) and 0 <= x < len(grid):
                neighbour = (y, x, (opposite, offset))
                if neighbour not in visited:
                    heappush(queue, (total, neighbour))
            else:
                index = col if side in (NORTH, SOUTH) else row
                door = (side, index * size + offset)
                if door not in exits or total < exits[door]:
                    exits[door] = total
    return exits


def _compose(grid: list[str], rooms: dict[str, Routes], size: int) -> Routes:
    """Combine child rooms of the given side length into one set of routes."""
    entrances: dict[Door, State] = {}
    last = len(grid) - 1
    for i in range(len(grid)):
        for row, col, side in (
            (0, i, NORTH),
            (last, i, SOUTH),
            (i, 0, WEST),
            (i, last, EAST),
        ):
            for entry in rooms[grid[row][col]]:
                if entry[0] == side:
                    entrances[side, i * size + entry[1]] = (row, col, entry)

    # Record both directions at once so the last entrance needs no search.
    routes: Routes = {}
    while len(entrances) > 1:
        start, state = entrances.popitem()
        for end, cost in _crossings(grid, rooms, size, state).items():
            if end in entrances:
                routes.setdefault(start, {})[end] = cost
                routes.setdefault(end, {})[start] = cost
    return routes


def _solve(text: str, expansions: int) -> int:
    """Build room routes from individual cells up to the root template."""
    templates = {}
    mundane_rooms = {}
    for header, recursive, mundane in batched(re.split(r"\n\s*\n", text.strip()), 3):
        name = header.split('"')[1]
        templates[name] = recursive.splitlines()
        mundane_rooms[name] = mundane.splitlines()

    # Cross an open cell between any two sides at a cost of one cell.
    doors = [(side, 0) for side in range(4)]
    floor = {a: {b: 1 for b in doors if b != a} for a in doors}
    cells = {"#": {}, ".": floor}
    rooms = {name: _compose(grid, cells, 1) for name, grid in mundane_rooms.items()}
    size = len(mundane_rooms["T"])

    root = templates["T"]
    for _ in range(expansions):
        rooms = {name: _compose(grid, rooms, size) for name, grid in templates.items()}
        size *= len(root)

    # Count steps by excluding the starting cell.
    cells_crossed = min(
        distance
        for (side, _), exits in _compose(root, rooms, size).items()
        if side == WEST
        for (end, _), distance in exits.items()
        if end == EAST
    )
    return cells_crossed - 1


def part_one(text: str) -> int:
    """Find the shortest crossing after eight recursive expansions.

    Args:
        text: Workshop schematic with recursive and mundane room diagrams.

    Returns:
        The fewest steps from the left edge to the right edge.
    """
    return _solve(text, 8)


def part_two(text: str) -> None:
    """Return None because the finale has no second puzzle."""
    return


if __name__ == "__main__":
    print(part_one((Path(__file__).resolve().parents[2] / "input.txt").read_text()))
