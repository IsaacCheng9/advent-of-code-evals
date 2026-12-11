"""Advent of Code 2026 Day 10: Icy Expanse."""

import math
from collections import deque
from pathlib import Path
from typing import NamedTuple

_DIRECTIONS: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
_INF = 10**9
_SMALL_PAIR_STATES = 2_000
_MAX_PAIR_STATES = 200_000


class _Component(NamedTuple):
    """Transition graph for one connected walkable region with robots."""

    size: int
    robots: tuple[int, ...]
    goals: frozenset[int]
    next_state: tuple[list[int], ...]
    prev_states: tuple[list[list[int]], ...]


class _TreeView(NamedTuple):
    """Rooted tree metadata pointing each cell toward a unique shelter."""

    goal: int
    parent: list[int]
    edge_dir: list[int]
    depth: list[int]


class _PairHeuristic(NamedTuple):
    """Pairwise broadcast lower bound backed by a flat or lazy SCS table."""

    i: int
    j: int
    nb: int
    table: list[int]
    scs: _TreeSCS | None


class _TreeSCS:
    """Lazy Shortest Common Supersequence lower bound for two tree robots.

    In a tree with a single shelter, every walk from cell u to the shelter must
    traverse the unique simple path u -> goal in order, so its direction string
    is a subsequence of any valid broadcast sequence. The Shortest Common
    Supersequence length of two robots' tree paths is therefore an admissible
    and consistent A* heuristic.
    """

    __slots__ = ("cache", "ea", "eb", "nb", "pam", "pb")

    def __init__(
        self,
        tree_a: _TreeView,
        tree_b: _TreeView,
        na: int,
        nb: int,
    ) -> None:
        cache = [-1] * (na * nb)
        base_ga = tree_a.goal * nb
        db = tree_b.depth
        for v in range(nb):
            cache[base_ga + v] = db[v]
        da = tree_a.depth
        gb = tree_b.goal
        for u in range(na):
            cache[u * nb + gb] = da[u]

        self.nb = nb
        self.pam = [p * nb if p != -1 else -1 for p in tree_a.parent]
        self.ea = tree_a.edge_dir
        self.pb = tree_b.parent
        self.eb = tree_b.edge_dir
        self.cache = cache

    def get(self, u: int, v: int) -> int:
        """Compute and cache SCS length for cell pair (u, v) iteratively."""
        nb = self.nb
        cache = self.cache
        key = u * nb + v
        val = cache[key]
        if val != -1:
            return val

        pam = self.pam
        ea = self.ea
        pb = self.pb
        eb = self.eb
        stack = [key]
        while stack:
            curr = stack[-1]
            if cache[curr] != -1:
                stack.pop()
                continue
            cu = curr // nb
            cv = curr - cu * nb
            if ea[cu] == eb[cv]:
                parent_key = pam[cu] + pb[cv]
                parent_val = cache[parent_key]
                if parent_val != -1:
                    cache[curr] = 1 + parent_val
                    stack.pop()
                else:
                    stack.append(parent_key)
            else:
                k1 = pam[cu] + cv
                k2 = curr - cv + pb[cv]
                v1 = cache[k1]
                v2 = cache[k2]
                if v1 != -1 and v2 != -1:
                    cache[curr] = 1 + min(v1, v2)
                    stack.pop()
                else:
                    if v1 == -1:
                        stack.append(k1)
                    if v2 == -1:
                        stack.append(k2)
        return cache[key]


def _parse_regions(text: str) -> list[list[str]]:
    """Split puzzle text into blank-line-separated region grids."""
    regions: list[list[str]] = []
    current: list[str] = []
    for line in text.splitlines():
        if stripped := line.strip():
            current.append(stripped)
        elif current:
            regions.append(current)
            current = []
    if current:
        regions.append(current)
    return regions


def _flood_component(
    grid: list[str],
    cell_id: list[list[int]],
    start_r: int,
    start_c: int,
) -> tuple[list[tuple[int, int]], list[int], list[int]]:
    """Flood-fill one walkable component and assign local cell ids."""
    rows = len(grid)
    cols = len(grid[0])
    cells: list[tuple[int, int]] = [(start_r, start_c)]
    cell_id[start_r][start_c] = 0
    robots: list[int] = []
    goals: list[int] = []
    head = 0

    while head < len(cells):
        cr, cc = cells[head]
        ch = grid[cr][cc]
        if ch == "@":
            robots.append(head)
        elif ch == "S":
            goals.append(head)
        head += 1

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

    return cells, robots, goals


