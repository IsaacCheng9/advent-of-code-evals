"""Solve Advent of Code 2026 Day 10: Icy Expanse."""

import math
import operator
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

# Directions ordered U, D, L, R so `d ^ 1` gives the opposite direction.
_DIRECTIONS: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
_TREE_PAIR_BFS_LIMIT = 500
_GENERAL_PAIR_BFS_LIMIT = 25_000
_INF = 1_000_000_000
_UNVISITED = -1
_CLOSED = -2

type _PairTable = tuple[tuple[int, ...], ...]
type _ReverseTrans = tuple[tuple[tuple[int, ...], ...], ...]


@dataclass(frozen=True, slots=True)
class _Component:
    """Compact integer-indexed representation of a robot-bearing component."""

    size: int
    cells: tuple[int, ...]
    trans: tuple[tuple[int, ...], ...]
    robots: tuple[int, ...]
    shelters: tuple[int, ...]
    is_tree: bool


@dataclass(frozen=True, slots=True)
class _TreeInfo:
    """Shelter-rooted tree metadata used for exact path lower bounds."""

    parent: tuple[int, ...]
    parent_dir: tuple[int, ...]
    dist: tuple[int, ...]
    deepest_leaf: tuple[int, ...]
    dir_counts: tuple[tuple[int, int, int, int], ...]


class _TreeScsOracle:
    """Compute exact pairwise tree-path SCS lower bounds via bit-parallel LCS.

    In a tree with one shelter, every edge on the unique simple path from a
    robot's tile to its shelter is a bridge. Any valid broadcast sequence must
    therefore contain that path's direction string as a subsequence, so any
    joint sequence for two trees is at least as long as the Shortest Common
    Supersequence (SCS) of both paths.

    Each node ``v`` in the second tree is assigned a descendant leaf ``L`` so
    the shelter-to-``v`` path is a prefix of the shelter-to-``L`` path. Using
    Allison-Dix bit-parallel LCS, each ``(L, u)`` row is stored as one Python
    integer whose lowest ``dist2[v]`` set bits count unmatched moves of ``v``,
    giving ``SCS(u, v) = dist1[u] + (row & mask[v]).bit_count()``.
    """

    __slots__ = (
        "_dist0",
        "_dist1",
        "_goal0",
        "_goal1",
        "_leaf1",
        "_leaf_pms",
        "_leaf_rows",
        "_leaf_rows_by_v",
        "_n0",
        "_nodes_by_leaf",
        "_parent0",
        "_parent1",
        "_pdir0",
        "_pdir1",
        "_v_mask",
    )

    def __init__(
        self,
        first: _Component,
        tree0: _TreeInfo,
        second: _Component,
        tree1: _TreeInfo,
    ) -> None:
        self._n0 = first.size
        self._goal0 = first.shelters[0]
        self._goal1 = second.shelters[0]
        self._parent0 = tree0.parent
        self._pdir0 = tree0.parent_dir
        self._dist0 = tree0.dist
        self._parent1 = tree1.parent
        self._pdir1 = tree1.parent_dir
        self._dist1 = tree1.dist
        self._leaf1 = tree1.deepest_leaf
        self._v_mask = tuple((1 << d) - 1 for d in tree1.dist)
        self._leaf_rows_by_v: list[list[int] | None] = [None] * second.size
        self._leaf_pms: dict[int, tuple[int, int, int, int]] = {}
        self._leaf_rows: dict[int, list[int]] = {}
        self._nodes_by_leaf: dict[int, list[int]] = {}
        for v, leaf in enumerate(self._leaf1):
            self._nodes_by_leaf.setdefault(leaf, []).append(v)

    def _fill_row(self, leaf: int, u: int) -> int:
        """Lazily populate bit-parallel LCS rows from root down to ``u``."""
        rows = self._leaf_rows.get(leaf)
        if rows is None:
            p1 = self._parent1
            d1 = self._pdir1
            goal1 = self._goal1
            pm = [0, 0, 0, 0]
            bit_pos = self._dist1[leaf] - 1
            cur = leaf
            while cur != goal1:
                pm[d1[cur]] |= 1 << bit_pos
                cur = p1[cur]
                bit_pos -= 1
            pms = (pm[0], pm[1], pm[2], pm[3])
            rows = [-1] * self._n0
            rows[self._goal0] = self._v_mask[leaf]
            self._leaf_pms[leaf] = pms
            self._leaf_rows[leaf] = rows
            for v in self._nodes_by_leaf[leaf]:
                self._leaf_rows_by_v[v] = rows
        else:
            pms = self._leaf_pms[leaf]

        parent0 = self._parent0
        pdir0 = self._pdir0
        chain: list[int] = []
        cur = u
        while rows[cur] == -1:
            chain.append(cur)
            cur = parent0[cur]

        state = rows[cur]
        for node in reversed(chain):
            matched = state & pms[pdir0[node]]
            state = (state + matched) | (state - matched)
            rows[node] = state
        return state

    def scs(self, u: int, v: int) -> int:
        """Return exact SCS length for unique shelter paths from ``(u, v)``."""
        rows = self._leaf_rows_by_v[v]
        if rows is None or (state := rows[u]) == -1:
            state = self._fill_row(self._leaf1[v], u)
        return self._dist0[u] + (state & self._v_mask[v]).bit_count()


