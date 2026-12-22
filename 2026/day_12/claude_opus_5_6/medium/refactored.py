"""Solve Advent of Code 2026 day 12 by summarising rooms level by level.

A fully expanded room only matters to its surroundings through the step counts
between its outer doors. Those counts are measured on the mundane diagrams,
then repeatedly combined using the recursive diagrams, so the enormous final
map is never built.
"""

import re
from collections import deque
from collections.abc import Iterable
from heapq import heappop, heappush
from pathlib import Path
from typing import NamedTuple

EXPANSIONS = 8

ROOM_PATTERN = re.compile(r'Room "(.)":\s+(\S+(?:\n\S+)*)\n\s*\n(\S+(?:\n\S+)*)')
OPPOSITE = {"N": "S", "S": "N", "W": "E", "E": "W"}

# A door is a (side, offset) pair, where the offset counts mundane rooms along
# that side of the enclosing room.
type Door = tuple[str, int]
type Distances = dict[Door, dict[Door, int]]


class Grid(NamedTuple):
    """Store a square diagram with cells flattened to integer positions.

    Each row is followed by one missing cell, so stepping off any side of the
    diagram always gives a position that is absent from `cells`.
    """

    size: int
    cells: dict[int, str]
    moves: dict[str, int]
    # Map each (side, cell) on the boundary to its index along that side.
    boundary: dict[tuple[str, int], int]


def parse_grid(diagram: str) -> Grid:
    """Return the grid for a diagram, leaving out any walls."""
    rows = diagram.split()
    size = len(rows)
    stride = size + 1
    cells = {
        r * stride + c: char
        for r, row in enumerate(rows)
        for c, char in enumerate(row)
        if char != "#"
    }
    boundary = {}
    for i in range(size):
        boundary["N", i] = i
        boundary["S", (size - 1) * stride + i] = i
        boundary["W", i * stride] = i
        boundary["E", i * stride + size - 1] = i
    moves = {"N": -stride, "S": stride, "W": -1, "E": 1}
    return Grid(size, cells, moves, boundary)


def add_distances(
    distances: Distances, start: Door, reached: Iterable[tuple[Door, int]]
) -> None:
    """Record the distances from a door in both directions."""
    for door, steps in reached:
        if door != start:
            distances.setdefault(start, {})[door] = steps
            distances.setdefault(door, {})[start] = steps


def measure_mundane(tiles: Grid) -> Distances:
    """Return the steps between each connected pair of doors in a room."""
    doors: dict[int, Door] = {
        cell: (side, 0) for side, cell in tiles.boundary if cell in tiles.cells
    }
    distances: Distances = {}
    # Distances are symmetric, so the last door needs no search of its own.
    for start in list(doors)[:-1]:
        steps = {start: 0}
        queue = deque([start])
        while queue:
            cell = queue.popleft()
            for move in tiles.moves.values():
                neighbour = cell + move
                if neighbour in tiles.cells and neighbour not in steps:
                    steps[neighbour] = steps[cell] + 1
                    queue.append(neighbour)
        reached = ((doors[cell], steps[cell]) for cell in doors if cell in steps)
        add_distances(distances, doors[start], reached)
    return distances


def search_from(
    layout: Grid, rooms: dict[str, Distances], width: int, cell: int, door: Door
) -> dict[Door, int]:
    """Return the fewest steps from one outer door to the others.

    Run Dijkstra's algorithm over (cell, door) states, each meaning that the
    room at that cell has just been entered through that door.

    Args:
        layout: The recursive diagram of the enclosing room.
        rooms: The door distances of every inner room.
        width: The number of mundane rooms along each side of an inner room.
        cell: The boundary cell to start in.
        door: The door of the inner room at that cell to start from.

    Returns:
        The steps to each reachable outer door of the enclosing room.
    """
    _, cells, moves, boundary = layout
    best = {(cell, door): 0}
    heap = [(0, cell, door)]
    reached: dict[Door, int] = {}
    while heap:
        steps, cell, door = heappop(heap)
        if steps > best[cell, door]:
            continue
        for (side, offset), inner_steps in rooms[cells[cell]][door].items():
            total = steps + inner_steps
            neighbour = cell + moves[side]
            if neighbour not in cells:
                exit_door = (side, boundary[side, cell] * width + offset)
                reached[exit_door] = min(total, reached.get(exit_door, total))
                continue
            entry = (OPPOSITE[side], offset)
            # Skip doors that lead nowhere else inside the neighbouring room.
            if entry not in rooms[cells[neighbour]]:
                continue
            total += 1
            state = (neighbour, entry)
            if state not in best or total < best[state]:
                best[state] = total
                heappush(heap, (total, neighbour, entry))
    return reached


def combine(layout: Grid, rooms: dict[str, Distances], width: int) -> Distances:
    """Return the door distances of a room built from smaller rooms.

    Leave out doors that connect to no other door, as no path crossing the
    room can use them. This keeps the number of doors small at every level.
    """
    starts = [
        (cell, (side, offset), (side, index * width + offset))
        for (side, cell), index in layout.boundary.items()
        for door_side, offset in rooms[layout.cells[cell]]
        if door_side == side
    ]
    distances: Distances = {}
    # Distances are symmetric, so the last door needs no search of its own.
    for cell, inner_door, outer_door in starts[:-1]:
        reached = search_from(layout, rooms, width, cell, inner_door)
        add_distances(distances, outer_door, reached.items())
    return distances


def fewest_steps(text: str, expansions: int) -> int:
    """Return the fewest steps from west to east across the workshop."""
    layouts: dict[str, Grid] = {}
    rooms: dict[str, Distances] = {}
    for name, layout, tiles in ROOM_PATTERN.findall(text):
        layouts[name] = parse_grid(layout)
        rooms[name] = measure_mundane(parse_grid(tiles))

    workshop = layouts["T"]
    width = 1
    for _ in range(expansions):
        rooms = {
            name: combine(layout, rooms, width) for name, layout in layouts.items()
        }
        width *= workshop.size

    return min(
        steps
        for (start_side, _), targets in combine(workshop, rooms, width).items()
        if start_side == "W"
        for (end_side, _), steps in targets.items()
        if end_side == "E"
    )


def part_one(text: str) -> int:
    """Return the fewest steps across the workshop after eight expansions."""
    return fewest_steps(text, EXPANSIONS)


def part_two(text: str) -> None:
    """Return None, as the final day has no second puzzle to compute."""


if __name__ == "__main__":
    puzzle = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = puzzle.read_text()
    print(part_one(puzzle_text))
    print(part_two(puzzle_text))