def _build_transitions(
    grid: list[str],
    cell_id: list[list[int]],
    cells: list[tuple[int, int]],
) -> tuple[tuple[list[int], ...], tuple[list[list[int]], ...]]:
    """Build forward and reverse step transition tables for one component."""
    rows = len(grid)
    cols = len(grid[0])
    size = len(cells)
    next_state = tuple([0] * size for _ in _DIRECTIONS)
    prev_states = tuple([[] for _ in range(size)] for _ in _DIRECTIONS)

    for idx, (cr, cc) in enumerate(cells):
        for d_idx, (dr, dc) in enumerate(_DIRECTIONS):
            nr = cr + dr
            nc = cc + dc
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#":
                target = cell_id[nr][nc]
            else:
                target = idx
            next_state[d_idx][idx] = target
            prev_states[d_idx][target].append(idx)

    return next_state, prev_states


def _extract_components(grid: list[str]) -> list[_Component]:
    """Partition a region grid into robot-bearing connected components."""
    rows = len(grid)
    cols = len(grid[0])
    cell_id = [[-1] * cols for _ in range(rows)]
    components: list[_Component] = []

    for r in range(rows):
        row_str = grid[r]
        for c in range(cols):
            if row_str[c] == "#" or cell_id[r][c] != -1:
                continue
            cells, robots, goals = _flood_component(grid, cell_id, r, c)
            if not robots:
                continue
            next_state, prev_states = _build_transitions(grid, cell_id, cells)
            components.append(
                _Component(
                    size=len(cells),
                    robots=tuple(robots),
                    goals=frozenset(goals),
                    next_state=next_state,
                    prev_states=prev_states,
                )
            )
    return components


def _single_distances(comp: _Component) -> list[int]:
    """Compute exact shortest distances to any shelter in one component."""
    dist = [_INF] * comp.size
    queue: deque[int] = deque()
    for goal in comp.goals:
        dist[goal] = 0
        queue.append(goal)

    prev_states = comp.prev_states
    while queue:
        curr = queue.popleft()
        next_dist = dist[curr] + 1
        for prev_by_cell in prev_states:
            for prev in prev_by_cell[curr]:
                if dist[prev] == _INF:
                    dist[prev] = next_dist
                    queue.append(prev)
    return dist


def _shortest_multi_robot(comp: _Component) -> int:
    """Find minimum individual moves for multiple robots in one component.

    Robots are indistinguishable, move one cell per instruction, and may not
    simultaneously occupy the same cell.

    Args:
        comp: Connected component containing two or more robots.

    Returns:
        Fewest total instructions to place every robot on a distinct shelter.

    Raises:
        ValueError: If no valid shelter configuration is reachable.
    """
    goals = comp.goals
    init_state = tuple(sorted(comp.robots))
    if all(pos in goals for pos in init_state):
        return 0

    next_state = comp.next_state
    queue: deque[tuple[tuple[int, ...], int]] = deque([(init_state, 0)])
    visited: set[tuple[int, ...]] = {init_state}

    while queue:
        state, dist = queue.popleft()
        occupied = set(state)
        next_dist = dist + 1
        for idx, pos in enumerate(state):
            for dir_next in next_state:
                nxt = dir_next[pos]
                if nxt == pos or nxt in occupied:
                    continue
                next_cfg = tuple(sorted(state[:idx] + (nxt,) + state[idx + 1 :]))
                if next_cfg in visited:
                    continue
                if all(cell in goals for cell in next_cfg):
                    return next_dist
                visited.add(next_cfg)
                queue.append((next_cfg, next_dist))

    raise ValueError("No valid shelter assignment reachable for component")


def _solve_region_individual(grid: list[str]) -> int:
    """Compute minimum individual instructions to shelter all robots."""
    total = 0
    for comp in _extract_components(grid):
        if len(comp.robots) == 1:
            dist = _single_distances(comp)[comp.robots[0]]
            if dist >= _INF:
                raise ValueError("No shelter reachable for robot")
            total += dist
        else:
            total += _shortest_multi_robot(comp)
    return total