def _dial_astar[S](
    start: S,
    is_goal: Callable[[S], bool],
    neighbors: Callable[[S], Iterable[S]],
    heuristic: Callable[[S], int],
    error_message: str,
) -> int:
    """Find shortest unit-cost path with Dial's bucket-queue A*.

    Requires an admissible, consistent integer heuristic returning ``_INF``
    for dead-end states. Because ``heuristic`` is consistent, the first pop of
    a state is optimal and closed states are never reopened.

    Args:
        start: Initial search state.
        is_goal: Predicate returning True on goal states.
        neighbors: Function yielding unit-cost successor states.
        heuristic: Consistent lower bound from a state to the goal.
        error_message: Message used when raising ``ValueError`` if unsolvable.

    Returns:
        Minimum number of steps from ``start`` to a goal state.

    Raises:
        ValueError: If no valid path reaches a goal state.
    """
    start_h = heuristic(start)
    if start_h >= _INF:
        raise ValueError(error_message)

    best_g: dict[S, int] = {start: 0}
    buckets: list[list[S]] = [[] for _ in range(start_h + 64)]
    buckets[start_h].append(start)
    cur_f = start_h

    while cur_f < len(buckets):
        bucket = buckets[cur_f]
        if not bucket:
            cur_f += 1
            continue

        state = bucket.pop()
        g = best_g[state]
        if g == _CLOSED:
            continue
        best_g[state] = _CLOSED
        if is_goal(state):
            return g

        next_g = g + 1
        for next_state in neighbors(state):
            bg = best_g.get(next_state, _UNVISITED)
            if bg == _UNVISITED or next_g < bg:
                next_h = heuristic(next_state)
                if next_h < _INF:
                    best_g[next_state] = next_g
                    next_f = next_g + next_h
                    if next_f >= len(buckets):
                        buckets.extend([] for _ in range(next_f - len(buckets) + 32))
                    buckets[next_f].append(next_state)

    raise ValueError(error_message)


def _parse_regions(text: str) -> list[list[str]]:
    """Split puzzle text into non-empty region grids."""
    regions: list[list[str]] = []
    current: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line:
            current.append(line)
        elif current:
            regions.append(current)
            current = []
    if current:
        regions.append(current)
    return regions


