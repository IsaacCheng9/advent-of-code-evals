"""Advent of Code 2026 Day 10: Icy Expanse."""

import heapq
from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import product
from math import prod
from pathlib import Path

type Coord = tuple[int, int]
type Grid = list[str]
type State = tuple[int, ...]

WALL = "#"
ROBOT = "@"
SHELTER = "S"
DIRECTIONS: tuple[Coord, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))

_UNREACHABLE = 10**9
_MAX_PDB_STATES = 25_000
_MAX_PDB_GROUP_SIZE = 3


@dataclass(frozen=True, slots=True)
class GridComponent:
    """A connected region of passable tiles containing at least one robot."""

    cells: list[Coord]
    robots: list[Coord]
    shelters: list[Coord]


@dataclass(frozen=True, slots=True)
class RobotMaze:
    """Compact graph representation of a single-robot component."""

    transitions: list[tuple[int, int, int, int]]
    goal_distances: list[int]
    start: int
    goal: int

    @property
    def size(self) -> int:
        """Return the number of passable cells in this component."""
        return len(self.transitions)


@dataclass(frozen=True, slots=True)
class PatternDB:
    """Exact broadcast distance table for a subset of robots."""

    robot_indices: tuple[int, ...]
    distances: list[int]
    strides: tuple[int, ...]

    def lookup(self, state: State) -> int:
        """Return the exact broadcast distance for this subset from state."""
        index = 0
        for robot_idx, stride in zip(self.robot_indices, self.strides, strict=True):
            index += state[robot_idx] * stride
        return self.distances[index]


def _parse_regions(text: str) -> list[Grid]:
    """Split puzzle input into non-empty region grids."""
    regions: list[Grid] = []
    for block in text.strip().split("\n\n"):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if lines:
            regions.append(lines)
    return regions


def _passable_neighbors(grid: Grid, pos: Coord) -> Iterator[Coord]:
    """Yield orthogonally adjacent non-wall coordinates within grid bounds."""
    rows, cols = len(grid), len(grid[0])
    r, c = pos
    for dr, dc in DIRECTIONS:
        nr, nc = r + dr, c + dc
        if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != WALL:
            yield (nr, nc)


def _extract_components(grid: Grid) -> list[GridComponent]:
    """Find all connected passable components that contain at least one robot."""
    rows, cols = len(grid), len(grid[0])
    visited: set[Coord] = set()
    components: list[GridComponent] = []

    for r in range(rows):
        for c in range(cols):
            start = (r, c)
            if grid[r][c] == WALL or start in visited:
                continue

            visited.add(start)
            queue: deque[Coord] = deque([start])
            cells: list[Coord] = []
            robots: list[Coord] = []
            shelters: list[Coord] = []

            while queue:
                pos = queue.popleft()
                cells.append(pos)
                tile = grid[pos[0]][pos[1]]
                if tile == ROBOT:
                    robots.append(pos)
                elif tile == SHELTER:
                    shelters.append(pos)

                for nxt in _passable_neighbors(grid, pos):
                    if nxt not in visited:
                        visited.add(nxt)
                        queue.append(nxt)

            if robots:
                components.append(GridComponent(cells, robots, shelters))

    return components


