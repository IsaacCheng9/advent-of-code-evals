"""Advent of Code 2026 Day 10: Icy Expanse."""

import heapq
import math
import sys
from collections import deque
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import NamedTuple

type Coord = tuple[int, int]
type State = tuple[int, ...]

_DIRECTIONS: tuple[Coord, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
_WALL = "#"
_ROBOT = "@"
_SHELTER = "S"
_UNREACHABLE = sys.maxsize
_MAX_PAIR_STATES = 200_000
_MIN_COMPONENTS_FOR_PAIR_HEURISTIC = 3


class _Component(NamedTuple):
    """Connected walkable component with indexed forward and reverse moves.

    Attributes:
        size: Number of walkable cells in the component.
        starts: Starting cell indices of all robots in the component.
        shelters: Cell indices of all shelters in the component.
        next_cell: Transition table indexed by [direction][cell], returning
            the destination cell after one step (or the same cell if blocked).
        prev_cells: Reverse transition table indexed by
            [direction][target_cell], listing all source cells that move into
            target_cell in that direction.
    """

    size: int
    starts: tuple[int, ...]
    shelters: frozenset[int]
    next_cell: tuple[tuple[int, ...], ...]
    prev_cells: tuple[tuple[tuple[int, ...], ...], ...]


class _PairHeuristicTable(NamedTuple):
    """Exact pairwise broadcast distance table for two robot components."""

    first: int
    second: int
    stride: int
    distances: list[int]


def _parse_regions(text: str) -> list[list[str]]:
    """Split puzzle text into individual region grids.

    Args:
        text: Raw puzzle input containing blank-line-separated grids.

    Returns:
        List of grids, where each grid is a list of equal-width row strings.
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


def _flood_fill_component(
    grid: list[str],
    start: Coord,
    seen: set[Coord],
) -> tuple[list[Coord], list[Coord], list[Coord]]:
    """Collect all walkable cells, robots, and shelters connected to start.

    Args:
        grid: Rectangular grid of path, crystal, robot, and shelter tiles.
        start: Unvisited walkable coordinate to begin the flood fill.
        seen: Set of already-visited coordinates, updated in place.

    Returns:
        Tuple of (cells, robots, shelters) coordinate lists for the component.
    """
    rows = len(grid)
    cols = len(grid[0])
    cells: list[Coord] = []
    robots: list[Coord] = []
    shelters: list[Coord] = []
    queue: deque[Coord] = deque([start])
    seen.add(start)

    while queue:
        row, col = queue.popleft()
        cells.append((row, col))
        tile = grid[row][col]
        if tile == _ROBOT:
            robots.append((row, col))
        elif tile == _SHELTER:
            shelters.append((row, col))

        for dr, dc in _DIRECTIONS:
            next_row, next_col = row + dr, col + dc
            if (
                0 <= next_row < rows
                and 0 <= next_col < cols
                and grid[next_row][next_col] != _WALL
                and (next_row, next_col) not in seen
            ):
                seen.add((next_row, next_col))
                queue.append((next_row, next_col))

    return cells, robots, shelters


def _build_component(
    cells: list[Coord],
    robots: list[Coord],
    shelters: list[Coord],
) -> _Component:
    """Index a walkable component and precompute its directional transitions.

    Args:
        cells: All walkable coordinates in the component.
        robots: Starting robot coordinates within cells.
        shelters: Shelter coordinates within cells.

    Returns:
        Immutable _Component with forward and reverse move tables.
    """
    cell_index = {pos: idx for idx, pos in enumerate(cells)}
    size = len(cells)
    next_lists = [[0] * size for _ in _DIRECTIONS]
    prev_lists = [[[] for _ in range(size)] for _ in _DIRECTIONS]

    for idx, (row, col) in enumerate(cells):
        for direction, (dr, dc) in enumerate(_DIRECTIONS):
            # Stay on the current cell when a wall blocks the move.
            target = cell_index.get((row + dr, col + dc), idx)
            next_lists[direction][idx] = target
            prev_lists[direction][target].append(idx)

    return _Component(
        size=size,
        starts=tuple(cell_index[pos] for pos in robots),
        shelters=frozenset(cell_index[pos] for pos in shelters),
        next_cell=tuple(tuple(row) for row in next_lists),
        prev_cells=tuple(
            tuple(tuple(sources) for sources in dir_prev) for dir_prev in prev_lists
        ),
    )


def _extract_components(grid: list[str]) -> list[_Component]:
    """Partition a region grid into connected components containing robots.

    Args:
        grid: Rectangular grid of '.', '#', '@', and 'S' characters.

    Returns:
        List of connected walkable components that contain at least one robot.
    """
    seen: set[Coord] = set()
    components: list[_Component] = []

    for row, line in enumerate(grid):
        for col, tile in enumerate(line):
            if tile == _WALL or (row, col) in seen:
                continue
            cells, robots, shelters = _flood_fill_component(grid, (row, col), seen)
            if robots:
                components.append(_build_component(cells, robots, shelters))

    return components


def _distances_to_shelters(component: _Component) -> list[int]:
    """Compute shortest distance from every cell to any shelter in a component.

    Runs multi-source reverse BFS from all shelters. Blocked self-loops in
    prev_cells are naturally ignored because visited cells are skipped.

    Args:
        component: Walkable component transition graph.

    Returns:
        List mapping each cell index to its shortest shelter distance, or
        _UNREACHABLE if no shelter can be reached.
    """
    dist = [_UNREACHABLE] * component.size
    queue: deque[int] = deque()
    for shelter in component.shelters:
        dist[shelter] = 0
        queue.append(shelter)

    while queue:
        curr = queue.popleft()
        next_dist = dist[curr] + 1
        for prev_by_cell in component.prev_cells:
            for prev_cell in prev_by_cell[curr]:
                if dist[prev_cell] == _UNREACHABLE:
                    dist[prev_cell] = next_dist
                    queue.append(prev_cell)

    return dist


def _shortest_multi_robot(component: _Component) -> int:
    """Find minimum individual moves for multiple robots sharing a component.

    Robots are indistinguishable, move one tile per instruction, and may not
    simultaneously occupy the same tile.

    Args:
        component: Connected component containing two or more robots.

    Returns:
        Fewest individual move instructions to place every robot on a distinct
        shelter.

    Raises:
        ValueError: If no valid shelter assignment is reachable.
    """
    init_state = tuple(sorted(component.starts))
    shelters = component.shelters
    if all(cell in shelters for cell in init_state):
        return 0

    queue: deque[tuple[State, int]] = deque([(init_state, 0)])
    visited: set[State] = {init_state}
    next_cell = component.next_cell

    while queue:
        state, dist = queue.popleft()
        occupied = set(state)
        for idx, cell in enumerate(state):
            for dir_next in next_cell:
                nxt = dir_next[cell]
                if nxt == cell or nxt in occupied:
                    continue
                next_state = tuple(sorted(state[:idx] + (nxt,) + state[idx + 1 :]))
                if next_state in visited:
                    continue
                if all(pos in shelters for pos in next_state):
                    return dist + 1
                visited.add(next_state)
                queue.append((next_state, dist + 1))

    raise ValueError("No valid shelter assignment reachable for component")


def _solve_region_individual(grid: list[str]) -> int:
    """Compute minimum individual instructions to shelter all robots in a grid.

    Args:
        grid: Rectangular grid of '.', '#', '@', and 'S' characters.

    Returns:
        Minimum total single-robot move instructions for the region.

    Raises:
        ValueError: If any robot cannot reach a shelter.
    """
    total_moves = 0
    for component in _extract_components(grid):
        if len(component.starts) == 1:
            dist = _distances_to_shelters(component)[component.starts[0]]
            if dist >= _UNREACHABLE:
                raise ValueError("No shelter reachable for robot")
            total_moves += dist
        else:
            total_moves += _shortest_multi_robot(component)
    return total_moves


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


def _pair_distances(
    comp_a: _Component,
    comp_b: _Component,
) -> list[int]:
    """Compute exact joint broadcast distances for two robot components.

    Runs reverse BFS from all shelter pairs so the resulting table serves as an
    admissible and consistent A* heuristic for regions with three or more
    robots.

    Args:
        comp_a: First robot component.
        comp_b: Second robot component.

    Returns:
        Flat table of length comp_a.size * comp_b.size indexed by
        cell_a * comp_b.size + cell_b giving minimum joint broadcast moves, or
        _UNREACHABLE if no joint shelter state is reachable.
    """
    stride = comp_b.size
    dist = [_UNREACHABLE] * (comp_a.size * stride)
    queue: deque[int] = deque()
    for shelter_a in comp_a.shelters:
        row_offset = shelter_a * stride
        for shelter_b in comp_b.shelters:
            state = row_offset + shelter_b
            dist[state] = 0
            queue.append(state)

    prev_a = comp_a.prev_cells
    prev_b = comp_b.prev_cells
    while queue:
        state = queue.popleft()
        cell_a, cell_b = divmod(state, stride)
        next_dist = dist[state] + 1
        for direction in range(len(_DIRECTIONS)):
            preds_a = prev_a[direction][cell_a]
            preds_b = prev_b[direction][cell_b]
            if not preds_a or not preds_b:
                continue
            for prev_cell_a in preds_a:
                row_offset = prev_cell_a * stride
                for prev_cell_b in preds_b:
                    prev_state = row_offset + prev_cell_b
                    if dist[prev_state] == _UNREACHABLE:
                        dist[prev_state] = next_dist
                        queue.append(prev_state)

    return dist


def _build_broadcast_heuristic(
    components: Sequence[_Component],
) -> Callable[[State], int]:
    """Build an admissible, consistent A* heuristic for broadcast mode.

    For regions with three or more robots, precomputes exact pairwise distance
    tables for component pairs whose joint state space fits within
    _MAX_PAIR_STATES. For two-robot regions (where a pair table would cover
    the entire state space, including states unreachable from the start) and
    any remaining uncovered components, falls back to exact single-robot
    distances.

    Args:
        components: Isolated single-robot components in the region.

    Returns:
        Callable mapping a joint state tuple to a lower bound on remaining
        broadcast moves (or _UNREACHABLE if proven unsolvable).
    """
    count = len(components)
    pair_tables: list[_PairHeuristicTable] = []
    covered: set[int] = set()

    if count >= _MIN_COMPONENTS_FOR_PAIR_HEURISTIC:
        for i in range(count):
            for j in range(i + 1, count):
                if components[i].size * components[j].size <= _MAX_PAIR_STATES:
                    pair_tables.append(
                        _PairHeuristicTable(
                            first=i,
                            second=j,
                            stride=components[j].size,
                            distances=_pair_distances(components[i], components[j]),
                        )
                    )
                    covered.add(i)
                    covered.add(j)

    single_tables: list[tuple[int, list[int]]] = [
        (idx, _distances_to_shelters(components[idx]))
        for idx in range(count)
        if idx not in covered
    ]

    def heuristic(state: State) -> int:
        best = 0
        for table in pair_tables:
            idx = state[table.first] * table.stride + state[table.second]
            best = max(best, table.distances[idx])
        for comp_idx, distances in single_tables:
            best = max(best, distances[state[comp_idx]])
        return best

    return heuristic


def _validate_broadcast_components(components: Sequence[_Component]) -> None:
    """Verify each component satisfies broadcast-mode assumptions.

    Args:
        components: Robot-bearing connected components in a region.

    Raises:
        ValueError: If any component contains multiple robots or no shelter.
    """
    for component in components:
        if len(component.starts) != 1:
            raise ValueError(
                "Broadcast solver expects one robot per connected component"
            )
        if not component.shelters:
            raise ValueError("Robot component has no reachable shelter")


def _search_broadcast_astar(components: Sequence[_Component]) -> int:
    """Run A* search to shelter two or more isolated robots via broadcast.

    Args:
        components: Two or more validated single-robot components.

    Returns:
        Minimum number of broadcast move instructions.

    Raises:
        ValueError: If no broadcast sequence shelters all robots at once.
    """
    start_state: State = tuple(comp.starts[0] for comp in components)
    shelter_sets = tuple(comp.shelters for comp in components)
    # Group forward transition tables by direction for fast state expansion.
    transitions_by_dir = tuple(
        tuple(comp.next_cell[direction] for comp in components)
        for direction in range(len(_DIRECTIONS))
    )

    heuristic = _build_broadcast_heuristic(components)
    initial_h = heuristic(start_state)
    if initial_h >= _UNREACHABLE:
        raise ValueError("No broadcast sequence shelters all robots")

    frontier: list[tuple[int, int, State]] = [(initial_h, 0, start_state)]
    best_cost: dict[State, int] = {start_state: 0}

    while frontier:
        _, cost, state = heapq.heappop(frontier)
        if cost > best_cost[state]:
            continue
        if all(
            cell in shelters for cell, shelters in zip(state, shelter_sets, strict=True)
        ):
            return cost

        next_cost = cost + 1
        for dir_transitions in transitions_by_dir:
            next_state = tuple(
                table[cell] for table, cell in zip(dir_transitions, state, strict=True)
            )
            if next_cost < best_cost.get(next_state, _UNREACHABLE):
                h_val = heuristic(next_state)
                if h_val >= _UNREACHABLE:
                    continue
                best_cost[next_state] = next_cost
                heapq.heappush(frontier, (next_cost + h_val, next_cost, next_state))

    raise ValueError("No broadcast sequence shelters all robots")


def _solve_region_broadcast(grid: list[str]) -> int:
    """Compute minimum broadcast instructions to shelter all robots in a grid.

    Args:
        grid: Rectangular grid of '.', '#', '@', and 'S' characters.

    Returns:
        Minimum number of broadcast move instructions for the region.

    Raises:
        ValueError: If a component violates the single-robot broadcast
            assumption or no broadcast sequence shelters all robots at once.
    """
    components = _extract_components(grid)
    _validate_broadcast_components(components)

    if not components:
        return 0
    if len(components) == 1:
        dist = _distances_to_shelters(components[0])[components[0].starts[0]]
        if dist >= _UNREACHABLE:
            raise ValueError("No shelter reachable for robot")
        return dist
    return _search_broadcast_astar(components)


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
