"""Advent of Code 2026 Day 10: Icy Expanse."""

import heapq
import sys
from collections import deque
from dataclasses import dataclass
from itertools import combinations
from math import prod
from pathlib import Path

DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))


@dataclass(frozen=True, slots=True)
class Maze:
    """One robot's walled-off component, compiled to an index automaton.

    Attributes:
        moves: moves[k][cell] is the cell reached by applying direction k
            (the same cell when blocked by a crystal).
        unmoves: unmoves[k][cell] lists the cells that direction k sends
            to cell, for stepping backwards.
        start: Index of the robot's starting cell.
        goal: Index of the component's shelter.
    """

    moves: tuple[tuple[int, ...], ...]
    unmoves: tuple[tuple[list[int], ...], ...]
    start: int
    goal: int

    @property
    def size(self) -> int:
        return len(self.moves[0])


def _parse_region(block: str) -> list[Maze]:
    """Split a region into its robot-containing components.

    Robots in different components can never interact, and the input gives
    each component exactly one robot and one shelter, so each component is
    an independent single-robot maze.

    Raises:
        ValueError: If a component does not hold exactly one robot and one
            shelter.
    """
    grid = block.splitlines()
    open_cells = {
        (r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch != "#"
    }
    mazes = []
    while open_cells:
        # Flood-fill one component, numbering cells in discovery order.
        seed = open_cells.pop()
        cells = [seed]
        index = {seed: 0}
        for r, c in cells:
            for dr, dc in DIRS:
                nxt = (r + dr, c + dc)
                if nxt in open_cells:
                    open_cells.remove(nxt)
                    index[nxt] = len(cells)
                    cells.append(nxt)
        robots = [i for i, (r, c) in enumerate(cells) if grid[r][c] == "@"]
        shelters = [i for i, (r, c) in enumerate(cells) if grid[r][c] == "S"]
        if not robots and not shelters:
            continue
        if len(robots) != 1 or len(shelters) != 1:
            raise ValueError("Expected one robot and one shelter per area.")
        moves = tuple(
            tuple(index.get((r + dr, c + dc), i) for i, (r, c) in enumerate(cells))
            for dr, dc in DIRS
        )
        unmoves = tuple(tuple([] for _ in cells) for _ in DIRS)
        for move, unmove in zip(moves, unmoves):
            for src, dst in enumerate(move):
                unmove[dst].append(src)
        mazes.append(Maze(moves, unmoves, robots[0], shelters[0]))
    return mazes


def _shortest_path(maze: Maze) -> int:
    """Return the BFS distance from the robot to its shelter."""
    dist = [-1] * maze.size
    dist[maze.start] = 0
    queue = deque([maze.start])
    while queue:
        cell = queue.popleft()
        if cell == maze.goal:
            return dist[cell]
        for move in maze.moves:
            nxt = move[cell]
            if dist[nxt] < 0:
                dist[nxt] = dist[cell] + 1
                queue.append(nxt)
    raise ValueError("Robot cannot reach its shelter.")


def part_one(text: str) -> int:
    """Multiply the per-region totals of individual shortest paths."""
    return prod(
        sum(map(_shortest_path, _parse_region(block)))
        for block in text.strip().split("\n\n")
    )


def _pair_distances(a: Maze, b: Maze) -> list[int]:
    """Return exact broadcast distances to the joint goal for two robots.

    Run a level-by-level backward BFS from (a.goal, b.goal) over the product
    automaton; entry i * b.size + j holds the fewest broadcasts taking robots
    at (i, j) to both shelters, or -1 if that is impossible.
    """
    nb = b.size
    dist = [-1] * (a.size * nb)
    dist[a.goal * nb + b.goal] = 0
    frontier = [(a.goal, b.goal)]
    unmoves = list(zip(a.unmoves, b.unmoves))
    step = 0
    while frontier:
        step += 1
        nxt_frontier = []
        for i, j in frontier:
            for un_a, un_b in unmoves:
                prev_bs = un_b[j]
                for pi in un_a[i]:
                    base = pi * nb
                    for pj in prev_bs:
                        if dist[base + pj] < 0:
                            dist[base + pj] = step
                            nxt_frontier.append((pi, pj))
        frontier = nxt_frontier
    return dist


def _broadcast_cost(mazes: list[Maze]) -> int:
    """Return the fewest broadcasts that shelter every robot at once.

    Run A* over joint states (one cell index per robot). The heuristic is
    the maximum over robot pairs of the exact two-robot distance: any joint
    solution solves every pair, so this is admissible, and it is consistent
    because one broadcast changes each pair distance by at most one.
    """
    if not mazes:
        return 0
    if len(mazes) == 1:
        return _shortest_path(mazes[0])

    tables = [
        (i, j, mazes[j].size, _pair_distances(mazes[i], mazes[j]))
        for i, j in combinations(range(len(mazes)), 2)
    ]

    def heuristic(state: tuple[int, ...]) -> int:
        return max(d[state[i] * nb + state[j]] for i, j, nb, d in tables)

    moves = [[m.moves[k] for m in mazes] for k in range(len(DIRS))]
    start = tuple(m.start for m in mazes)
    goal = tuple(m.goal for m in mazes)
    best = {start: 0}
    heap = [(heuristic(start), 0, start)]
    while heap:
        _, cost, state = heapq.heappop(heap)
        if state == goal:
            return cost
        if cost > best[state]:
            continue
        cost += 1
        for move in moves:
            nxt = tuple(m[p] for m, p in zip(move, state))
            if cost < best.get(nxt, cost + 1):
                best[nxt] = cost
                heapq.heappush(heap, (cost + heuristic(nxt), cost, nxt))
    raise ValueError("Robots cannot all reach shelters.")


def part_two(text: str) -> int:
    """Multiply the per-region minimum broadcast instruction counts."""
    return prod(
        _broadcast_cost(_parse_region(block)) for block in text.strip().split("\n\n")
    )


if __name__ == "__main__":
    data = Path(sys.argv[1] if len(sys.argv) > 1 else "input.txt").read_text()
    print(part_one(data))
    print(part_two(data))
