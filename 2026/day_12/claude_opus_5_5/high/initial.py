"""Advent of Code 2026 Day 12: Unfathomable Workshop."""

import heapq
import re
import sys
from collections import deque
from functools import cache

EXPANSIONS = 8
START_ROOM = "T"
LEFT, RIGHT, TOP, BOTTOM = range(4)


def parse(text: str) -> dict[str, tuple[list[str], list[str]]]:
    """Parse rooms into (recursive grid, mundane grid) pairs."""
    chunks = re.split(r'Room "(.)":', text)[1:]
    rooms = {}
    for name, body in zip(chunks[::2], chunks[1::2]):
        lines = [ln.strip() for ln in body.strip().splitlines() if ln.strip()]
        n = len(lines[0])
        rooms[name] = (lines[:n], lines[n : 2 * n])
    return rooms


def bfs(grid: list[str], start: tuple[int, int]) -> dict:
    """Return BFS distances from start over open cells."""
    n = len(grid)
    dist = {start: 0}
    queue = deque([start])
    while queue:
        r, c = queue.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = r + dr, c + dc
            if 0 <= a < n and 0 <= b < n and grid[a][b] == "." and (a, b) not in dist:
                dist[(a, b)] = dist[(r, c)] + 1
                queue.append((a, b))
    return dist


def find_doors(grid: list[str]) -> dict[tuple[int, int], tuple[int, int]]:
    """Map each (side, 0) port of a mundane room to its door cell."""
    n = len(grid)
    doors = {}
    for i in range(n):
        if grid[i][0] == ".":
            doors[(LEFT, 0)] = (i, 0)
        if grid[i][n - 1] == ".":
            doors[(RIGHT, 0)] = (i, n - 1)
        if grid[0][i] == ".":
            doors[(TOP, 0)] = (0, i)
        if grid[n - 1][i] == ".":
            doors[(BOTTOM, 0)] = (n - 1, i)
    return doors


def solve(text: str, expansions: int = EXPANSIONS) -> int:
    """Find the shortest left-to-right path in the fully expanded map.

    Treat each expanded block (room type, depth) as a black box described by
    shortest distances between its live boundary ports. A port is a doorway
    cell on the block's outer edge, identified by (side, index) where index
    counts mundane rooms along that side. Ports that connect to no other port
    inside the block are dead ends and are dropped, which keeps the port sets
    small. A block at depth k is built from its N x N children at depth k-1 by
    running Dijkstra over the children's port graphs, linking facing ports of
    adjacent children with a single step.
    """
    rooms = parse(text)
    n = len(next(iter(rooms.values()))[0])

    @cache
    def block(name: str, depth: int) -> dict:
        """Return {port: {port: dist}} for live ports of the block."""
        if depth == 0:
            grid = rooms[name][1]
            doors = find_doors(grid)
            matrix = {}
            for port, cell in doors.items():
                dist = bfs(grid, cell)
                matrix[port] = {
                    other: dist[c]
                    for other, c in doors.items()
                    if other != port and c in dist
                }
            return {p: d for p, d in matrix.items() if d}

        span = n ** (depth - 1)
        recipe = rooms[name][0]
        children = [
            [block(recipe[i][j], depth - 1) for j in range(n)] for i in range(n)
        ]

        def neighbours(node):
            i, j, port = node
            for other, cost in children[i][j][port].items():
                yield (i, j, other), cost
            side, pos = port
            ni, nj, nside = {
                LEFT: (i, j - 1, RIGHT),
                RIGHT: (i, j + 1, LEFT),
                TOP: (i - 1, j, BOTTOM),
                BOTTOM: (i + 1, j, TOP),
            }[side]
            if 0 <= ni < n and 0 <= nj < n and (nside, pos) in children[ni][nj]:
                yield (ni, nj, (nside, pos)), 1

        boundary = {}
        for i in range(n):
            for j in range(n):
                for side, pos in children[i][j]:
                    if side == LEFT and j == 0:
                        boundary[(i, j, (side, pos))] = (LEFT, i * span + pos)
                    elif side == RIGHT and j == n - 1:
                        boundary[(i, j, (side, pos))] = (RIGHT, i * span + pos)
                    elif side == TOP and i == 0:
                        boundary[(i, j, (side, pos))] = (TOP, j * span + pos)
                    elif side == BOTTOM and i == n - 1:
                        boundary[(i, j, (side, pos))] = (BOTTOM, j * span + pos)

        result = {}
        for src, src_port in boundary.items():
            dist = {src: 0}
            heap = [(0, src)]
            while heap:
                d, node = heapq.heappop(heap)
                if d > dist[node]:
                    continue
                for nxt, cost in neighbours(node):
                    nd = d + cost
                    if nd < dist.get(nxt, 1 << 62):
                        dist[nxt] = nd
                        heapq.heappush(heap, (nd, nxt))
            reach = {
                boundary[node]: d
                for node, d in dist.items()
                if node in boundary and node != src
            }
            if reach:
                result[src_port] = reach
        return result

    top = block(START_ROOM, expansions + 1)
    return min(
        d
        for port, reach in top.items()
        if port[0] == LEFT
        for other, d in reach.items()
        if other[0] == RIGHT
    )


def part_one(text: str) -> int | str:
    """Solve part one."""
    return solve(text)


def part_two(text: str) -> int | str:
    """Solve part two."""
    return None


if __name__ == "__main__":
    with open(sys.argv[1] if len(sys.argv) > 1 else "input.txt") as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
