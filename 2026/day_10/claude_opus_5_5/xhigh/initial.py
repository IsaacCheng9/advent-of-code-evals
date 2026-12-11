"""Advent of Code 2026 Day 10: Icy Expanse."""

import heapq
import itertools
import math
import sys
from collections import deque
from pathlib import Path

WALL = "#"
ROBOT = "@"
SHELTER = "S"
DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))
# Cap pattern-database groups at this many robots and joint states.
MAX_PATTERN_SIZE = 2
PATTERN_STATE_LIMIT = 100_000


def parse_regions(text: str) -> list[list[str]]:
    """Split the puzzle input into regions separated by blank lines."""
    regions = []
    for block in text.strip("\n").split("\n\n"):
        lines = [line for line in block.splitlines() if line.strip()]
        if lines:
            regions.append(lines)
    return regions


def build_graph(
    grid: list[str],
) -> tuple[dict[int, list[int]], list[int], list[int]]:
    """Return the adjacency of open cells, robot cells and shelter cells.

    Cells are encoded as ``row * width + col`` so states are cheap tuples of
    ints.
    """
    width = max(len(line) for line in grid)
    rows = [line.ljust(width, WALL) for line in grid]
    adjacency: dict[int, list[int]] = {}
    robots: list[int] = []
    shelters: list[int] = []
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            if ch == WALL:
                continue
            cell = r * width + c
            if ch == ROBOT:
                robots.append(cell)
            elif ch == SHELTER:
                shelters.append(cell)
            neighbours = []
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                in_bounds = 0 <= nr < len(rows) and 0 <= nc < width
                if in_bounds and rows[nr][nc] != WALL:
                    neighbours.append(nr * width + nc)
            adjacency[cell] = neighbours
    return adjacency, robots, shelters


def bfs_distances(adjacency: dict[int, list[int]], start: int) -> dict[int, int]:
    """Return shortest-path distances from ``start`` ignoring other robots."""
    dist = {start: 0}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        for nxt in adjacency[cell]:
            if nxt not in dist:
                dist[nxt] = dist[cell] + 1
                queue.append(nxt)
    return dist


def components(adjacency: dict[int, list[int]]) -> list[set[int]]:
    """Return the connected components of the open-cell graph."""
    seen: set[int] = set()
    result = []
    for start in adjacency:
        if start in seen:
            continue
        comp = set(bfs_distances(adjacency, start))
        seen |= comp
        result.append(comp)
    return result


def min_assignment(positions: tuple[int, ...], dists: list[dict[int, int]]) -> int:
    """Return the min-cost robot-to-shelter matching via bitmask DP.

    ``dp[mask]`` holds the cheapest way to send the first ``popcount(mask)``
    robots to the shelters in ``mask``.
    """
    k = len(positions)
    unreachable = sys.maxsize
    dp = [unreachable] * (1 << k)
    dp[0] = 0
    for mask in range(1 << k):
        cost = dp[mask]
        if cost == unreachable:
            continue
        robot = positions[mask.bit_count()] if mask.bit_count() < k else None
        if robot is None:
            continue
        for s in range(k):
            if not mask & (1 << s):
                new = cost + dists[s].get(robot, unreachable)
                dp[mask | (1 << s)] = min(dp[mask | (1 << s)], new)
    return dp[-1]


def solve_component(
    adjacency: dict[int, list[int]],
    robots: list[int],
    shelters: list[int],
) -> int:
    """Return the fewest single-robot moves to park every robot in a shelter.

    Run A* over joint (unordered) robot positions. One move shifts a single
    robot by one cell, which changes the min-cost matching by at most one, so
    the matching cost is a consistent heuristic. Ties on f are broken towards
    larger g so the search dives straight down optimal plateaus.
    """
    if not robots:
        return 0
    dists = [bfs_distances(adjacency, s) for s in shelters]
    start = tuple(sorted(robots))
    goal = tuple(sorted(shelters))
    h_cache: dict[tuple[int, ...], int] = {}

    def heuristic(state: tuple[int, ...]) -> int:
        h = h_cache.get(state)
        if h is None:
            h = min_assignment(state, dists)
            h_cache[state] = h
        return h

    best = {start: 0}
    counter = 0
    heap = [(heuristic(start), 0, counter, start)]
    while heap:
        _, neg_g, _, state = heapq.heappop(heap)
        g = -neg_g
        if state == goal:
            return g
        if best.get(state, math.inf) < g:
            continue
        occupied = set(state)
        for i, cell in enumerate(state):
            for nxt in adjacency[cell]:
                if nxt in occupied:
                    continue
                new_state = tuple(sorted(state[:i] + (nxt,) + state[i + 1 :]))
                new_g = g + 1
                if new_g < best.get(new_state, math.inf):
                    best[new_state] = new_g
                    counter += 1
                    f = new_g + heuristic(new_state)
                    heapq.heappush(heap, (f, -new_g, counter, new_state))
    raise ValueError("Robots cannot all reach shelters")


def solve_region(grid: list[str]) -> int:
    """Return the fewest instructions to shelter every robot in a region."""
    adjacency, robots, shelters = build_graph(grid)
    total = 0
    for comp in components(adjacency):
        comp_robots = [r for r in robots if r in comp]
        comp_shelters = [s for s in shelters if s in comp]
        if len(comp_robots) > len(comp_shelters):
            raise ValueError("Not enough shelters in a connected area")
        if len(comp_robots) < len(comp_shelters):
            # Spare shelters would need a subset choice; inputs keep counts
            # equal, so flag anything unexpected rather than guess.
            raise ValueError("Unequal robots and shelters in an area")
        total += solve_component(adjacency, comp_robots, comp_shelters)
    return total


