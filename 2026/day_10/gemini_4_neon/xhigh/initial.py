"""Solve Advent of Code 2026 Day 10: Icy Expanse."""

import heapq
import math
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path

type Coord = tuple[int, int]

_DIRECTIONS: tuple[Coord, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
_PAIR_TABLE_LIMIT = 25_000
_INF = sys.maxsize


@dataclass(frozen=True, slots=True)
class _RobotAutomaton:
    """Compact deterministic transition system for one isolated robot."""

    size: int
    trans: tuple[tuple[int, ...], ...]
    rev: tuple[tuple[tuple[int, ...], ...], ...]
    start: int
    goals: frozenset[int]
    single_dist: tuple[int, ...]
    tree_dir_counts: tuple[tuple[int, int, int, int], ...] | None


def _parse_regions(text: str) -> list[list[str]]:
    """Split puzzle text into non-empty region grids.

    Args:
        text: Raw puzzle input containing regions separated by blank lines.

    Returns:
        List of regions, where each region is a list of row strings.
    """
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


def _extract_components(
    grid: list[str],
) -> list[tuple[dict[Coord, tuple[Coord, ...]], list[Coord], set[Coord]]]:
    """Partition walkable tiles of a region into connected components.

    Args:
        grid: Region map of '#', '.', '@', and 'S' tiles.

    Returns:
        List of tuples ``(neighbors, robots, shelters)`` for each component
        that contains at least one robot.
    """
    rows = len(grid)
    visited: set[Coord] = set()
    components: list[
        tuple[dict[Coord, tuple[Coord, ...]], list[Coord], set[Coord]]
    ] = []

    for r in range(rows):
        for c, ch in enumerate(grid[r]):
            if ch == "#" or (r, c) in visited:
                continue

            queue: deque[Coord] = deque([(r, c)])
            visited.add((r, c))
            neighbors: dict[Coord, tuple[Coord, ...]] = {}
            robots: list[Coord] = []
            shelters: set[Coord] = set()

            while queue:
                cr, cc = queue.popleft()
                tile = grid[cr][cc]
                if tile == "@":
                    robots.append((cr, cc))
                elif tile == "S":
                    shelters.add((cr, cc))

                adj: list[Coord] = []
                for dr, dc in _DIRECTIONS:
                    nr, nc = cr + dr, cc + dc
                    if (
                        0 <= nr < rows
                        and 0 <= nc < len(grid[nr])
                        and grid[nr][nc] != "#"
                    ):
                        adj.append((nr, nc))
                        if (nr, nc) not in visited:
                            visited.add((nr, nc))
                            queue.append((nr, nc))
                neighbors[(cr, cc)] = tuple(adj)

            if robots:
                components.append((neighbors, robots, shelters))

    return components


def _distances_to_shelters(
    neighbors: dict[Coord, tuple[Coord, ...]],
    shelters: set[Coord],
) -> dict[Coord, int]:
    """Compute shortest-path distance from every tile to its nearest shelter.

    Args:
        neighbors: Adjacency list for a connected component.
        shelters: Shelter coordinates inside the component.

    Returns:
        Mapping from each reachable tile coordinate to its minimum step count
        to any shelter.
    """
    distances: dict[Coord, int] = {pos: 0 for pos in shelters}
    queue: deque[Coord] = deque(shelters)

    while queue:
        pos = queue.popleft()
        next_dist = distances[pos] + 1
        for nxt in neighbors[pos]:
            if nxt not in distances:
                distances[nxt] = next_dist
                queue.append(nxt)

    return distances


def _min_component_steps(
    neighbors: dict[Coord, tuple[Coord, ...]],
    robots: list[Coord],
    shelters: set[Coord],
) -> int:
    """Find minimum single-robot moves to place all robots on unique shelters.

    Uses a single multi-source BFS when a component has one robot, and falls
    back to A* search over unordered robot configurations when multiple robots
    share a connected component.

    Args:
        neighbors: Adjacency list for a connected component.
        robots: Starting coordinates of robots in the component.
        shelters: Coordinates of shelters in the component.

    Returns:
        Minimum total number of single-step instructions for this component.

    Raises:
        ValueError: If there are fewer shelters than robots or no valid move
            sequence exists.
    """
    if len(shelters) < len(robots):
        raise ValueError("Component has fewer shelters than robots.")

    dist_to_shelter = _distances_to_shelters(neighbors, shelters)

    if len(robots) == 1:
        return dist_to_shelter[robots[0]]

    # Robots are interchangeable, so canonicalize states as sorted tuples.
    # The sum of distances to nearest shelters is an admissible, consistent
    # heuristic because each instruction moves one robot by one edge.
    start = tuple(sorted(robots))
    start_h = sum(dist_to_shelter[pos] for pos in start)
    heap: list[tuple[int, int, tuple[Coord, ...]]] = [(start_h, 0, start)]
    best_g: dict[tuple[Coord, ...], int] = {start: 0}

    while heap:
        _, g, state = heapq.heappop(heap)
        if g != best_g.get(state):
            continue
        if all(pos in shelters for pos in state):
            return g

        occupied = set(state)
        cur_h = sum(dist_to_shelter[pos] for pos in state)
        next_g = g + 1

        for idx, pos in enumerate(state):
            pos_h = dist_to_shelter[pos]
            for nxt in neighbors[pos]:
                if nxt in occupied:
                    continue
                next_state = tuple(sorted((*state[:idx], nxt, *state[idx + 1 :])))
                if next_g < best_g.get(next_state, sys.maxsize):
                    best_g[next_state] = next_g
                    next_h = cur_h - pos_h + dist_to_shelter[nxt]
                    heapq.heappush(heap, (next_g + next_h, next_g, next_state))

    raise ValueError("No valid sequence moves all robots to shelters.")


def _min_region_steps(grid: list[str]) -> int:
    """Compute minimum instructions to shelter every robot in one region.

    Args:
        grid: Region grid rows.

    Returns:
        Sum of minimum instructions across all robot-bearing components.
    """
    return sum(
        _min_component_steps(neighbors, robots, shelters)
        for neighbors, robots, shelters in _extract_components(grid)
    )


def part_one(text: str) -> int | str:
    """Solve Day 10 Part 1.

    Args:
        text: Puzzle input containing one or more regions separated by blank
            lines.

    Returns:
        Product of the minimum instructions required for each region.
    """
    return math.prod(_min_region_steps(grid) for grid in _parse_regions(text))


def _build_automaton(
    neighbors: dict[Coord, tuple[Coord, ...]],
    start: Coord,
    shelters: set[Coord],
) -> _RobotAutomaton:
    """Build a compact integer-indexed automaton for a single-robot component.

    Args:
        neighbors: Adjacency list for the connected component.
        start: Starting coordinate of the robot.
        shelters: Shelter coordinates in the component.

    Returns:
        Deterministic automaton with forward/reverse transitions, shelter
        distances, and tree directional edge counts when applicable.
    """
    nodes = sorted(neighbors)
    index = {pos: idx for idx, pos in enumerate(nodes)}
    size = len(nodes)

    trans_lists = [[0] * size for _ in range(4)]
    rev_lists: list[list[list[int]]] = [[[] for _ in range(size)] for _ in range(4)]
    for pos, u in index.items():
        r, c = pos
        for d_idx, (dr, dc) in enumerate(_DIRECTIONS):
            nxt = (r + dr, c + dc)
            v = index.get(nxt, u)
            trans_lists[d_idx][u] = v
            rev_lists[d_idx][v].append(u)

    dist_map = _distances_to_shelters(neighbors, shelters)
    single_dist = tuple(dist_map.get(pos, -1) for pos in nodes)

    edge_count = sum(len(adj) for adj in neighbors.values()) // 2
    tree_dir_counts: tuple[tuple[int, int, int, int], ...] | None = None
    if len(shelters) == 1 and edge_count == size - 1:
        # In a tree with one shelter, every edge on the unique simple path to
        # the shelter is a bridge and must be traversed at least once in its
        # direction by any valid broadcast sequence.
        goal_pos = next(iter(shelters))
        goal_idx = index[goal_pos]
        counts: list[tuple[int, int, int, int] | None] = [None] * size
        counts[goal_idx] = (0, 0, 0, 0)
        queue: deque[tuple[Coord, tuple[int, int, int, int]]] = deque(
            [(goal_pos, (0, 0, 0, 0))]
        )
        while queue:
            v_pos, v_counts = queue.popleft()
            for u_pos in neighbors[v_pos]:
                u_idx = index[u_pos]
                if counts[u_idx] is None:
                    step = (v_pos[0] - u_pos[0], v_pos[1] - u_pos[1])
                    d_idx = _DIRECTIONS.index(step)
                    next_counts = list(v_counts)
                    next_counts[d_idx] += 1
                    u_counts = (
                        next_counts[0],
                        next_counts[1],
                        next_counts[2],
                        next_counts[3],
                    )
                    counts[u_idx] = u_counts
                    queue.append((u_pos, u_counts))
        if all(c is not None for c in counts):
            tree_dir_counts = tuple(c for c in counts if c is not None)

    return _RobotAutomaton(
        size=size,
        trans=tuple(tuple(row) for row in trans_lists),
        rev=tuple(tuple(tuple(pre) for pre in row) for row in rev_lists),
        start=index[start],
        goals=frozenset(index[pos] for pos in shelters),
        single_dist=single_dist,
        tree_dir_counts=tree_dir_counts,
    )


def _pairwise_broadcast_distances(
    first: _RobotAutomaton,
    second: _RobotAutomaton,
) -> list[int]:
    """Compute exact minimum broadcast steps for a pair of isolated robots.

    Performs reverse multi-source BFS from all joint shelter states over the
    product state space ``first.size * second.size``.

    Args:
        first: First robot automaton.
        second: Second robot automaton.

    Returns:
        Flat table indexed by ``u * second.size + v`` giving the minimum
        broadcast steps from ``(u, v)`` to ``first.goals x second.goals``, or
        ``-1`` if unreachable.
    """
    n2 = second.size
    dist = [-1] * (first.size * n2)
    queue: deque[int] = deque()
    for g1 in first.goals:
        base = g1 * n2
        for g2 in second.goals:
            state = base + g2
            dist[state] = 0
            queue.append(state)

    rev1 = first.rev
    rev2 = second.rev
    while queue:
        state = queue.popleft()
        next_dist = dist[state] + 1
        u1, u2 = divmod(state, n2)
        for d_idx in range(4):
            pre1 = rev1[d_idx][u1]
            pre2 = rev2[d_idx][u2]
            for p1 in pre1:
                p_base = p1 * n2
                for p2 in pre2:
                    prev_state = p_base + p2
                    if dist[prev_state] == -1:
                        dist[prev_state] = next_dist
                        queue.append(prev_state)

    return dist


def _min_broadcast_isolated(automata: list[_RobotAutomaton]) -> int:
    """Find minimum broadcast steps when every robot is in its own component.

    Deduplicates identical automata and runs A* search guided by an admissible,
    consistent heuristic combining exact pairwise pattern databases, exact
    single-robot shelter distances, and tree directional edge lower bounds.

    Args:
        automata: List of single-robot automata for a region.

    Returns:
        Minimum broadcast instruction count so all robots are simultaneously
        in shelters.

    Raises:
        ValueError: If no broadcast sequence places every robot in a shelter.
    """
    unique: list[_RobotAutomaton] = []
    seen: set[tuple[int, tuple[tuple[int, ...], ...], int, frozenset[int]]] = set()
    for automaton in automata:
        key = (automaton.size, automaton.trans, automaton.start, automaton.goals)
        if key not in seen:
            seen.add(key)
            unique.append(automaton)

    count = len(unique)
    if count == 0:
        return 0
    if count == 1:
        ans = unique[0].single_dist[unique[0].start]
        if ans == -1:
            raise ValueError("No valid broadcast sequence reaches a shelter.")
        return ans

    pair_tables: list[tuple[int, int, int, list[int]]] = []
    covered_in_pairs = [False] * count
    for i in range(count):
        for j in range(i + 1, count):
            if unique[i].size * unique[j].size <= _PAIR_TABLE_LIMIT:
                table = _pairwise_broadcast_distances(unique[i], unique[j])
                pair_tables.append((i, j, unique[j].size, table))
                covered_in_pairs[i] = True
                covered_in_pairs[j] = True

    if count == 2 and pair_tables:
        _, _, n2, table = pair_tables[0]
        ans = table[unique[0].start * n2 + unique[1].start]
        if ans == -1:
            raise ValueError("No valid broadcast sequence reaches all shelters.")
        return ans

    uncovered_singles = [
        (i, unique[i].single_dist) for i in range(count) if not covered_in_pairs[i]
    ]
    tree_indices: list[tuple[int, tuple[tuple[int, int, int, int], ...]]] = [
        (i, tree_counts)
        for i, automaton in enumerate(unique)
        if (tree_counts := automaton.tree_dir_counts) is not None
    ]
    use_tree_bound = bool(tree_indices)

    trans_list = [a.trans for a in unique]
    goals_list = [a.goals for a in unique]
    start = tuple(a.start for a in unique)

    def heuristic(state: tuple[int, ...]) -> int:
        bound = 0
        for i, j, nj, table in pair_tables:
            val = table[state[i] * nj + state[j]]
            if val == -1:
                return _INF
            bound = max(bound, val)
        for i, dists in uncovered_singles:
            val = dists[state[i]]
            if val == -1:
                return _INF
            bound = max(bound, val)
        if use_tree_bound:
            m0 = m1 = m2 = m3 = 0
            for i, counts in tree_indices:
                c0, c1, c2, c3 = counts[state[i]]
                m0 = max(m0, c0)
                m1 = max(m1, c1)
                m2 = max(m2, c2)
                m3 = max(m3, c3)
            bound = max(bound, m0 + m1 + m2 + m3)
        return bound

    start_h = heuristic(start)
    if start_h == _INF:
        raise ValueError("No valid broadcast sequence reaches all shelters.")

    heap: list[tuple[int, int, tuple[int, ...]]] = [(start_h, 0, start)]
    best_g: dict[tuple[int, ...], int] = {start: 0}

    while heap:
        _, g, state = heapq.heappop(heap)
        if g != best_g.get(state):
            continue
        if all(state[i] in goals_list[i] for i in range(count)):
            return g

        next_g = g + 1
        for d_idx in range(4):
            next_state = tuple(trans_list[i][d_idx][state[i]] for i in range(count))
            if next_state == state:
                continue
            if next_g < best_g.get(next_state, _INF):
                next_h = heuristic(next_state)
                if next_h != _INF:
                    best_g[next_state] = next_g
                    heapq.heappush(heap, (next_g + next_h, next_g, next_state))

    raise ValueError("No valid broadcast sequence reaches all shelters.")


def _step_component_broadcast(
    positions: tuple[Coord, ...],
    walkable: set[Coord],
    direction: Coord,
) -> tuple[Coord, ...]:
    """Advance all robots in one connected component under a broadcast move.

    Processes robots from front to back along ``direction`` so chains of
    adjacent robots advance simultaneously unless blocked by a wall or a
    stationary robot.

    Args:
        positions: Sorted current coordinates of robots in the component.
        walkable: Walkable tile coordinates in the component.
        direction: Movement delta ``(dr, dc)``.

    Returns:
        Sorted tuple of robot coordinates after applying the move.
    """
    dr, dc = direction
    ordered = sorted(positions, key=lambda p: p[0] * dr + p[1] * dc, reverse=True)
    occupied: set[Coord] = set()
    moved: list[Coord] = []
    for r, c in ordered:
        nxt = (r + dr, c + dc)
        target = nxt if nxt in walkable and nxt not in occupied else (r, c)
        occupied.add(target)
        moved.append(target)
    return tuple(sorted(moved))


def _min_broadcast_general(
    components: list[tuple[dict[Coord, tuple[Coord, ...]], list[Coord], set[Coord]]],
) -> int:
    """Find minimum broadcast steps when any component holds multiple robots.

    Args:
        components: Robot-bearing connected components of a region.

    Returns:
        Minimum broadcast instruction count so all robots occupy shelters.

    Raises:
        ValueError: If no valid broadcast sequence exists.
    """
    walkables = [set(neighbors) for neighbors, _, _ in components]
    shelters_list = [shelters for _, _, shelters in components]
    dist_maps = [
        _distances_to_shelters(neighbors, shelters)
        for neighbors, _, shelters in components
    ]
    start = tuple(tuple(sorted(robots)) for _, robots, _ in components)

    def heuristic(state: tuple[tuple[Coord, ...], ...]) -> int:
        bound = 0
        for comp_state, d_map in zip(state, dist_maps):
            for pos in comp_state:
                dist = d_map.get(pos, -1)
                if dist == -1:
                    return _INF
                bound = max(bound, dist)
        return bound

    start_h = heuristic(start)
    if start_h == _INF:
        raise ValueError("No valid broadcast sequence reaches all shelters.")

    heap: list[tuple[int, int, tuple[tuple[Coord, ...], ...]]] = [(start_h, 0, start)]
    best_g: dict[tuple[tuple[Coord, ...], ...], int] = {start: 0}

    while heap:
        _, g, state = heapq.heappop(heap)
        if g != best_g.get(state):
            continue
        if all(
            all(pos in shelters for pos in comp_state)
            for comp_state, shelters in zip(state, shelters_list)
        ):
            return g

        next_g = g + 1
        for direction in _DIRECTIONS:
            next_state = tuple(
                _step_component_broadcast(comp_state, walkable, direction)
                for comp_state, walkable in zip(state, walkables)
            )
            if next_state == state:
                continue
            if next_g < best_g.get(next_state, _INF):
                next_h = heuristic(next_state)
                if next_h != _INF:
                    best_g[next_state] = next_g
                    heapq.heappush(heap, (next_g + next_h, next_g, next_state))

    raise ValueError("No valid broadcast sequence reaches all shelters.")


def _min_broadcast_region_steps(grid: list[str]) -> int:
    """Compute minimum broadcast instructions to shelter all robots in a region.

    Args:
        grid: Region grid rows.

    Returns:
        Minimum broadcast instruction count for this region.

    Raises:
        ValueError: If any component has fewer shelters than robots or no
            valid broadcast sequence exists.
    """
    components = _extract_components(grid)
    if not components:
        return 0

    for _, robots, shelters in components:
        if len(shelters) < len(robots):
            raise ValueError("Component has fewer shelters than robots.")

    if all(len(robots) == 1 for _, robots, _ in components):
        automata = [
            _build_automaton(neighbors, robots[0], shelters)
            for neighbors, robots, shelters in components
        ]
        return _min_broadcast_isolated(automata)

    return _min_broadcast_general(components)


def part_two(text: str) -> int | str | None:
    """Solve Day 10 Part 2.

    Args:
        text: Puzzle input containing one or more regions separated by blank
            lines.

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
    p2 = part_two(puzzle_text)
    if p2 is not None:
        print(f"Part 2: {p2}")
