"""Advent of Code 2026 Day 10: Icy Expanse."""

import heapq
import math
import sys
from collections import deque
from functools import cache
from itertools import combinations
from pathlib import Path

type Cell = tuple[int, int]

_DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _neighbours(cell: Cell, open_cells: set[Cell]) -> list[Cell]:
    r, c = cell
    return [
        n for n in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)) if n in open_cells
    ]


def _bfs(start: Cell, open_cells: set[Cell]) -> dict[Cell, int]:
    dist = {start: 0}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        for n in _neighbours(cell, open_cells):
            if n not in dist:
                dist[n] = dist[cell] + 1
                queue.append(n)
    return dist


def _solve_component(
    robots: list[Cell], shelters: list[Cell], open_cells: set[Cell]
) -> int:
    """Return the fewest moves to put every robot in its own shelter.

    Run A* over joint robot positions, where a move shifts one robot by one
    step onto a free cell. The heuristic is the minimum-cost assignment of
    robots to distinct shelters using single-robot BFS distances, which
    ignores collisions and is therefore admissible.
    """
    shelter_dists = [_bfs(s, open_cells) for s in shelters]
    shelter_set = set(shelters)

    @cache
    def heuristic(state: tuple[Cell, ...]) -> float:
        # DP over robots, tracking which shelters are already used.
        best: dict[int, float] = {0: 0}
        for pos in state:
            nxt: dict[int, float] = {}
            for mask, cost in best.items():
                for j, dists in enumerate(shelter_dists):
                    if mask >> j & 1 or pos not in dists:
                        continue
                    new_mask = mask | 1 << j
                    new_cost = cost + dists[pos]
                    if new_cost < nxt.get(new_mask, math.inf):
                        nxt[new_mask] = new_cost
            best = nxt
        return min(best.values(), default=math.inf)

    start = tuple(sorted(robots))
    if heuristic(start) == math.inf:
        raise ValueError("Robots cannot all reach distinct shelters.")
    g_score = {start: 0}
    heap = [(heuristic(start), 0, start)]
    while heap:
        _, g, state = heapq.heappop(heap)
        if g > g_score[state]:
            continue
        if all(p in shelter_set for p in state):
            return g
        occupied = set(state)
        for i, pos in enumerate(state):
            for n in _neighbours(pos, open_cells):
                if n in occupied:
                    continue
                # Robots are interchangeable, so keep states canonical.
                new_state = tuple(sorted(state[:i] + (n,) + state[i + 1 :]))
                new_g = g + 1
                if new_g < g_score.get(new_state, math.inf):
                    h = heuristic(new_state)
                    if h == math.inf:
                        continue
                    g_score[new_state] = new_g
                    heapq.heappush(heap, (new_g + h, new_g, new_state))
    raise ValueError("No solution for component.")


def _solve_region(block: str) -> int:
    grid = block.splitlines()
    open_cells: set[Cell] = set()
    robots: set[Cell] = set()
    shelters: set[Cell] = set()
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch in ".@S":
                open_cells.add((r, c))
            if ch == "@":
                robots.add((r, c))
            elif ch == "S":
                shelters.add((r, c))

    # Walled-off components are independent, so solve each separately.
    total = 0
    seen: set[Cell] = set()
    for cell in sorted(open_cells):
        if cell in seen:
            continue
        component = set(_bfs(cell, open_cells))
        seen |= component
        comp_robots = sorted(robots & component)
        if comp_robots:
            total += _solve_component(
                comp_robots, sorted(shelters & component), component
            )
    return total


def part_one(text: str) -> int | str:
    """Return the product of the minimum moves for each region."""
    blocks = [b for b in text.strip("\n").split("\n\n") if b.strip()]
    return math.prod(_solve_region(b) for b in blocks)