def _build_robot_maze(component: GridComponent) -> RobotMaze:
    """Build transition table and goal distances for a 1-robot component.

    Args:
        component: Connected component with exactly one robot and one shelter.

    Returns:
        Compact RobotMaze with per-direction transitions and exact BFS
        distances from every cell to the shelter.

    Raises:
        ValueError: If the component does not have one robot and one shelter.
    """
    if len(component.robots) != 1 or len(component.shelters) != 1:
        raise ValueError("Expected exactly one robot and one shelter per component")

    pos_to_idx = {pos: idx for idx, pos in enumerate(component.cells)}
    transitions: list[tuple[int, int, int, int]] = []
    for idx, (r, c) in enumerate(component.cells):
        # Stay in place when a move would hit a wall or leave the component.
        transitions.append(
            (
                pos_to_idx.get((r + DIRECTIONS[0][0], c + DIRECTIONS[0][1]), idx),
                pos_to_idx.get((r + DIRECTIONS[1][0], c + DIRECTIONS[1][1]), idx),
                pos_to_idx.get((r + DIRECTIONS[2][0], c + DIRECTIONS[2][1]), idx),
                pos_to_idx.get((r + DIRECTIONS[3][0], c + DIRECTIONS[3][1]), idx),
            )
        )

    start = pos_to_idx[component.robots[0]]
    goal = pos_to_idx[component.shelters[0]]

    # Run backward BFS from the shelter since non-wall moves are symmetric.
    goal_distances = [_UNREACHABLE] * len(component.cells)
    goal_distances[goal] = 0
    queue: deque[int] = deque([goal])
    while queue:
        u = queue.popleft()
        next_dist = goal_distances[u] + 1
        for v in transitions[u]:
            if goal_distances[v] == _UNREACHABLE:
                goal_distances[v] = next_dist
                queue.append(v)

    return RobotMaze(transitions, goal_distances, start, goal)


def _shortest_path_multi(grid: Grid, starts: list[Coord], shelters: set[Coord]) -> int:
    """Compute minimum individual moves for multiple robots in one component."""
    init_state = tuple(sorted(starts))
    queue: deque[tuple[tuple[Coord, ...], int]] = deque([(init_state, 0)])
    visited: set[tuple[Coord, ...]] = {init_state}

    while queue:
        state, dist = queue.popleft()
        if all(pos in shelters for pos in state):
            return dist
        occupied = set(state)
        for idx, pos in enumerate(state):
            for nxt in _passable_neighbors(grid, pos):
                if nxt in occupied:
                    continue
                new_state = tuple(sorted(state[:idx] + (nxt,) + state[idx + 1 :]))
                if new_state not in visited:
                    visited.add(new_state)
                    queue.append((new_state, dist + 1))

    raise ValueError("Unable to move all robots into shelters")


def _min_region_instructions(grid: Grid) -> int:
    """Find minimum individual instructions to shelter every robot in grid."""
    total = 0
    for component in _extract_components(grid):
        if len(component.robots) == 1 and len(component.shelters) == 1:
            maze = _build_robot_maze(component)
            dist = maze.goal_distances[maze.start]
            if dist == _UNREACHABLE:
                raise ValueError(
                    f"No path from {component.robots[0]} to {component.shelters[0]}"
                )
            total += dist
        else:
            total += _shortest_path_multi(
                grid, component.robots, set(component.shelters)
            )
    return total


def part_one(text: str) -> int:
    """Return the product of minimum individual instructions across regions.

    Args:
        text: Puzzle input containing regions separated by blank lines.

    Returns:
        Product of minimum instruction counts for all regions.
    """
    return prod(_min_region_instructions(region) for region in _parse_regions(text))


def _reverse_transitions(
    transitions: list[tuple[int, int, int, int]],
) -> list[list[list[int]]]:
    """Invert a transition table to map (dest_cell, direction) to sources."""
    reverse: list[list[list[int]]] = [
        [[] for _ in range(len(DIRECTIONS))] for _ in range(len(transitions))
    ]
    for src, dests in enumerate(transitions):
        for direction, dest in enumerate(dests):
            reverse[dest][direction].append(src)
    return reverse


