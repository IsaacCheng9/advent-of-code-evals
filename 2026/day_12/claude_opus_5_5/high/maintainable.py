"""Advent of Code 2026 Day 12: Unfathomable Workshop.

The fully expanded map is far too large to build, so each block of the map is
summarised by the shortest distances between the doorways on its outer edge.
A block is a room type deployed at some depth: depth 0 is the room in mundane
mode (a grid of walls and floor), and depth d is the room in recursive mode
whose N x N layout is filled with depth d - 1 blocks. Each summary is built
from the summaries of the block's children, so only one summary per (room,
depth) pair is ever computed.
"""

import heapq
import re
import sys
from collections import deque
from dataclasses import dataclass
from enum import IntEnum
from functools import cache

START_ROOM = "T"
RECURSIVE_EXPANSIONS = 8
FLOOR = "."


class Side(IntEnum):
    """Identify one of the four outer walls of a block."""

    LEFT = 0
    RIGHT = 1
    TOP = 2
    BOTTOM = 3


# A doorway on a block's outer wall, identified by the wall it sits on and the
# index, counted along that wall, of the mundane room it belongs to.
type Port = tuple[Side, int]
# Shortest distances from each port to every other port reachable from it.
type DistanceTable = dict[Port, dict[Port, int]]
type Cell = tuple[int, int]

# Map each side to the (row, column) offset of the neighbouring block and the
# side of that neighbour which faces back towards us.
NEIGHBOUR_ACROSS: dict[Side, tuple[int, int, Side]] = {
    Side.LEFT: (0, -1, Side.RIGHT),
    Side.RIGHT: (0, 1, Side.LEFT),
    Side.TOP: (-1, 0, Side.BOTTOM),
    Side.BOTTOM: (1, 0, Side.TOP),
}


@dataclass(frozen=True)
class Room:
    """Hold both deployments of a room type from the schematic.

    Attributes:
        layout: Room names placed by a recursive deployment.
        floor_plan: Walls and floor of a mundane deployment.
    """

    layout: list[str]
    floor_plan: list[str]


def parse_rooms(text: str) -> dict[str, Room]:
    """Parse the schematic into rooms keyed by their single-character name."""
    chunks = re.split(r'Room "(.)":', text)[1:]
    rooms = {}
    for name, body in zip(chunks[::2], chunks[1::2], strict=True):
        lines = [line.strip() for line in body.splitlines() if line.strip()]
        size = len(lines[0])
        rooms[name] = Room(layout=lines[:size], floor_plan=lines[size:])
    return rooms


def floor_distances(grid: list[str], start: Cell) -> dict[Cell, int]:
    """Return the BFS step count from start to every reachable floor cell."""
    size = len(grid)
    distances = {start: 0}
    queue = deque([start])
    while queue:
        row, col = queue.popleft()
        for d_row, d_col, _ in NEIGHBOUR_ACROSS.values():
            cell = (row + d_row, col + d_col)
            r, c = cell
            if (
                0 <= r < size
                and 0 <= c < size
                and grid[r][c] == FLOOR
                and cell not in distances
            ):
                distances[cell] = distances[(row, col)] + 1
                queue.append(cell)
    return distances


def find_doorways(grid: list[str]) -> dict[Port, Cell]:
    """Locate the single doorway on each outer wall of a mundane room."""
    last = len(grid) - 1
    doorways = {}
    for i in range(len(grid)):
        if grid[i][0] == FLOOR:
            doorways[(Side.LEFT, 0)] = (i, 0)
        if grid[i][last] == FLOOR:
            doorways[(Side.RIGHT, 0)] = (i, last)
        if grid[0][i] == FLOOR:
            doorways[(Side.TOP, 0)] = (0, i)
        if grid[last][i] == FLOOR:
            doorways[(Side.BOTTOM, 0)] = (last, i)
    return doorways


def drop_dead_ends(table: DistanceTable) -> DistanceTable:
    """Remove ports that lead to no other port.

    A path entering a block through such a port can never leave it, so the
    port is useless for routing and pruning it keeps the tables small.
    """
    return {port: reach for port, reach in table.items() if reach}