def _extract_components(grid: list[str]) -> list[_Component]:
    """Partition walkable tiles of a region into robot-bearing components.

    Walks tiles in row-major order and runs BFS in a fixed direction order so
    translated copies of the same maze receive identical local node IDs and
    transition tables.

    Args:
        grid: Region map of '#', '.', '@', and 'S' tiles.

    Returns:
        List of components containing at least one robot.
    """
    rows = len(grid)
    cols = max((len(row) for row in grid), default=0)
    row_lens = tuple(len(row) for row in grid)
    tile_id = [-1] * (rows * cols)
    step_deltas = tuple((dr, dc, dr * cols + dc) for dr, dc in _DIRECTIONS)
    components: list[_Component] = []

    for r, row_str in enumerate(grid):
        base = r * cols
        for c, ch in enumerate(row_str):
            start_cell = base + c
            if ch == "#" or tile_id[start_cell] != -1:
                continue

            tile_id[start_cell] = 0
            cells = [start_cell]
            coords = [(r, c)]
            robots: list[int] = []
            shelters: list[int] = []

            idx = 0
            while idx < len(cells):
                cell = cells[idx]
                cr, cc = coords[idx]
                tile = grid[cr][cc]
                if tile == "@":
                    robots.append(idx)
                elif tile == "S":
                    shelters.append(idx)

                for dr, dc, delta in step_deltas:
                    nr, nc = cr + dr, cc + dc
                    if (
                        0 <= nr < rows
                        and 0 <= nc < row_lens[nr]
                        and grid[nr][nc] != "#"
                    ):
                        nxt = cell + delta
                        if tile_id[nxt] == -1:
                            tile_id[nxt] = len(cells)
                            cells.append(nxt)
                            coords.append((nr, nc))
                idx += 1

            if not robots:
                continue

            size = len(cells)
            trans = [[0] * size for _ in range(4)]
            directed_edges = 0
            for u, (cell, (cr, cc)) in enumerate(zip(cells, coords)):
                for d, (dr, dc, delta) in enumerate(step_deltas):
                    nr, nc = cr + dr, cc + dc
                    v = (
                        tile_id[cell + delta]
                        if 0 <= nr < rows and 0 <= nc < cols
                        else -1
                    )
                    if v != -1:
                        trans[d][u] = v
                        directed_edges += 1
                    else:
                        trans[d][u] = u

            components.append(
                _Component(
                    size=size,
                    cells=tuple(cells),
                    trans=tuple(tuple(row) for row in trans),
                    robots=tuple(robots),
                    shelters=tuple(shelters),
                    is_tree=(directed_edges // 2 == size - 1),
                )
            )

    return components


def _distances_to_shelters(comp: _Component) -> list[int]:
    """Compute shortest-path steps from every node to its nearest shelter."""
    dist = [_INF] * comp.size
    queue = list(comp.shelters)
    for goal in queue:
        dist[goal] = 0

    trans = comp.trans
    head = 0
    while head < len(queue):
        u = queue[head]
        head += 1
        next_dist = dist[u] + 1
        for td in trans:
            v = td[u]
            if dist[v] == _INF:
                dist[v] = next_dist
                queue.append(v)

    return dist


def _min_component_steps(comp: _Component) -> int:
    """Find minimum single-robot moves to shelter all robots in a component."""
    if len(comp.shelters) < len(comp.robots):
        raise ValueError("Component has fewer shelters than robots.")

    dist = _distances_to_shelters(comp)
    if len(comp.robots) == 1:
        ans = dist[comp.robots[0]]
        if ans >= _INF:
            raise ValueError("No valid sequence moves robot to a shelter.")
        return ans

    shelters = frozenset(comp.shelters)
    trans = comp.trans
    start = tuple(sorted(comp.robots))

    def neighbors(state: tuple[int, ...]) -> list[tuple[int, ...]]:
        occupied = set(state)
        out: list[tuple[int, ...]] = []
        for idx, u in enumerate(state):
            for td in trans:
                v = td[u]
                if v != u and v not in occupied:
                    out.append(tuple(sorted((*state[:idx], v, *state[idx + 1 :]))))
        return out

    def heuristic(state: tuple[int, ...]) -> int:
        total = 0
        for u in state:
            if dist[u] >= _INF:
                return _INF
            total += dist[u]
        return total

    return _dial_astar(
        start=start,
        is_goal=lambda state: all(u in shelters for u in state),
        neighbors=neighbors,
        heuristic=heuristic,
        error_message="No valid sequence moves all robots to shelters.",
    )


def _min_region_steps(grid: list[str]) -> int:
    """Compute minimum single-robot instructions for one region."""
    return sum(_min_component_steps(comp) for comp in _extract_components(grid))


def part_one(text: str) -> int:
    """Solve Day 10 Part 1.

    Args:
        text: Puzzle input containing regions separated by blank lines.

    Returns:
        Product of the minimum instructions required for each region.
    """
    return math.prod(_min_region_steps(grid) for grid in _parse_regions(text))


def _build_reverse_transitions(comp: _Component) -> _ReverseTrans:
    """Invert transitions so ``rev[d][v]`` lists predecessors of ``v``."""
    rev: list[tuple[tuple[int, ...], ...]] = []
    for td in comp.trans:
        preds: list[list[int]] = [[] for _ in range(comp.size)]
        for u, v in enumerate(td):
            preds[v].append(u)
        rev.append(tuple(tuple(p) for p in preds))
    return tuple(rev)


def _build_tree_info(comp: _Component) -> _TreeInfo:
    """Root a single-shelter tree component at its shelter and compute bounds.

    Args:
        comp: Tree component with exactly one shelter.

    Returns:
        Parent links, shelter-ward directions, distances, deepest descendant
        leaves, and per-direction edge counts on each node's path to shelter.
    """
    size = comp.size
    goal = comp.shelters[0]
    parent = [-1] * size
    parent_dir = [-1] * size
    dist = [-1] * size
    dist[goal] = 0
    order = [goal]

    trans = comp.trans
    head = 0
    while head < len(order):
        v = order[head]
        head += 1
        next_dist = dist[v] + 1
        for d in range(4):
            u = trans[d][v]
            if dist[u] == -1:
                dist[u] = next_dist
                parent[u] = v
                parent_dir[u] = d ^ 1
                order.append(u)

    deepest_leaf = list(range(size))
    deepest_depth = list(dist)
    for node in reversed(order):
        p = parent[node]
        if p != -1 and deepest_depth[node] > deepest_depth[p]:
            deepest_depth[p] = deepest_depth[node]
            deepest_leaf[p] = deepest_leaf[node]

    dir_counts: list[tuple[int, int, int, int]] = [(0, 0, 0, 0)] * size
    for node in order[1:]:
        counts = list(dir_counts[parent[node]])
        counts[parent_dir[node]] += 1
        dir_counts[node] = (counts[0], counts[1], counts[2], counts[3])

    return _TreeInfo(
        parent=tuple(parent),
        parent_dir=tuple(parent_dir),
        dist=tuple(dist),
        deepest_leaf=tuple(deepest_leaf),
        dir_counts=tuple(dir_counts),
    )


def _pairwise_broadcast_distances(
    first: _Component,
    rev_first: _ReverseTrans,
    second: _Component,
    rev_second: _ReverseTrans,
) -> _PairTable:
    """Compute exact minimum broadcast steps for a pair of isolated robots.

    Runs reverse multi-source BFS from ``first.shelters x second.shelters``.

    Args:
        first: First robot component.
        rev_first: Reverse transition tables for ``first``.
        second: Second robot component.
        rev_second: Reverse transition tables for ``second``.

    Returns:
        2D tuple ``dist[u][v]`` of exact broadcast distances, or ``_INF`` if
        unreachable.
    """
    dist = [[_INF] * second.size for _ in range(first.size)]
    frontier: list[tuple[int, int]] = []
    for g1 in first.shelters:
        row = dist[g1]
        for g2 in second.shelters:
            row[g2] = 0
            frontier.append((g1, g2))

    rev_pairs = tuple(zip(rev_first, rev_second))
    step = 0
    while frontier:
        step += 1
        next_frontier: list[tuple[int, int]] = []
        for u1, u2 in frontier:
            for r1_d, r2_d in rev_pairs:
                pre1 = r1_d[u1]
                if not pre1:
                    continue
                pre2 = r2_d[u2]
                if not pre2:
                    continue
                for p1 in pre1:
                    row = dist[p1]
                    for p2 in pre2:
                        if row[p2] == _INF:
                            row[p2] = step
                            next_frontier.append((p1, p2))
        frontier = next_frontier

    return tuple(tuple(row) for row in dist)


def _build_isolated_heuristics(
    unique: list[_Component],
) -> tuple[
    tuple[tuple[int, int, _PairTable], ...],
    tuple[tuple[int, int, _TreeScsOracle], ...],
    tuple[tuple[int, list[int]], ...],
    tuple[tuple[int, tuple[tuple[int, int, int, int], ...]], ...],
]:
    """Build admissible, consistent heuristic components for isolated robots.

    Uses exact pairwise reverse BFS when a pair's product state space is small
    (or non-tree within ``_GENERAL_PAIR_BFS_LIMIT``), lazy bit-parallel tree
    SCS for larger single-shelter tree pairs, single-robot shelter distances
    for any remaining uncovered components, and directional edge count bounds
    when three or more single-shelter trees are present.

    Args:
        unique: Deduplicated single-robot components.

    Returns:
        Tuple ``(pair_tables, scs_oracles, uncovered, tree_dirs)``.
    """
    count = len(unique)
    revs: dict[int, _ReverseTrans] = {}
    trees: dict[int, _TreeInfo] = {}
    pair_tables: list[tuple[int, int, _PairTable]] = []
    scs_oracles: list[tuple[int, int, _TreeScsOracle]] = []
    covered = [False] * count

    for i in range(count):
        ci = unique[i]
        tree_i = ci.is_tree and len(ci.shelters) == 1
        for j in range(i + 1, count):
            cj = unique[j]
            tree_j = cj.is_tree and len(cj.shelters) == 1
            both_trees = tree_i and tree_j
            limit = _TREE_PAIR_BFS_LIMIT if both_trees else _GENERAL_PAIR_BFS_LIMIT
            if ci.size * cj.size <= limit:
                if i not in revs:
                    revs[i] = _build_reverse_transitions(ci)
                if j not in revs:
                    revs[j] = _build_reverse_transitions(cj)
                table = _pairwise_broadcast_distances(ci, revs[i], cj, revs[j])
                pair_tables.append((i, j, table))
                covered[i] = covered[j] = True
            elif both_trees:
                if i not in trees:
                    trees[i] = _build_tree_info(ci)
                if j not in trees:
                    trees[j] = _build_tree_info(cj)
                oracle = _TreeScsOracle(ci, trees[i], cj, trees[j])
                scs_oracles.append((i, j, oracle))
                covered[i] = covered[j] = True

    uncovered = tuple(
        (i, _distances_to_shelters(unique[i])) for i in range(count) if not covered[i]
    )

    tree_dirs: tuple[tuple[int, tuple[tuple[int, int, int, int], ...]], ...] = ()
    if count >= 3:
        td_list: list[tuple[int, tuple[tuple[int, int, int, int], ...]]] = []
        for i, comp in enumerate(unique):
            if comp.is_tree and len(comp.shelters) == 1:
                if i not in trees:
                    trees[i] = _build_tree_info(comp)
                td_list.append((i, trees[i].dir_counts))
        if len(td_list) >= 3:
            tree_dirs = tuple(td_list)

    return tuple(pair_tables), tuple(scs_oracles), uncovered, tree_dirs


def _min_broadcast_isolated(components: list[_Component]) -> int:
    """Find minimum broadcast steps when every robot is in its own component.

    Args:
        components: Single-robot components of a region.

    Returns:
        Minimum broadcast instruction count to shelter all robots at once.

    Raises:
        ValueError: If no valid broadcast sequence exists.
    """
    unique: list[_Component] = []
    seen: set[tuple[int, tuple[tuple[int, ...], ...], int, tuple[int, ...]]] = set()
    for comp in components:
        key = (comp.size, comp.trans, comp.robots[0], comp.shelters)
        if key not in seen:
            seen.add(key)
            unique.append(comp)

    count = len(unique)
    if count == 0:
        return 0
    if count == 1:
        ans = _distances_to_shelters(unique[0])[unique[0].robots[0]]
        if ans >= _INF:
            raise ValueError("No valid broadcast sequence reaches a shelter.")
        return ans

    pair_tables, scs_oracles, uncovered, tree_dirs = _build_isolated_heuristics(unique)

    if count == 2 and pair_tables:
        ans = pair_tables[0][2][unique[0].robots[0]][unique[1].robots[0]]
        if ans >= _INF:
            raise ValueError("No valid broadcast sequence reaches all shelters.")
        return ans

    if count == 2 and scs_oracles:
        c0, c1 = unique[0], unique[1]
        tr0_0, tr0_1, tr0_2, tr0_3 = c0.trans
        tr1_0, tr1_1, tr1_2, tr1_3 = c1.trans
        scs = scs_oracles[0][2].scs
        goal_pair = (c0.shelters[0], c1.shelters[0])

        def pair_neighbors(state: tuple[int, int]) -> tuple[tuple[int, int], ...]:
            u, v = state
            return (
                (tr0_0[u], tr1_0[v]),
                (tr0_1[u], tr1_1[v]),
                (tr0_2[u], tr1_2[v]),
                (tr0_3[u], tr1_3[v]),
            )

        return _dial_astar(
            start=(c0.robots[0], c1.robots[0]),
            is_goal=goal_pair.__eq__,
            neighbors=pair_neighbors,
            heuristic=lambda state: scs(state[0], state[1]),
            error_message="No valid broadcast sequence reaches all shelters.",
        )

    scs_fns = tuple((i, j, oracle.scs) for i, j, oracle in scs_oracles)
    trans_by_dir = tuple(tuple(c.trans[d] for c in unique) for d in range(4))
    goals_sets = tuple(frozenset(c.shelters) for c in unique)
    single_goal = (
        tuple(c.shelters[0] for c in unique)
        if all(len(c.shelters) == 1 for c in unique)
        else None
    )
    _getitem = operator.getitem
    _map = map

    def heuristic(state: tuple[int, ...]) -> int:
        bound = 0
        for i, j, table in pair_tables:
            bound = max(bound, table[state[i]][state[j]])
        if bound >= _INF:
            return _INF
        for i, j, scs_fn in scs_fns:
            bound = max(bound, scs_fn(state[i], state[j]))
        for i, dists in uncovered:
            bound = max(bound, dists[state[i]])
        if bound >= _INF:
            return _INF
        if tree_dirs:
            m0 = m1 = m2 = m3 = 0
            for i, counts in tree_dirs:
                c0, c1, c2, c3 = counts[state[i]]
                m0 = max(m0, c0)
                m1 = max(m1, c1)
                m2 = max(m2, c2)
                m3 = max(m3, c3)
            bound = max(bound, m0 + m1 + m2 + m3)
        return bound

    def neighbors(state: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
        return tuple(tuple(_map(_getitem, td, state)) for td in trans_by_dir)

    is_goal: Callable[[tuple[int, ...]], bool] = (
        single_goal.__eq__
        if single_goal is not None
        else lambda state: all(state[i] in goals_sets[i] for i in range(count))
    )

    return _dial_astar(
        start=tuple(c.robots[0] for c in unique),
        is_goal=is_goal,
        neighbors=neighbors,
        heuristic=heuristic,
        error_message="No valid broadcast sequence reaches all shelters.",
    )


def _step_component_broadcast(
    positions: tuple[int, ...],
    comp: _Component,
    dir_idx: int,
) -> tuple[int, ...]:
    """Advance all robots in one component under a single broadcast direction.

    Orders robots from front to back along ``dir_idx`` using flat grid cell
    indices (ascending for U/L, descending for D/R) so adjacent robot chains
    advance together unless blocked by a wall or stationary robot.

    Args:
        positions: Current local node IDs of robots in the component.
        comp: Component transition and grid-cell metadata.
        dir_idx: Direction index in ``0..3`` (U, D, L, R).

    Returns:
        Sorted tuple of robot node IDs after applying the move.
    """
    cells = comp.cells
    td = comp.trans[dir_idx]
    ordered = sorted(positions, key=cells.__getitem__, reverse=dir_idx in (1, 3))
    occupied: set[int] = set()
    moved: list[int] = []
    for u in ordered:
        nxt = td[u]
        target = nxt if nxt not in occupied else u
        occupied.add(target)
        moved.append(target)
    return tuple(sorted(moved))


def _min_broadcast_general(components: list[_Component]) -> int:
    """Find minimum broadcast steps when a component has multiple robots."""
    shelters_list = tuple(frozenset(comp.shelters) for comp in components)
    dist_maps = tuple(_distances_to_shelters(comp) for comp in components)
    start = tuple(tuple(sorted(comp.robots)) for comp in components)

    def heuristic(state: tuple[tuple[int, ...], ...]) -> int:
        bound = 0
        for comp_state, dists in zip(state, dist_maps):
            for u in comp_state:
                bound = max(bound, dists[u])
        return bound

    def neighbors(
        state: tuple[tuple[int, ...], ...],
    ) -> list[tuple[tuple[int, ...], ...]]:
        return [
            tuple(
                _step_component_broadcast(comp_state, comp, dir_idx)
                for comp_state, comp in zip(state, components)
            )
            for dir_idx in range(4)
        ]

    return _dial_astar(
        start=start,
        is_goal=lambda state: all(
            all(u in shelters for u in comp_state)
            for comp_state, shelters in zip(state, shelters_list)
        ),
        neighbors=neighbors,
        heuristic=heuristic,
        error_message="No valid broadcast sequence reaches all shelters.",
    )


def _min_broadcast_region_steps(grid: list[str]) -> int:
    """Compute minimum broadcast instructions to shelter a region's robots."""
    components = _extract_components(grid)
    if not components:
        return 0

    for comp in components:
        if len(comp.shelters) < len(comp.robots):
            raise ValueError("Component has fewer shelters than robots.")

    if all(len(comp.robots) == 1 for comp in components):
        return _min_broadcast_isolated(components)

    return _min_broadcast_general(components)


def part_two(text: str) -> int:
    """Solve Day 10 Part 2.

    Args:
        text: Puzzle input containing regions separated by blank lines.

    Returns:
        Product of the minimum broadcast instructions required for each region.
    """
    return math.prod(_min_broadcast_region_steps(grid) for grid in _parse_regions(text))


if __name__ == "__main__":
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
