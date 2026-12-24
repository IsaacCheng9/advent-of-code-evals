"""Advent of Code 2026 Day 10: Icy Expanse."""

import math
from collections import deque
from operator import getitem
from pathlib import Path
from typing import NamedTuple

type Coord = tuple[int, int]
type State = tuple[int, ...]

_DIRECTIONS: tuple[Coord, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
_INF = 10**9
# Cap exact pairwise reverse-BFS tables; larger tree pairs use _TreeSCS.
_EXACT_PAIR_LIMIT = 2_000


class _Component(NamedTuple):
    """Walkable connected component containing one or more robots."""

    size: int
    robots: tuple[int, ...]
    shelters: frozenset[int]
    next_state: tuple[list[int], ...]


class _TreeInfo(NamedTuple):
    """Rooted tree metadata for a single-shelter acyclic component."""

    goal: int
    parent: list[int]
    parent_dir: list[int]
    depth: list[int]
    bfs_order: list[int]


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


def _extract_components(grid: list[str]) -> list[_Component]:
    """Extract robot-bearing connected components with dense transition tables.

    Args:
        grid: Rectangular grid of '.', '#', '@', and 'S' characters.

    Returns:
        A list of connected walkable components that contain at least one
        robot, each with integer-indexed single-step transition tables.
    """
    rows = len(grid)
    cols = len(grid[0])
    cell_id = [[-1] * cols for _ in range(rows)]
    components: list[_Component] = []

    for r in range(rows):
        row_str = grid[r]
        id_row = cell_id[r]
        for c in range(cols):
            if row_str[c] == "#" or id_row[c] != -1:
                continue

            id_row[c] = 0
            cells: list[Coord] = [(r, c)]
            next_state: tuple[list[int], ...] = tuple([0] for _ in _DIRECTIONS)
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

                for d_idx, (dr, dc) in enumerate(_DIRECTIONS):
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#":
                        nid = cell_id[nr][nc]
                        if nid == -1:
                            nid = len(cells)
                            cell_id[nr][nc] = nid
                            cells.append((nr, nc))
                            for table in next_state:
                                table.append(nid)
                        next_state[d_idx][head] = nid
                head += 1

            if not robots:
                continue

            components.append(
                _Component(
                    size=len(cells),
                    robots=tuple(robots),
                    shelters=frozenset(shelters),
                    next_state=next_state,
                )
            )

    return components


def _reverse_transitions(
    next_state: tuple[list[int], ...],
) -> tuple[list[list[int]], ...]:
    """Invert forward transition tables for backward BFS.

    Args:
        next_state: Per-direction forward transition tables.

    Returns:
        Per-direction lists mapping each target cell to all predecessor cells.
    """
    size = len(next_state[0])
    prev_states = tuple([[] for _ in range(size)] for _ in _DIRECTIONS)
    for d_idx, table in enumerate(next_state):
        rev = prev_states[d_idx]
        for src, dst in enumerate(table):
            rev[dst].append(src)
    return prev_states


def _shortest_single_robot(comp: _Component) -> int:
    """Find the minimum moves for one robot to reach any shelter.

    Args:
        comp: Single-robot connected component.

    Returns:
        Fewest orthogonal moves from the robot's start cell to any shelter.

    Raises:
        ValueError: If no shelter is reachable from the robot's start cell.
    """
    start = comp.robots[0]
    shelters = comp.shelters
    if start in shelters:
        return 0

    visited = bytearray(comp.size)
    visited[start] = 1
    queue: deque[tuple[int, int]] = deque([(start, 0)])
    next_state = comp.next_state

    while queue:
        curr, dist = queue.popleft()
        next_dist = dist + 1
        for table in next_state:
            nxt = table[curr]
            if not visited[nxt]:
                if nxt in shelters:
                    return next_dist
                visited[nxt] = 1
                queue.append((nxt, next_dist))

    raise ValueError("No shelter reachable from robot")


def _shortest_multi_robot(comp: _Component) -> int:
    """Find the minimum total moves for multiple robots sharing a component.

    Robots are indistinguishable, move one tile per instruction, and may not
    simultaneously occupy the same tile.

    Args:
        comp: Multi-robot connected component.

    Returns:
        Fewest total single-robot instructions to place every robot on a
        distinct shelter.

    Raises:
        ValueError: If no valid shelter configuration is reachable.
    """
    shelters = comp.shelters
    if len(shelters) < len(comp.robots):
        raise ValueError("Not enough shelters for robots in component")

    init_state = tuple(sorted(comp.robots))
    if all(pos in shelters for pos in init_state):
        return 0

    next_state = comp.next_state
    queue: deque[tuple[State, int]] = deque([(init_state, 0)])
    visited: set[State] = {init_state}

    while queue:
        state, dist = queue.popleft()
        occupied = set(state)
        next_dist = dist + 1
        for idx, pos in enumerate(state):
            for table in next_state:
                nxt = table[pos]
                if nxt == pos or nxt in occupied:
                    continue
                next_state_tuple = tuple(
                    sorted(state[:idx] + (nxt,) + state[idx + 1 :])
                )
                if next_state_tuple in visited:
                    continue
                if all(cell in shelters for cell in next_state_tuple):
                    return next_dist
                visited.add(next_state_tuple)
                queue.append((next_state_tuple, next_dist))

    raise ValueError("No valid shelter assignment reachable for component")


def _solve_region(grid: list[str]) -> int:
    """Compute the minimum instructions to shelter all robots in one region.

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
        Product of minimum move counts across all regions.
    """
    return math.prod(_solve_region(region) for region in _parse_regions(text))


def _single_distances(
    comp: _Component,
    prev_states: tuple[list[list[int]], ...],
) -> list[int]:
    """Compute exact shortest distances to a shelter for one robot component.

    Args:
        comp: Robot component transition graph.
        prev_states: Reverse transition tables for comp.

    Returns:
        List mapping each cell index to its shortest distance to any shelter,
        or _INF if unreachable.
    """
    dist = [_INF] * comp.size
    queue: deque[int] = deque()
    for goal in comp.shelters:
        dist[goal] = 0
        queue.append(goal)

    while queue:
        curr = queue.popleft()
        next_dist = dist[curr] + 1
        for prev_by_cell in prev_states:
            for prev in prev_by_cell[curr]:
                if dist[prev] == _INF:
                    dist[prev] = next_dist
                    queue.append(prev)
    return dist


def _pair_distances(
    comp_a: _Component,
    prev_a: tuple[list[list[int]], ...],
    comp_b: _Component,
    prev_b: tuple[list[list[int]], ...],
) -> list[int]:
    """Compute exact joint broadcast distances for two robot components.

    Runs reverse BFS from all shelter pairs so the resulting table serves as
    an admissible and consistent A* heuristic for the full region.

    Args:
        comp_a: First robot component.
        prev_a: Reverse transition tables for comp_a.
        comp_b: Second robot component.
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

    prev_dirs = tuple(zip(prev_a, prev_b, strict=True))
    while queue:
        curr = queue.popleft()
        va = curr // nb
        vb = curr - va * nb
        next_dist = dist[curr] + 1
        for pa_table, pb_table in prev_dirs:
            pa = pa_table[va]
            if not pa:
                continue
            pb = pb_table[vb]
            if not pb:
                continue
            for ua in pa:
                base = ua * nb
                for ub in pb:
                    prev_idx = base + ub
                    if dist[prev_idx] == _INF:
                        dist[prev_idx] = next_dist
                        queue.append(prev_idx)
    return dist


def _build_tree_info(
    comp: _Component,
    prev_states: tuple[list[list[int]], ...],
) -> _TreeInfo | None:
    """Build rooted tree metadata if comp is a single-shelter tree.

    Args:
        comp: Connected single-robot component.
        prev_states: Reverse transition tables for comp.

    Returns:
        Tree metadata rooted at the unique shelter, or None if the component
        contains cycles or does not have exactly one shelter.
    """
    if len(comp.shelters) != 1:
        return None
    non_self_edges = sum(
        1 for table in comp.next_state for src, dst in enumerate(table) if dst != src
    )
    if non_self_edges != 2 * (comp.size - 1):
        return None

    goal = next(iter(comp.shelters))
    parent = [-1] * comp.size
    parent_dir = [-1] * comp.size
    depth = [-1] * comp.size
    depth[goal] = 0
    order = [goal]
    head = 0

    while head < len(order):
        curr = order[head]
        head += 1
        next_depth = depth[curr] + 1
        for d_idx, rev in enumerate(prev_states):
            for prev in rev[curr]:
                if prev != curr and depth[prev] == -1:
                    depth[prev] = next_depth
                    parent[prev] = curr
                    parent_dir[prev] = d_idx
                    order.append(prev)

    if len(order) != comp.size:
        return None
    return _TreeInfo(
        goal=goal,
        parent=parent,
        parent_dir=parent_dir,
        depth=depth,
        bfs_order=order,
    )


class _TreeSCS:
    """Exact Shortest Common Supersequence heuristic for two tree components.

    In a tree with a single shelter, every valid broadcast sequence moving a
    robot from u to its shelter must contain the unique simple path from u to
    the shelter as a subsequence. The SCS length of two such paths is therefore
    both admissible and consistent.

    Uses bit-parallel LCS (Allison-Dix/Hyyro) in one linear pass over each tree
    against the other robot's start-to-goal path for O(1) lookups whenever
    either robot is on its main path, falling back to an iterative memoized
    recurrence when both robots are in dead-end branches.
    """

    __slots__ = (
        "_cache",
        "_da",
        "_db",
        "_depa",
        "_depb",
        "_nb",
        "_pa",
        "_pb",
        "_pm_a",
        "_pm_b",
        "_pos_a",
        "_pos_b",
        "_v_a",
        "_v_b",
    )

    def __init__(
        self,
        comp_a: _Component,
        tree_a: _TreeInfo,
        comp_b: _Component,
        tree_b: _TreeInfo,
    ) -> None:
        """Precompute bit-parallel LCS tables for a pair of tree components."""
        self._pa = tree_a.parent
        self._da = tree_a.parent_dir
        self._depa = tree_a.depth
        self._pb = tree_b.parent
        self._db = tree_b.parent_dir
        self._depb = tree_b.depth
        self._nb = comp_b.size
        self._pos_b, self._pm_b, self._v_a = self._precompute_path_lcs(
            comp_a.size, tree_a, comp_b.robots[0], comp_b.size, tree_b
        )
        self._pos_a, self._pm_a, self._v_b = self._precompute_path_lcs(
            comp_b.size, tree_b, comp_a.robots[0], comp_a.size, tree_a
        )
        self._cache: dict[int, int] = {}

    @staticmethod
    def _precompute_path_lcs(
        src_size: int,
        src_tree: _TreeInfo,
        path_start: int,
        path_size: int,
        path_tree: _TreeInfo,
    ) -> tuple[list[int], list[int], list[int]]:
        """Precompute bit-parallel LCS masks for every source node vs a path."""
        path_nodes: list[int] = []
        node = path_start
        while node != path_tree.goal:
            path_nodes.append(node)
            node = path_tree.parent[node]
        path_nodes.reverse()

        length = len(path_nodes)
        pos = [-1] * path_size
        pos[path_tree.goal] = 0
        eq_masks = [0, 0, 0, 0]
        for j, nd in enumerate(path_nodes):
            pos[nd] = j + 1
            eq_masks[path_tree.parent_dir[nd]] |= 1 << j

        mask_all = (1 << length) - 1
        prefix_masks = [(1 << j) - 1 for j in range(length + 1)]
        s_rows = [0] * src_size
        v_rows = [0] * src_size
        s_rows[src_tree.goal] = mask_all

        parent = src_tree.parent
        pdir = src_tree.parent_dir
        for u in src_tree.bfs_order[1:]:
            prev_s = s_rows[parent[u]]
            carry = prev_s & eq_masks[pdir[u]]
            cur_s = ((prev_s + carry) | (prev_s - carry)) & mask_all
            s_rows[u] = cur_s
            v_rows[u] = mask_all ^ cur_s

        return pos, prefix_masks, v_rows

    def _lookup_known(self, u: int, v: int) -> int | None:
        """Return SCS(u, v) if already known via path masks or cache."""
        jb = self._pos_b[v]
        if jb >= 0:
            return (
                self._depa[u]
                + self._depb[v]
                - (self._v_a[u] & self._pm_b[jb]).bit_count()
            )
        ja = self._pos_a[u]
        if ja >= 0:
            return (
                self._depa[u]
                + self._depb[v]
                - (self._v_b[v] & self._pm_a[ja]).bit_count()
            )
        return self._cache.get(u * self._nb + v)

    def dist(self, u: int, v: int) -> int:
        """Return the exact SCS lower bound for robot positions (u, v)."""
        known = self._lookup_known(u, v)
        if known is not None:
            return known

        nb = self._nb
        pa = self._pa
        pb = self._pb
        da = self._da
        db = self._db
        cache = self._cache
        stack: list[tuple[int, int]] = [(u, v)]

        while stack:
            cu, cv = stack[-1]
            if self._lookup_known(cu, cv) is not None:
                stack.pop()
                continue
            pu = pa[cu]
            pv = pb[cv]
            if da[cu] == db[cv]:
                val = self._lookup_known(pu, pv)
                if val is not None:
                    cache[cu * nb + cv] = val + 1
                    stack.pop()
                else:
                    stack.append((pu, pv))
            else:
                v1 = self._lookup_known(pu, cv)
                v2 = self._lookup_known(cu, pv)
                if v1 is not None and v2 is not None:
                    cache[cu * nb + cv] = min(v1, v2) + 1
                    stack.pop()
                else:
                    if v1 is None:
                        stack.append((pu, cv))
                    if v2 is None:
                        stack.append((cu, pv))

        return cache[u * nb + v]


def _solve_region_broadcast(grid: list[str]) -> int:
    """Compute minimum broadcast instructions to shelter all robots in a region.

    Uses bucket-queue A* over the joint robot state with a consistent integer
    heuristic combining exact pairwise reverse-BFS tables (for small pairs),
    bit-parallel tree SCS bounds (for larger tree pairs), and exact single-
    robot distances (for any remaining components).

    Args:
        grid: Rectangular grid of '.', '#', '@', and 'S' characters.

    Returns:
        Minimum number of broadcast move instructions for the region.

    Raises:
        ValueError: If a component has multiple robots, lacks a shelter, or
            no broadcast sequence shelters all robots at once.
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

    prev_tables = [_reverse_transitions(comp.next_state) for comp in comps]

    if count == 1:
        dist = _single_distances(comps[0], prev_tables[0])[comps[0].robots[0]]
        if dist >= _INF:
            raise ValueError("No shelter reachable for robot")
        return dist

    if count == 2 and comps[0].size * comps[1].size <= _EXACT_PAIR_LIMIT:
        table = _pair_distances(comps[0], prev_tables[0], comps[1], prev_tables[1])
        ans = table[comps[0].robots[0] * comps[1].size + comps[1].robots[0]]
        if ans >= _INF:
            raise ValueError("No broadcast sequence shelters all robots")
        return ans

    trees = [
        _build_tree_info(comp, prev)
        for comp, prev in zip(comps, prev_tables, strict=True)
    ]

    pair_tables: list[tuple[int, int, int, list[int]]] = []
    scs_pairs: list[tuple[int, int, _TreeSCS]] = []
    covered: set[int] = set()

    for i in range(count):
        for j in range(i + 1, count):
            if comps[i].size * comps[j].size <= _EXACT_PAIR_LIMIT:
                pair_tables.append(
                    (
                        i,
                        j,
                        comps[j].size,
                        _pair_distances(
                            comps[i], prev_tables[i], comps[j], prev_tables[j]
                        ),
                    )
                )
                covered.add(i)
                covered.add(j)
            elif trees[i] is not None and trees[j] is not None:
                scs_pairs.append(
                    (i, j, _TreeSCS(comps[i], trees[i], comps[j], trees[j]))
                )
                covered.add(i)
                covered.add(j)

    single_tables: list[tuple[int, list[int]]] = [
        (i, _single_distances(comps[i], prev_tables[i]))
        for i in range(count)
        if i not in covered
    ]

    def heuristic(state: State) -> int:
        best = 0
        for i, j, nj, table in pair_tables:
            best = max(best, table[state[i] * nj + state[j]])
        for i, j, scs in scs_pairs:
            best = max(best, scs.dist(state[i], state[j]))
        for i, table in single_tables:
            best = max(best, table[state[i]])
        return best

    starts = tuple(comp.robots[0] for comp in comps)
    h0 = heuristic(starts)
    if h0 >= _INF:
        raise ValueError("No broadcast sequence shelters all robots")

    goal_sets = tuple(comp.shelters for comp in comps)
    single_goal: State | None = (
        tuple(next(iter(s)) for s in goal_sets)
        if all(len(s) == 1 for s in goal_sets)
        else None
    )
    dir_next = tuple(
        tuple(comp.next_state[d_idx] for comp in comps)
        for d_idx in range(len(_DIRECTIONS))
    )

    # Consistent integer heuristic guarantees monotonic f = g + h, so a bucket
    # queue pops states in optimal order and marking closed states with -1
    # skips stale entries in O(1). LIFO popping breaks f-ties toward larger g.
    g_score: dict[State, int] = {starts: 0}
    g_get = g_score.get
    buckets: list[list[State]] = [[] for _ in range(h0 + 128)]
    buckets[h0].append(starts)
    f = h0

    while f < len(buckets):
        bucket = buckets[f]
        if not bucket:
            f += 1
            continue
        state = bucket.pop()
        g = g_score[state]
        if g < 0:
            continue
        if (
            state == single_goal
            if single_goal is not None
            else all(state[i] in goal_sets[i] for i in range(count))
        ):
            return g
        g_score[state] = -1
        next_g = g + 1

        for next_by_robot in dir_next:
            next_state = tuple(map(getitem, next_by_robot, state))
            if next_g < g_get(next_state, _INF):
                h_val = heuristic(next_state)
                if h_val >= _INF:
                    continue
                g_score[next_state] = next_g
                next_f = next_g + h_val
                if next_f >= len(buckets):
                    buckets.extend([] for _ in range(next_f - len(buckets) + 64))
                buckets[next_f].append(next_state)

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
