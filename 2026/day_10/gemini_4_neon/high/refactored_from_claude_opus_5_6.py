"""Solve Advent of Code 2026 Day 10: Icy Expanse."""

import math
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path

Position = tuple[int, int]
MoveQuad = tuple[int, int, int, int]

DIRECTIONS: tuple[Position, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
# Precompute exact 2-robot broadcast distances only when the pair state space
# is small enough that backward BFS is cheaper than the search it avoids.
EXACT_PAIR_STATE_LIMIT = 1024


@dataclass(frozen=True, slots=True)
class RobotMaze:
    """Transition table and shelter distances for one isolated robot."""

    moves: list[MoveQuad]
    distances: list[int]


@dataclass(frozen=True, slots=True)
class TreeIndex:
    """Tree structure rooted at a robot's unique shelter for SCS bounds."""

    shelter: int
    main_dirs: list[int]
    attach_masks: list[int]
    children: list[list[tuple[int, int]]]
    on_main: bytearray


@dataclass(frozen=True, slots=True)
class ScsPair:
    """Bit-parallel SCS lower bound between two tree-maze robots."""

    first_idx: int
    second_idx: int
    attach_first: list[int]
    masks_first_to_second: list[int]
    dist_second: list[int]
    on_main_first: bytearray
    attach_second: list[int]
    masks_second_to_first: list[int]
    dist_first: list[int]
    on_main_second: bytearray

    @classmethod
    def from_trees(
        cls,
        first_idx: int,
        first_tree: TreeIndex,
        first_dist: list[int],
        second_idx: int,
        second_tree: TreeIndex,
        second_dist: list[int],
    ) -> ScsPair:
        """Build symmetric bit-parallel SCS tables for two tree-maze robots."""
        return cls(
            first_idx=first_idx,
            second_idx=second_idx,
            attach_first=first_tree.attach_masks,
            masks_first_to_second=build_scs_masks(first_tree.main_dirs, second_tree),
            dist_second=second_dist,
            on_main_first=first_tree.on_main,
            attach_second=second_tree.attach_masks,
            masks_second_to_first=build_scs_masks(second_tree.main_dirs, first_tree),
            dist_first=first_dist,
            on_main_second=second_tree.on_main,
        )

    def lower_bound(self, state: tuple[int, ...]) -> int:
        """Return the admissible SCS lower bound for this pair in state."""
        a = state[self.first_idx]
        b = state[self.second_idx]
        if self.on_main_first[a]:
            return (
                self.dist_second[b]
                + (self.masks_first_to_second[b] & self.attach_first[a]).bit_count()
            )
        if self.on_main_second[b]:
            return (
                self.dist_first[a]
                + (self.masks_second_to_first[a] & self.attach_second[b]).bit_count()
            )
        return max(
            self.dist_second[b]
            + (self.masks_first_to_second[b] & self.attach_first[a]).bit_count(),
            self.dist_first[a]
            + (self.masks_second_to_first[a] & self.attach_second[b]).bit_count(),
        )


def parse_regions(text: str) -> list[list[str]]:
    """Split puzzle input into non-empty region grids."""
    return [block.splitlines() for block in text.strip().split("\n\n") if block.strip()]


def find_robots(grid: list[str]) -> list[Position]:
    """Return the starting coordinates of every robot in the grid."""
    return [
        (row_idx, col_idx)
        for row_idx, row in enumerate(grid)
        for col_idx, tile in enumerate(row)
        if tile == "@"
    ]


def shelter_distances(grid: list[str], start: Position) -> dict[Position, int]:
    """Return the shortest distance from start to each reachable shelter."""
    rows = len(grid)
    distances = {start: 0}
    shelters: dict[Position, int] = {}
    if grid[start[0]][start[1]] == "S":
        shelters[start] = 0

    queue = deque([start])
    while queue:
        row, col = queue.popleft()
        next_dist = distances[row, col] + 1
        for dr, dc in DIRECTIONS:
            nr = row + dr
            nc = col + dc
            if not (0 <= nr < rows and 0 <= nc < len(grid[nr])):
                continue
            tile = grid[nr][nc]
            if tile == "#":
                continue
            neighbour = (nr, nc)
            if neighbour in distances:
                continue
            distances[neighbour] = next_dist
            if tile == "S":
                shelters[neighbour] = next_dist
            queue.append(neighbour)
    return shelters


def fewest_instructions(grid: list[str]) -> int:
    """Return the fewest instructions that move every robot onto a shelter.

    Robots are interchangeable, so whenever one blocks another's shortest path
    the two can swap targets without increasing the total. Collisions therefore
    never add cost, and the answer is the minimum-cost assignment of robots to
    distinct shelters.

    Args:
        grid: The rows of a single region's map.

    Returns:
        The minimum total number of instructions.

    Raises:
        ValueError: If the robots cannot all reach separate shelters.
    """
    robots = find_robots(grid)
    shelter_bits: dict[Position, int] = {}

    # Assign robots one at a time, tracking the cheapest cost per shelter mask.
    costs = {0: 0}
    for robot in robots:
        options = [
            (shelter_bits.setdefault(shelter, 1 << len(shelter_bits)), dist)
            for shelter, dist in shelter_distances(grid, robot).items()
        ]
        next_costs: dict[int, int] = {}
        for occupied, cost in costs.items():
            for bit, dist in options:
                if occupied & bit:
                    continue
                key = occupied | bit
                total = cost + dist
                if total < next_costs.get(key, total + 1):
                    next_costs[key] = total
        costs = next_costs

    if not costs:
        raise ValueError("Robots cannot all reach separate shelters.")
    return min(costs.values())


def part_one(text: str) -> int:
    """Return the product of the fewest instructions for each region."""
    return math.prod(fewest_instructions(grid) for grid in parse_regions(text))


def build_robot_maze(grid: list[str], start: Position) -> RobotMaze:
    """Index the reachable tiles for one robot and compute shelter distances.

    Args:
        grid: The rows of a single region's map.
        start: The robot's starting position, assigned tile index 0.

    Returns:
        The robot's 4-direction move table (staying put on walls) and each
        tile's shortest distance to a shelter.

    Raises:
        ValueError: If the robot shares its area or cannot reach a shelter.
    """
    rows = len(grid)
    ids = {start: 0}
    tiles = [start]
    moves: list[MoveQuad] = []

    # Growing tiles during iteration performs a BFS over all reachable tiles.
    for row, col in tiles:
        targets: list[int] = []
        for dr, dc in DIRECTIONS:
            nr = row + dr
            nc = col + dc
            if not (0 <= nr < rows and 0 <= nc < len(grid[nr])) or grid[nr][nc] == "#":
                nr, nc = row, col
            pos = (nr, nc)
            tile_id = ids.get(pos)
            if tile_id is None:
                tile_id = len(tiles)
                ids[pos] = tile_id
                tiles.append(pos)
            targets.append(tile_id)
        moves.append((targets[0], targets[1], targets[2], targets[3]))

    if any(grid[r][c] == "@" for r, c in tiles[1:]):
        raise ValueError("Robots must be isolated from each other.")

    # Moves between open tiles are symmetric, so BFS outwards from shelters.
    queue = [ids[r, c] for r, c in tiles if grid[r][c] == "S"]
    if not queue:
        raise ValueError("Robot cannot reach a shelter.")
    distances = [-1] * len(tiles)
    for shelter in queue:
        distances[shelter] = 0
    for tile in queue:
        next_dist = distances[tile] + 1
        for target in moves[tile]:
            if distances[target] == -1:
                distances[target] = next_dist
                queue.append(target)

    return RobotMaze(moves=moves, distances=distances)


def is_single_shelter_tree(maze: RobotMaze) -> bool:
    """Return whether a robot's maze is a tree containing a single shelter."""
    if maze.distances.count(0) != 1:
        return False
    directed_edges = sum(
        sum(target != tile for target in targets)
        for tile, targets in enumerate(maze.moves)
    )
    return directed_edges == 2 * (len(maze.moves) - 1)


def build_tree_index(maze: RobotMaze) -> TreeIndex:
    """Root a single-shelter tree maze at its shelter and index its main path.

    The main path is the unique simple path from start (tile 0) to the shelter,
    stored in reverse (from shelter outward) so that every prefix of length d
    equals the reversed path from the main-path tile at distance d.
    """
    tile_count = len(maze.moves)
    shelter = maze.distances.index(0)
    parent = [-1] * tile_count
    parent_dir = [-1] * tile_count
    children: list[list[tuple[int, int]]] = [[] for _ in range(tile_count)]

    for tile, targets in enumerate(maze.moves):
        dist = maze.distances[tile]
        if dist == 0:
            continue
        for direction, target in enumerate(targets):
            if maze.distances[target] == dist - 1:
                parent[tile] = target
                parent_dir[tile] = direction
                children[target].append((tile, direction))
                break

    on_main = bytearray(tile_count)
    main_dirs: list[int] = []
    cur = 0
    while cur != shelter:
        on_main[cur] = 1
        main_dirs.append(parent_dir[cur])
        cur = parent[cur]
    on_main[shelter] = 1
    main_dirs.reverse()

    # For each tile, store the bitmask covering its nearest main-path ancestor.
    attach_masks = [0] * tile_count
    queue = [shelter]
    for tile in queue:
        if on_main[tile]:
            attach_masks[tile] = (1 << maze.distances[tile]) - 1
        for child, _ in children[tile]:
            if not on_main[child]:
                attach_masks[child] = attach_masks[tile]
            queue.append(child)

    return TreeIndex(
        shelter=shelter,
        main_dirs=main_dirs,
        attach_masks=attach_masks,
        children=children,
        on_main=on_main,
    )


def build_scs_masks(main_dirs: list[int], target: TreeIndex) -> list[int]:
    """Precompute bit-parallel LCS masks from main_dirs to every target tile.

    Uses the Crochemore-Iliopoulos-Pinzon bit-parallel recurrence along a BFS
    from target.shelter. For any main-path prefix of length i and any target
    tile t at distance d, the shortest common supersequence length is:
        d + (masks[t] & ((1 << i) - 1)).bit_count()

    This is an admissible, consistent lower bound on joint broadcast steps
    because in a tree with one shelter, every valid broadcast sequence must
    contain each robot's unique simple path to its shelter as a subsequence.
    """
    char_masks = [0, 0, 0, 0]
    for idx, direction in enumerate(main_dirs):
        char_masks[direction] |= 1 << idx
    all_ones = (1 << len(main_dirs)) - 1

    masks = [0] * len(target.children)
    masks[target.shelter] = all_ones
    queue = [target.shelter]
    for tile in queue:
        state_mask = masks[tile]
        for child, direction in target.children[tile]:
            matched = state_mask & char_masks[direction]
            masks[child] = ((state_mask + matched) | (state_mask - matched)) & all_ones
            queue.append(child)
    return masks


def build_reverse_moves(moves: list[MoveQuad]) -> list[list[list[int]]]:
    """Return predecessors grouped by direction and destination tile."""
    tile_count = len(moves)
    reverse: list[list[list[int]]] = [[[] for _ in range(tile_count)] for _ in range(4)]
    for src, targets in enumerate(moves):
        for direction, dst in enumerate(targets):
            reverse[direction][dst].append(src)
    return reverse


def exact_pair_distances(
    first: RobotMaze,
    rev_first: list[list[list[int]]],
    second: RobotMaze,
    rev_second: list[list[list[int]]],
) -> list[int]:
    """Compute exact 2-robot broadcast distances via backward BFS."""
    n_first = len(first.moves)
    n_second = len(second.moves)
    table = [-1] * (n_first * n_second)

    frontier: list[tuple[int, int]] = []
    for sa, da in enumerate(first.distances):
        if da != 0:
            continue
        for sb, db in enumerate(second.distances):
            if db == 0:
                table[sa * n_second + sb] = 0
                frontier.append((sa, sb))

    steps = 0
    while frontier:
        steps += 1
        next_frontier: list[tuple[int, int]] = []
        for va, vb in frontier:
            for direction in range(4):
                preds_a = rev_first[direction][va]
                if not preds_a:
                    continue
                preds_b = rev_second[direction][vb]
                if not preds_b:
                    continue
                for ua in preds_a:
                    row_offset = ua * n_second
                    for ub in preds_b:
                        idx = row_offset + ub
                        if table[idx] == -1:
                            table[idx] = steps
                            next_frontier.append((ua, ub))
        frontier = next_frontier
    return table


def _search_two_robots(first: RobotMaze, second: RobotMaze) -> int:
    """Run bucketed A* for two robots using packed states and tree SCS bounds.

    Uses LIFO f-buckets so states with the largest g (smallest h) are expanded
    first in O(1) time without a binary heap. Packing (g, a, b) into a single
    integer avoids tuple allocations and hash-set overhead on large mazes.
    """
    m0, d0 = first.moves, first.distances
    m1, d1 = second.moves, second.distances
    n0, n1 = len(m0), len(m1)

    shift = n1.bit_length()
    mask_b = (1 << shift) - 1
    g_shift = n0.bit_length() + shift
    state_mask = (1 << g_shift) - 1
    visited = bytearray(n0 << shift)

    use_scs = is_single_shelter_tree(first) and is_single_shelter_tree(second)
    if use_scs:
        tree0 = build_tree_index(first)
        tree1 = build_tree_index(second)
        s01 = build_scs_masks(tree0.main_dirs, tree1)
        s10 = build_scs_masks(tree1.main_dirs, tree0)
        am0, on0 = tree0.attach_masks, tree0.on_main
        am1, on1 = tree1.attach_masks, tree1.on_main
        f0 = d1[0] + (s01[0] & am0[0]).bit_count()
    else:
        f0 = max(d0[0], d1[0])

    buckets: list[list[int]] = [[0]]
    f = f0
    while True:
        bucket_idx = f - f0
        if bucket_idx >= len(buckets):
            raise ValueError("Robots cannot all be sheltered at once.")
        stack = buckets[bucket_idx]
        if not stack:
            f += 1
            continue
        while stack:
            entry = stack.pop()
            state = entry & state_mask
            if visited[state]:
                continue
            g = entry >> g_shift
            if g == f:
                return f
            visited[state] = 1
            g1 = g + 1
            g1_shifted = g1 << g_shift
            base = g1 - f0
            a = state >> shift
            b = state & mask_b

            for na, nb in zip(m0[a], m1[b], strict=True):
                ns = (na << shift) | nb
                if visited[ns]:
                    continue
                if use_scs:
                    if on0[na]:
                        nh = d1[nb] + (s01[nb] & am0[na]).bit_count()
                    elif on1[nb]:
                        nh = d0[na] + (s10[na] & am1[nb]).bit_count()
                    else:
                        nh = max(
                            d1[nb] + (s01[nb] & am0[na]).bit_count(),
                            d0[na] + (s10[na] & am1[nb]).bit_count(),
                        )
                else:
                    nh = max(d0[na], d1[nb])
                if nh == 0 and g1 == f:
                    return f
                target_idx = base + nh
                if target_idx >= len(buckets):
                    buckets.extend([] for _ in range(target_idx - len(buckets) + 1))
                buckets[target_idx].append(g1_shifted | ns)
        f += 1


def _search_many_robots(robots: list[RobotMaze]) -> int:
    """Run bucketed A* for three or more robots with pairwise lower bounds.

    Small robot pairs use exact 2-robot backward BFS tables; larger tree-maze
    pairs use bit-parallel tree SCS bounds; all pairs are combined with
    single-robot shelter distances for an admissible, consistent heuristic.
    """
    count = len(robots)
    tables = [robot.moves for robot in robots]
    dists = [robot.distances for robot in robots]
    trees: list[TreeIndex | None] = [
        build_tree_index(robot) if is_single_shelter_tree(robot) else None
        for robot in robots
    ]
    rev_cache: dict[int, list[list[list[int]]]] = {}

    exact_pairs: list[tuple[int, int, int, list[int]]] = []
    scs_pairs: list[ScsPair] = []

    for i in range(count):
        ni = len(tables[i])
        for j in range(i + 1, count):
            nj = len(tables[j])
            if ni * nj <= EXACT_PAIR_STATE_LIMIT:
                rev_i = rev_cache.setdefault(i, build_reverse_moves(tables[i]))
                rev_j = rev_cache.setdefault(j, build_reverse_moves(tables[j]))
                pair_table = exact_pair_distances(robots[i], rev_i, robots[j], rev_j)
                if pair_table[0] == -1:
                    raise ValueError("Robots cannot all be sheltered at once.")
                exact_pairs.append((i, j, nj, pair_table))
            else:
                tree_i, tree_j = trees[i], trees[j]
                if tree_i is not None and tree_j is not None:
                    scs_pairs.append(
                        ScsPair.from_trees(i, tree_i, dists[i], j, tree_j, dists[j])
                    )

    def heuristic(state: tuple[int, ...]) -> int:
        best = max(map(list.__getitem__, dists, state))
        for i, j, nj, pair_table in exact_pairs:
            bound = pair_table[state[i] * nj + state[j]]
            if bound < 0:
                return -1
            best = max(best, bound)
        for pair in scs_pairs:
            best = max(best, pair.lower_bound(state))
        return best

    start = (0,) * count
    f0 = heuristic(start)
    if f0 < 0:
        raise ValueError("Robots cannot all be sheltered at once.")

    buckets: list[list[tuple[int, tuple[int, ...]]]] = [[(0, start)]]
    visited: set[tuple[int, ...]] = set()
    f = f0
    while True:
        bucket_idx = f - f0
        if bucket_idx >= len(buckets):
            raise ValueError("Robots cannot all be sheltered at once.")
        stack = buckets[bucket_idx]
        if not stack:
            f += 1
            continue
        while stack:
            g, state = stack.pop()
            if state in visited:
                continue
            if g == f:
                return f
            visited.add(state)
            g1 = g + 1
            base = g1 - f0
            for successor in zip(*map(list.__getitem__, tables, state)):
                if successor in visited:
                    continue
                nh = heuristic(successor)
                if nh < 0:
                    continue
                if nh == 0 and g1 == f:
                    return f
                target_idx = base + nh
                if target_idx >= len(buckets):
                    buckets.extend([] for _ in range(target_idx - len(buckets) + 1))
                buckets[target_idx].append((g1, successor))
        f += 1


def fewest_broadcasts(grid: list[str]) -> int:
    """Return the fewest broadcasts that put every robot on a shelter.

    Walls isolate the robots in every region, so each robot moves independently
    under the shared broadcast instruction stream.

    Args:
        grid: The rows of a single region's map.

    Returns:
        The minimum number of broadcast instructions.

    Raises:
        ValueError: If robots share an area or cannot all be sheltered at once.
    """
    robots = [build_robot_maze(grid, start) for start in find_robots(grid)]
    if not robots:
        return 0
    if len(robots) == 1:
        return robots[0].distances[0]
    if len(robots) == 2:
        return _search_two_robots(robots[0], robots[1])
    return _search_many_robots(robots)


def part_two(text: str) -> int:
    """Return the product of the fewest broadcasts for each region."""
    return math.prod(fewest_broadcasts(grid) for grid in parse_regions(text))


if __name__ == "__main__":
    local_input = Path(__file__).resolve().with_name("input.txt")
    default_path = (
        local_input
        if local_input.exists()
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_path
    puzzle_input = input_path.read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
