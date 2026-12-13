"""Advent of Code 2026 Day 12: Unfathomable Workshop.

The fully expanded map is far too large to build, so solve it hierarchically.
Every room, at every expansion level, is a square whose only openings are the
four centre doors on its sides. A room at level k is therefore summarised by
two 4x4 tables:

- ``port[a][b]`` - shortest walk inside the room from door a to door b.
- ``side[s][b]`` - shortest walk from any open cell on side s to door b.

Level 0 tables come from BFS over each mundane diagram (where the door is the
only open cell on its side, so ``side == port``). Level k + 1 tables come from
Dijkstra over the recursive diagram, treated as a grid of level k blocks whose
doors are joined internally by ``port`` and to facing doors of neighbouring
blocks by a single step.
"""

import heapq
import sys
from collections import deque
from functools import cache

EXPANSIONS = 8
START_ROOM = "T"
INF = float("inf")

# Side indices, plus the (row, col) offset to the neighbour across each side
# and the side of that neighbour which faces back.
LEFT, RIGHT, UP, DOWN = range(4)
STEP = ((0, -1), (0, 1), (-1, 0), (1, 0))
OPPOSITE = (RIGHT, LEFT, DOWN, UP)

type Table = list[list[float]]


def parse(text: str) -> dict[str, tuple[list[str], list[str]]]:
    """Parse rooms into ``{name: (recursive diagram, mundane diagram)}``."""
    rooms = {}
    for block in text.split('Room "')[1:]:
        header, *rest = block.splitlines()
        lines = [line for line in rest if line.strip()]
        size = len(lines) // 2
        rooms[header[0]] = (lines[:size], lines[size:])
    return rooms


def door_cells(n: int) -> list[tuple[int, int]]:
    """Return the door cell on each side of an n x n square, by side index."""
    mid = n // 2
    return [(mid, 0), (mid, n - 1), (0, mid), (n - 1, mid)]


def side_cells(n: int, side: int) -> list[tuple[int, int]]:
    """Return every cell along one side of an n x n square."""
    return [
        [(i, 0) for i in range(n)],
        [(i, n - 1) for i in range(n)],
        [(0, i) for i in range(n)],
        [(n - 1, i) for i in range(n)],
    ][side]


def mundane_table(diagram: list[str]) -> Table:
    """Return door-to-door BFS distances inside a mundane room."""
    n = len(diagram)
    doors = door_cells(n)
    table = []
    for start in doors:
        dist = {start: 0}
        queue = deque([start])
        while queue:
            r, c = queue.popleft()
            for dr, dc in STEP:
                nxt = (r + dr, c + dc)
                if (
                    0 <= nxt[0] < n
                    and 0 <= nxt[1] < n
                    and diagram[nxt[0]][nxt[1]] == "."
                    and nxt not in dist
                ):
                    dist[nxt] = dist[r, c] + 1
                    queue.append(nxt)
        table.append([dist.get(door, INF) for door in doors])
    return table


def node_id(n: int, r: int, c: int, door: int) -> int:
    """Return the flat index of a (row, col, door) node in an n x n grid."""
    return (r * n + c) * 4 + door


@cache
def cross_links(n: int) -> list[int]:
    """Map each node to the facing door of the neighbouring block, or -1."""
    links = []
    for r in range(n):
        for c in range(n):
            for door, (dr, dc) in enumerate(STEP):
                nr, nc = r + dr, c + dc
                inside = 0 <= nr < n and 0 <= nc < n
                links.append(node_id(n, nr, nc, OPPOSITE[door]) if inside else -1)
    return links


def dijkstra(
    diagram: list[str], port: dict[str, Table], sources: dict[int, float]
) -> list[float]:
    """Return shortest distances to every node of a grid of blocks.

    Nodes are the four doors of each block, indexed by ``node_id``. Doors of
    one block are joined by that block's port table, and each door is one step
    from the facing door of its neighbour.

    Args:
        diagram: Recursive diagram naming the child block at each cell.
        port: Door-to-door table of each child room at the current level.
        sources: Initial distances for the multi-source search.

    Returns:
        Shortest distance to each node, or ``INF`` where unreachable.
    """
    blocks = [port[name] for row in diagram for name in row]
    links = cross_links(len(diagram))
    dist = [INF] * len(links)
    for node, d in sources.items():
        dist[node] = min(dist[node], d)
    heap = [(d, node) for node, d in sources.items()]
    heapq.heapify(heap)
    while heap:
        d, node = heapq.heappop(heap)
        if d > dist[node]:
            continue
        cell, door = divmod(node, 4)
        base = cell * 4
        for other, cost in enumerate(blocks[cell][door]):
            nd = d + cost
            if nd < dist[base + other]:
                dist[base + other] = nd
                heapq.heappush(heap, (nd, base + other))
        nxt = links[node]
        if nxt >= 0 and d + 1 < dist[nxt]:
            dist[nxt] = d + 1
            heapq.heappush(heap, (d + 1, nxt))
    return dist


def side_sources(
    diagram: list[str], side: dict[str, Table], s: int
) -> dict[int, float]:
    """Seed every door of each child block on side s with its entry cost."""
    n = len(diagram)
    return {
        node_id(n, r, c, b): side[diagram[r][c]][s][b]
        for r, c in side_cells(n, s)
        for b in range(4)
    }


def expand(
    diagram: list[str], port: dict[str, Table], side: dict[str, Table]
) -> tuple[Table, Table]:
    """Return the next-level port and side tables for one recursive room."""
    n = len(diagram)
    centres = [node_id(n, r, c, s) for s, (r, c) in enumerate(door_cells(n))]

    def to_centres(sources: dict[int, float]) -> list[float]:
        dist = dijkstra(diagram, port, sources)
        return [dist[centre] for centre in centres]

    new_port = [to_centres({centre: 0}) for centre in centres]
    new_side = [to_centres(side_sources(diagram, side, s)) for s in range(4)]
    return new_port, new_side


def solve(text: str, expansions: int) -> float:
    """Return the fewest steps from the left to the right edge of the map."""
    rooms = parse(text)
    port = {name: mundane_table(mundane) for name, (_, mundane) in rooms.items()}
    side = {name: [row[:] for row in table] for name, table in port.items()}
    for _ in range(expansions):
        tables = {
            name: expand(diagram, port, side) for name, (diagram, _) in rooms.items()
        }
        port = {name: p for name, (p, _) in tables.items()}
        side = {name: s for name, (_, s) in tables.items()}

    # The map is the start room's diagram of fully expanded blocks; cross it
    # from any block on its left side to any block on its right side.
    diagram = rooms[START_ROOM][0]
    n = len(diagram)
    dist = dijkstra(diagram, port, side_sources(diagram, side, LEFT))
    return min(
        dist[node_id(n, r, c, b)] + side[diagram[r][c]][RIGHT][b]
        for r, c in side_cells(n, RIGHT)
        for b in range(4)
    )


def part_one(text: str) -> int:
    return int(solve(text, EXPANSIONS))


def part_two(text: str) -> None:
    return None


if __name__ == "__main__":
    with open(sys.argv[1] if len(sys.argv) > 1 else "input.txt") as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