def mundane_table(floor_plan: list[str]) -> DistanceTable:
    """Summarise a mundane room by BFS between its doorways."""
    doorways = find_doorways(floor_plan)
    table = {}
    for port, cell in doorways.items():
        distances = floor_distances(floor_plan, cell)
        table[port] = {
            other: distances[other_cell]
            for other, other_cell in doorways.items()
            if other != port and other_cell in distances
        }
    return drop_dead_ends(table)


def recursive_table(children: list[list[DistanceTable]], span: int) -> DistanceTable:
    """Summarise a block from the summaries of its N x N children.

    Nodes of the search graph are (row, col, port) triples naming a port of a
    child. Edges either cross a child using its distance table or take a
    single step through a doorway into the facing port of the adjacent child.
    Running Dijkstra from every child port on the block's outer wall gives the
    distances between the block's own ports.

    Args:
        children: Distance tables of the child blocks, indexed [row][col].
        span: Number of mundane rooms along one wall of each child, used to
            renumber child ports as ports of the combined block.

    Returns:
        The distance table of the combined block, without dead-end ports.
    """
    size = len(children)

    def neighbours(node: tuple[int, int, Port]):
        row, col, port = node
        for other, cost in children[row][col][port].items():
            yield (row, col, other), cost
        side, index = port
        d_row, d_col, facing = NEIGHBOUR_ACROSS[side]
        n_row, n_col = row + d_row, col + d_col
        inside = 0 <= n_row < size and 0 <= n_col < size
        if inside and (facing, index) in children[n_row][n_col]:
            yield (n_row, n_col, (facing, index)), 1

    # Map each child port on the block's outer wall to the block-level port it
    # becomes. Its index is offset by the child's position along that wall.
    outer_ports: dict[tuple[int, int, Port], Port] = {}
    for row in range(size):
        for col in range(size):
            for side, index in children[row][col]:
                on_outer_wall = {
                    Side.LEFT: col == 0,
                    Side.RIGHT: col == size - 1,
                    Side.TOP: row == 0,
                    Side.BOTTOM: row == size - 1,
                }[side]
                if on_outer_wall:
                    offset = row if side in (Side.LEFT, Side.RIGHT) else col
                    outer_ports[(row, col, (side, index))] = (
                        side,
                        offset * span + index,
                    )

    table = {}
    for source, source_port in outer_ports.items():
        distances = {source: 0}
        heap = [(0, source)]
        while heap:
            distance, node = heapq.heappop(heap)
            if distance > distances[node]:
                continue
            for neighbour, cost in neighbours(node):
                candidate = distance + cost
                if candidate < distances.get(neighbour, sys.maxsize):
                    distances[neighbour] = candidate
                    heapq.heappush(heap, (candidate, neighbour))
        table[source_port] = {
            outer_ports[node]: distance
            for node, distance in distances.items()
            if node in outer_ports and node != source
        }
    return drop_dead_ends(table)


def shortest_crossing(text: str, expansions: int = RECURSIVE_EXPANSIONS) -> int:
    """Return the fewest steps from the left edge to the right edge.

    Args:
        text: The schematic.
        expansions: Number of recursive expansions applied to the start room
            before every room is deployed in mundane mode.

    Returns:
        The length of the shortest left-to-right path in the expanded map.
    """
    rooms = parse_rooms(text)
    layout_size = len(rooms[START_ROOM].layout)

    @cache
    def block_table(name: str, depth: int) -> DistanceTable:
        room = rooms[name]
        if depth == 0:
            return mundane_table(room.floor_plan)
        children = [
            [block_table(child, depth - 1) for child in row] for row in room.layout
        ]
        return recursive_table(children, span=layout_size ** (depth - 1))

    # The start room is itself deployed recursively, so the expansions sit on
    # top of one extra level of nesting.
    workshop = block_table(START_ROOM, expansions + 1)
    return min(
        distance
        for (side, _), reach in workshop.items()
        if side == Side.LEFT
        for (other_side, _), distance in reach.items()
        if other_side == Side.RIGHT
    )


def part_one(text: str) -> int:
    """Solve part one."""
    return shortest_crossing(text)


def part_two(text: str) -> None:
    """Return nothing, as day 12 has no part two puzzle."""


if __name__ == "__main__":
    with open(sys.argv[1] if len(sys.argv) > 1 else "input.txt") as file:
        data = file.read()
    print(part_one(data))
    print(part_two(data))
