"""Advent of Code 2026 Day 12: Unfathomable Workshop."""

import heapq
from collections import deque
from dataclasses import dataclass
from pathlib import Path

UP, DOWN, LEFT, RIGHT = 0, 1, 2, 3
ROOT_ROOM = "T"
EXPANSIONS = 8

# Adjacency list over the four doorway sides (UP, DOWN, LEFT, RIGHT).
# Entry i contains (dest_side, distance) pairs reachable from side i.
type PortGraph = tuple[tuple[tuple[int, int], ...], ...]


@dataclass(frozen=True, slots=True)
class Room:
    """Recursive and mundane square grids for a single room type."""

    recursive: tuple[str, ...]
    mundane: tuple[str, ...]


def _parse_rooms(text: str) -> dict[str, Room]:
    """Parse room schematics into recursive and mundane grids."""
    rooms: dict[str, Room] = {}
    normalized = text.replace("\r\n", "\n").strip()
    for block in normalized.split('Room "')[1:]:
        name = block[0]
        sections = [
            tuple(section.strip().splitlines())
            for section in block.split("\n\n")[1:]
            if section.strip()
        ]
        rooms[name] = Room(recursive=sections[0], mundane=sections[1])
    return rooms


def _build_port_graph(
    pairs: dict[tuple[int, int], int],
) -> PortGraph:
    """Build a symmetric four-side adjacency tuple from directed pairs."""
    adj: list[list[tuple[int, int]]] = [[] for _ in range(4)]
    for (src, dst), dist in pairs.items():
        adj[src].append((dst, dist))
    return tuple(tuple(edges) for edges in adj)


def _mundane_port_graph(grid: tuple[str, ...]) -> PortGraph:
    """Compute shortest-path distances between the four outer doorways."""
    size = len(grid)
    u_col = next(c for c in range(size) if grid[0][c] == ".")
    d_col = next(c for c in range(size) if grid[size - 1][c] == ".")
    l_row = next(r for r in range(size) if grid[r][0] == ".")
    r_row = next(r for r in range(size) if grid[r][size - 1] == ".")
    ports = (
        (0, u_col),
        (size - 1, d_col),
        (l_row, 0),
        (r_row, size - 1),
    )

    pairs: dict[tuple[int, int], int] = {}
    # Three sources suffice because distances on the grid are symmetric.
    for src in (UP, DOWN, LEFT):
        start = ports[src]
        seen = {start: 0}
        queue = deque([start])
        while queue:
            r, c = queue.popleft()
            d = seen[(r, c)]
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < size
                    and 0 <= nc < size
                    and grid[nr][nc] == "."
                    and (nr, nc) not in seen
                ):
                    seen[(nr, nc)] = d + 1
                    queue.append((nr, nc))
        for dst in range(src + 1, 4):
            end = ports[dst]
            if end in seen:
                pairs[(src, dst)] = seen[end]
                pairs[(dst, src)] = seen[end]
    return _build_port_graph(pairs)


def _outer_port_nodes(size: int) -> tuple[int, int, int, int]:
    """Return flat node indices for the four center outer doorways."""
    mid = size // 2
    return (
        (mid << 2) | UP,
        (((size - 1) * size + mid) << 2) | DOWN,
        ((mid * size) << 2) | LEFT,
        ((mid * size + size - 1) << 2) | RIGHT,
    )


def _dijkstra_ports(
    cell_graphs: list[PortGraph],
    size: int,
    start: int,
    targets: dict[int, int],
) -> dict[int, int]:
    """Find shortest paths from one outer doorway to target outer doorways.

    Each node encodes ((r * size + c) << 2) | side. Non-center outer
    doorways of a room are dead ends, so sub-rooms only exchange paths
    through their four center doorways.
    """
    dist = [-1] * (4 * size * size)
    dist[start] = 0
    heap: list[tuple[int, int]] = [(0, start)]
    found: dict[int, int] = {}
    remaining = len(targets)

    while heap:
        d, node = heapq.heappop(heap)
        if d > dist[node]:
            continue
        if node in targets:
            found[targets[node]] = d
            remaining -= 1
            if remaining == 0:
                break

        cell = node >> 2
        side = node & 3
        base = cell << 2

        for next_side, step in cell_graphs[cell][side]:
            nxt = base | next_side
            nd = d + step
            prev = dist[nxt]
            if prev == -1 or nd < prev:
                dist[nxt] = nd
                heapq.heappush(heap, (nd, nxt))

        r, c = divmod(cell, size)
        if side == UP:
            adj = ((cell - size) << 2) | DOWN if r > 0 else -1
        elif side == DOWN:
            adj = ((cell + size) << 2) | UP if r < size - 1 else -1
        elif side == LEFT:
            adj = ((cell - 1) << 2) | RIGHT if c > 0 else -1
        else:
            adj = ((cell + 1) << 2) | LEFT if c < size - 1 else -1

        if adj != -1:
            nd = d + 1
            prev = dist[adj]
            if prev == -1 or nd < prev:
                dist[adj] = nd
                heapq.heappush(heap, (nd, adj))

    return found


def _expand_port_graph(
    rec_grid: tuple[str, ...],
    sub_graphs: dict[str, PortGraph],
) -> PortGraph:
    """Compute center-doorway distances for one recursive expansion level."""
    size = len(rec_grid)
    cell_graphs = [sub_graphs[ch] for row in rec_grid for ch in row]
    outer = _outer_port_nodes(size)

    pairs: dict[tuple[int, int], int] = {}
    for src in (UP, DOWN, LEFT):
        targets = {outer[dst]: dst for dst in range(src + 1, 4)}
        for dst, d in _dijkstra_ports(cell_graphs, size, outer[src], targets).items():
            pairs[(src, dst)] = d
            pairs[(dst, src)] = d
    return _build_port_graph(pairs)


def _shortest_crossing(text: str, expansions: int = EXPANSIONS) -> int:
    """Return fewest steps across room T after the given expansions."""
    rooms = _parse_rooms(text)
    cur_graphs = {
        name: _mundane_port_graph(room.mundane) for name, room in rooms.items()
    }
    for _ in range(expansions):
        cur_graphs = {
            name: _expand_port_graph(room.recursive, cur_graphs)
            for name, room in rooms.items()
        }

    root_grid = rooms[ROOT_ROOM].recursive
    size = len(root_grid)
    cell_graphs = [cur_graphs[ch] for row in root_grid for ch in row]
    outer = _outer_port_nodes(size)
    return _dijkstra_ports(cell_graphs, size, outer[LEFT], {outer[RIGHT]: RIGHT})[RIGHT]


def part_one(text: str) -> int | str:
    """Return fewest steps from left to right edge after 8 expansions."""
    return _shortest_crossing(text, expansions=EXPANSIONS)


def part_two(text: str) -> int | str | None:
    """Return None because Day 12 has no Part 2 coding puzzle."""
    return None


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
