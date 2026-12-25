from collections import deque
from dataclasses import dataclass
from math import prod
from operator import getitem

# Maximum product of two robots' reachable tile counts for building an exact
# pairwise pattern database via backward BFS.
_MAX_PDB_STATES = 2_000
# Cap on active pairwise heuristics per region so per-state A* work stays small
# when a region contains many robots.
_MAX_PAIR_BOUNDS = 24

type _MoveTables = tuple[list[int], list[int], list[int], list[int]]
type _RevTables = tuple[
    list[list[int]], list[list[int]], list[list[int]], list[list[int]]
]
type _PairBound = tuple[int, int, list[list[int]], list[int]]


@dataclass(frozen=True, slots=True)
class _Region:
    moves: _MoveTables
    robots: tuple[int, ...]
    shelters: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class _RobotMaze:
    moves: _MoveTables
    rev: _RevTables
    shelters: tuple[int, ...]
    dist: list[int]
    is_tree: bool


def _parse_region(region_text: str) -> _Region:
    """Parse a region map into dense tile indices and four direction tables.

    Args:
        region_text: Multiline ASCII map for a single region.

    Returns:
        A ``_Region`` with left, right, up, and down transition tables (staying
        in place when blocked by a crystal) plus robot and shelter indices.
    """
    lines = region_text.splitlines()
    height = len(lines)
    width = max((len(row) for row in lines), default=0)
    grid = [-1] * (height * width)
    robots: list[int] = []
    shelters: list[int] = []
    tile_count = 0

    for r, row in enumerate(lines):
        base = r * width
        for c, tile in enumerate(row):
            if tile == "#":
                continue
            grid[base + c] = tile_count
            if tile == "@":
                robots.append(tile_count)
            elif tile == "S":
                shelters.append(tile_count)
            tile_count += 1

    left = list(range(tile_count))
    right = list(range(tile_count))
    up = list(range(tile_count))
    down = list(range(tile_count))
    for r, row in enumerate(lines):
        base = r * width
        for c, tile in enumerate(row):
            if tile == "#":
                continue
            u = grid[base + c]
            if c > 0 and (v := grid[base + c - 1]) >= 0:
                left[u] = v
            if c + 1 < width and (v := grid[base + c + 1]) >= 0:
                right[u] = v
            if r > 0 and (v := grid[base - width + c]) >= 0:
                up[u] = v
            if r + 1 < height and (v := grid[base + width + c]) >= 0:
                down[u] = v

    return _Region((left, right, up, down), tuple(robots), tuple(shelters))


def _bfs_distances(moves: _MoveTables, starts: tuple[int, ...]) -> list[int]:
    """Compute shortest-path distances from one or more start tiles.

    Args:
        moves: Four directional transition tables over tile indices.
        starts: Tile indices at distance zero.

    Returns:
        List mapping each tile index to its shortest distance, or -1 if
        unreachable.
    """
    m0, m1, m2, m3 = moves
    dist = [-1] * len(m0)
    queue = deque(starts)
    for start in starts:
        dist[start] = 0
    while queue:
        u = queue.popleft()
        next_dist = dist[u] + 1
        for v in (m0[u], m1[u], m2[u], m3[u]):
            if dist[v] == -1:
                dist[v] = next_dist
                queue.append(v)
    return dist


def _minimum_moves(region_text: str) -> int:
    """Find the minimum total moves to assign each robot a distinct shelter.

    Args:
        region_text: Multiline ASCII map for a single region.

    Returns:
        Minimum total individual robot instructions for the region.

    Raises:
        ValueError: If robots cannot all be assigned distinct shelters.
    """
    region = _parse_region(region_text)
    shelter_bits = {tile: 1 << idx for idx, tile in enumerate(region.shelters)}
    costs: dict[int, int] = {0: 0}

    for robot in region.robots:
        distances = _bfs_distances(region.moves, (robot,))
        # Keep only the cheapest cost for each bitmask of occupied shelters.
        # In isolated mazes each robot reaches only one shelter, so the dict
        # stays size one.
        next_costs: dict[int, int] = {}
        for shelter, bit in shelter_bits.items():
            distance = distances[shelter]
            if distance < 0:
                continue
            for used, cost in costs.items():
                if used & bit:
                    continue
                assigned = used | bit
                total = cost + distance
                if assigned not in next_costs or total < next_costs[assigned]:
                    next_costs[assigned] = total
        costs = next_costs

    if not costs:
        raise ValueError("No distinct shelter assignment reaches all robots")
    return min(costs.values())


