"""Advent of Code 2026 Day 10: Icy Expanse."""

import heapq
import math
from collections import deque
from pathlib import Path
from typing import NamedTuple

type Coord = tuple[int, int]

_DIRECTIONS: tuple[Coord, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
_INF = 10**9
_MAX_PAIR_STATES = 200_000


class _RobotComponent(NamedTuple):
    """Transition tables for one robot in an isolated connected component."""

    size: int
    start: int
    goals: frozenset[int]
    next_state: tuple[list[int], ...]
    prev_states: tuple[list[list[int]], ...]


def _parse_regions(text: str) -> list[list[str]]:
    """Split puzzle text into individual region grids.

    Args:
        text: Raw puzzle input containing blank-line-separated grids.

    Returns:
        A list of grids, where each grid is a list of equal-width row strings.
    """
    regions: list[list[str]] = []
    current: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            current.append(stripped)
        elif current:
            regions.append(current)
            current = []
    if current:
        regions.append(current)
    return regions


def _shortest_single_robot(
    start: Coord,
    walkable: set[Coord],
    shelters: set[Coord],
) -> int:
    """Find the minimum moves for one robot to reach any shelter.

    Args:
        start: Starting (row, col) coordinate of the robot.
        walkable: All non-crystal coordinates in this connected component.
        shelters: Shelter coordinates in this connected component.

    Returns:
        The fewest single-tile orthogonal moves from start to a shelter.

    Raises:
        ValueError: If no shelter is reachable from start.
    """
    if start in shelters:
        return 0
    queue: deque[tuple[Coord, int]] = deque([(start, 0)])
    visited: set[Coord] = {start}
    while queue:
        (r, c), dist = queue.popleft()
        for dr, dc in _DIRECTIONS:
            nxt = (r + dr, c + dc)
            if nxt not in walkable or nxt in visited:
                continue
            if nxt in shelters:
                return dist + 1
            visited.add(nxt)
            queue.append((nxt, dist + 1))
    raise ValueError(f"No shelter reachable from robot at {start}")


def _shortest_multi_robot(
    starts: list[Coord],
    walkable: set[Coord],
    shelters: set[Coord],
) -> int:
    """Find the minimum total moves for multiple robots sharing a component.

    Robots are indistinguishable, move one tile per instruction, and may not
    simultaneously occupy the same tile.

    Args:
        starts: Starting coordinates of all robots in the component.
        walkable: All non-crystal coordinates in this connected component.
        shelters: Shelter coordinates in this connected component.

    Returns:
        The fewest total instructions to place every robot on a distinct
        shelter.

    Raises:
        ValueError: If no valid shelter configuration is reachable.
    """
    init_state = tuple(sorted(starts))
    if all(pos in shelters for pos in init_state):
        return 0

    queue: deque[tuple[tuple[Coord, ...], int]] = deque([(init_state, 0)])
    visited: set[tuple[Coord, ...]] = {init_state}

    while queue:
        state, dist = queue.popleft()
        occupied = set(state)
        for idx, (r, c) in enumerate(state):
            for dr, dc in _DIRECTIONS:
                nxt = (r + dr, c + dc)
                if nxt not in walkable or nxt in occupied:
                    continue
                next_state = tuple(sorted(state[:idx] + (nxt,) + state[idx + 1 :]))
                if next_state in visited:
                    continue
                if all(pos in shelters for pos in next_state):
                    return dist + 1
                visited.add(next_state)
                queue.append((next_state, dist + 1))
    raise ValueError("No valid shelter assignment reachable for component")


def _solve_region(grid: list[str]) -> int:
    """Compute the minimum instructions to shelter all robots in one region.

    Args:
        grid: Rectangular grid of '.', '#', '@', and 'S' characters.

    Returns:
        Minimum total single-robot move instructions for the region.
    """
    rows = len(grid)
    cols = len(grid[0])
    seen: set[Coord] = set()
    total_moves = 0

    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "#" or (r, c) in seen:
                continue
            walkable: set[Coord] = {(r, c)}
            robots: list[Coord] = []
            shelters: set[Coord] = set()
            queue: deque[Coord] = deque([(r, c)])
            seen.add((r, c))

            while queue:
                cr, cc = queue.popleft()
                ch = grid[cr][cc]
                if ch == "@":
                    robots.append((cr, cc))
                elif ch == "S":
                    shelters.add((cr, cc))
                for dr, dc in _DIRECTIONS:
                    nr, nc = cr + dr, cc + dc
                    if (
                        0 <= nr < rows
                        and 0 <= nc < cols
                        and grid[nr][nc] != "#"
                        and (nr, nc) not in seen
                    ):
                        seen.add((nr, nc))
                        walkable.add((nr, nc))
                        queue.append((nr, nc))

            if not robots:
                continue
            if len(robots) == 1:
                total_moves += _shortest_single_robot(robots[0], walkable, shelters)
            else:
                total_moves += _shortest_multi_robot(robots, walkable, shelters)

    return total_moves


def part_one(text: str) -> int | str:
    """Solve Advent of Code 2026 Day 10 Part 1.

    Args:
        text: Full puzzle input text.

    Returns:
        The product of minimum move counts across all regions.
    """
    regions = _parse_regions(text)
    return math.prod(_solve_region(region) for region in regions)


def _extract_robot_components(grid: list[str]) -> list[_RobotComponent]:
    """Extract per-robot transition graphs for broadcast mode.

    Args:
        grid: Rectangular grid of '.', '#', '@', and 'S' characters.

    Returns:
        A list of isolated robot components with forward and reverse
        single-step transition tables.

    Raises:
        ValueError: If a component contains multiple robots or lacks a shelter.
    """
    rows = len(grid)
    cols = len(grid[0])
    seen: set[Coord] = set()
    components: list[_RobotComponent] = []

    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "#" or (r, c) in seen:
                continue
            cells: list[Coord] = []
            robots: list[Coord] = []
            shelters: list[Coord] = []
            queue: deque[Coord] = deque([(r, c)])
            seen.add((r, c))

            while queue:
                cr, cc = queue.popleft()
                cells.append((cr, cc))
                ch = grid[cr][cc]
                if ch == "@":
                    robots.append((cr, cc))
                elif ch == "S":
                    shelters.append((cr, cc))
                for dr, dc in _DIRECTIONS:
                    nr, nc = cr + dr, cc + dc
                    if (
                        0 <= nr < rows
                        and 0 <= nc < cols
                        and grid[nr][nc] != "#"
                        and (nr, nc) not in seen
                    ):
                        seen.add((nr, nc))
                        queue.append((nr, nc))

            if not robots:
                continue
            if len(robots) != 1:
                raise ValueError(
                    "Broadcast solver expects one robot per connected component"
                )
            if not shelters:
                raise ValueError("Robot component has no reachable shelter")

            cell_index = {pos: idx for idx, pos in enumerate(cells)}
            size = len(cells)
            next_state = tuple([0] * size for _ in _DIRECTIONS)
            prev_states = tuple([[] for _ in range(size)] for _ in _DIRECTIONS)
            for idx, (cr, cc) in enumerate(cells):
                for d_idx, (dr, dc) in enumerate(_DIRECTIONS):
                    target = cell_index.get((cr + dr, cc + dc), idx)
                    next_state[d_idx][idx] = target
                    prev_states[d_idx][target].append(idx)

            components.append(
                _RobotComponent(
                    size=size,
                    start=cell_index[robots[0]],
                    goals=frozenset(cell_index[pos] for pos in shelters),
                    next_state=next_state,
                    prev_states=prev_states,
                )
            )

    return components


def _single_distances(comp: _RobotComponent) -> list[int]:
    """Compute exact shortest distances to a shelter for one robot component.

    Args:
        comp: Robot component transition graph.

    Returns:
        List mapping each cell index to its shortest distance to any shelter,
        or _INF if unreachable.
    """
    dist = [_INF] * comp.size
    queue: deque[int] = deque()
    for goal in comp.goals:
        dist[goal] = 0
        queue.append(goal)

    while queue:
        curr = queue.popleft()
        next_dist = dist[curr] + 1
        for prev_by_cell in comp.prev_states:
            for prev in prev_by_cell[curr]:
                if dist[prev] == _INF:
                    dist[prev] = next_dist
                    queue.append(prev)
    return dist


def _pair_distances(
    comp_a: _RobotComponent,
    comp_b: _RobotComponent,
) -> list[int]:
    """Compute exact joint broadcast distances for two robot components.

    Runs reverse BFS from all shelter pairs so the resulting table serves as
    an admissible and consistent A* heuristic for the full region.

    Args:
        comp_a: First robot component.
        comp_b: Second robot component.

    Returns:
        Flat table of length comp_a.size * comp_b.size indexed by
        u * comp_b.size + v giving the minimum joint broadcast moves to place
        both robots in shelters, or _INF if unreachable.
    """
    nb = comp_b.size
    dist = [_INF] * (comp_a.size * nb)
    queue: deque[int] = deque()
    for ga in comp_a.goals:
        base = ga * nb
        for gb in comp_b.goals:
            idx = base + gb
            dist[idx] = 0
            queue.append(idx)

    prev_a = comp_a.prev_states
    prev_b = comp_b.prev_states
    while queue:
        curr = queue.popleft()
        va, vb = divmod(curr, nb)
        next_dist = dist[curr] + 1
        for d_idx in range(len(_DIRECTIONS)):
            pa = prev_a[d_idx][va]
            pb = prev_b[d_idx][vb]
            if not pa or not pb:
                continue
            for ua in pa:
                base = ua * nb
                for ub in pb:
                    prev_idx = base + ub
                    if dist[prev_idx] == _INF:
                        dist[prev_idx] = next_dist
                        queue.append(prev_idx)
    return dist


def _solve_region_broadcast(grid: list[str]) -> int:
    """Compute minimum broadcast instructions to shelter all robots in a region.

    Uses A* search over the joint robot state with an admissible, consistent
    heuristic given by the maximum over exact pairwise (or single-robot)
    backward-BFS distances.

    Args:
        grid: Rectangular grid of '.', '#', '@', and 'S' characters.

    Returns:
        Minimum number of broadcast move instructions for the region.

    Raises:
        ValueError: If no broadcast sequence shelters all robots at once.
    """
    comps = _extract_robot_components(grid)
    count = len(comps)
    if count == 0:
        return 0
    if count == 1:
        dist = _single_distances(comps[0])[comps[0].start]
        if dist >= _INF:
            raise ValueError("No shelter reachable for robot")
        return dist

    starts = tuple(comp.start for comp in comps)
    goal_sets = tuple(comp.goals for comp in comps)
    next_tables = tuple(comp.next_state for comp in comps)

    pair_tables: list[tuple[int, int, int, list[int]]] = []
    covered: set[int] = set()
    if count >= 3:
        for i in range(count):
            for j in range(i + 1, count):
                if comps[i].size * comps[j].size <= _MAX_PAIR_STATES:
                    pair_tables.append(
                        (
                            i,
                            j,
                            comps[j].size,
                            _pair_distances(comps[i], comps[j]),
                        )
                    )
                    covered.add(i)
                    covered.add(j)

    single_tables: list[tuple[int, list[int]]] = [
        (i, _single_distances(comps[i])) for i in range(count) if i not in covered
    ]

    def heuristic(state: tuple[int, ...]) -> int:
        best = 0
        for i, j, nj, table in pair_tables:
            best = max(best, table[state[i] * nj + state[j]])
        for i, table in single_tables:
            best = max(best, table[state[i]])
        return best

    h0 = heuristic(starts)
    if h0 >= _INF:
        raise ValueError("No broadcast sequence shelters all robots")

    pq: list[tuple[int, int, tuple[int, ...]]] = [(h0, 0, starts)]
    g_score: dict[tuple[int, ...], int] = {starts: 0}

    while pq:
        _, g, state = heapq.heappop(pq)
        if all(state[i] in goal_sets[i] for i in range(count)):
            return g
        if g > g_score[state]:
            continue
        next_g = g + 1
        for d_idx in range(len(_DIRECTIONS)):
            next_state = tuple(next_tables[i][d_idx][state[i]] for i in range(count))
            if next_g < g_score.get(next_state, _INF):
                h_val = heuristic(next_state)
                if h_val >= _INF:
                    continue
                g_score[next_state] = next_g
                heapq.heappush(pq, (next_g + h_val, next_g, next_state))

    raise ValueError("No broadcast sequence shelters all robots")


def part_two(text: str) -> int | str:
    """Solve Advent of Code 2026 Day 10 Part 2.

    Args:
        text: Full puzzle input text.

    Returns:
        The product of minimum broadcast instruction counts across all regions.
    """
    regions = _parse_regions(text)
    return math.prod(_solve_region_broadcast(region) for region in regions)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    p2 = part_two(puzzle_text)
    if p2 is not None:
        print(f"Part 2: {p2}")
