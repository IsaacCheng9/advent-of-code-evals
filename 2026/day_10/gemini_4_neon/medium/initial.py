"""Advent of Code 2026 Day 10: Icy Expanse."""

import heapq
from collections import deque
from math import prod
from pathlib import Path

type Coord = tuple[int, int]
DIRECTIONS: tuple[Coord, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
_INF = 10**9
_MAX_PDB_STATES = 25_000
_MAX_PDB_GROUP = 3


def _parse_regions(text: str) -> list[list[str]]:
    """Split puzzle input into non-empty region grids."""
    regions: list[list[str]] = []
    for block in text.strip().split("\n\n"):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if lines:
            regions.append(lines)
    return regions


def _shortest_path_single(grid: list[str], start: Coord, goal: Coord) -> int:
    """Compute shortest path length for one robot in a grid via BFS."""
    rows, cols = len(grid), len(grid[0])
    queue: deque[tuple[int, int, int]] = deque([(start[0], start[1], 0)])
    visited: set[Coord] = {start}
    while queue:
        r, c, dist = queue.popleft()
        if (r, c) == goal:
            return dist
        for dr, dc in DIRECTIONS:
            nr, nc = r + dr, c + dc
            if (
                0 <= nr < rows
                and 0 <= nc < cols
                and grid[nr][nc] != "#"
                and (nr, nc) not in visited
            ):
                visited.add((nr, nc))
                queue.append((nr, nc, dist + 1))
    raise ValueError(f"No path from {start} to {goal}")


def _shortest_path_multi(
    grid: list[str], starts: list[Coord], shelters: set[Coord]
) -> int:
    """Compute minimum total moves for multiple robots in one component."""
    rows, cols = len(grid), len(grid[0])
    init_state = tuple(sorted(starts))
    queue: deque[tuple[tuple[Coord, ...], int]] = deque([(init_state, 0)])
    visited: set[tuple[Coord, ...]] = {init_state}
    while queue:
        state, dist = queue.popleft()
        if all(pos in shelters for pos in state):
            return dist
        occupied = set(state)
        for idx, (r, c) in enumerate(state):
            for dr, dc in DIRECTIONS:
                nr, nc = r + dr, c + dc
                nxt = (nr, nc)
                if (
                    0 <= nr < rows
                    and 0 <= nc < cols
                    and grid[nr][nc] != "#"
                    and nxt not in occupied
                ):
                    new_state = tuple(sorted(state[:idx] + (nxt,) + state[idx + 1 :]))
                    if new_state not in visited:
                        visited.add(new_state)
                        queue.append((new_state, dist + 1))
    raise ValueError("Unable to move all robots into shelters")


def _min_region_instructions(grid: list[str]) -> int:
    """Find minimum instructions to place every robot in a region into a shelter."""
    rows, cols = len(grid), len(grid[0])
    visited: set[Coord] = set()
    total = 0

    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "#" or (r, c) in visited:
                continue
            comp_robots: list[Coord] = []
            comp_shelters: list[Coord] = []
            queue: deque[Coord] = deque([(r, c)])
            visited.add((r, c))
            while queue:
                cr, cc = queue.popleft()
                ch = grid[cr][cc]
                if ch == "@":
                    comp_robots.append((cr, cc))
                elif ch == "S":
                    comp_shelters.append((cr, cc))
                for dr, dc in DIRECTIONS:
                    nr, nc = cr + dr, cc + dc
                    if (
                        0 <= nr < rows
                        and 0 <= nc < cols
                        and grid[nr][nc] != "#"
                        and (nr, nc) not in visited
                    ):
                        visited.add((nr, nc))
                        queue.append((nr, nc))

            if not comp_robots:
                continue
            if len(comp_robots) == 1 and len(comp_shelters) == 1:
                total += _shortest_path_single(grid, comp_robots[0], comp_shelters[0])
            else:
                total += _shortest_path_multi(grid, comp_robots, set(comp_shelters))

    return total


def part_one(text: str) -> int | str:
    """Return the product of minimum instructions across all regions.

    Args:
        text: Puzzle input containing regions separated by blank lines.

    Returns:
        Product of minimum instruction counts for all regions.
    """
    regions = _parse_regions(text)
    return prod(_min_region_instructions(region) for region in regions)


def _extract_robot_components(
    grid: list[str],
) -> list[tuple[list[list[int]], list[int], int, int]]:
    """Extract per-robot transition tables and goal distances for a region."""
    rows, cols = len(grid), len(grid[0])
    visited: set[Coord] = set()
    components: list[tuple[list[list[int]], list[int], int, int]] = []

    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "#" or (r, c) in visited:
                continue
            queue: deque[Coord] = deque([(r, c)])
            visited.add((r, c))
            cells: list[Coord] = []
            robots: list[int] = []
            shelters: list[int] = []
            while queue:
                cr, cc = queue.popleft()
                cell_idx = len(cells)
                cells.append((cr, cc))
                if grid[cr][cc] == "@":
                    robots.append(cell_idx)
                elif grid[cr][cc] == "S":
                    shelters.append(cell_idx)
                for dr, dc in DIRECTIONS:
                    nr, nc = cr + dr, cc + dc
                    if (
                        0 <= nr < rows
                        and 0 <= nc < cols
                        and grid[nr][nc] != "#"
                        and (nr, nc) not in visited
                    ):
                        visited.add((nr, nc))
                        queue.append((nr, nc))

            if not robots:
                continue
            if len(robots) != 1 or len(shelters) != 1:
                raise ValueError(
                    "Broadcast solver expects one robot and one shelter per component"
                )

            pos_to_idx = {pos: idx for idx, pos in enumerate(cells)}
            n_cells = len(cells)
            trans: list[list[int]] = [[0] * 4 for _ in range(n_cells)]
            for idx, (cr, cc) in enumerate(cells):
                for d, (dr, dc) in enumerate(DIRECTIONS):
                    nxt = (cr + dr, cc + dc)
                    trans[idx][d] = pos_to_idx.get(nxt, idx)

            goal = shelters[0]
            dist = [_INF] * n_cells
            dist[goal] = 0
            dq: deque[int] = deque([goal])
            while dq:
                u = dq.popleft()
                for d in range(4):
                    v = trans[u][d]
                    if dist[v] == _INF:
                        dist[v] = dist[u] + 1
                        dq.append(v)

            components.append((trans, dist, robots[0], goal))

    return components


def _build_pattern_db(
    components: list[tuple[list[list[int]], list[int], int, int]],
    group: list[int],
) -> tuple[list[int], list[int]]:
    """Compute exact broadcast distances to shelters for a subset of robots."""
    k = len(group)
    sizes = [len(components[ci][0]) for ci in group]
    rev: list[list[list[list[int]]]] = []
    for ci in group:
        trans = components[ci][0]
        n_cells = len(trans)
        r_table: list[list[list[int]]] = [
            [[] for _ in range(4)] for _ in range(n_cells)
        ]
        for u in range(n_cells):
            for d in range(4):
                r_table[trans[u][d]][d].append(u)
        rev.append(r_table)

    strides = [1] * k
    for j in range(k - 2, -1, -1):
        strides[j] = strides[j + 1] * sizes[j + 1]
    total_states = strides[0] * sizes[0]

    goal_tup = tuple(components[ci][3] for ci in group)
    goal_idx = sum(goal_tup[j] * strides[j] for j in range(k))

    dist = [_INF] * total_states
    dist[goal_idx] = 0
    queue: deque[tuple[int, tuple[int, ...]]] = deque([(goal_idx, goal_tup)])
    while queue:
        u_idx, u_tup = queue.popleft()
        next_dist = dist[u_idx] + 1
        for d in range(4):
            pred_lists = [rev[j][u_tup[j]][d] for j in range(k)]
            if any(not preds for preds in pred_lists):
                continue
            stack: list[tuple[int, int, tuple[int, ...]]] = [(0, 0, ())]
            while stack:
                j, idx_acc, tup_acc = stack.pop()
                if j == k:
                    if dist[idx_acc] == _INF:
                        dist[idx_acc] = next_dist
                        queue.append((idx_acc, tup_acc))
                else:
                    stride = strides[j]
                    for v in pred_lists[j]:
                        stack.append((j + 1, idx_acc + v * stride, tup_acc + (v,)))

    return dist, strides


def _min_region_broadcast(grid: list[str]) -> int:
    """Find minimum broadcast instructions to place all robots in shelters."""
    components = _extract_robot_components(grid)
    k = len(components)
    if k == 0:
        return 0

    # Partition robots into small pattern-database groups when state space fits.
    dbs: list[tuple[list[int], list[int], list[int]]] = []
    idx = 0
    while idx < k:
        group = [idx]
        prod_size = len(components[idx][0])
        idx += 1
        while (
            idx < k
            and len(group) < _MAX_PDB_GROUP
            and prod_size * len(components[idx][0]) <= _MAX_PDB_STATES
        ):
            prod_size *= len(components[idx][0])
            group.append(idx)
            idx += 1
        if len(group) >= 2:
            db, strides = _build_pattern_db(components, group)
            dbs.append((group, db, strides))

    start = tuple(comp[2] for comp in components)
    goal = tuple(comp[3] for comp in components)
    trans_list = [comp[0] for comp in components]
    single_dists = [comp[1] for comp in components]

    def heuristic(state: tuple[int, ...]) -> int:
        best = max(single_dists[i][state[i]] for i in range(k))
        for group, db, strides in dbs:
            db_idx = 0
            for j, ci in enumerate(group):
                db_idx += state[ci] * strides[j]
            val = db[db_idx]
            best = max(best, val)
        return best

    pq: list[tuple[int, int, tuple[int, ...]]] = [(heuristic(start), 0, start)]
    best_g: dict[tuple[int, ...], int] = {start: 0}

    while pq:
        _, g, state = heapq.heappop(pq)
        if state == goal:
            return g
        if g > best_g[state]:
            continue
        next_g = g + 1
        for d in range(4):
            nxt = tuple(trans_list[i][state[i]][d] for i in range(k))
            if nxt == state:
                continue
            prev = best_g.get(nxt)
            if prev is None or next_g < prev:
                best_g[nxt] = next_g
                h_val = heuristic(nxt)
                if h_val < _INF:
                    heapq.heappush(pq, (next_g + h_val, next_g, nxt))

    raise ValueError("Unable to move all robots into shelters via broadcast")


def part_two(text: str) -> int | str | None:
    """Return the product of minimum broadcast instructions across all regions.

    Args:
        text: Puzzle input containing regions separated by blank lines.

    Returns:
        Product of minimum broadcast instruction counts for all regions.
    """
    regions = _parse_regions(text)
    return prod(_min_region_broadcast(region) for region in regions)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    p2 = part_two(puzzle_text)
    if p2 is not None:
        print(f"Part 2: {p2}")