def _build_tree_view(comp: _Component) -> _TreeView | None:
    """Build parent/edge metadata if comp is a tree with a single shelter.

    Args:
        comp: Robot component transition graph.

    Returns:
        A _TreeView rooted at the unique shelter, or None if comp contains
        cycles or does not have exactly one shelter.
    """
    if len(comp.goals) != 1:
        return None
    non_self_edges = sum(
        1 for dir_next in comp.next_state for u, v in enumerate(dir_next) if u != v
    )
    if non_self_edges != 2 * (comp.size - 1):
        return None

    goal = next(iter(comp.goals))
    parent = [-1] * comp.size
    edge_dir = [-1] * comp.size
    depth = [-1] * comp.size
    depth[goal] = 0
    queue: deque[int] = deque([goal])
    visited = 1

    while queue:
        curr = queue.popleft()
        next_depth = depth[curr] + 1
        for d_idx, prev_by_cell in enumerate(comp.prev_states):
            for prev in prev_by_cell[curr]:
                if prev != curr and depth[prev] == -1:
                    depth[prev] = next_depth
                    parent[prev] = curr
                    edge_dir[prev] = d_idx
                    visited += 1
                    queue.append(prev)

    if visited != comp.size:
        return None
    return _TreeView(goal=goal, parent=parent, edge_dir=edge_dir, depth=depth)


