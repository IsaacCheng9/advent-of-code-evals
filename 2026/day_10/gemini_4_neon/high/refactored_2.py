"""Advent of Code 2026 Day 10: Icy Expanse."""

import math
from collections import deque
from pathlib import Path
from typing import NamedTuple

type Coord = tuple[int, int]

_DIRECTIONS: tuple[Coord, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
_INF = 10**9
_MAX_EXACT_PAIR_STATES = 4_000


class _Component(NamedTuple):
    """Connected walkable component with robots and forward transitions."""

    size: int
    robots: tuple[int, ...]
    shelters: frozenset[int]
    next_state: tuple[list[int], ...]


class _TreeRooting(NamedTuple):
    """Parent pointers and edge directions toward a unique shelter in a tree."""

    goal: int
    parent: list[int]
    parent_dir: list[int]
    dist: list[int]


class _LazyTreeScs:
    """Lazy Shortest Common Supersequence lower bound for two tree robots.

    In a tree with a single shelter, every walk from a cell u to the shelter
    must traverse the unique simple path P(u) in order. Any joint broadcast
    sequence therefore contains both P_a(u) and P_b(v) as subsequences, making
    SCS(P_a(u), P_b(v)) an admissible and consistent A* heuristic.
    """

    __slots__ = (
        "_nb",
        "_par_a",
        "_par_b",
        "_pdir_a",
        "_pdir_b",
        "table",
    )

    def __init__(self, tree_a: _TreeRooting, tree_b: _TreeRooting) -> None:
        """Initialize the base cases of the flat SCS memoization table.

        Args:
            tree_a: Rooted tree metadata for the first robot component.
            tree_b: Rooted tree metadata for the second robot component.
        """
        na = len(tree_a.dist)
        nb = len(tree_b.dist)
        self._nb = nb
        self._par_a = tree_a.parent
        self._pdir_a = tree_a.parent_dir
        self._par_b = tree_b.parent
        self._pdir_b = tree_b.parent_dir

        table = [-1] * (na * nb)
        goal_a_row = tree_a.goal * nb
        for v, dist_v in enumerate(tree_b.dist):
            table[goal_a_row + v] = dist_v
        goal_b = tree_b.goal
        for u, dist_u in enumerate(tree_a.dist):
            table[u * nb + goal_b] = dist_u
        self.table = table

    def __call__(self, u: int, v: int) -> int:
        """Return SCS(P_a(u), P_b(v)), computing and caching entries on demand.

        Uses an explicit stack to avoid Python recursion limits on deep mazes.

        Args:
            u: Cell index in the first tree component.
            v: Cell index in the second tree component.

        Returns:
            Length of the shortest common supersequence of the shelter paths.
        """
        nb = self._nb
        table = self.table
        idx = u * nb + v
        cached = table[idx]
        if cached != -1:
            return cached

        par_a = self._par_a
        pdir_a = self._pdir_a
        par_b = self._par_b
        pdir_b = self._pdir_b

        stack: list[tuple[int, int, int]] = [(u, v, idx)]
        while stack:
            cu, cv, cidx = stack[-1]
            if table[cidx] != -1:
                stack.pop()
                continue
            pu = par_a[cu]
            pv = par_b[cv]
            if pdir_a[cu] == pdir_b[cv]:
                pidx = pu * nb + pv
                pval = table[pidx]
                if pval != -1:
                    table[cidx] = pval + 1
                    stack.pop()
                else:
                    stack.append((pu, pv, pidx))
            else:
                idx1 = pu * nb + cv
                idx2 = cu * nb + pv
                v1 = table[idx1]
                v2 = table[idx2]
                if v1 != -1 and v2 != -1:
                    table[cidx] = min(v1, v2) + 1
                    stack.pop()
                else:
                    if v1 == -1:
                        stack.append((pu, cv, idx1))
                    if v2 == -1:
                        stack.append((cu, pv, idx2))
        return table[idx]


def _parse_regions(text: str) -> list[list[str]]:
    """Split puzzle text into individual region grids.

    Args:
        text: Raw puzzle input containing blank-line-separated grids.

    Returns:
        A list of grids, where each grid is a list of row strings.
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


def _extract_components(grid: list[str]) -> list[_Component]:
    """Extract robot-containing connected components and transition tables.

    Args:
        grid: Rectangular grid of '.', '#', '@', and 'S' characters.

    Returns:
        List of components that contain at least one robot, with compact
        integer cell indexing and forward transition tables.
    """
    rows = len(grid)
    cols = len(grid[0])
    cell_id = [[-1] * cols for _ in range(rows)]
    components: list[_Component] = []

    for r in range(rows):
        row = grid[r]
        for c in range(cols):
            if row[c] == "#" or cell_id[r][c] != -1:
                continue

            cells: list[Coord] = [(r, c)]
            cell_id[r][c] = 0
            robots: list[int] = []
            shelters: list[int] = []

            head = 0
            while head < len(cells):
                cr, cc = cells[head]
                ch = grid[cr][cc]
                if ch == "@":
                    robots.append(head)
                elif ch == "S":
                    shelters.append(head)
                for dr, dc in _DIRECTIONS:
                    nr = cr + dr
                    nc = cc + dc
                    if (
                        0 <= nr < rows
                        and 0 <= nc < cols
                        and grid[nr][nc] != "#"
                        and cell_id[nr][nc] == -1
                    ):
                        cell_id[nr][nc] = len(cells)
                        cells.append((nr, nc))
                head += 1

            if not robots:
                continue

            size = len(cells)
            next_state = tuple([0] * size for _ in _DIRECTIONS)
            for idx, (cr, cc) in enumerate(cells):
                for d_idx, (dr, dc) in enumerate(_DIRECTIONS):
                    nr = cr + dr
                    nc = cc + dc
                    if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#":
                        target = cell_id[nr][nc]
                    else:
                        target = idx
                    next_state[d_idx][idx] = target

            components.append(
                _Component(
                    size=size,
                    robots=tuple(robots),
                    shelters=frozenset(shelters),
                    next_state=next_state,
                )
            )

    return components


def _shortest_single_robot(comp: _Component) -> int:
    """Find the fewest moves for a single robot to reach any shelter.

    Args:
        comp: Connected component containing exactly one robot.

    Returns:
        Minimum single-tile orthogonal moves from the robot to a shelter.

    Raises:
        ValueError: If no shelter is reachable from the robot.
    """
    start = comp.robots[0]
    shelters = comp.shelters
    if start in shelters:
        return 0

    dist = [-1] * comp.size
    dist[start] = 0
    queue: deque[int] = deque([start])
    next_state = comp.next_state

    while queue:
        curr = queue.popleft()
        next_dist = dist[curr] + 1
        for d_next in next_state:
            nxt = d_next[curr]
            if dist[nxt] == -1:
                if nxt in shelters:
                    return next_dist
                dist[nxt] = next_dist
                queue.append(nxt)

    raise ValueError("No shelter reachable from robot")


def _shortest_multi_robot(comp: _Component) -> int:
    """Find the fewest individual moves for multiple robots in one component.

    Robots are indistinguishable, move one tile per instruction, and may not
    occupy the same tile simultaneously.

    Args:
        comp: Connected component containing two or more robots.

    Returns:
        Fewest total moves to place every robot onto a distinct shelter.

    Raises:
        ValueError: If no valid shelter configuration is reachable.
    """
    shelters = comp.shelters
    init_state = tuple(sorted(comp.robots))
    if all(pos in shelters for pos in init_state):
        return 0

    next_state = comp.next_state
    queue: deque[tuple[tuple[int, ...], int]] = deque([(init_state, 0)])
    visited: set[tuple[int, ...]] = {init_state}

    while queue:
        state, dist = queue.popleft()
        occupied = set(state)
        for idx, pos in enumerate(state):
            for d_next in next_state:
                nxt = d_next[pos]
                if nxt == pos or nxt in occupied:
                    continue
                next_pos = tuple(sorted(state[:idx] + (nxt,) + state[idx + 1 :]))
                if next_pos in visited:
                    continue
                if all(cell in shelters for cell in next_pos):
                    return dist + 1
                visited.add(next_pos)
                queue.append((next_pos, dist + 1))

    raise ValueError("No valid shelter assignment reachable for component")


def _solve_region_individual(grid: list[str]) -> int:
    """Compute minimum individual instructions to shelter all robots in a grid.

    Args:
        grid: Rectangular grid of '.', '#', '@', and 'S' characters.

    Returns:
        Minimum total single-robot move instructions for the region.
    """
    total = 0
    for comp in _extract_components(grid):
        if len(comp.robots) == 1:
            total += _shortest_single_robot(comp)
        else:
            total += _shortest_multi_robot(comp)
    return total


def part_one(text: str) -> int:
    """Solve Advent of Code 2026 Day 10 Part 1.

    Args:
        text: Full puzzle input text.

    Returns:
        Product of minimum individual move counts across all regions.
    """
    return math.prod(
        _solve_region_individual(region) for region in _parse_regions(text)
    )


def _try_root_tree(comp: _Component) -> _TreeRooting | None:
    """Root a component at its unique shelter if it is a single-goal tree.

    Args:
        comp: Robot component transition graph.

    Returns:
        Tree rooting metadata if the component is a tree with one shelter,
        otherwise None.
    """
    if len(comp.shelters) != 1:
        return None
    directed_edges = sum(
        1 for d_next in comp.next_state for u, v in enumerate(d_next) if v != u
    )
    if directed_edges != 2 * (comp.size - 1):
        return None

    goal = next(iter(comp.shelters))
    parent = [-1] * comp.size
    parent_dir = [-1] * comp.size
    dist = [-1] * comp.size
    dist[goal] = 0
    order = [goal]

    for curr in order:
        next_dist = dist[curr] + 1
        # _DIRECTIONS pairs opposite moves at indices (0, 1) and (2, 3), so
        # stepping from curr to neighbor via d_idx means neighbor steps back
        # toward curr via d_idx ^ 1.
        for d_idx, d_next in enumerate(comp.next_state):
            neighbor = d_next[curr]
            if neighbor != curr and dist[neighbor] == -1:
                dist[neighbor] = next_dist
                parent[neighbor] = curr
                parent_dir[neighbor] = d_idx ^ 1
                order.append(neighbor)

    if len(order) != comp.size:
        return None
    return _TreeRooting(
        goal=goal,
        parent=parent,
        parent_dir=parent_dir,
        dist=dist,
    )


def _single_distances(comp: _Component) -> list[int]:
    """Compute exact shortest distances to a shelter for one robot component.

    Args:
        comp: Robot component transition graph.

    Returns:
        List mapping each cell index to its shortest distance to any shelter,
        or _INF if unreachable.
    """
    dist = [_INF] * comp.size
    queue: deque[int] = deque()
    for goal in comp.shelters:
        dist[goal] = 0
        queue.append(goal)

    next_state = comp.next_state
    while queue:
        curr = queue.popleft()
        next_dist = dist[curr] + 1
        for d_next in next_state:
            neighbor = d_next[curr]
            if dist[neighbor] == _INF:
                dist[neighbor] = next_dist
                queue.append(neighbor)
    return dist


def _reverse_transitions(
    next_state: tuple[list[int], ...],
) -> tuple[list[list[int]], ...]:
    """Invert forward per-direction transition tables including wall loops.

    Args:
        next_state: Forward transition tables indexed by [direction][cell].

    Returns:
        Reverse transition lists indexed by [direction][target_cell].
    """
    size = len(next_state[0])
    prev_states = tuple([[] for _ in range(size)] for _ in next_state)
    for d_idx, d_next in enumerate(next_state):
        prev_by_cell = prev_states[d_idx]
        for cell, target in enumerate(d_next):
            prev_by_cell[target].append(cell)
    return prev_states


def _pair_distances(
    comp_a: _Component,
    comp_b: _Component,
    prev_a: tuple[list[list[int]], ...],
    prev_b: tuple[list[list[int]], ...],
) -> list[int]:
    """Compute exact joint broadcast distances for two robot components.

    Runs reverse BFS from all shelter pairs so the resulting table serves as
    an admissible and consistent A* heuristic for the full region.

    Args:
        comp_a: First robot component.
        comp_b: Second robot component.
        prev_a: Reverse transition tables for comp_a.
        prev_b: Reverse transition tables for comp_b.

    Returns:
        Flat table of length comp_a.size * comp_b.size indexed by
        u * comp_b.size + v giving the minimum joint broadcast moves to place
        both robots in shelters, or _INF if unreachable.
    """
    nb = comp_b.size
    dist = [_INF] * (comp_a.size * nb)
    queue: deque[int] = deque()
    for ga in comp_a.shelters:
        base = ga * nb
        for gb in comp_b.shelters:
            idx = base + gb
            dist[idx] = 0
            queue.append(idx)

    prev_pairs = tuple(zip(prev_a, prev_b))
    while queue:
        curr = queue.popleft()
        va, vb = divmod(curr, nb)
        next_dist = dist[curr] + 1
        for prev_a_dir, prev_b_dir in prev_pairs:
            pa = prev_a_dir[va]
            pb = prev_b_dir[vb]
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


def _solve_pair_broadcast_tree(
    comp_a: _Component,
    comp_b: _Component,
    tree_a: _TreeRooting,
    tree_b: _TreeRooting,
) -> int:
    """Solve broadcast mode for two single-goal trees via bucketed A*.

    Uses a flat integer state, a bytearray closed set, and the consistent
    lazy tree-SCS heuristic. Because edge costs are 1 and h is consistent,
    popping states in increasing f-bucket order guarantees optimal g on first
    expansion, and LIFO bucket order breaks f-ties toward deeper states.

    Args:
        comp_a: First robot component.
        comp_b: Second robot component.
        tree_a: Rooted tree metadata for comp_a.
        tree_b: Rooted tree metadata for comp_b.

    Returns:
        Minimum number of broadcast instructions to shelter both robots.

    Raises:
        ValueError: If no broadcast sequence shelters both robots at once.
    """
    na = comp_a.size
    nb = comp_b.size
    start_a = comp_a.robots[0]
    start_b = comp_b.robots[0]
    goal_idx = tree_a.goal * nb + tree_b.goal

    scs = _LazyTreeScs(tree_a, tree_b)
    scs_table = scs.table
    h0 = scs(start_a, start_b)

    closed = bytearray(na * nb)
    buckets: list[list[int]] = [[] for _ in range(h0 + 1)]
    buckets[h0].append(start_a * nb + start_b)
    dir_pairs = tuple(zip(comp_a.next_state, comp_b.next_state))

    f = h0
    while f < len(buckets):
        bucket = buckets[f]
        if not bucket:
            f += 1
            continue
        state = bucket.pop()
        if closed[state]:
            continue
        if state == goal_idx:
            return f
        closed[state] = 1
        u, v = divmod(state, nb)
        next_g = f - scs_table[state] + 1

        for next_u, next_v in dir_pairs:
            nu = next_u[u]
            nv = next_v[v]
            ns = nu * nb + nv
            if closed[ns]:
                continue
            hv = scs_table[ns]
            if hv == -1:
                hv = scs(nu, nv)
            nf = next_g + hv
            if nf >= len(buckets):
                buckets.extend([] for _ in range(nf - len(buckets) + 1))
            buckets[nf].append(ns)

    raise ValueError("No broadcast sequence shelters all robots")


def _solve_region_broadcast(grid: list[str]) -> int:
    """Compute minimum broadcast instructions to shelter a region's robots.

    Uses bucketed A* (Dial's buckets with LIFO tie-breaking) over the joint
    robot state with a consistent heuristic combining exact pairwise reverse
    BFS (for small pairs), lazy tree-path SCS lower bounds (for larger tree
    pairs), and exact single-robot distances (as a general fallback).

    Args:
        grid: Rectangular grid of '.', '#', '@', and 'S' characters.

    Returns:
        Minimum number of broadcast move instructions for the region.

    Raises:
        ValueError: If any component is invalid or no joint shelter sequence
            exists.
    """
    comps = _extract_components(grid)
    count = len(comps)
    if count == 0:
        return 0

    for comp in comps:
        if len(comp.robots) != 1:
            raise ValueError(
                "Broadcast solver expects one robot per connected component"
            )
        if not comp.shelters:
            raise ValueError("Robot component has no reachable shelter")

    if count == 1:
        dist = _single_distances(comps[0])[comps[0].robots[0]]
        if dist >= _INF:
            raise ValueError("No shelter reachable for robot")
        return dist

    trees = [_try_root_tree(comp) for comp in comps]
    if count == 2 and trees[0] is not None and trees[1] is not None:
        return _solve_pair_broadcast_tree(comps[0], comps[1], trees[0], trees[1])

    exact_pairs: list[tuple[int, int, int, list[int]]] = []
    scs_pairs: list[tuple[int, int, _LazyTreeScs]] = []
    prev_cache: dict[int, tuple[list[list[int]], ...]] = {}
    covered: set[int] = set()

    for i in range(count):
        for j in range(i + 1, count):
            if count >= 3 and comps[i].size * comps[j].size <= _MAX_EXACT_PAIR_STATES:
                if i not in prev_cache:
                    prev_cache[i] = _reverse_transitions(comps[i].next_state)
                if j not in prev_cache:
                    prev_cache[j] = _reverse_transitions(comps[j].next_state)
                exact_pairs.append(
                    (
                        i,
                        j,
                        comps[j].size,
                        _pair_distances(
                            comps[i], comps[j], prev_cache[i], prev_cache[j]
                        ),
                    )
                )
                covered.add(i)
                covered.add(j)
            elif trees[i] is not None and trees[j] is not None:
                scs_pairs.append((i, j, _LazyTreeScs(trees[i], trees[j])))
                covered.add(i)
                covered.add(j)

    single_tables: list[tuple[int, list[int]]] = [
        (i, _single_distances(comps[i])) for i in range(count) if i not in covered
    ]

    def heuristic(state: tuple[int, ...]) -> int:
        best = 0
        for i, j, nj, table in exact_pairs:
            val = table[state[i] * nj + state[j]]
            best = max(best, val)
        for i, j, scs_fn in scs_pairs:
            val = scs_fn(state[i], state[j])
            best = max(best, val)
        for i, table in single_tables:
            val = table[state[i]]
            best = max(best, val)
        return best

    starts = tuple(comp.robots[0] for comp in comps)
    h0 = heuristic(starts)
    if h0 >= _INF:
        raise ValueError("No broadcast sequence shelters all robots")

    goal_sets = tuple(comp.shelters for comp in comps)
    dir_next = tuple(
        tuple(comp.next_state[d] for comp in comps) for d in range(len(_DIRECTIONS))
    )

    buckets: list[list[tuple[tuple[int, ...], int]]] = [[] for _ in range(h0 + 1)]
    buckets[h0].append((starts, 0))
    closed: set[tuple[int, ...]] = set()

    f = h0
    while f < len(buckets):
        bucket = buckets[f]
        if not bucket:
            f += 1
            continue
        state, g = bucket.pop()
        if state in closed:
            continue
        if all(pos in goals for pos, goals in zip(state, goal_sets)):
            return g
        closed.add(state)
        next_g = g + 1

        for next_by_robot in dir_next:
            next_state = tuple(nxt[pos] for nxt, pos in zip(next_by_robot, state))
            if next_state in closed:
                continue
            hv = heuristic(next_state)
            if hv >= _INF:
                continue
            nf = next_g + hv
            if nf >= len(buckets):
                buckets.extend([] for _ in range(nf - len(buckets) + 1))
            buckets[nf].append((next_state, next_g))

    raise ValueError("No broadcast sequence shelters all robots")


def part_two(text: str) -> int:
    """Solve Advent of Code 2026 Day 10 Part 2.

    Args:
        text: Full puzzle input text.

    Returns:
        Product of minimum broadcast instruction counts across all regions.
    """
    return math.prod(_solve_region_broadcast(region) for region in _parse_regions(text))


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
