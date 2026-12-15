"""Solve Advent of Code 2026 Day 10: Icy Expanse."""

import heapq
import math
import sys
from collections import deque
from collections.abc import Callable, Container, Iterable
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path
from typing import Protocol, Self

type Coord = tuple[int, int]
type _ReverseTransitions = list[list[list[int]]]
type _RegionRobotState = tuple[tuple[Coord, ...], ...]

_DIRECTIONS: tuple[Coord, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
# Cap exact pairwise reverse-BFS tables so small-to-medium mazes get exact
# pattern-database bounds while large mazes fall back to single-robot bounds.
_PAIR_TABLE_LIMIT = 25_000


class _SearchState(Protocol):
    """Protocol for search states usable in dicts and priority queues."""

    def __lt__(self, other: Self, /) -> bool: ...
    def __hash__(self) -> int: ...


@dataclass(frozen=True, slots=True)
class _Component:
    """Connected component of walkable tiles holding at least one robot."""

    neighbors: dict[Coord, tuple[Coord, ...]]
    robots: tuple[Coord, ...]
    shelters: frozenset[Coord]


@dataclass(frozen=True, slots=True)
class _RobotAutomaton:
    """Compact integer-indexed transition system for one isolated robot."""

    size: int
    transitions: tuple[tuple[int, ...], ...]
    start: int
    goals: frozenset[int]
    distances: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class _PairTable:
    """Exact minimum broadcast steps for a pair of isolated robots."""

    first_idx: int
    second_idx: int
    second_size: int
    distances: tuple[int, ...]

    def distance(self, first_pos: int, second_pos: int) -> int | None:
        """Return exact broadcast steps from ``(first_pos, second_pos)``."""
        dist = self.distances[first_pos * self.second_size + second_pos]
        return None if dist == -1 else dist


def _parse_regions(text: str) -> list[list[str]]:
    """Split puzzle text into non-empty region grids."""
    lines = (line.strip() for line in text.splitlines())
    return [list(group) for non_empty, group in groupby(lines, bool) if non_empty]


def _flood_fill_component(
    grid: list[str],
    start: Coord,
    visited: set[Coord],
) -> _Component | None:
    """Explore one connected walkable component starting from ``start``.

    Args:
        grid: Region map rows of '#', '.', '@', and 'S' tiles.
        start: Unvisited walkable coordinate to seed the search.
        visited: Shared set of visited coordinates, updated in place.

    Returns:
        Extracted component if it contains at least one robot, else None.

    Raises:
        ValueError: If the component has fewer shelters than robots.
    """
    rows = len(grid)
    visited.add(start)
    queue: deque[Coord] = deque([start])
    neighbors: dict[Coord, tuple[Coord, ...]] = {}
    robots: list[Coord] = []
    shelters: set[Coord] = set()

    while queue:
        row, col = queue.popleft()
        tile = grid[row][col]
        if tile == "@":
            robots.append((row, col))
        elif tile == "S":
            shelters.add((row, col))

        adjacent: list[Coord] = []
        for dr, dc in _DIRECTIONS:
            next_row, next_col = row + dr, col + dc
            if (
                0 <= next_row < rows
                and 0 <= next_col < len(grid[next_row])
                and grid[next_row][next_col] != "#"
            ):
                nxt = (next_row, next_col)
                adjacent.append(nxt)
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
        neighbors[(row, col)] = tuple(adjacent)

    if not robots:
        return None
    if len(shelters) < len(robots):
        raise ValueError("Component has fewer shelters than robots.")
    return _Component(
        neighbors=neighbors,
        robots=tuple(sorted(robots)),
        shelters=frozenset(shelters),
    )


def _extract_components(grid: list[str]) -> list[_Component]:
    """Partition walkable tiles of a region into robot-bearing components."""
    visited: set[Coord] = set()
    components: list[_Component] = []

    for row_idx, row in enumerate(grid):
        for col_idx, tile in enumerate(row):
            start = (row_idx, col_idx)
            if tile == "#" or start in visited:
                continue
            component = _flood_fill_component(grid, start, visited)
            if component is not None:
                components.append(component)

    return components


def _distances_to_shelters(component: _Component) -> dict[Coord, int]:
    """Compute shortest-path distance from each tile to its nearest shelter."""
    distances: dict[Coord, int] = {pos: 0 for pos in component.shelters}
    queue: deque[Coord] = deque(component.shelters)

    while queue:
        pos = queue.popleft()
        next_dist = distances[pos] + 1
        for nxt in component.neighbors[pos]:
            if nxt not in distances:
                distances[nxt] = next_dist
                queue.append(nxt)

    return distances


def _astar_search[State: _SearchState](
    start: State,
    is_goal: Callable[[State], bool],
    neighbors: Callable[[State], Iterable[State]],
    heuristic: Callable[[State], int | None],
) -> int:
    """Find the minimum number of unit-cost transitions to a goal state.

    Args:
        start: Initial search state.
        is_goal: Predicate returning True when a state satisfies the goal.
        neighbors: Function returning states reachable in one step.
        heuristic: Admissible lower bound on remaining steps, or None when no
            goal is reachable from the given state.

    Returns:
        Minimum step count from ``start`` to a goal state.

    Raises:
        ValueError: If no goal state is reachable from ``start``.
    """
    start_h = heuristic(start)
    if start_h is None:
        raise ValueError("No valid sequence reaches all shelters.")

    heap: list[tuple[int, int, State]] = [(start_h, 0, start)]
    best_g: dict[State, int] = {start: 0}

    while heap:
        _, g, state = heapq.heappop(heap)
        if g != best_g.get(state):
            continue
        if is_goal(state):
            return g

        next_g = g + 1
        for next_state in neighbors(state):
            if next_state == state:
                continue
            prev_g = best_g.get(next_state)
            if prev_g is None or next_g < prev_g:
                next_h = heuristic(next_state)
                if next_h is not None:
                    best_g[next_state] = next_g
                    heapq.heappush(heap, (next_g + next_h, next_g, next_state))

    raise ValueError("No valid sequence reaches all shelters.")


def _min_component_steps(component: _Component) -> int:
    """Find minimum single-robot moves to place all robots on unique shelters.

    Uses the direct BFS distance when a component holds one robot, and runs A*
    over canonicalized robot positions when multiple robots share a component.

    Args:
        component: Validated robot-bearing component.

    Returns:
        Minimum total single-step instructions for this component.
    """
    dist_to_shelter = _distances_to_shelters(component)
    if len(component.robots) == 1:
        return dist_to_shelter[component.robots[0]]

    # Robots are interchangeable, so canonicalize states as sorted tuples.
    # Summing each robot's shortest shelter distance is admissible and
    # consistent because each instruction moves one robot by one edge.
    def neighbors(state: tuple[Coord, ...]) -> list[tuple[Coord, ...]]:
        occupied = set(state)
        return [
            tuple(sorted((*state[:idx], nxt, *state[idx + 1 :])))
            for idx, pos in enumerate(state)
            for nxt in component.neighbors[pos]
            if nxt not in occupied
        ]

    return _astar_search(
        start=component.robots,
        is_goal=lambda state: all(pos in component.shelters for pos in state),
        neighbors=neighbors,
        heuristic=lambda state: sum(dist_to_shelter[pos] for pos in state),
    )


def _min_region_steps(grid: list[str]) -> int:
    """Compute minimum individual instructions to shelter every robot."""
    return sum(
        _min_component_steps(component) for component in _extract_components(grid)
    )


def part_one(text: str) -> int:
    """Solve Day 10 Part 1.

    Args:
        text: Puzzle input containing one or more regions separated by blank
            lines.

    Returns:
        Product of the minimum instructions required for each region.
    """
    return math.prod(_min_region_steps(grid) for grid in _parse_regions(text))


def _build_automaton(component: _Component) -> _RobotAutomaton:
    """Compile a single-robot component into an integer-indexed automaton."""
    nodes = sorted(component.neighbors)
    index = {pos: idx for idx, pos in enumerate(nodes)}
    transitions = tuple(
        tuple(
            index.get((row + dr, col + dc), idx) for idx, (row, col) in enumerate(nodes)
        )
        for dr, dc in _DIRECTIONS
    )
    dist_map = _distances_to_shelters(component)
    return _RobotAutomaton(
        size=len(nodes),
        transitions=transitions,
        start=index[component.robots[0]],
        goals=frozenset(index[pos] for pos in component.shelters),
        distances=tuple(dist_map[pos] for pos in nodes),
    )


def _reverse_transitions(automaton: _RobotAutomaton) -> _ReverseTransitions:
    """Invert forward transitions into predecessor lists for reverse BFS."""
    reverse: _ReverseTransitions = [
        [[] for _ in range(automaton.size)] for _ in _DIRECTIONS
    ]
    for dir_idx, targets in enumerate(automaton.transitions):
        for source, target in enumerate(targets):
            reverse[dir_idx][target].append(source)
    return reverse


def _pairwise_broadcast_distances(
    first: _RobotAutomaton,
    first_rev: _ReverseTransitions,
    second: _RobotAutomaton,
    second_rev: _ReverseTransitions,
) -> tuple[int, ...]:
    """Compute exact minimum broadcast steps for a pair of isolated robots.

    Runs reverse multi-source BFS from all joint shelter states over the
    product state space ``first.size * second.size``.

    Args:
        first: First robot automaton.
        first_rev: Predecessor lists ``first_rev[dir_idx][target]``.
        second: Second robot automaton.
        second_rev: Predecessor lists ``second_rev[dir_idx][target]``.

    Returns:
        Flat tuple indexed by ``u * second.size + v`` giving the minimum
        broadcast steps from ``(u, v)`` to ``first.goals x second.goals``, or
        ``-1`` if unreachable.
    """
    second_size = second.size
    dist = [-1] * (first.size * second_size)
    queue: deque[int] = deque()

    for goal_a in first.goals:
        base = goal_a * second_size
        for goal_b in second.goals:
            state = base + goal_b
            dist[state] = 0
            queue.append(state)

    while queue:
        state = queue.popleft()
        next_dist = dist[state] + 1
        pos_a, pos_b = divmod(state, second_size)
        for rev_a, rev_b in zip(first_rev, second_rev, strict=True):
            for prev_a in rev_a[pos_a]:
                prev_base = prev_a * second_size
                for prev_b in rev_b[pos_b]:
                    prev_state = prev_base + prev_b
                    if dist[prev_state] == -1:
                        dist[prev_state] = next_dist
                        queue.append(prev_state)

    return tuple(dist)


def _build_pair_tables(automata: list[_RobotAutomaton]) -> list[_PairTable]:
    """Build exact pairwise pattern databases within ``_PAIR_TABLE_LIMIT``."""
    pair_tables: list[_PairTable] = []
    rev_cache: dict[int, _ReverseTransitions] = {}

    def get_reverse(idx: int) -> _ReverseTransitions:
        if idx not in rev_cache:
            rev_cache[idx] = _reverse_transitions(automata[idx])
        return rev_cache[idx]

    for i, first in enumerate(automata):
        for j in range(i + 1, len(automata)):
            second = automata[j]
            if first.size * second.size <= _PAIR_TABLE_LIMIT:
                distances = _pairwise_broadcast_distances(
                    first,
                    get_reverse(i),
                    second,
                    get_reverse(j),
                )
                pair_tables.append(
                    _PairTable(
                        first_idx=i,
                        second_idx=j,
                        second_size=second.size,
                        distances=distances,
                    )
                )

    return pair_tables


def _make_isolated_heuristic(
    automata: list[_RobotAutomaton],
    pair_tables: list[_PairTable],
) -> Callable[[tuple[int, ...]], int | None]:
    """Build an admissible, consistent heuristic for isolated broadcast search.

    Combines exact pairwise pattern-database distances with single-robot
    shelter distances for any robot not covered by a pair table.

    Args:
        automata: Deduplicated single-robot automata for a region.
        pair_tables: Precomputed exact pairwise distance tables.

    Returns:
        Heuristic returning a lower bound on remaining broadcast steps, or None
        when any tracked pair cannot reach its shelters simultaneously.
    """
    covered = {
        idx for table in pair_tables for idx in (table.first_idx, table.second_idx)
    }
    uncovered = [
        (idx, automaton.distances)
        for idx, automaton in enumerate(automata)
        if idx not in covered
    ]

    def heuristic(state: tuple[int, ...]) -> int | None:
        bound = 0
        for table in pair_tables:
            dist = table.distance(state[table.first_idx], state[table.second_idx])
            if dist is None:
                return None
            bound = max(bound, dist)
        for idx, distances in uncovered:
            bound = max(bound, distances[state[idx]])
        return bound

    return heuristic


def _min_broadcast_isolated(automata: list[_RobotAutomaton]) -> int:
    """Find minimum broadcast steps when every robot is in its own component.

    Deduplicates identical automata and runs A* over their joint positions
    using pairwise pattern-database and single-robot lower bounds.

    Args:
        automata: Single-robot automata for a region.

    Returns:
        Minimum broadcast instruction count so all robots are simultaneously
        in shelters.
    """
    unique = list(dict.fromkeys(automata))
    if not unique:
        return 0
    if len(unique) == 1:
        return unique[0].distances[unique[0].start]

    pair_tables = _build_pair_tables(unique)
    heuristic = _make_isolated_heuristic(unique, pair_tables)

    goals_by_robot = tuple(automaton.goals for automaton in unique)
    dir_transitions = tuple(
        tuple(automaton.transitions[dir_idx] for automaton in unique)
        for dir_idx in range(len(_DIRECTIONS))
    )
    start = tuple(automaton.start for automaton in unique)

    def is_goal(state: tuple[int, ...]) -> bool:
        return all(
            pos in goals for pos, goals in zip(state, goals_by_robot, strict=True)
        )

    def neighbors(state: tuple[int, ...]) -> list[tuple[int, ...]]:
        return [
            tuple(table[pos] for table, pos in zip(tables, state, strict=True))
            for tables in dir_transitions
        ]

    return _astar_search(start, is_goal, neighbors, heuristic)


def _step_component_broadcast(
    positions: tuple[Coord, ...],
    walkable: Container[Coord],
    direction: Coord,
) -> tuple[Coord, ...]:
    """Advance all robots in one connected component under a broadcast move.

    Processes robots from front to back along ``direction`` so chains of
    adjacent robots advance simultaneously unless blocked by a wall or a
    stationary robot.

    Args:
        positions: Current coordinates of robots in the component.
        walkable: Walkable tile coordinates in the component.
        direction: Movement delta ``(dr, dc)``.

    Returns:
        Sorted tuple of robot coordinates after applying the move.
    """
    dr, dc = direction
    ordered = sorted(positions, key=lambda pos: pos[0] * dr + pos[1] * dc, reverse=True)
    occupied: set[Coord] = set()
    for row, col in ordered:
        nxt = (row + dr, col + dc)
        target = nxt if nxt in walkable and nxt not in occupied else (row, col)
        occupied.add(target)
    return tuple(sorted(occupied))


def _min_broadcast_general(components: list[_Component]) -> int:
    """Find minimum broadcast steps when a component holds multiple robots."""
    dist_maps = [_distances_to_shelters(component) for component in components]
    start: _RegionRobotState = tuple(component.robots for component in components)

    def is_goal(state: _RegionRobotState) -> bool:
        return all(
            pos in component.shelters
            for comp_state, component in zip(state, components, strict=True)
            for pos in comp_state
        )

    def neighbors(state: _RegionRobotState) -> list[_RegionRobotState]:
        return [
            tuple(
                _step_component_broadcast(comp_state, component.neighbors, direction)
                for comp_state, component in zip(state, components, strict=True)
            )
            for direction in _DIRECTIONS
        ]

    def heuristic(state: _RegionRobotState) -> int:
        return max(
            (
                dist_map[pos]
                for comp_state, dist_map in zip(state, dist_maps, strict=True)
                for pos in comp_state
            ),
            default=0,
        )

    return _astar_search(start, is_goal, neighbors, heuristic)


def _min_broadcast_region_steps(grid: list[str]) -> int:
    """Compute minimum broadcast instructions to shelter all robots."""
    components = _extract_components(grid)
    if not components:
        return 0

    if all(len(component.robots) == 1 for component in components):
        automata = [_build_automaton(component) for component in components]
        return _min_broadcast_isolated(automata)

    return _min_broadcast_general(components)


def part_two(text: str) -> int:
    """Solve Day 10 Part 2.

    Args:
        text: Puzzle input containing one or more regions separated by blank
            lines.

    Returns:
        Product of the minimum broadcast instructions required for each region.
    """
    return math.prod(_min_broadcast_region_steps(grid) for grid in _parse_regions(text))


def main() -> None:
    """Run both puzzle parts against the given or default input file."""
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")


if __name__ == "__main__":
    main()
