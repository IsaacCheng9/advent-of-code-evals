"""Solve Advent of Code 2026 day 12: Unfathomable Workshop.

The fully expanded map is far too large to build, but every copy of a room
expanded to the same depth is identical. Each room is therefore summarised by
the fewest steps between the ports on its boundary. The summaries for one
depth are combined to produce the summaries for the next.
"""

import re
from collections import deque
from heapq import heappop, heappush
from itertools import batched
from pathlib import Path
from typing import NamedTuple

EXPANSIONS = 8
START_ROOM = "T"

# Map each side to its (row, column) direction and the side it faces.
SIDES = {
    "N": (-1, 0, "S"),
    "S": (1, 0, "N"),
    "W": (0, -1, "E"),
    "E": (0, 1, "W"),
}


class Room(NamedTuple):
    """Store the two diagrams of a room type."""

    layout: list[str]
    tiles: list[str]


class Port(NamedTuple):
    """Identify a doorway on the boundary of a room.

    The offset counts mundane rooms from the top or left end of the side.
    """

    side: str
    offset: int


class Location(NamedTuple):
    """Identify a port of the room at a position in a layout."""

    row: int
    col: int
    port: Port


type Position = tuple[int, int]
# Map each port to the fewest steps to every other port it can reach. Ports
# that reach no others are omitted, as no shortest path can use them.
type PortDistances = dict[Port, dict[Port, int]]


def parse_rooms(text: str) -> dict[str, Room]:
    """Return the room types in the schematic, keyed by name."""
    blocks = re.split(r"\n{2,}", text.strip())
    return {
        header.removeprefix('Room "').removesuffix('":'): Room(
            layout.splitlines(), tiles.splitlines()
        )
        for header, layout, tiles in batched(blocks, 3, strict=True)
    }


def find_doors(tiles: list[str]) -> dict[Position, Port]:
    """Return the position of each doorway in a mundane room."""
    last = len(tiles) - 1
    return {
        (row, col): Port(side, 0)
        for i in range(len(tiles))
        for side, row, col in (
            ("N", 0, i),
            ("S", last, i),
            ("W", i, 0),
            ("E", i, last),
        )
        if tiles[row][col] == "."
    }


def walk_tiles(tiles: list[str], start: Position) -> dict[Position, int]:
    """Return the fewest steps from the start to each reachable tile."""
    size = len(tiles)
    steps = {start: 0}
    queue = deque([start])
    while queue:
        row, col = queue.popleft()
        for row_step, col_step, _ in SIDES.values():
            new_row, new_col = position = (row + row_step, col + col_step)
            if (
                0 <= new_row < size
                and 0 <= new_col < size
                and tiles[new_row][new_col] == "."
                and position not in steps
            ):
                steps[position] = steps[row, col] + 1
                queue.append(position)
    return steps


def measure_mundane_room(tiles: list[str]) -> PortDistances:
    """Return the port distances of a room deployed in mundane mode."""
    doors = find_doors(tiles)
    distances: PortDistances = {}
    for start, start_port in doors.items():
        steps = walk_tiles(tiles, start)
        reachable = {
            port: steps[position]
            for position, port in doors.items()
            if position != start and position in steps
        }
        if reachable:
            distances[start_port] = reachable
    return distances


def find_outer_ports(
    layout: list[str], rooms: dict[str, PortDistances], width: int
) -> dict[Location, Port]:
    """Map ports on the edge of a layout to ports of the enclosing room.

    Args:
        layout: The names of the inner rooms.
        rooms: The port distances of each inner room type.
        width: The width of each inner room, in mundane rooms.
    """
    last = len(layout) - 1
    outer_ports: dict[Location, Port] = {}
    for row, names in enumerate(layout):
        for col, name in enumerate(names):
            # Record how far along each outer side this inner room lies.
            edges = {}
            if row == 0:
                edges["N"] = col
            if row == last:
                edges["S"] = col
            if col == 0:
                edges["W"] = row
            if col == last:
                edges["E"] = row
            for port in rooms[name]:
                if port.side in edges:
                    offset = edges[port.side] * width + port.offset
                    outer_ports[Location(row, col, port)] = Port(port.side, offset)
    return outer_ports


def walk_layout(
    layout: list[str],
    rooms: dict[str, PortDistances],
    outer_ports: dict[Location, Port],
    start: Location,
) -> dict[Port, int]:
    """Return the fewest steps from the start to each other outer port.

    Run Dijkstra's algorithm over the ports through which inner rooms are
    entered. Each move crosses a whole inner room, then either reaches an
    outer port or takes one more step into the adjacent inner room.
    """
    best = {start: 0}
    heap = [(0, start)]
    reached: dict[Port, int] = {}
    while heap:
        entry_steps, location = heappop(heap)
        if entry_steps > best[location]:
            continue
        row, col, entry_port = location
        for exit_port, crossing_steps in rooms[layout[row][col]][entry_port].items():
            steps = entry_steps + crossing_steps
            outer_port = outer_ports.get(Location(row, col, exit_port))
            if outer_port is not None:
                reached[outer_port] = min(steps, reached.get(outer_port, steps))
                continue

            row_step, col_step, facing_side = SIDES[exit_port.side]
            neighbour = Location(
                row + row_step,
                col + col_step,
                Port(facing_side, exit_port.offset),
            )
            if neighbour.port not in rooms[layout[neighbour.row][neighbour.col]]:
                continue
            steps += 1
            if neighbour not in best or steps < best[neighbour]:
                best[neighbour] = steps
                heappush(heap, (steps, neighbour))

    reached.pop(outer_ports[start], None)
    return reached


def measure_recursive_room(
    layout: list[str], rooms: dict[str, PortDistances], width: int
) -> PortDistances:
    """Return the port distances of a room deployed in recursive mode.

    Args:
        layout: The names of the inner rooms.
        rooms: The port distances of each inner room type.
        width: The width of each inner room, in mundane rooms.
    """
    outer_ports = find_outer_ports(layout, rooms, width)
    distances: PortDistances = {}
    for start, start_port in outer_ports.items():
        reachable = walk_layout(layout, rooms, outer_ports, start)
        if reachable:
            distances[start_port] = reachable
    return distances


def fewest_steps_across(text: str, expansions: int) -> int:
    """Return the fewest steps from the left to the right of the workshop."""
    schematic = parse_rooms(text)
    start_layout = schematic[START_ROOM].layout
    rooms = {name: measure_mundane_room(room.tiles) for name, room in schematic.items()}
    width = 1
    for _ in range(expansions):
        rooms = {
            name: measure_recursive_room(room.layout, rooms, width)
            for name, room in schematic.items()
        }
        width *= len(start_layout)

    workshop = measure_recursive_room(start_layout, rooms, width)
    return min(
        steps
        for start, reachable in workshop.items()
        if start.side == "W"
        for end, steps in reachable.items()
        if end.side == "E"
    )


def part_one(text: str) -> int:
    """Return the fewest steps across the fully expanded workshop."""
    return fewest_steps_across(text, EXPANSIONS)


def part_two(text: str) -> None:
    """Return None, as part two has no puzzle to solve."""


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
