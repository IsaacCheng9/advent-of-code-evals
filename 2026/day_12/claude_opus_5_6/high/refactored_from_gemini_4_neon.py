"""Advent of Code 2026 Day 12: Unfathomable Workshop.

Every room is a maze without loops, so at most one route joins any two of its
doors. Expanding a room keeps those routes and only changes how long each
sub-room takes to cross, so trace every route once and then update the crossing
lengths level by level.
"""

from collections import defaultdict
from math import inf
from pathlib import Path

type Grid = list[str]
# A crossing of one room: its name, the side entered, and the side exited.
type Leg = tuple[str, str, str]

EXPANSIONS = 8
OPPOSITE = {"N": "S", "S": "N", "W": "E", "E": "W"}


def _parse_rooms(text: str) -> dict[str, tuple[Grid, Grid]]:
    """Map each room name to its recursive and mundane grids."""
    rooms = {}
    for block in text.split("Room ")[1:]:
        header, recursive, mundane = block.split("\n\n")[:3]
        rooms[header[1]] = (recursive.split(), mundane.split())
    return rooms


def _flatten(grid: Grid, pad: str) -> tuple[str, dict[str, int], dict[str, range]]:
    """Flatten a square grid into one string surrounded by padding.

    Args:
        grid: Rows of the square grid.
        pad: Character marking positions outside the grid.

    Returns:
        The padded cells, the index offset of a step towards each side, and the
        indices of the cells along each side.
    """
    size = len(grid)
    width = size + 1
    cells = pad * width + pad.join(grid) + pad * width
    offsets = {"N": -width, "S": width, "W": -1, "E": 1}
    last_row = size * width
    edges = {
        "N": range(width, width + size),
        "S": range(last_row, last_row + size),
        "W": range(width, last_row + 1, width),
        "E": range(width + size - 1, last_row + size, width),
    }
    return cells, offsets, edges


def _measure_mundane_room(name: str, grid: Grid) -> dict[Leg, int]:
    """Count the steps between each connected pair of doors in a mundane room."""
    cells, offsets, edges = _flatten(grid, "#")
    doors = {edge[len(grid) // 2]: side for side, edge in edges.items()}

    lengths = {}
    for start, entry in doors.items():
        distances = {start: 0}
        queue = [start]
        for cell in queue:
            for offset in offsets.values():
                neighbour = cell + offset
                if cells[neighbour] == "." and neighbour not in distances:
                    distances[neighbour] = distances[cell] + 1
                    queue.append(neighbour)
        for end, side in doors.items():
            if end != start and end in distances:
                lengths[name, entry, side] = distances[end]
    return lengths


def _trace_routes(
    name: str, grid: Grid, exits: dict[tuple[str, str], list[str]]
) -> dict[Leg, list[Leg]]:
    """Trace the route between each connected pair of a recursive room's doors.

    Args:
        name: Name of the room to trace.
        grid: Recursive grid of sub-room names.
        exits: Sides reachable from each (sub-room name, side entered).

    Returns:
        The sub-room crossings making up each crossing of this room.

    Raises:
        ValueError: If the room has a loop, or a route uses an outer door away
            from the centre of its side.
    """
    cells, offsets, edges = _flatten(grid, " ")
    centres = {(edge[len(grid) // 2], side) for side, edge in edges.items()}
    # Include off-centre doors, which must not form a way through the room.
    starts = [
        (cell, side)
        for side, edge in edges.items()
        for cell in edge
        if (cells[cell], side) in exits
    ]

    routes = {}
    for start in starts:
        visited = set()
        stack: list[tuple[int, str, list[Leg]]] = [(*start, [])]
        while stack:
            cell, entry, route = stack.pop()
            if (cell, entry) in visited:
                raise ValueError(f"Room {name!r} has a loop")
            visited.add((cell, entry))
            sub_room = cells[cell]
            for side in exits.get((sub_room, entry), ()):
                visited.add((cell, side))
                extended = [*route, (sub_room, entry, side)]
                neighbour = cell + offsets[side]
                if cells[neighbour] != " ":
                    stack.append((neighbour, OPPOSITE[side], extended))
                elif start in centres and (cell, side) in centres:
                    routes[name, start[1], side] = extended
                else:
                    raise ValueError(f"Room {name!r} has an off-centre route")
    return routes


def _shortest_crossing(text: str, expansions: int) -> int:
    """Count the fewest steps from west to east across room T.

    Args:
        text: Raw puzzle schematic.
        expansions: Number of recursive expansions before mundane deployment.

    Returns:
        Fewest steps from the leftmost to the rightmost column.

    Raises:
        ValueError: If the rooms break the structure this solution relies on,
            or no route crosses room T.
    """
    rooms = _parse_rooms(text)

    lengths: dict[Leg, float] = {}
    for name, (_, mundane) in rooms.items():
        lengths |= _measure_mundane_room(name, mundane)

    exits = defaultdict(list)
    for name, entry, side in lengths:
        exits[name, entry].append(side)

    routes: dict[Leg, list[Leg]] = {}
    for name, (recursive, _) in rooms.items():
        routes |= _trace_routes(name, recursive, exits)
    # Expansion may block a crossing but must never open one, otherwise the
    # traced routes would be incomplete at deeper levels.
    if not routes.keys() <= lengths.keys():
        raise ValueError("Expansion connects doors that were not connected")

    blocked = dict.fromkeys(lengths, inf)
    # Fill in the initial recursive deployment of room T, then each expansion.
    for _ in range(expansions + 1):
        # Moving between consecutive sub-rooms takes one extra step.
        lengths = blocked | {
            leg: sum(map(lengths.__getitem__, route), len(route) - 1)
            for leg, route in routes.items()
        }

    steps = lengths.get(("T", "W", "E"), inf)
    if steps == inf:
        raise ValueError("No route crosses room 'T'")
    return int(steps)


def part_one(text: str) -> int:
    """Count the fewest steps across the workshop after eight expansions."""
    return _shortest_crossing(text, EXPANSIONS)


def part_two(text: str) -> None:
    """Return nothing, as Day 12 has no second puzzle."""


if __name__ == "__main__":
    puzzle_input = Path(__file__).with_name("input.txt").read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