def _pair_distances(
    trans_a: list[tuple[int, ...]],
    goal_a: list[bool],
    trans_b: list[tuple[int, ...]],
    goal_b: list[bool],
) -> list[int]:
    """Return exact broadcast distances to goal for every pair of positions.

    Run a reverse BFS over the product of two robots' automata, starting from
    every state where both robots are in their shelters. The result is
    indexed by ``a * len(trans_b) + b``.
    """
    size_b = len(trans_b)
    rev_a = [[[] for _ in trans_a] for _ in _DIRECTIONS]
    rev_b = [[[] for _ in trans_b] for _ in _DIRECTIONS]
    for d in range(len(_DIRECTIONS)):
        for x, row in enumerate(trans_a):
            rev_a[d][row[d]].append(x)
        for y, row in enumerate(trans_b):
            rev_b[d][row[d]].append(y)
    dist = [math.inf] * (len(trans_a) * size_b)
    queue: deque[tuple[int, int]] = deque()
    for x, gx in enumerate(goal_a):
        for y, gy in enumerate(goal_b):
            if gx and gy:
                dist[x * size_b + y] = 0
                queue.append((x, y))
    while queue:
        x, y = queue.popleft()
        nd = dist[x * size_b + y] + 1
        for d in range(len(_DIRECTIONS)):
            for px in rev_a[d][x]:
                for py in rev_b[d][y]:
                    key = px * size_b + py
                    if dist[key] > nd:
                        dist[key] = nd
                        queue.append((px, py))
    return dist


def _solve_broadcast(block: str) -> int:
    """Return the fewest broadcast instructions to shelter every robot.

    Each robot gets its own deterministic automaton (cell index per
    direction). A* runs over the joint state of all robots, using the maximum
    over robot pairs of the exact pairwise broadcast distance as heuristic.
    Every pair's distance changes by at most one per instruction, so the
    heuristic is consistent and the first goal popped is optimal.
    """
    grid = block.splitlines()
    open_cells = {
        (r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch in ".@S"
    }
    robots = sorted(cell for cell in open_cells if grid[cell[0]][cell[1]] == "@")
    trans: list[list[tuple[int, ...]]] = []
    goal: list[list[bool]] = []
    start: list[int] = []
    claimed: set[Cell] = set()
    for robot in robots:
        component = list(_bfs(robot, open_cells))
        if claimed & set(component):
            # Shared areas would need collision rules the input never uses.
            raise ValueError("Expected each robot in its own walled area.")
        claimed |= set(component)
        index = {cell: i for i, cell in enumerate(component)}
        trans.append(
            [
                tuple(index.get((r + dr, c + dc), i) for dr, dc in _DIRECTIONS)
                for i, (r, c) in enumerate(component)
            ]
        )
        goal.append([grid[r][c] == "S" for r, c in component])
        start.append(index[robot])

    n = len(robots)
    singles = [_bfs_to_goal(t, g) for t, g in zip(trans, goal)]
    pairs = [
        (i, j, len(trans[j]), _pair_distances(trans[i], goal[i], trans[j], goal[j]))
        for i, j in combinations(range(n), 2)
    ]

    def heuristic(state: tuple[int, ...]) -> float:
        h = max((singles[i][p] for i, p in enumerate(state)), default=0)
        for i, j, size_j, dist in pairs:
            h = max(h, dist[state[i] * size_j + state[j]])
        return h

    initial = tuple(start)
    if heuristic(initial) == math.inf:
        raise ValueError("Robots can never all be sheltered together.")
    g_score = {initial: 0}
    heap = [(heuristic(initial), 0, initial)]
    while heap:
        _, g, state = heapq.heappop(heap)
        if g > g_score[state]:
            continue
        if all(goal[i][p] for i, p in enumerate(state)):
            return g
        for d in range(len(_DIRECTIONS)):
            new_state = tuple(trans[i][p][d] for i, p in enumerate(state))
            new_g = g + 1
            if new_g < g_score.get(new_state, math.inf):
                h = heuristic(new_state)
                if h == math.inf:
                    continue
                g_score[new_state] = new_g
                heapq.heappush(heap, (new_g + h, new_g, new_state))
    raise ValueError("No broadcast solution for region.")


def _bfs_to_goal(trans: list[tuple[int, ...]], goal: list[bool]) -> list[float]:
    """Return each position's fewest instructions to reach a shelter alone."""
    rev: list[list[int]] = [[] for _ in trans]
    for x, row in enumerate(trans):
        for y in row:
            rev[y].append(x)
    dist = [0 if g else math.inf for g in goal]
    queue = deque(i for i, g in enumerate(goal) if g)
    while queue:
        y = queue.popleft()
        for x in rev[y]:
            if dist[x] == math.inf:
                dist[x] = dist[y] + 1
                queue.append(x)
    return dist


def part_two(text: str) -> int | str:
    """Return the product of the minimum broadcast instructions per region."""
    blocks = [b for b in text.strip("\n").split("\n\n") if b.strip()]
    return math.prod(_solve_broadcast(b) for b in blocks)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    data = Path(path).read_text()
    print(f"Part 1: {part_one(data)}")
    print(f"Part 2: {part_two(data)}")
