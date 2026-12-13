"""Advent of Code 2026 Day 12: Unfathomable Workshop."""

import heapq
import sys
from collections import deque

EXPANSIONS = 8
SIDES = "LRUD"


def parse(text: str) -> dict[str, tuple[list[str], list[str]]]:
    """Parse rooms into {name: (recursive grid, mundane grid)}."""
    rooms = {}
    for block in text.split('Room "')[1:]:
        name = block[0]
        lines = [
            l
            for l in block.splitlines()[1:]
            if l.strip() and " " not in l and not l.startswith("`")
        ]
        n = len(lines) // 2
        rooms[name] = (lines[:n], lines[n:])
    return rooms


def door_cells(n: int) -> list[tuple[int, int]]:
    """Return door cells for sides L, R, U, D of an n x n room."""
    m = n // 2
    return [(m, 0), (m, n - 1), (0, m), (n - 1, m)]


def room_matrix(grid: list[str]) -> list[list[float]]:
    """BFS door-to-door distances inside a mundane room."""
    n = len(grid)
    doors = door_cells(n)
    mat = []
    for sr, sc in doors:
        dist = {(sr, sc): 0}
        q = deque([(sr, sc)])
        while q:
            r, c = q.popleft()
            for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if (
                    0 <= nr < n
                    and 0 <= nc < n
                    and grid[nr][nc] == "."
                    and (nr, nc) not in dist
                ):
                    dist[(nr, nc)] = dist[(r, c)] + 1
                    q.append((nr, nc))
        mat.append([dist.get(d, float("inf")) for d in doors])
    return mat


def dijkstra(grid, pmat, sources):
    """Run Dijkstra over (row, col, port) nodes of a grid of sub-blocks.

    Ports within a sub-block connect with that sub-block's port matrix, and
    facing ports of adjacent sub-blocks connect with cost 1.
    """
    n = len(grid)
    dist = {}
    heap = [(d, node) for node, d in sources.items()]
    heapq.heapify(heap)
    best = dict(sources)
    while heap:
        d, node = heapq.heappop(heap)
        if node in dist:
            continue
        dist[node] = d
        r, c, p = node
        mat = pmat[grid[r][c]]
        nbrs = [((r, c, q), d + mat[p][q]) for q in range(4) if q != p]
        dr, dc, op = ((0, -1, 1), (0, 1, 0), (-1, 0, 3), (1, 0, 2))[p]
        nr, nc = r + dr, c + dc
        if 0 <= nr < n and 0 <= nc < n:
            nbrs.append(((nr, nc, op), d + 1))
        for nn, nd in nbrs:
            if nd < best.get(nn, float("inf")):
                best[nn] = nd
                heapq.heappush(heap, (nd, nn))
    return dist


def edge_cells(n: int, s: int) -> list[tuple[int, int]]:
    """Return sub-block coordinates along side s of an n x n grid."""
    return [
        [(i, 0) for i in range(n)],
        [(i, n - 1) for i in range(n)],
        [(0, i) for i in range(n)],
        [(n - 1, i) for i in range(n)],
    ][s]


def solve(text: str, expansions: int) -> int:
    """Compute the crossing distance hierarchically.

    Each block of level k exposes four ports (the centre door on each side)
    with P[a][b] port-to-port distances and E[s][b] distances from anywhere
    on side s to port b. Level k + 1 is a grid of level k blocks.
    """
    rooms = parse(text)
    pmat = {x: room_matrix(m) for x, (_, m) in rooms.items()}
    emat = {x: [row[:] for row in pmat[x]] for x in rooms}
    for _ in range(expansions):
        newp, newe = {}, {}
        for x, (rec, _) in rooms.items():
            n = len(rec)
            m = n // 2
            centre = [(m, 0, 0), (m, n - 1, 1), (0, m, 2), (n - 1, m, 3)]
            newp[x] = []
            for a in range(4):
                dist = dijkstra(rec, pmat, {centre[a]: 0})
                newp[x].append([dist.get(centre[b], float("inf")) for b in range(4)])
            newe[x] = []
            for s in range(4):
                src = {}
                for r, c in edge_cells(n, s):
                    for b in range(4):
                        v = emat[rec[r][c]][s][b]
                        if v < src.get((r, c, b), float("inf")):
                            src[(r, c, b)] = v
                dist = dijkstra(rec, pmat, src)
                newe[x].append([dist.get(centre[b], float("inf")) for b in range(4)])
        pmat, emat = newp, newe
    rec = rooms["T"][0]
    n = len(rec)
    src = {
        (r, c, b): emat[rec[r][c]][0][b] for r, c in edge_cells(n, 0) for b in range(4)
    }
    dist = dijkstra(rec, pmat, src)
    return min(
        dist.get((r, c, a), float("inf")) + emat[rec[r][c]][1][a]
        for r, c in edge_cells(n, 1)
        for a in range(4)
    )


def part_one(text: str) -> int | str:
    return solve(text, EXPANSIONS)


def part_two(text: str) -> int | str | None:
    return None


if __name__ == "__main__":
    with open(sys.argv[1] if len(sys.argv) > 1 else "input.txt") as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
