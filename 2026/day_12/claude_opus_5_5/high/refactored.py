"""Advent of Code 2026 Day 12: Unfathomable Workshop.

The fully expanded map is far too large to build, so treat every expanded
room as a black box. A block is a room type expanded to some depth, and it is
summarised by the shortest distances between the doorways on its outer edge
(its ports). Blocks are built bottom-up: a depth-0 block is a single mundane
room solved with BFS, and a depth-k block is an N x N arrangement of
depth-(k-1) blocks solved with Dijkstra over their port graphs. Memoising by
(room, depth) keeps the work proportional to rooms x depth.
"""

import heapq
import re
import sys
from collections import deque
from functools import cache

EXPANSIONS = 8
START_ROOM = "T"

LEFT, RIGHT, TOP, BOTTOM = range(4)
# For each side, the (row, col) step to the neighbouring child and the side of
# that neighbour which faces back.
ACROSS = {
    LEFT: (0, -1, RIGHT),
    RIGHT: (0, 1, LEFT),
    TOP: (-1, 0, BOTTOM),
    BOTTOM: (1, 0, TOP),
}

# A port is (side, offset), where offset counts mundane rooms along that side.
type Port = tuple[int, int]
# Shortest distances between live ports: {port: {other_port: steps}}.
type Block = dict[Port, dict[Port, int]]
type Room = tuple[list[str], list[str]]


def parse(text: str) -> dict[str, Room]:
    """Map each room name to its (recursive, mundane) grids."""
    chunks = re.split(r'Room "(.)":', text)[1:]
    rooms = {}
    for name, body in zip(chunks[::2], chunks[1::2]):
        lines = body.split()
        size = len(lines[0])
        rooms[name] = (lines[:size], lines[size : 2 * size])
    return rooms


def bfs(grid: list[str], start: tuple[int, int]) -> dict[tuple[int, int], int]:
    """Return step counts from start to every reachable open cell."""
    size = len(grid)
    dist = {start: 0}
    queue = deque([start])
    while queue:
        r, c = queue.popleft()
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if (
                0 <= nr < size
                and 0 <= nc < size
                and grid[nr][nc] == "."
                and (nr, nc) not in dist
            ):
                dist[nr, nc] = dist[r, c] + 1
                queue.append((nr, nc))
    return dist


def mundane_block(grid: list[str]) -> Block:
    """Summarise a single mundane room by distances between its doors."""
    last = len(grid) - 1
    doors = {}
    for i in range(len(grid)):
        if grid[i][0] == ".":
            doors[LEFT, 0] = (i, 0)
        if grid[i][last] == ".":
            doors[RIGHT, 0] = (i, last)
        if grid[0][i] == ".":
            doors[TOP, 0] = (0, i)
        if grid[last][i] == ".":
            doors[BOTTOM, 0] = (last, i)

    block = {}
    for port, cell in doors.items():
        dist = bfs(grid, cell)
        reach = {
            other: dist[target]
            for other, target in doors.items()
            if other != port and target in dist
        }
        # Drop dead-end doors, which can never lie on a through path.
        if reach:
            block[port] = reach
    return block


def compose_block(children: list[list[Block]], span: int) -> Block:
    """Combine an N x N arrangement of child blocks into one block.

    Nodes are (row, col, port) for each live child port. Edges join ports
    inside the same child (at the child's internal distance) and facing ports
    of adjacent children (one step through the shared doorway). Dijkstra from
    each port on the outer edge then yields the parent's port distances, with
    child offsets rescaled by span, the child's side length in rooms.
    """
    n = len(children)
    graph = {}
    outer = {}
    for i, row in enumerate(children):
        for j, child in enumerate(row):
            for (side, pos), reach in child.items():
                node = (i, j, (side, pos))
                edges = [((i, j, other), d) for other, d in reach.items()]
                di, dj, facing = ACROSS[side]
                ni, nj = i + di, j + dj
                if 0 <= ni < n and 0 <= nj < n:
                    if (facing, pos) in children[ni][nj]:
                        edges.append(((ni, nj, (facing, pos)), 1))
                elif side in (LEFT, RIGHT):
                    outer[node] = (side, i * span + pos)
                else:
                    outer[node] = (side, j * span + pos)
                graph[node] = edges

    block = {}
    for source, port in outer.items():
        dist = {source: 0}
        heap = [(0, source)]
        while heap:
            d, node = heapq.heappop(heap)
            if d > dist[node]:
                continue
            for nxt, cost in graph[node]:
                nd = d + cost
                if nd < dist.get(nxt, sys.maxsize):
                    dist[nxt] = nd
                    heapq.heappush(heap, (nd, nxt))
        reach = {
            outer[node]: d
            for node, d in dist.items()
            if node in outer and node != source
        }
        if reach:
            block[port] = reach
    return block


def solve(text: str, expansions: int = EXPANSIONS) -> int:
    """Return the fewest steps from the left edge to the right edge."""
    rooms = parse(text)
    n = len(rooms[START_ROOM][0])

    @cache
    def block(name: str, depth: int) -> Block:
        if depth == 0:
            return mundane_block(rooms[name][1])
        recipe = rooms[name][0]
        children = [[block(cell, depth - 1) for cell in row] for row in recipe]
        return compose_block(children, n ** (depth - 1))

    # The starting map is already START_ROOM's recipe (depth 1), so the
    # expansions add on top of that before the mundane deployment.
    top = block(START_ROOM, expansions + 1)
    return min(
        d
        for (side, _), reach in top.items()
        if side == LEFT
        for (other_side, _), d in reach.items()
        if other_side == RIGHT
    )


def part_one(text: str) -> int:
    """Solve part one."""
    return solve(text)


def part_two(text: str) -> None:
    """Return nothing: Day 12 has no part two puzzle."""


if __name__ == "__main__":
    with open(sys.argv[1] if len(sys.argv) > 1 else "input.txt") as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
