"""Advent of Code 2026 Day 10: Icy Expanse."""

import heapq
import math
import sys
from collections import deque
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

type Coord = tuple[int, int]
# Pairwise heuristic entry: (first_idx, second_idx, second_size, distances).
type _PairTable = tuple[int, int, int, list[int]]
# Single-robot heuristic entry: (robot_idx, distances).
type _SingleTable = tuple[int, list[int]]

_CRYSTAL = "#"
_ROBOT = "@"
_SHELTER = "S"
_DIRECTIONS: tuple[Coord, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
_UNREACHABLE = 10**9
_MAX_PAIR_STATES = 200_000


class _GridComponent(NamedTuple):
    """Connected non-crystal region on a grid."""

    cells: list[Coord]
    robots: list[Coord]
    shelters: set[Coord]


class _RobotComponent(NamedTuple):
    """Indexed transition tables for one robot in an isolated component."""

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
    for raw_line in text.splitlines():
        if line := raw_line.strip():
            current.append(line)
        elif current:
            regions.append(current)
            current = []
    if current:
        regions.append(current)
    return regions


def _flood_component(
    grid: list[str],
    start: Coord,
    seen: set[Coord],
) -> _GridComponent:
    """Collect all walkable cells, robots, and shelters reachable from start.

    Args:
        grid: Rectangular grid of '.', '#', '@', and 'S' characters.
        start: Unvisited non-crystal coordinate to seed the BFS.
        seen: Set of already visited coordinates, updated in place.

    Returns:
        Connected component containing start.
    """
    rows = len(grid)
    cols = len(grid[0])
    cells: list[Coord] = []
    robots: list[Coord] = []
    shelters: set[Coord] = set()
    queue: deque[Coord] = deque([start])
    seen.add(start)

    while queue:
        pos = queue.popleft()
        row, col = pos
        cells.append(pos)
        tile = grid[row][col]
        if tile == _ROBOT:
            robots.append(pos)
        elif tile == _SHELTER:
            shelters.add(pos)

        for d_row, d_col in _DIRECTIONS:
            next_row = row + d_row
            next_col = col + d_col
            if (
                0 <= next_row < rows
                and 0 <= next_col < cols
                and grid[next_row][next_col] != _CRYSTAL
            ):
                next_pos = (next_row, next_col)
                if next_pos not in seen:
                    seen.add(next_pos)
                    queue.append(next_pos)

    return _GridComponent(cells=cells, robots=robots, shelters=shelters)


def _find_components(grid: list[str]) -> list[_GridComponent]:
    """Partition non-crystal cells into connected components with robots.

    Args:
        grid: Rectangular grid of '.', '#', '@', and 'S' characters.

    Returns:
        Connected components that contain at least one robot.
    """
    if not grid:
        return []
    seen: set[Coord] = set()
    components: list[_GridComponent] = []
    for row_idx, row in enumerate(grid):
        for col_idx, tile in enumerate(row):
            if tile == _CRYSTAL:
                continue
            pos = (row_idx, col_idx)
            if pos in seen:
                continue
            component = _flood_component(grid, pos, seen)
            if component.robots:
                components.append(component)
    return components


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
    if not shelters:
        raise ValueError(f"No shelter reachable from robot at {start}")
    if start in shelters:
        return 0

    queue: deque[tuple[Coord, int]] = deque([(start, 0)])
    visited: set[Coord] = {start}
    while queue:
        (row, col), dist = queue.popleft()
        next_dist = dist + 1
        for d_row, d_col in _DIRECTIONS:
            next_pos = (row + d_row, col + d_col)
            if next_pos not in walkable or next_pos in visited:
                continue
            if next_pos in shelters:
                return next_dist
            visited.add(next_pos)
            queue.append((next_pos, next_dist))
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
    if len(shelters) < len(starts):
        raise ValueError("No valid shelter assignment reachable for component")

    init_state = tuple(sorted(starts))
    if all(pos in shelters for pos in init_state):
        return 0

    queue: deque[tuple[tuple[Coord, ...], int]] = deque([(init_state, 0)])
    visited: set[tuple[Coord, ...]] = {init_state}

    while queue:
        state, dist = queue.popleft()
        occupied = set(state)
        next_dist = dist + 1
        for idx, (row, col) in enumerate(state):
            for d_row, d_col in _DIRECTIONS:
                next_pos = (row + d_row, col + d_col)
                if next_pos not in walkable or next_pos in occupied:
                    continue
                next_state = tuple(sorted(state[:idx] + (next_pos,) + state[idx + 1 :]))
                if next_state in visited:
                    continue
                if all(pos in shelters for pos in next_state):
                    return next_dist
                visited.add(next_state)
                queue.append((next_state, next_dist))
    raise ValueError("No valid shelter assignment reachable for component")


def _solve_region_individual(grid: list[str]) -> int:
    """Compute the minimum instructions to shelter all robots in one region.

    Args:
        grid: Rectangular grid of '.', '#', '@', and 'S' characters.

    Returns:
        Minimum total single-robot move instructions for the region.
    """
    total_moves = 0
    for component in _find_components(grid):
        walkable = set(component.cells)
        if len(component.robots) == 1:
            total_moves += _shortest_single_robot(
                component.robots[0], walkable, component.shelters
            )
        else:
            total_moves += _shortest_multi_robot(
                component.robots, walkable, component.shelters
            )
    return total_moves


def part_one(text: str) -> int:
    """Solve Advent of Code 2026 Day 10 Part 1.

    Args:
        text: Full puzzle input text.

    Returns:
        The product of minimum move counts across all regions.
    """
    regions = _parse_regions(text)
    return math.prod(_solve_region_individual(region) for region in regions)


def _build_robot_component(component: _GridComponent) -> _RobotComponent:
    """Build forward and reverse transition tables for one robot component.

    Args:
        component: Connected grid component containing a single robot.

    Returns:
        Indexed transition graph for broadcast simulation and reverse BFS.

    Raises:
        ValueError: If the component contains multiple robots or no shelter.
    """
    if len(component.robots) != 1:
        raise ValueError("Broadcast solver expects one robot per connected component")
    if not component.shelters:
        raise ValueError("Robot component has no reachable shelter")

    cell_index = {pos: idx for idx, pos in enumerate(component.cells)}
    size = len(component.cells)
    next_state = tuple([0] * size for _ in _DIRECTIONS)
    prev_states = tuple([[] for _ in range(size)] for _ in _DIRECTIONS)
    for idx, (row, col) in enumerate(component.cells):
        for d_idx, (d_row, d_col) in enumerate(_DIRECTIONS):
            target = cell_index.get((row + d_row, col + d_col), idx)
            next_state[d_idx][idx] = target
            prev_states[d_idx][target].append(idx)

    return _RobotComponent(
        size=size,
        start=cell_index[component.robots[0]],
        goals=frozenset(cell_index[pos] for pos in component.shelters),
        next_state=next_state,
        prev_states=prev_states,
    )


def _single_distances(comp: _RobotComponent) -> list[int]:
    """Compute exact shortest distances to a shelter for one robot component.

    Args:
        comp: Robot component transition graph.

    Returns:
        List mapping each cell index to its shortest distance to any shelter,
        or _UNREACHABLE if no shelter can be reached.
    """
    dist = [_UNREACHABLE] * comp.size
    queue: deque[int] = deque()
    for goal in comp.goals:
        dist[goal] = 0
        queue.append(goal)

    while queue:
        curr = queue.popleft()
        next_dist = dist[curr] + 1
        for prev_by_cell in comp.prev_states:
            for prev in prev_by_cell[curr]:
                if dist[prev] == _UNREACHABLE:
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
        cell_a * comp_b.size + cell_b giving the minimum joint broadcast moves
        to place both robots in shelters, or _UNREACHABLE if impossible.
    """
    size_b = comp_b.size
    dist = [_UNREACHABLE] * (comp_a.size * size_b)
    queue: deque[int] = deque()
    for goal_a in comp_a.goals:
        row_offset = goal_a * size_b
        for goal_b in comp_b.goals:
            idx = row_offset + goal_b
            dist[idx] = 0
            queue.append(idx)

    prev_by_dir = tuple(zip(comp_a.prev_states, comp_b.prev_states, strict=True))
    while queue:
        curr = queue.popleft()
        cell_a, cell_b = divmod(curr, size_b)
        next_dist = dist[curr] + 1
        for preds_by_a, preds_by_b in prev_by_dir:
            preds_a = preds_by_a[cell_a]
            preds_b = preds_by_b[cell_b]
            if not preds_a or not preds_b:
                continue
            for prev_a in preds_a:
                row_offset = prev_a * size_b
                for prev_b in preds_b:
                    prev_idx = row_offset + prev_b
                    if dist[prev_idx] == _UNREACHABLE:
                        dist[prev_idx] = next_dist
                        queue.append(prev_idx)
    return dist


def _build_broadcast_heuristic(
    components: list[_RobotComponent],
) -> Callable[[tuple[int, ...]], int]:
    """Build an admissible, consistent heuristic over joint robot states.

    Uses exact pairwise reverse-BFS tables whenever a pair's product state
    space fits within _MAX_PAIR_STATES (for regions with three or more robots),
    falling back to exact single-robot tables for any uncovered robots. Every
    robot is covered by at least one exact table, so the heuristic returns 0 if
    and only if all robots are in shelters.

    Args:
        components: Isolated robot components for one region.

    Returns:
        Callable mapping a joint state tuple to a lower bound on remaining
        broadcast moves, or _UNREACHABLE if the state cannot be solved.
    """
    count = len(components)
    pair_tables: list[_PairTable] = []
    covered: set[int] = set()
    if count >= 3:
        for i in range(count):
            for j in range(i + 1, count):
                if components[i].size * components[j].size <= _MAX_PAIR_STATES:
                    pair_tables.append(
                        (
                            i,
                            j,
                            components[j].size,
                            _pair_distances(components[i], components[j]),
                        )
                    )
                    covered.add(i)
                    covered.add(j)

    single_tables: list[_SingleTable] = [
        (i, _single_distances(components[i])) for i in range(count) if i not in covered
    ]

    def heuristic(state: tuple[int, ...]) -> int:
        best = 0
        for first, second, second_size, distances in pair_tables:
            best = max(best, distances[state[first] * second_size + state[second]])
        for index, distances in single_tables:
            best = max(best, distances[state[index]])
        return best

    return heuristic


def _solve_region_broadcast(grid: list[str]) -> int:
    """Compute minimum broadcast moves to shelter all robots in a region.

    Uses A* search over the joint robot state with an admissible, consistent
    heuristic given by the maximum over exact pairwise and single-robot
    reverse-BFS distances.

    Args:
        grid: Rectangular grid of '.', '#', '@', and 'S' characters.

    Returns:
        Minimum number of broadcast move instructions for the region.

    Raises:
        ValueError: If no broadcast sequence shelters all robots at once.
    """
    components = [_build_robot_component(comp) for comp in _find_components(grid)]
    if not components:
        return 0
    if len(components) == 1:
        dist = _single_distances(components[0])[components[0].start]
        if dist >= _UNREACHABLE:
            raise ValueError("No shelter reachable for robot")
        return dist

    starts = tuple(comp.start for comp in components)
    transitions_by_dir = tuple(
        tuple(comp.next_state[d_idx] for comp in components)
        for d_idx in range(len(_DIRECTIONS))
    )
    heuristic = _build_broadcast_heuristic(components)

    initial_h = heuristic(starts)
    if initial_h >= _UNREACHABLE:
        raise ValueError("No broadcast sequence shelters all robots")

    open_heap: list[tuple[int, int, tuple[int, ...]]] = [(initial_h, 0, starts)]
    g_score: dict[tuple[int, ...], int] = {starts: 0}

    while open_heap:
        f_score, moves, state = heapq.heappop(open_heap)
        if moves > g_score[state]:
            continue
        # Every robot is covered by an exact distance table, so h == 0 iff all
        # robots are simultaneously in shelters.
        if f_score == moves:
            return moves

        next_moves = moves + 1
        for transitions in transitions_by_dir:
            next_state = tuple(map(list.__getitem__, transitions, state))
            if next_moves < g_score.get(next_state, _UNREACHABLE):
                est_remaining = heuristic(next_state)
                if est_remaining >= _UNREACHABLE:
                    continue
                g_score[next_state] = next_moves
                heapq.heappush(
                    open_heap,
                    (next_moves + est_remaining, next_moves, next_state),
                )

    raise ValueError("No broadcast sequence shelters all robots")


def part_two(text: str) -> int:
    """Solve Advent of Code 2026 Day 10 Part 2.

    Args:
        text: Full puzzle input text.

    Returns:
        The product of minimum broadcast instruction counts across all regions.
    """
    regions = _parse_regions(text)
    return math.prod(_solve_region_broadcast(region) for region in regions)


if __name__ == "__main__":
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parent / "input.txt"
    )
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