def part_one(text: str) -> int | str:
    """Multiply the minimum instruction counts over all regions."""
    return math.prod(solve_region(grid) for grid in parse_regions(text))


def broadcast_automata(
    grid: list[str],
) -> list[tuple[list[tuple[int, ...]], frozenset[int]]]:
    """Return each robot's movement automaton under broadcast instructions.

    Every robot gets the cells of its own connected area, numbered from 0 at
    its start. ``moves[cell][d]`` is the cell reached after broadcasting
    direction ``d``, which is ``cell`` itself when a crystal blocks the way.

    Raises:
        ValueError: If two robots share an area, since they could collide.
    """
    width = max(len(line) for line in grid)
    rows = [line.ljust(width, WALL) for line in grid]
    claimed: set[tuple[int, int]] = set()
    automata = []
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            if ch != ROBOT:
                continue
            if (r, c) in claimed:
                raise ValueError("Robots sharing an area may collide")
            cells = [(r, c)]
            index = {(r, c): 0}
            # Appending while iterating walks the area breadth-first.
            for cr, cc in cells:
                for dr, dc in DIRECTIONS:
                    nr, nc = cr + dr, cc + dc
                    if (nr, nc) in index:
                        continue
                    in_bounds = 0 <= nr < len(rows) and 0 <= nc < width
                    if in_bounds and rows[nr][nc] != WALL:
                        index[nr, nc] = len(cells)
                        cells.append((nr, nc))
            claimed.update(cells)
            # Any neighbour missing from the area index is a crystal.
            moves = [
                tuple(index.get((cr + dr, cc + dc), i) for dr, dc in DIRECTIONS)
                for i, (cr, cc) in enumerate(cells)
            ]
            shelters = frozenset(
                i for i, (cr, cc) in enumerate(cells) if rows[cr][cc] == SHELTER
            )
            automata.append((moves, shelters))
    return automata


def pattern_database(
    automata: list[tuple[list[tuple[int, ...]], frozenset[int]]],
) -> dict[tuple[int, ...], int]:
    """Return exact broadcast distances to safety for a subset of robots.

    Run a backward BFS over the joint positions of only these robots, seeded
    with every combination of their shelters. A joint predecessor under one
    direction is any combination of per-robot predecessors under it.
    """
    preimages = []
    for moves, _ in automata:
        pre: list[list[list[int]]] = [[[] for _ in moves] for _ in DIRECTIONS]
        for cell, targets in enumerate(moves):
            for d, target in enumerate(targets):
                pre[d][target].append(cell)
        preimages.append(pre)
    goals = list(itertools.product(*(sorted(s) for _, s in automata)))
    dist = dict.fromkeys(goals, 0)
    queue = deque(goals)
    while queue:
        state = queue.popleft()
        steps = dist[state] + 1
        for d in range(len(DIRECTIONS)):
            options = (pre[d][cell] for pre, cell in zip(preimages, state))
            for prev in itertools.product(*options):
                if prev not in dist:
                    dist[prev] = steps
                    queue.append(prev)
    return dist


def solve_broadcast(grid: list[str]) -> int:
    """Return the fewest broadcast instructions to shelter every robot.

    Run A* over joint robot positions. The heuristic is the max, over every
    group of ``k`` robots, of that group's exact distance from a pattern
    database. Each projection is a relaxation that one instruction changes
    by at most one, so the max is admissible and consistent. It is also zero
    exactly at the goal, as every robot belongs to some group. ``k`` is the
    largest size up to ``MAX_PATTERN_SIZE`` whose tables stay small.

    Raises:
        ValueError: If the robots can never all be sheltered at once.
    """
    automata = broadcast_automata(grid)
    if not automata:
        return 0
    largest = max(len(moves) for moves, _ in automata)
    size = 1
    while (
        size < min(MAX_PATTERN_SIZE, len(automata))
        and largest ** (size + 1) <= PATTERN_STATE_LIMIT
    ):
        size += 1
    patterns = [
        (group, pattern_database([automata[i] for i in group]))
        for group in itertools.combinations(range(len(automata)), size)
    ]

    def heuristic(state: tuple[int, ...]) -> int | None:
        best = 0
        for group, table in patterns:
            steps = table.get(tuple(state[i] for i in group))
            if steps is None:
                return None
            best = max(best, steps)
        return best

    start = (0,) * len(automata)
    h = heuristic(start)
    if h is None:
        raise ValueError("Robots cannot all reach shelters")
    best_g = {start: 0}
    heap = [(h, 0, start)]
    while heap:
        f, neg_g, state = heapq.heappop(heap)
        g = -neg_g
        if f == g:
            return g
        if best_g[state] < g:
            continue
        for d in range(len(DIRECTIONS)):
            nxt = tuple(moves[cell][d] for (moves, _), cell in zip(automata, state))
            if g + 1 < best_g.get(nxt, sys.maxsize):
                h = heuristic(nxt)
                if h is not None:
                    best_g[nxt] = g + 1
                    heapq.heappush(heap, (g + 1 + h, -(g + 1), nxt))
    raise ValueError("Robots cannot all be sheltered at once")


def part_two(text: str) -> int | str | None:
    """Multiply the minimum broadcast instruction counts over all regions."""
    return math.prod(solve_broadcast(grid) for grid in parse_regions(text))


if __name__ == "__main__":
    default = Path(__file__).resolve().parents[2] / "input.txt"
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else default
    data = path.read_text()
    print("Part 1:", part_one(data))
    print("Part 2:", part_two(data))
