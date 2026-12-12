"""Advent of Code 2026 Day 12: Unfathomable Workshop."""

import heapq
import sys
from collections import deque
from pathlib import Path

type Port = tuple[str, int]
type PortGraph = dict[Port, dict[Port, int]]

EXPANSIONS = 8
START_ROOM = "T"


def parse(text: str) -> dict[str, tuple[list[str], list[str]]]:
    """Parse the schematic into room name -> (template, mundane) grids.

    Args:
        text: The raw puzzle input.

    Returns:
        A mapping from room name to its recursive template rows and its
        mundane wall/floor rows.
    """
    paragraphs = [p.split() for p in text.strip().split("\n\n") if p.strip()]
    rooms = {}
    for i in range(0, len(paragraphs), 3):
        header = " ".join(paragraphs[i])
        name = header.split('"')[1]
        rooms[name] = (paragraphs[i + 1], paragraphs[i + 2])
    return rooms


def mundane_ports(grid: list[str]) -> PortGraph:
    """Compute door-to-door distances inside a single mundane room.

    A port is (side, offset) where offset is the door's cell index along that
    wall. Doors that reach no other door are dropped since a shortest path
    never uses them.

    Args:
        grid: The mundane room rows.

    Returns:
        A port graph of finite distances between distinct doors.
    """
    n = len(grid)
    doors: dict[Port, tuple[int, int]] = {}
    for i in range(n):
        for side, cell in (
            ("N", (0, i)),
            ("S", (n - 1, i)),
            ("W", (i, 0)),
            ("E", (i, n - 1)),
        ):
            if grid[cell[0]][cell[1]] == ".":
                doors[(side, i)] = cell

    graph: PortGraph = {}
    for port, start in doors.items():
        dist = {start: 0}
        queue = deque([start])
        while queue:
            r, c = queue.popleft()
            for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if (
                    0 <= nr < n
                    and 0 <= nc < n
                    and grid[nr][nc] == "."
                    and (nr, nc) not in dist
                ):
                    dist[(nr, nc)] = dist[(r, c)] + 1
                    queue.append((nr, nc))
        reach = {
            other: dist[cell]
            for other, cell in doors.items()
            if other != port and cell in dist
        }
        if reach:
            graph[port] = reach
    return graph


def compose(
    template: list[str], subs: dict[str, PortGraph], sub_size: int
) -> PortGraph:
    """Build the boundary port graph of a block from its sub-blocks.

    Every active port of every sub-block becomes a node. Edges are the
    sub-block's internal distances plus a single step between facing ports of
    neighbouring sub-blocks at the same offset. Dijkstra from each port on the
    block's outer boundary yields the block's own port graph.

    Args:
        template: The recursive template rows naming each sub-block.
        subs: The port graph of every room type one level down.
        sub_size: The side length of one sub-block in cells.

    Returns:
        The port graph of the composed block, with offsets in cells.
    """
    n = len(template)
    adj: dict[tuple[int, int, str, int], list] = {}
    boundary: dict[tuple[int, int, str, int], Port] = {}
    neighbours = {"E": (0, 1, "W"), "W": (0, -1, "E"), "S": (1, 0, "N")}
    neighbours["N"] = (-1, 0, "S")
    for r in range(n):
        for c in range(n):
            for (side, off), reach in subs[template[r][c]].items():
                node = (r, c, side, off)
                edges = [((r, c, *other), d) for other, d in reach.items()]
                dr, dc, facing = neighbours[side]
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < n
                    and 0 <= nc < n
                    and (facing, off) in subs[template[nr][nc]]
                ):
                    edges.append(((nr, nc, facing, off), 1))
                adj[node] = edges
                if not (0 <= nr < n and 0 <= nc < n):
                    along = c if side in "NS" else r
                    boundary[node] = (side, along * sub_size + off)

    graph: PortGraph = {}
    for src, port in boundary.items():
        dist = {src: 0}
        heap = [(0, src)]
        while heap:
            d, u = heapq.heappop(heap)
            if d > dist[u]:
                continue
            for v, w in adj[u]:
                if d + w < dist.get(v, sys.maxsize):
                    dist[v] = d + w
                    heapq.heappush(heap, (d + w, v))
        reach = {boundary[v]: d for v, d in dist.items() if v in boundary and v != src}
        if reach:
            graph[port] = reach
    return graph


def part_one(text: str, expansions: int = EXPANSIONS) -> int | str:
    """Find the fewest steps across the fully expanded workshop.

    The map after `expansions` recursive expansions plus the mundane deploy
    is a block of depth expansions + 1. Because each room only exposes a few
    doors, every block type at every depth is summarised by distances between
    its active boundary ports, built bottom-up from the mundane rooms.

    Args:
        text: The raw puzzle input.
        expansions: The number of recursive expansions to perform.

    Returns:
        The shortest path length from the leftmost to the rightmost column.
    """
    rooms = parse(text)
    graphs = {name: mundane_ports(m) for name, (_, m) in rooms.items()}
    size = len(next(iter(rooms.values()))[1])
    for _ in range(expansions):
        graphs = {name: compose(t, graphs, size) for name, (t, _) in rooms.items()}
        size *= len(next(iter(rooms.values()))[0])
    top = compose(rooms[START_ROOM][0], graphs, size)
    return min(
        d
        for (side, _), reach in top.items()
        if side == "W"
        for (other, _), d in reach.items()
        if other == "E"
    )


def part_two(text: str) -> int | str | None:
    """Solve part two (not yet available)."""
    return None


if __name__ == "__main__":
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "input.txt")
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
