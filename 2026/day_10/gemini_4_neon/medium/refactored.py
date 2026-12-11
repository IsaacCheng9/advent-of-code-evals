"""Advent of Code 2026 Day 10: Icy Expanse."""

from array import array
from collections import deque
from dataclasses import dataclass
from math import prod
from pathlib import Path

type Coord = tuple[int, int]
type TransByDir = tuple[tuple[int, ...], ...]

# Order pairs opposite directions via XOR 1: U(0)<->D(1), L(2)<->R(3).
DIRECTIONS: tuple[Coord, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
_INF = 10**9
_MAX_PDB3_STATES = 6_000
_MAX_FLAT_PAIR_STATES = 2_000_000
_UNVISITED_U16 = 0xFFFF


@dataclass(frozen=True, slots=True)
class _Component:
    """Connected walkable component with precomputed directional transitions."""

    n_cells: int
    trans_by_dir: TransByDir
    robots: tuple[int, ...]
    shelters: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class _Spine:
    """Tree spine from robot start to shelter with off-spine distances."""

    dirs: tuple[int, ...]
    spine_idx: tuple[int, ...]
    off_dist: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class _ScsPair:
    """Pairwise shortest-common-supersequence heuristic data for two trees."""

    robot_a: int
    robot_b: int
    idx_a: tuple[int, ...]
    idx_b: tuple[int, ...]
    off_a: tuple[int, ...]
    off_b: tuple[int, ...]
    scs: list[list[int]]


@dataclass(frozen=True, slots=True)
class _PatternDb3:
    """Exact broadcast distance lookup table for a triple of robots."""

    r0: int
    r1: int
    r2: int
    dist: list[int]
    stride0: int
    stride1: int


def _parse_regions(text: str) -> list[list[str]]:
    """Split puzzle input into non-empty region grids."""
    regions: list[list[str]] = []
    for block in text.strip().split("\n\n"):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if lines:
            regions.append(lines)
    return regions


def _extract_components(grid: list[str]) -> list[_Component]:
    """Extract connected walkable components that contain at least one robot."""
    rows, cols = len(grid), len(grid[0])
    visited: set[Coord] = set()
    components: list[_Component] = []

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
                ch = grid[cr][cc]
                if ch == "@":
                    robots.append(cell_idx)
                elif ch == "S":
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

            pos_to_idx = {pos: idx for idx, pos in enumerate(cells)}
            trans_by_dir: TransByDir = tuple(
                tuple(
                    pos_to_idx.get((cr + dr, cc + dc), idx)
                    for idx, (cr, cc) in enumerate(cells)
                )
                for dr, dc in DIRECTIONS
            )
            components.append(
                _Component(
                    n_cells=len(cells),
                    trans_by_dir=trans_by_dir,
                    robots=tuple(robots),
                    shelters=tuple(shelters),
                )
            )

    return components


def _bfs_distances(trans_by_dir: TransByDir, goal: int) -> list[int]:
    """Compute shortest-path distances from every cell to a goal cell."""
    n_cells = len(trans_by_dir[0])
    dist = [_INF] * n_cells
    dist[goal] = 0
    queue: deque[int] = deque([goal])
    while queue:
        u = queue.popleft()
        next_dist = dist[u] + 1
        for td in trans_by_dir:
            v = td[u]
            if dist[v] == _INF:
                dist[v] = next_dist
                queue.append(v)
    return dist


def _shortest_path_multi(comp: _Component) -> int:
    """Compute minimum total moves for multiple robots in one component."""
    shelters = set(comp.shelters)
    init_state = tuple(sorted(comp.robots))
    queue: deque[tuple[tuple[int, ...], int]] = deque([(init_state, 0)])
    visited: set[tuple[int, ...]] = {init_state}

    while queue:
        state, dist = queue.popleft()
        if all(pos in shelters for pos in state):
            return dist
        occupied = set(state)
        for idx, pos in enumerate(state):
            for td in comp.trans_by_dir:
                nxt = td[pos]
                if nxt != pos and nxt not in occupied:
                    new_state = tuple(sorted(state[:idx] + (nxt,) + state[idx + 1 :]))
                    if new_state not in visited:
                        visited.add(new_state)
                        queue.append((new_state, dist + 1))

    raise ValueError("Unable to move all robots into shelters")


def _min_region_instructions(grid: list[str]) -> int:
    """Find minimum instructions to move every robot in a region to a shelter."""
    total = 0
    for comp in _extract_components(grid):
        if len(comp.robots) == 1 and len(comp.shelters) == 1:
            dist = _bfs_distances(comp.trans_by_dir, comp.shelters[0])[comp.robots[0]]
            if dist == _INF:
                raise ValueError("No path from robot to shelter")
            total += dist
        else:
            total += _shortest_path_multi(comp)
    return total


def part_one(text: str) -> int:
    """Return the product of minimum instructions across all regions.

    Args:
        text: Puzzle input containing regions separated by blank lines.

    Returns:
        Product of minimum instruction counts for all regions.
    """
    return prod(_min_region_instructions(reg) for reg in _parse_regions(text))


def _build_spine(comp: _Component) -> _Spine | None:
    """Extract the start-to-goal spine if the component is a tree.

    In a tree, every broadcast sequence reaching the shelter must contain the
    unique start-to-goal direction sequence as a subsequence.
    """
    n_cells = comp.n_cells
    directed_edges = sum(
        1 for td in comp.trans_by_dir for u, v in enumerate(td) if v != u
    )
    if directed_edges != 2 * (n_cells - 1):
        return None

    start = comp.robots[0]
    goal = comp.shelters[0]
    parent = [-1] * n_cells
    parent_dir = [-1] * n_cells
    parent[goal] = goal
    queue: deque[int] = deque([goal])
    while queue:
        u = queue.popleft()
        for d, td in enumerate(comp.trans_by_dir):
            v = td[u]
            if v != u and parent[v] == -1:
                parent[v] = u
                parent_dir[v] = d ^ 1
                queue.append(v)

    spine_nodes: list[int] = []
    spine_dirs: list[int] = []
    cur = start
    while cur != goal:
        spine_nodes.append(cur)
        spine_dirs.append(parent_dir[cur])
        cur = parent[cur]
    spine_nodes.append(goal)

    spine_idx = [-1] * n_cells
    off_dist = [-1] * n_cells
    bfs: deque[int] = deque()
    for i, node in enumerate(spine_nodes):
        spine_idx[node] = i
        off_dist[node] = 0
        bfs.append(node)

    while bfs:
        u = bfs.popleft()
        si = spine_idx[u]
        od = off_dist[u] + 1
        for td in comp.trans_by_dir:
            v = td[u]
            if spine_idx[v] == -1:
                spine_idx[v] = si
                off_dist[v] = od
                bfs.append(v)

    return _Spine(
        dirs=tuple(spine_dirs),
        spine_idx=tuple(spine_idx),
        off_dist=tuple(off_dist),
    )


def _build_scs_table(seq_a: tuple[int, ...], seq_b: tuple[int, ...]) -> list[list[int]]:
    """Build suffix shortest-common-supersequence DP table for two sequences."""
    len_a, len_b = len(seq_a), len(seq_b)
    scs = [[0] * (len_b + 1) for _ in range(len_a + 1)]
    scs[len_a] = list(range(len_b, -1, -1))
    for i in range(len_a - 1, -1, -1):
        row = scs[i]
        nxt_row = scs[i + 1]
        row[len_b] = len_a - i
        ca = seq_a[i]
        for j in range(len_b - 1, -1, -1):
            if ca == seq_b[j]:
                row[j] = 1 + nxt_row[j + 1]
            else:
                row[j] = 1 + min(nxt_row[j], row[j + 1])
    return scs


def _reverse_transitions(comp: _Component) -> list[list[list[int]]]:
    """Build reverse adjacency lists rev[u][d] of predecessors under dir d."""
    rev: list[list[list[int]]] = [[[] for _ in range(4)] for _ in range(comp.n_cells)]
    for d, td in enumerate(comp.trans_by_dir):
        for u, v in enumerate(td):
            rev[v][d].append(u)
    return rev


def _build_pdb3(components: list[_Component], r0: int, r1: int, r2: int) -> _PatternDb3:
    """Compute exact backward broadcast distances for three robots."""
    c0, c1, c2 = components[r0], components[r1], components[r2]
    stride1 = c2.n_cells
    stride0 = c1.n_cells * stride1
    rev0 = _reverse_transitions(c0)
    rev1 = _reverse_transitions(c1)
    rev2 = _reverse_transitions(c2)

    g0, g1, g2 = c0.shelters[0], c1.shelters[0], c2.shelters[0]
    goal_idx = g0 * stride0 + g1 * stride1 + g2
    dist = [_INF] * (c0.n_cells * stride0)
    dist[goal_idx] = 0

    frontier: list[tuple[int, int, int]] = [(g0, g1, g2)]
    step = 0
    while frontier:
        step += 1
        next_frontier: list[tuple[int, int, int]] = []
        for u0, u1, u2 in frontier:
            r0_u = rev0[u0]
            r1_u = rev1[u1]
            r2_u = rev2[u2]
            for d in range(4):
                p0 = r0_u[d]
                if not p0:
                    continue
                p1 = r1_u[d]
                if not p1:
                    continue
                p2 = r2_u[d]
                if not p2:
                    continue
                for v0 in p0:
                    base0 = v0 * stride0
                    for v1 in p1:
                        base1 = base0 + v1 * stride1
                        for v2 in p2:
                            idx = base1 + v2
                            if dist[idx] == _INF:
                                dist[idx] = step
                                next_frontier.append((v0, v1, v2))
        frontier = next_frontier

    return _PatternDb3(r0=r0, r1=r1, r2=r2, dist=dist, stride0=stride0, stride1=stride1)


def _search_pair_flat(
    c0: _Component,
    c1: _Component,
    d0: list[int],
    d1: list[int],
    scs_pair: _ScsPair | None,
) -> int:
    """Run bucketed A* with flat 16-bit distance storage for two robots."""
    t0_d = c0.trans_by_dir
    t1_d = c1.trans_by_dir
    shift = c1.n_cells.bit_length()
    mask = (1 << shift) - 1

    s0, s1 = c0.robots[0], c1.robots[0]
    g0, g1 = c0.shelters[0], c1.shelters[0]
    start = (s0 << shift) | s1
    goal = (g0 << shift) | g1

    if scs_pair is not None:
        idx0, idx1 = scs_pair.idx_a, scs_pair.idx_b
        off0, off1 = scs_pair.off_a, scs_pair.off_b
        scs = scs_pair.scs

        def heuristic(u: int, v: int) -> int:
            scs_lb = min(off0[u], off1[v]) + scs[idx0[u]][idx1[v]]
            return max(d0[u], d1[v], scs_lb)
    else:

        def heuristic(u: int, v: int) -> int:
            return max(d0[u], d1[v])

    h0 = heuristic(s0, s1)
    buckets: list[list[tuple[int, int]]] = [[] for _ in range(h0 + 32)]
    buckets[h0].append((start, 0))
    best_g = array("H", [_UNVISITED_U16]) * (c0.n_cells << shift)
    best_g[start] = 0
    f = h0
    max_f = h0

    while f <= max_f:
        bucket = buckets[f]
        while bucket:
            state, g = bucket.pop()
            if state == goal:
                return f
            if g > best_g[state]:
                continue
            u = state >> shift
            v = state & mask
            ng = g + 1
            for d in range(4):
                nu, nv = t0_d[d][u], t1_d[d][v]
                ns = (nu << shift) | nv
                if ng < best_g[ns]:
                    best_g[ns] = ng
                    nf = ng + heuristic(nu, nv)
                    if nf >= len(buckets):
                        buckets.extend([] for _ in range(nf - len(buckets) + 32))
                    buckets[nf].append((ns, ng))
                    max_f = max(max_f, nf)
        f += 1

    raise ValueError("Unable to move all robots into shelters via broadcast")


def _search_general(
    components: list[_Component],
    single_dists: list[list[int]],
    pdb3s: list[_PatternDb3],
    scs_pairs: list[_ScsPair],
) -> int:
    """Run bucketed A* for an arbitrary number of robot components."""
    k = len(components)
    start = tuple(c.robots[0] for c in components)
    goal = tuple(c.shelters[0] for c in components)
    trans_d = [[c.trans_by_dir[d] for c in components] for d in range(4)]

    def heuristic(state: tuple[int, ...]) -> int:
        best = 0
        for i in range(k):
            v = single_dists[i][state[i]]
            best = max(best, v)
        for pdb in pdb3s:
            val = pdb.dist[
                state[pdb.r0] * pdb.stride0
                + state[pdb.r1] * pdb.stride1
                + state[pdb.r2]
            ]
            best = max(best, val)
        for pair in scs_pairs:
            ua, ub = state[pair.robot_a], state[pair.robot_b]
            val = (
                min(pair.off_a[ua], pair.off_b[ub])
                + pair.scs[pair.idx_a[ua]][pair.idx_b[ub]]
            )
            best = max(best, val)
        return best

    h0 = heuristic(start)
    if h0 >= _INF:
        raise ValueError("Unable to move all robots into shelters via broadcast")

    buckets: list[list[tuple[tuple[int, ...], int]]] = [[] for _ in range(h0 + 32)]
    buckets[h0].append((start, 0))
    best_g: dict[tuple[int, ...], int] = {start: 0}
    f = h0
    max_f = h0

    while f <= max_f:
        bucket = buckets[f]
        while bucket:
            state, g = bucket.pop()
            if state == goal:
                return f
            if g > best_g[state]:
                continue
            ng = g + 1
            for d in range(4):
                td = trans_d[d]
                nxt = tuple(td[i][state[i]] for i in range(k))
                prev = best_g.get(nxt)
                if prev is None or ng < prev:
                    best_g[nxt] = ng
                    h_val = heuristic(nxt)
                    if h_val < _INF:
                        nf = ng + h_val
                        if nf >= len(buckets):
                            buckets.extend([] for _ in range(nf - len(buckets) + 32))
                        buckets[nf].append((nxt, ng))
                        max_f = max(max_f, nf)
        f += 1

    raise ValueError("Unable to move all robots into shelters via broadcast")


def _min_region_broadcast(grid: list[str]) -> int:
    """Find minimum broadcast instructions to move all robots into shelters."""
    components = _extract_components(grid)
    k = len(components)
    if k == 0:
        return 0

    for comp in components:
        if len(comp.robots) != 1 or len(comp.shelters) != 1:
            raise ValueError(
                "Broadcast solver expects one robot and one shelter per component"
            )

    single_dists = [
        _bfs_distances(comp.trans_by_dir, comp.shelters[0]) for comp in components
    ]
    if k == 1:
        dist = single_dists[0][components[0].robots[0]]
        if dist == _INF:
            raise ValueError("Unable to move all robots into shelters via broadcast")
        return dist

    # Build 3-robot exact PDBs for small components where state space fits.
    pdb3s: list[_PatternDb3] = []
    idx = 0
    while idx + 2 < k:
        prod_size = (
            components[idx].n_cells
            * components[idx + 1].n_cells
            * components[idx + 2].n_cells
        )
        if prod_size <= _MAX_PDB3_STATES:
            pdb3s.append(_build_pdb3(components, idx, idx + 1, idx + 2))
            idx += 3
        else:
            idx += 1

    # Otherwise build pairwise Spine-SCS heuristics for tree components.
    scs_pairs: list[_ScsPair] = []
    if not pdb3s:
        spines = [_build_spine(comp) for comp in components]
        for i in range(k):
            sp_i = spines[i]
            if sp_i is None:
                continue
            for j in range(i + 1, k):
                sp_j = spines[j]
                if sp_j is None:
                    continue
                scs_pairs.append(
                    _ScsPair(
                        robot_a=i,
                        robot_b=j,
                        idx_a=sp_i.spine_idx,
                        idx_b=sp_j.spine_idx,
                        off_a=sp_i.off_dist,
                        off_b=sp_j.off_dist,
                        scs=_build_scs_table(sp_i.dirs, sp_j.dirs),
                    )
                )

    if (
        k == 2
        and components[0].n_cells * components[1].n_cells <= _MAX_FLAT_PAIR_STATES
    ):
        return _search_pair_flat(
            components[0],
            components[1],
            single_dists[0],
            single_dists[1],
            scs_pairs[0] if scs_pairs else None,
        )

    return _search_general(components, single_dists, pdb3s, scs_pairs)


def part_two(text: str) -> int:
    """Return the product of minimum broadcast instructions across all regions.

    Args:
        text: Puzzle input containing regions separated by blank lines.

    Returns:
        Product of minimum broadcast instruction counts for all regions.
    """
    return prod(_min_region_broadcast(reg) for reg in _parse_regions(text))


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