def _extract_robot_maze(region: _Region, start: int) -> _RobotMaze:
    """Build a compact local subgraph for one robot's reachable component.

    Args:
        region: Parsed region containing global move tables and shelters.
        start: Global tile index of the robot's starting position.

    Returns:
        A ``_RobotMaze`` with ``start`` mapped to local index 0, forward and
        reverse transition tables, distances to reachable shelters, and a flag
        indicating whether the component is a single-shelter tree.
    """
    m0, m1, m2, m3 = region.moves
    local_index = {start: 0}
    order = [start]
    queue = deque([start])
    directed_edges = 0

    while queue:
        u = queue.popleft()
        for v in (m0[u], m1[u], m2[u], m3[u]):
            if v != u:
                directed_edges += 1
                if v not in local_index:
                    local_index[v] = len(order)
                    order.append(v)
                    queue.append(v)

    n = len(order)
    local_moves: _MoveTables = (
        [local_index[m0[u]] for u in order],
        [local_index[m1[u]] for u in order],
        [local_index[m2[u]] for u in order],
        [local_index[m3[u]] for u in order],
    )
    rev: _RevTables = (
        [[] for _ in range(n)],
        [[] for _ in range(n)],
        [[] for _ in range(n)],
        [[] for _ in range(n)],
    )
    for d in range(4):
        rev_d = rev[d]
        for u, v in enumerate(local_moves[d]):
            rev_d[v].append(u)

    shelter_set = set(region.shelters)
    local_shelters = tuple(local_index[u] for u in order if u in shelter_set)
    dist = _bfs_distances(local_moves, local_shelters)
    is_tree = (directed_edges // 2 == n - 1) and len(local_shelters) == 1
    return _RobotMaze(local_moves, rev, local_shelters, dist, is_tree)


def _pairwise_pdb(
    maze_a: _RobotMaze, maze_b: _RobotMaze
) -> tuple[list[list[int]], list[int]]:
    """Compute exact minimum broadcasts for a pair of robots via backward BFS.

    Args:
        maze_a: Local maze for the first robot.
        maze_b: Local maze for the second robot.

    Returns:
        Pair ``(rows, col_map)`` where ``rows[u][col_map[v]]`` gives the exact
        minimum broadcast count from ``(u, v)`` to shelters, or -1 if no
        broadcast sequence solves the pair from ``(u, v)``.
    """
    na = len(maze_a.dist)
    nb = len(maze_b.dist)
    rows = [[-1] * nb for _ in range(na)]
    queue: deque[tuple[int, int]] = deque()
    for sa in maze_a.shelters:
        for sb in maze_b.shelters:
            rows[sa][sb] = 0
            queue.append((sa, sb))

    rev_a = maze_a.rev
    rev_b = maze_b.rev
    while queue:
        ua, ub = queue.popleft()
        next_dist = rows[ua][ub] + 1
        for d in range(4):
            preds_a = rev_a[d][ua]
            preds_b = rev_b[d][ub]
            if preds_a and preds_b:
                for pa in preds_a:
                    row = rows[pa]
                    for pb in preds_b:
                        if row[pb] == -1:
                            row[pb] = next_dist
                            queue.append((pa, pb))

    return rows, list(range(nb))


def _tree_main_path(maze: _RobotMaze) -> tuple[list[int], list[int]]:
    """Extract a tree's unique start-to-shelter path and ancestor mapping.

    Args:
        maze: A single-shelter tree ``_RobotMaze``.

    Returns:
        Tuple ``(path_dirs, ancestor_index)`` where ``path_dirs`` lists the
        direction indices along the unique path from tile 0 to the shelter, and
        ``ancestor_index[u]`` gives the path index of ``u``'s closest ancestor
        on that path.
    """
    n = len(maze.dist)
    goal = maze.shelters[0]
    dist = maze.dist
    moves = maze.moves

    parent = [-1] * n
    parent_dir = [-1] * n
    for u in range(n):
        du = dist[u]
        if du == 0:
            continue
        for d in range(4):
            v = moves[d][u]
            if dist[v] == du - 1:
                parent[u] = v
                parent_dir[u] = d
                break

    path: list[int] = []
    u = 0
    while u != goal:
        path.append(u)
        u = parent[u]
    path.append(goal)

    ancestor = [-1] * n
    for idx, node in enumerate(path):
        ancestor[node] = idx
    for u in range(n):
        if ancestor[u] != -1:
            continue
        cur = u
        chain: list[int] = []
        while ancestor[cur] == -1:
            chain.append(cur)
            cur = parent[cur]
        anc_idx = ancestor[cur]
        for node in chain:
            ancestor[node] = anc_idx

    path_dirs = [parent_dir[node] for node in path[:-1]]
    return path_dirs, ancestor


def _pairwise_scs(
    dirs_a: list[int], anc_a: list[int], dirs_b: list[int], anc_b: list[int]
) -> tuple[list[list[int]], list[int]]:
    """Build a shortest common supersequence lower-bound table for two trees.

    In a tree, removing any edge on a robot's unique simple path to its shelter
    disconnects the robot from the shelter, so every valid broadcast sequence
    must contain that path's direction sequence as a subsequence. The shortest
    common supersequence of two main-path suffixes is therefore an admissible
    and consistent heuristic for any pair of states in the two trees.

    Args:
        dirs_a: Direction sequence along robot A's main path.
        anc_a: Nearest main-path ancestor index for every tile of robot A.
        dirs_b: Direction sequence along robot B's main path.
        anc_b: Nearest main-path ancestor index for every tile of robot B.

    Returns:
        Pair ``(rows, col_map)`` where ``rows[u][col_map[v]]`` is the SCS
        length of the remaining main-path suffixes from ``(u, v)``.
    """
    len_a = len(dirs_a)
    len_b = len(dirs_b)
    scs = [[0] * (len_b + 1) for _ in range(len_a + 1)]
    scs[len_a] = list(range(len_b, -1, -1))
    for i in range(len_a - 1, -1, -1):
        row = scs[i]
        next_row = scs[i + 1]
        dir_a = dirs_a[i]
        row[len_b] = len_a - i
        for j in range(len_b - 1, -1, -1):
            if dir_a == dirs_b[j]:
                row[j] = 1 + next_row[j + 1]
            else:
                row[j] = 1 + min(next_row[j], row[j + 1])

    rows_a = [scs[ai] for ai in anc_a]
    return rows_a, anc_b


def _build_pair_bounds(mazes: list[_RobotMaze]) -> list[_PairBound]:
    """Construct admissible, consistent pairwise lower bounds for A*.

    Uses exact two-robot pattern databases for small sub-mazes when there are
    more than two robots, and falls back to tree main-path SCS tables for
    larger tree mazes.

    Args:
        mazes: Local mazes for every robot in the region.

    Returns:
        List of ``(i, j, rows_a, col_b)`` lookup entries.

    Raises:
        ValueError: If an exact pairwise PDB proves no solution exists.
    """
    k = len(mazes)
    tree_paths = [_tree_main_path(m) if m.is_tree else None for m in mazes]
    pair_bounds: list[_PairBound] = []

    for i in range(k):
        maze_a = mazes[i]
        for j in range(i + 1, k):
            maze_b = mazes[j]
            if k > 2 and len(maze_a.dist) * len(maze_b.dist) <= _MAX_PDB_STATES:
                rows_a, col_b = _pairwise_pdb(maze_a, maze_b)
                if rows_a[0][col_b[0]] < 0:
                    raise ValueError("No broadcast sequence reaches all shelters")
                pair_bounds.append((i, j, rows_a, col_b))
            elif (path_a := tree_paths[i]) is not None and (
                path_b := tree_paths[j]
            ) is not None:
                rows_a, col_b = _pairwise_scs(*path_a, *path_b)
                pair_bounds.append((i, j, rows_a, col_b))

    if len(pair_bounds) > _MAX_PAIR_BOUNDS:
        pair_bounds.sort(key=lambda entry: entry[2][0][entry[3][0]], reverse=True)
        pair_bounds = pair_bounds[:_MAX_PAIR_BOUNDS]
    return pair_bounds


def _minimum_broadcasts(region_text: str) -> int:
    """Find the shortest broadcast sequence moving all robots into shelters.

    Uses bucketed A* (Dial's queue with LIFO tie-breaking) guided by the
    maximum of single-robot shelter distances and pairwise lower bounds.
    Because every component heuristic is consistent, ``f = g + h`` never
    decreases along transitions and popping from the end of bucket ``f``
    prefers deeper states (smaller ``h``).

    Args:
        region_text: Multiline ASCII map for a single region.

    Returns:
        Minimum number of broadcast instructions for the region.

    Raises:
        ValueError: If no broadcast sequence places every robot in a shelter.
    """
    region = _parse_region(region_text)
    mazes = [_extract_robot_maze(region, robot) for robot in region.robots]
    k = len(mazes)
    if k == 0:
        return 0
    for maze in mazes:
        if maze.dist[0] < 0:
            raise ValueError("No broadcast sequence reaches all shelters")
    if k == 1:
        return mazes[0].dist[0]

    pair_bounds = _build_pair_bounds(mazes)
    dists = tuple(maze.dist for maze in mazes)
    dir_moves = tuple(tuple(maze.moves[d] for maze in mazes) for d in range(4))

    start = (0,) * k
    h0 = max(
        max(d[0] for d in dists),
        max((rows_a[0][col_b[0]] for _, _, rows_a, col_b in pair_bounds), default=0),
    )
    buckets: list[list[tuple[tuple[int, ...], int]]] = [[] for _ in range(h0 + 1)]
    buckets[h0].append((start, 0))
    best = {start: 0}
    f = h0

    while f < len(buckets):
        bucket = buckets[f]
        if not bucket:
            f += 1
            continue
        state, g = bucket.pop()
        if g != best[state]:
            continue
        if f == g:
            return g

        next_g = g + 1
        for moves_d in dir_moves:
            nxt = tuple(map(getitem, moves_d, state))
            prev = best.get(nxt)
            if prev is not None and prev <= next_g:
                continue

            h = max(map(getitem, dists, nxt))
            dead_end = False
            for i, j, rows_a, col_b in pair_bounds:
                bound = rows_a[nxt[i]][col_b[nxt[j]]]
                if bound < 0:
                    dead_end = True
                    break
                h = max(h, bound)
            if dead_end:
                # Permanently prune states whose pairwise PDB has no solution.
                best[nxt] = 0
                continue

            best[nxt] = next_g
            next_f = next_g + h
            if next_f >= len(buckets):
                buckets.extend([] for _ in range(next_f - len(buckets) + 1))
            buckets[next_f].append((nxt, next_g))

    raise ValueError("No broadcast sequence reaches all shelters")


def _split_regions(text: str) -> list[str]:
    """Split puzzle input into non-empty region blocks."""
    stripped = text.strip()
    return [block for block in stripped.split("\n\n") if block] if stripped else []


def part_one(text: str) -> int:
    """Multiply the minimum individual instruction counts across all regions.

    Args:
        text: Full puzzle input with regions separated by blank lines.

    Returns:
        Product of the minimum instruction counts for all regions.
    """
    return prod(_minimum_moves(region) for region in _split_regions(text))


def part_two(text: str) -> int:
    """Multiply the minimum broadcast instruction counts across all regions.

    Args:
        text: Full puzzle input with regions separated by blank lines.

    Returns:
        Product of the minimum broadcast counts for all regions.
    """
    return prod(_minimum_broadcasts(region) for region in _split_regions(text))
