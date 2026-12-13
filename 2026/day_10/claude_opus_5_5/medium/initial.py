"""Advent of Code 2026 Day 10: Icy Expanse."""

import heapq
import itertools
import sys
from collections import deque
from pathlib import Path

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _components(grid: list[str]) -> list[set[tuple[int, int]]]:
    """Return connected components of open (non-crystal) tiles."""
    seen: set[tuple[int, int]] = set()
    comps = []
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == "#" or (r, c) in seen:
                continue
            comp = {(r, c)}
            stack = [(r, c)]
            seen.add((r, c))
            while stack:
                y, x = stack.pop()
                for dy, dx in DIRS:
                    ny, nx = y + dy, x + dx
                    if (
                        0 <= ny < len(grid)
                        and 0 <= nx < len(grid[ny])
                        and grid[ny][nx] != "#"
                        and (ny, nx) not in seen
                    ):
                        seen.add((ny, nx))
                        comp.add((ny, nx))
                        stack.append((ny, nx))
            comps.append(comp)
    return comps


def _solve_component(grid: list[str], comp: set[tuple[int, int]]) -> int:
    """Return the fewest moves to put every robot in comp on a shelter.

    Run a BFS over joint robot positions; robots are interchangeable, so a
    state is a frozenset of occupied tiles. Components with no robots cost 0.
    """
    robots = frozenset(p for p in comp if grid[p[0]][p[1]] == "@")
    shelters = {p for p in comp if grid[p[0]][p[1]] == "S"}
    if not robots:
        return 0
    dist = {robots: 0}
    queue = deque([robots])
    while queue:
        state = queue.popleft()
        if state <= shelters:
            return dist[state]
        for y, x in state:
            for dy, dx in DIRS:
                nxt = (y + dy, x + dx)
                if nxt in comp and nxt not in state:
                    new = (state - {(y, x)}) | {nxt}
                    if new not in dist:
                        dist[new] = dist[state] + 1
                        queue.append(new)
    raise ValueError("Robots cannot all reach shelters.")


def part_one(text: str) -> int | str:
    """Multiply the minimum instruction counts across all regions."""
    product = 1
    for block in text.strip().split("\n\n"):
        grid = block.splitlines()
        product *= sum(_solve_component(grid, c) for c in _components(grid))
    return product


def _broadcast_cost(grid: list[str]) -> int:
    """Return the fewest broadcast instructions to shelter every robot.

    Each robot lives in its own component with one shelter, so robots never
    interact; the joint state is a tuple of per-robot cell indices. Run A*
    over joint states with an admissible, consistent heuristic: the max over
    all robot pairs of the exact pair distance, precomputed by a backward BFS
    on each pair's product automaton.
    """
    comps = [c for c in _components(grid) if any(grid[y][x] == "@" for y, x in c)]
    trans, start, goal, sizes = [], [], [], []
    for comp in comps:
        cells = sorted(comp)
        idx = {p: i for i, p in enumerate(cells)}
        trans.append(
            [
                [idx.get((y + dy, x + dx), idx[(y, x)]) for y, x in cells]
                for dy, dx in DIRS
            ]
        )
        start.append(next(idx[p] for p in cells if grid[p[0]][p[1]] == "@"))
        goal.append(next(idx[p] for p in cells if grid[p[0]][p[1]] == "S"))
        sizes.append(len(cells))
    if not comps:
        return 0

    rev = []
    for i, size in enumerate(sizes):
        r = [[[] for _ in range(size)] for _ in DIRS]
        for k in range(len(DIRS)):
            for p, q in enumerate(trans[i][k]):
                r[k][q].append(p)
        rev.append(r)

    pairs = []
    for i, j in itertools.combinations(range(len(comps)), 2):
        nj = sizes[j]
        dist = [-1] * (sizes[i] * nj)
        g = goal[i] * nj + goal[j]
        dist[g] = 0
        queue = deque([g])
        while queue:
            s = queue.popleft()
            a, b = divmod(s, nj)
            for k in range(len(DIRS)):
                for pa in rev[i][k][a]:
                    for pb in rev[j][k][b]:
                        t = pa * nj + pb
                        if dist[t] < 0:
                            dist[t] = dist[s] + 1
                            queue.append(t)
        pairs.append((i, j, nj, dist))

    target = tuple(goal)

    def heuristic(state: tuple[int, ...]) -> int:
        if not pairs:
            return 0 if state == target else 1
        return max(d[state[i] * nj + state[j]] for i, j, nj, d in pairs)

    init = tuple(start)
    best = {init: 0}
    heap = [(heuristic(init), 0, init)]
    while heap:
        _, d, state = heapq.heappop(heap)
        if state == target:
            return d
        if d > best[state]:
            continue
        for k in range(len(DIRS)):
            nxt = tuple(trans[i][k][p] for i, p in enumerate(state))
            if nxt not in best or best[nxt] > d + 1:
                best[nxt] = d + 1
                heapq.heappush(heap, (d + 1 + heuristic(nxt), d + 1, nxt))
    raise ValueError("Robots cannot all reach shelters.")


def part_two(text: str) -> int | str | None:
    """Multiply the minimum broadcast instruction counts across regions."""
    product = 1
    for block in text.strip().split("\n\n"):
        product *= _broadcast_cost(block.splitlines())
    return product


if __name__ == "__main__":
    data = Path(sys.argv[1] if len(sys.argv) > 1 else "input.txt").read_text()
    print(part_one(data))
    print(part_two(data))