def _build_pattern_db(
    mazes: list[RobotMaze], robot_indices: tuple[int, ...]
) -> PatternDB:
    """Compute exact broadcast distances to shelters for a subset of robots.

    Performs a backward BFS over the Cartesian product of the subset's cells,
    starting from all selected robots at their shelters.

    Args:
        mazes: All robot mazes in the region.
        robot_indices: Indices of the robots included in this pattern database.

    Returns:
        Populated PatternDB with flat mixed-radix indexing.
    """
    group_size = len(robot_indices)
    sizes = [mazes[i].size for i in robot_indices]
    rev_tables = [_reverse_transitions(mazes[i].transitions) for i in robot_indices]

    # Compute mixed-radix strides for flat array indexing.
    strides = [1] * group_size
    for j in range(group_size - 2, -1, -1):
        strides[j] = strides[j + 1] * sizes[j + 1]
    total_states = strides[0] * sizes[0]
    strides_tuple = tuple(strides)

    goal_state = tuple(mazes[i].goal for i in robot_indices)
    goal_idx = sum(
        pos * stride for pos, stride in zip(goal_state, strides_tuple, strict=True)
    )

    distances = [_UNREACHABLE] * total_states
    distances[goal_idx] = 0
    queue: deque[tuple[int, State]] = deque([(goal_idx, goal_state)])

    while queue:
        curr_idx, curr_state = queue.popleft()
        next_dist = distances[curr_idx] + 1
        for direction in range(len(DIRECTIONS)):
            pred_lists = [
                rev_tables[j][curr_state[j]][direction] for j in range(group_size)
            ]
            if not all(pred_lists):
                continue
            for prev_state in product(*pred_lists):
                prev_idx = 0
                for pos, stride in zip(prev_state, strides_tuple, strict=True):
                    prev_idx += pos * stride
                if distances[prev_idx] == _UNREACHABLE:
                    distances[prev_idx] = next_dist
                    queue.append((prev_idx, prev_state))

    return PatternDB(robot_indices, distances, strides_tuple)


def _build_pattern_dbs(mazes: list[RobotMaze]) -> list[PatternDB]:
    """Partition robots into small pattern databases that fit the state cap."""
    dbs: list[PatternDB] = []
    idx = 0
    while idx < len(mazes):
        group = [idx]
        state_count = mazes[idx].size
        idx += 1
        while (
            idx < len(mazes)
            and len(group) < _MAX_PDB_GROUP_SIZE
            and state_count * mazes[idx].size <= _MAX_PDB_STATES
        ):
            state_count *= mazes[idx].size
            group.append(idx)
            idx += 1
        if len(group) >= 2:
            dbs.append(_build_pattern_db(mazes, tuple(group)))
    return dbs


def _min_region_broadcast(grid: Grid) -> int:
    """Find minimum broadcast instructions to shelter every robot in grid."""
    mazes = [_build_robot_maze(comp) for comp in _extract_components(grid)]
    if not mazes:
        return 0

    pattern_dbs = _build_pattern_dbs(mazes)
    start: State = tuple(maze.start for maze in mazes)
    goal: State = tuple(maze.goal for maze in mazes)
    transitions = [maze.transitions for maze in mazes]
    single_dists = [maze.goal_distances for maze in mazes]
    num_robots = len(mazes)

    def heuristic(state: State) -> int:
        # Take the max over admissible single-robot and subset PDB distances.
        best = max(single_dists[i][state[i]] for i in range(num_robots))
        for db in pattern_dbs:
            best = max(best, db.lookup(state))
        return best

    # Run A* over the joint robot state space.
    heap: list[tuple[int, int, State]] = [(heuristic(start), 0, start)]
    best_g: dict[State, int] = {start: 0}

    while heap:
        _, g, state = heapq.heappop(heap)
        if state == goal:
            return g
        if g > best_g[state]:
            continue

        next_g = g + 1
        for direction in range(len(DIRECTIONS)):
            nxt = tuple(transitions[i][state[i]][direction] for i in range(num_robots))
            if nxt == state:
                continue
            prev_g = best_g.get(nxt)
            if prev_g is None or next_g < prev_g:
                best_g[nxt] = next_g
                h_val = heuristic(nxt)
                if h_val < _UNREACHABLE:
                    heapq.heappush(heap, (next_g + h_val, next_g, nxt))

    raise ValueError("Unable to move all robots into shelters via broadcast")


def part_two(text: str) -> int:
    """Return the product of minimum broadcast instructions across regions.

    Args:
        text: Puzzle input containing regions separated by blank lines.

    Returns:
        Product of minimum broadcast instruction counts for all regions.
    """
    return prod(_min_region_broadcast(region) for region in _parse_regions(text))


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