def _pair_distances(comp_a: _Component, comp_b: _Component) -> list[int]:
    """Compute exact joint broadcast distances for two robot components.

    Runs reverse BFS from all shelter pairs so the flat table serves as an
    admissible and consistent A* heuristic.

    Args:
        comp_a: First robot component.
        comp_b: Second robot component.

    Returns:
        Flat list of length comp_a.size * comp_b.size indexed by
        u * comp_b.size + v, or _INF for unreachable pairs.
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

    # Pre-multiply comp_a predecessor indices by nb to avoid repeated products.
    prev_a_scaled = tuple(
        [[u * nb for u in preds] for preds in dir_preds]
        for dir_preds in comp_a.prev_states
    )
    prev_b = comp_b.prev_states

    while queue:
        curr = queue.popleft()
        va = curr // nb
        vb = curr - va * nb
        next_dist = dist[curr] + 1
        for d_idx in range(len(_DIRECTIONS)):
            pa = prev_a_scaled[d_idx][va]
            if not pa:
                continue
            pb = prev_b[d_idx][vb]
            if not pb:
                continue
            for base in pa:
                for ub in pb:
                    prev_idx = base + ub
                    if dist[prev_idx] == _INF:
                        dist[prev_idx] = next_dist
                        queue.append(prev_idx)
    return dist


def _push_bucket[T](buckets: list[list[T]], idx: int, item: T, max_f: int) -> int:
    """Append item to buckets[idx], growing buckets as needed."""
    if idx >= len(buckets):
        buckets.extend([] for _ in range(idx - len(buckets) + 64))
    buckets[idx].append(item)
    return max(max_f, idx)


def _init_pair_heuristic(
    comp_a: _Component,
    comp_b: _Component,
) -> tuple[list[int], _TreeSCS | None, int]:
    """Build a flat heuristic cache and starting lower bound for two robots."""
    na = comp_a.size
    nb = comp_b.size
    start_a = comp_a.robots[0]
    start_b = comp_b.robots[0]

    tree_a = _build_tree_view(comp_a)
    tree_b = _build_tree_view(comp_b)
    if tree_a is not None and tree_b is not None:
        scs = _TreeSCS(tree_a, tree_b, na, nb)
        return scs.cache, scs, scs.get(start_a, start_b)

    da = _single_distances(comp_a)
    db = _single_distances(comp_b)
    h_cache = [max(da[u], db[v]) for u in range(na) for v in range(nb)]
    return h_cache, None, h_cache[start_a * nb + start_b]


def _solve_pair_broadcast(comp_a: _Component, comp_b: _Component) -> int:
    """Solve broadcast mode for a two-robot region with flat bucket A*.

    Uses exact reverse BFS directly for small state spaces, lazy tree SCS for
    larger single-shelter trees, and single-robot distances otherwise.

    Args:
        comp_a: First robot component.
        comp_b: Second robot component.

    Returns:
        Minimum broadcast moves to place both robots in shelters.

    Raises:
        ValueError: If no broadcast sequence shelters both robots.
    """
    na = comp_a.size
    nb = comp_b.size
    start_state = comp_a.robots[0] * nb + comp_b.robots[0]

    if na * nb <= _SMALL_PAIR_STATES:
        dist = _pair_distances(comp_a, comp_b)[start_state]
        if dist >= _INF:
            raise ValueError("No broadcast sequence shelters all robots")
        return dist

    h_cache, scs, h0 = _init_pair_heuristic(comp_a, comp_b)
    if h0 >= _INF:
        raise ValueError("No broadcast sequence shelters all robots")

    get_scs = scs.get if scs is not None else None
    g_score = [_INF] * (na * nb)
    g_score[start_state] = 0
    buckets: list[list[int]] = [[] for _ in range(h0 + 128)]
    buckets[h0].append(start_state)
    dir_trans = tuple(
        (
            comp_a.next_state[d],
            comp_b.next_state[d],
            [u * nb for u in comp_a.next_state[d]],
        )
        for d in range(len(_DIRECTIONS))
    )
    goals_a = comp_a.goals
    goals_b = comp_b.goals

    f = h0
    max_f = h0
    while f <= max_f:
        bucket = buckets[f]
        while bucket:
            state = bucket.pop()
            g = g_score[state]
            h = h_cache[state]
            if g + h != f:
                continue
            u = state // nb
            v = state - u * nb
            if h == 0 and u in goals_a and v in goals_b:
                return g
            next_g = g + 1
            for next_a, next_b, next_a_scaled in dir_trans:
                nv = next_b[v]
                next_state = next_a_scaled[u] + nv
                if next_g >= g_score[next_state]:
                    continue
                hv = h_cache[next_state]
                if hv == -1 and get_scs is not None:
                    hv = get_scs(next_a[u], nv)
                if hv < _INF:
                    g_score[next_state] = next_g
                    max_f = _push_bucket(buckets, next_g + hv, next_state, max_f)
        f += 1

    raise ValueError("No broadcast sequence shelters all robots")


def _build_multi_heuristics(
    comps: list[_Component],
    starts: tuple[int, ...],
) -> tuple[list[_PairHeuristic], list[tuple[int, list[int]]], int]:
    """Construct pairwise and fallback single-robot heuristics for N robots.

    Selects exact reverse-BFS tables for small pairs, lazy tree SCS for larger
    single-shelter trees, exact tables for moderate non-tree pairs, and
    single-robot distances for any remaining robots. Pairs are sorted by
    descending initial lower bound to trigger early cutoffs during lazy A*.
    """
    count = len(comps)
    trees = [_build_tree_view(comp) for comp in comps]
    ranked_pairs: list[tuple[int, _PairHeuristic]] = []
    covered: set[int] = set()

    for i in range(count):
        for j in range(i + 1, count):
            ci = comps[i]
            cj = comps[j]
            product = ci.size * cj.size
            if product <= _SMALL_PAIR_STATES:
                table = _pair_distances(ci, cj)
                h_init = table[starts[i] * cj.size + starts[j]]
                term = _PairHeuristic(i, j, cj.size, table, None)
            elif trees[i] is not None and trees[j] is not None:
                ti = trees[i]
                tj = trees[j]
                assert ti is not None and tj is not None
                scs = _TreeSCS(ti, tj, ci.size, cj.size)
                h_init = scs.get(starts[i], starts[j])
                term = _PairHeuristic(i, j, cj.size, scs.cache, scs)
            elif product <= _MAX_PAIR_STATES:
                table = _pair_distances(ci, cj)
                h_init = table[starts[i] * cj.size + starts[j]]
                term = _PairHeuristic(i, j, cj.size, table, None)
            else:
                continue
            ranked_pairs.append((h_init, term))
            covered.add(i)
            covered.add(j)

    ranked_pairs.sort(key=lambda entry: entry[0], reverse=True)
    pair_terms = [term for _, term in ranked_pairs]
    single_terms = [
        (i, _single_distances(comps[i])) for i in range(count) if i not in covered
    ]

    h0 = ranked_pairs[0][0] if ranked_pairs else 0
    for i, table in single_terms:
        h0 = max(h0, table[starts[i]])
    return pair_terms, single_terms, h0


def _scan_pairs(
    pair_terms: list[_PairHeuristic],
    state: tuple[int, ...],
    g: int,
    f: int,
    start_idx: int,
) -> tuple[int, int]:
    """Check pair heuristics from start_idx, stopping at the first exceeding f.

    Returns:
        (dest_f, next_cursor), where dest_f is _INF if unreachable, > f if a
        pair deferred this state to a later bucket, or f if all pairs passed.
    """
    for idx in range(start_idx, len(pair_terms)):
        term = pair_terms[idx]
        u = state[term.i]
        v = state[term.j]
        hv = term.table[u * term.nb + v]
        if hv == -1 and term.scs is not None:
            hv = term.scs.get(u, v)
        if hv >= _INF:
            return _INF, idx
        nf = g + hv
        if nf > f:
            return nf, idx + 1
    return f, len(pair_terms)


def _evaluate_neighbor(
    pair_terms: list[_PairHeuristic],
    single_terms: list[tuple[int, list[int]]],
    state: tuple[int, ...],
    g: int,
    f: int,
) -> tuple[int, int]:
    """Compute initial bucket and pair cursor for a generated state."""
    dest_f = f
    for i, table in single_terms:
        hv = table[state[i]]
        if hv >= _INF:
            return _INF, 0
        dest_f = max(dest_f, g + hv)
    if dest_f > f:
        return dest_f, 0
    return _scan_pairs(pair_terms, state, g, f, 0)


def _solve_multi_broadcast(comps: list[_Component]) -> int:
    """Solve broadcast mode for three or more robots via lazy bucket A*.

    Because the combined heuristic is consistent, every generated state has
    true f' >= current f. Stopping pair evaluation at the first pair exceeding
    f and deferring remaining pairs until bucket f' is popped preserves exact
    optimality while skipping unnecessary lookups.

    Args:
        comps: Three or more isolated single-robot components.

    Returns:
        Minimum broadcast moves to place all robots in shelters.

    Raises:
        ValueError: If no broadcast sequence shelters all robots.
    """
    count = len(comps)
    starts = tuple(comp.robots[0] for comp in comps)
    goal_sets = tuple(comp.goals for comp in comps)
    pair_terms, single_terms, h0 = _build_multi_heuristics(comps, starts)
    if h0 >= _INF:
        raise ValueError("No broadcast sequence shelters all robots")

    trans_by_dir = tuple(
        tuple(comp.next_state[d] for comp in comps) for d in range(len(_DIRECTIONS))
    )
    n_pairs = len(pair_terms)
    getitem = list.__getitem__

    g_score: dict[tuple[int, ...], int] = {starts: 0}
    buckets: list[list[tuple[int, int, tuple[int, ...]]]] = [
        [] for _ in range(h0 + 128)
    ]
    buckets[h0].append((0, n_pairs, starts))

    f = h0
    max_f = h0
    while f <= max_f:
        bucket = buckets[f]
        while bucket:
            g, cursor, state = bucket.pop()
            if g > g_score[state]:
                continue

            if cursor < n_pairs:
                dest_f, next_cursor = _scan_pairs(pair_terms, state, g, f, cursor)
                if dest_f > f:
                    if dest_f < _INF:
                        max_f = _push_bucket(
                            buckets, dest_f, (g, next_cursor, state), max_f
                        )
                    continue

            if all(state[i] in goal_sets[i] for i in range(count)):
                return g

            next_g = g + 1
            for dir_tables in trans_by_dir:
                next_state = tuple(map(getitem, dir_tables, state, strict=True))
                if next_g >= g_score.get(next_state, _INF):
                    continue
                dest_f, next_cursor = _evaluate_neighbor(
                    pair_terms, single_terms, next_state, next_g, f
                )
                if dest_f < _INF:
                    g_score[next_state] = next_g
                    max_f = _push_bucket(
                        buckets, dest_f, (next_g, next_cursor, next_state), max_f
                    )
        f += 1

    raise ValueError("No broadcast sequence shelters all robots")


def _solve_region_broadcast(grid: list[str]) -> int:
    """Compute minimum broadcast instructions to shelter all robots.

    Args:
        grid: Rectangular region grid.

    Returns:
        Minimum broadcast move count for the region.

    Raises:
        ValueError: If a component has multiple robots, lacks a shelter, or
            cannot be sheltered simultaneously.
    """
    comps = _extract_components(grid)
    for comp in comps:
        if len(comp.robots) != 1:
            raise ValueError(
                "Broadcast solver expects one robot per connected component"
            )
        if not comp.goals:
            raise ValueError("Robot component has no reachable shelter")

    match comps:
        case []:
            return 0
        case [only]:
            dist = _single_distances(only)[only.robots[0]]
            if dist >= _INF:
                raise ValueError("No shelter reachable for robot")
            return dist
        case [first, second]:
            return _solve_pair_broadcast(first, second)
        case _:
            return _solve_multi_broadcast(comps)


def part_one(text: str) -> int:
    """Solve Advent of Code 2026 Day 10 Part 1.

    Args:
        text: Full puzzle input text.

    Returns:
        Product of minimum individual instruction counts across all regions.
    """
    return math.prod(
        _solve_region_individual(region) for region in _parse_regions(text)
    )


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
