"""Advent of Code 2026 Day 12: Unfathomable Workshop.

The fully expanded workshop is far too large to build, but it is
self-similar: every copy of a room at the same depth is identical. Each block
is therefore summarised by the shortest distances between the doors on its
outer edge, and a block's summary is built from the summaries of the smaller
blocks in its layout. Working upwards from single cells, each level costs one
small shortest-path search per room type, however large the block it covers.
"""

import heapq
import math
import re
import sys
from itertools import batched
from pathlib import Path
from typing import NamedTuple

# A door is (side, offset), with the offset counted in cells along that side.
type Door = tuple[str, int]
type Summary = dict[Door, dict[Door, int]]
# A node is a door of the part at (row, col) within a layout.
type Node = tuple[int, int, str, int]

EXPANSIONS = 8
START_ROOM = "T"
ROOM_HEADER = re.compile(r'^Room "(.)":$', re.MULTILINE)

# Map each side to the step towards the neighbour it opens onto and the side
# of that neighbour which faces back.
NEIGHBOURS = {
    "N": (-1, 0, "S"),
    "S": (1, 0, "N"),
    "W": (0, -1, "E"),
    "E": (0, 1, "W"),
}

# Treat a floor cell as a block with a free door on every side, and a wall
# cell as a block with none, so mundane rooms need no special case.
_CELL_DOORS = [(side, 0) for side in NEIGHBOURS]
CELLS: dict[str, Summary] = {
    ".": {
        door: {other: 0 for other in _CELL_DOORS if other != door}
        for door in _CELL_DOORS
    },
    "#": {},
}


class Room(NamedTuple):
    """A room type's recursive layout and mundane wall plan."""

    layout: list[str]
    mundane: list[str]


def parse(text: str) -> dict[str, Room]:
    """Parse the schematic into rooms keyed by their one-character name."""
    _, *chunks = ROOM_HEADER.split(text)
    rooms = {}
    for name, body in batched(chunks, 2, strict=True):
        layout, mundane = (part.split() for part in body.strip().split("\n\n"))
        rooms[name] = Room(layout, mundane)
    return rooms


def shortest_paths(
    graph: dict[Node, list[tuple[Node, int]]], source: Node
) -> dict[Node, int]:
    """Return the distance from source to every reachable node (Dijkstra)."""
    dist = {source: 0}
    heap = [(0, source)]
    while heap:
        d, node = heapq.heappop(heap)
        if d > dist[node]:
            continue
        for neighbour, weight in graph[node]:
            if d + weight < dist.get(neighbour, math.inf):
                dist[neighbour] = d + weight
                heapq.heappush(heap, (d + weight, neighbour))
    return dist


def summarise(layout: list[str], parts: dict[str, Summary], part_size: int) -> Summary:
    """Summarise a square block laid out as a grid of smaller parts.

    Every door of every part becomes a node. A part's summary joins its own
    doors, and a door is one step from the facing door of the neighbouring
    part at the same offset. Doors with no neighbouring part lie on the
    block's outer edge, and a search from each of them gives the block's
    door-to-door distances.

    Args:
        layout: Rows naming the part at each position.
        parts: The summary of each part by name.
        part_size: The side length of one part, in cells.

    Returns:
        The block's summary. Outer doors that reach no other outer door are
        left out, since a shortest path never enters a dead end.
    """
    n = len(layout)
    graph: dict[Node, list[tuple[Node, int]]] = {}
    outer: dict[Node, Door] = {}
    for r, row in enumerate(layout):
        for c, name in enumerate(row):
            for (side, offset), reach in parts[name].items():
                edges = [((r, c, *other), d) for other, d in reach.items()]
                dr, dc, facing = NEIGHBOURS[side]
                nr, nc = r + dr, c + dc
                node = (r, c, side, offset)
                if not (0 <= nr < n and 0 <= nc < n):
                    along = c if side in "NS" else r
                    outer[node] = (side, along * part_size + offset)
                elif (facing, offset) in parts[layout[nr][nc]]:
                    edges.append(((nr, nc, facing, offset), 1))
                graph[node] = edges

    # Every step can be walked both ways, so search from each outer door
    # towards the later ones only and record each distance in both directions.
    doors = list(outer)
    summary: Summary = {}
    for i, source in enumerate(doors[:-1]):
        dist = shortest_paths(graph, source)
        for target in doors[i + 1 :]:
            if target in dist:
                a, b = outer[source], outer[target]
                summary.setdefault(a, {})[b] = dist[target]
                summary.setdefault(b, {})[a] = dist[target]
    return summary


def part_one(text: str, expansions: int = EXPANSIONS) -> int | str:
    """Find the fewest steps across the fully expanded workshop.

    Args:
        text: The raw puzzle input.
        expansions: The number of recursive expansions before the mundane
            deployment.

    Returns:
        The fewest steps from the leftmost column to the rightmost column.
    """
    rooms = parse(text)
    blocks = {name: summarise(room.mundane, CELLS, 1) for name, room in rooms.items()}
    size = len(rooms[START_ROOM].mundane)
    for _ in range(expansions):
        blocks = {
            name: summarise(room.layout, blocks, size) for name, room in rooms.items()
        }
        size *= len(rooms[START_ROOM].layout)
    workshop = summarise(rooms[START_ROOM].layout, blocks, size)
    return min(
        steps
        for (side, _), reach in workshop.items()
        if side == "W"
        for (other, _), steps in reach.items()
        if other == "E"
    )


def part_two(text: str) -> int | str | None:
    """Return None, as the finale has no second puzzle."""
    return None


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).parents[2] / "input.txt"
    )
    data = path.read_text()
    print("Part 1:", part_one(data))
    print("Part 2:", part_two(data))
