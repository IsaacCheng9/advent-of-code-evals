"""Advent of Code 2026 Day 10: Icy Expanse.

Both parts are shortest-path searches over the joint state of every robot in
a region, solved with A* and an admissible, consistent heuristic built from
exact distances of relaxed sub-problems.
"""

import heapq
import math
import sys
from collections import deque
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from functools import cache
from itertools import combinations
from pathlib import Path

type Cell = tuple[int, int]

# Up, down, left, right; part two indexes instructions by position here.
DIRECTIONS: tuple[Cell, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))


@dataclass(frozen=True)
class Region:
    """One group of robots and the map they move around."""

    open_cells: frozenset[Cell]
    robots: frozenset[Cell]
    shelters: frozenset[Cell]


def _parse_region(block: str) -> Region:
    tiles = {
        (r, c): ch
        for r, row in enumerate(block.splitlines())
        for c, ch in enumerate(row)
    }

    def cells_of(chars: str) -> frozenset[Cell]:
        return frozenset(cell for cell, ch in tiles.items() if ch in chars)

    return Region(cells_of(".@S"), cells_of("@"), cells_of("S"))


def parse_regions(text: str) -> list[Region]:
    """Parse the blank-line-separated region maps."""
    blocks = text.strip("\n").split("\n\n")
    return [_parse_region(block) for block in blocks if block.strip()]


def _neighbours(cell: Cell, open_cells: frozenset[Cell]) -> Iterator[Cell]:
    r, c = cell
    for dr, dc in DIRECTIONS:
        if (r + dr, c + dc) in open_cells:
            yield r + dr, c + dc


def _bfs_distances(start: Cell, open_cells: frozenset[Cell]) -> dict[Cell, int]:
    """Return the step distance from start to every reachable open cell."""
    distances = {start: 0}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        for neighbour in _neighbours(cell, open_cells):
            if neighbour not in distances:
                distances[neighbour] = distances[cell] + 1
                queue.append(neighbour)
    return distances


def _a_star[S: tuple](
    start: S,
    successors: Callable[[S], Iterable[S]],
    heuristic: Callable[[S], float],
    is_goal: Callable[[S], bool],
) -> int:
    """Return the fewest unit-cost steps from start to a goal state.

    Args:
        start: The initial state.
        successors: Yield the states one step away from a state.
        heuristic: Lower-bound the remaining steps; must be consistent, so
            the first goal popped is optimal. States scored as infinite are
            dead ends and are pruned.
        is_goal: Report whether a state is a goal.

    Returns:
        The length of the shortest path to any goal state.

    Raises:
        ValueError: If no goal state is reachable.
    """
    best = {start: 0}
    heap = [(heuristic(start), 0, start)]
    while heap:
        _, steps, state = heapq.heappop(heap)
        if steps > best[state]:
            continue  # Stale entry superseded by a shorter path.
        if is_goal(state):
            return steps
        for successor in successors(state):
            new_steps = steps + 1
            if new_steps >= best.get(successor, math.inf):
                continue
            estimate = heuristic(successor)
            if estimate == math.inf:
                continue
            best[successor] = new_steps
            heapq.heappush(heap, (new_steps + estimate, new_steps, successor))
    raise ValueError("No goal state is reachable.")


def _connected_components(open_cells: frozenset[Cell]) -> list[frozenset[Cell]]:
    components = []
    unvisited = set(open_cells)
    while unvisited:
        component = frozenset(_bfs_distances(unvisited.pop(), open_cells))
        unvisited -= component
        components.append(component)
    return components


# Part one: robots move one at a time.


def _min_assignment_cost(
    positions: Sequence[Cell], shelter_distances: Sequence[dict[Cell, int]]
) -> float:
    """Return the cheapest way to send each robot to a distinct shelter.

    Ignore collisions between robots, which makes this a lower bound on the
    true cost. Solve the assignment with a DP over robots, keyed by the
    bitmask of shelters already taken.
    """
    cost_by_taken: dict[int, float] = {0: 0}
    for position in positions:
        next_cost: dict[int, float] = {}
        for taken, cost in cost_by_taken.items():
            for shelter, distances in enumerate(shelter_distances):
                if taken >> shelter & 1 or position not in distances:
                    continue
                key = taken | 1 << shelter
                candidate = cost + distances[position]
                if candidate < next_cost.get(key, math.inf):
                    next_cost[key] = candidate
        cost_by_taken = next_cost
    return min(cost_by_taken.values(), default=math.inf)


def _min_individual_moves(
    robots: frozenset[Cell], shelters: frozenset[Cell], open_cells: frozenset[Cell]
) -> int:
    """Return the fewest single-robot moves to put every robot in a shelter.

    A state is the sorted tuple of robot positions; robots are
    interchangeable, so sorting merges equivalent states.
    """
    shelter_distances = [_bfs_distances(s, open_cells) for s in shelters]

    @cache
    def heuristic(state: tuple[Cell, ...]) -> float:
        return _min_assignment_cost(state, shelter_distances)

    def successors(state: tuple[Cell, ...]) -> Iterator[tuple[Cell, ...]]:
        occupied = set(state)
        for i, position in enumerate(state):
            for step in _neighbours(position, open_cells):
                if step not in occupied:
                    yield tuple(sorted(state[:i] + (step,) + state[i + 1 :]))

    return _a_star(
        tuple(sorted(robots)),
        successors,
        heuristic,
        lambda state: all(position in shelters for position in state),
    )


def _solve_individual(region: Region) -> int:
    """Return the fewest single-robot moves to shelter every robot.

    Walled-off areas cannot interact, so solve each one separately.
    """
    total = 0
    for component in _connected_components(region.open_cells):
        if robots := region.robots & component:
            total += _min_individual_moves(
                robots, region.shelters & component, component
            )
    return total


def part_one(text: str) -> int:
    """Return the product of the minimum moves for each region."""
    return math.prod(_solve_individual(region) for region in parse_regions(text))


# Part two: every robot obeys the same broadcast instruction.


@dataclass(frozen=True)
class Automaton:
    """A deterministic response to broadcast instructions.

    For a single robot, states index the cells of its walled area; see
    _pair_automaton for two robots moving together. transitions[s][d] is
    the state after the instruction DIRECTIONS[d], which is s itself when the
    move is blocked.
    """

    transitions: tuple[tuple[int, ...], ...]
    sheltered: tuple[bool, ...]

    def __len__(self) -> int:
        return len(self.transitions)


def _build_automaton(cells: Sequence[Cell], shelters: frozenset[Cell]) -> Automaton:
    """Build the automaton of a robot confined to cells."""
    index = {cell: i for i, cell in enumerate(cells)}
    transitions = tuple(
        tuple(index.get((r + dr, c + dc), i) for dr, dc in DIRECTIONS)
        for i, (r, c) in enumerate(cells)
    )
    return Automaton(transitions, tuple(cell in shelters for cell in cells))


def _pair_automaton(a: Automaton, b: Automaton) -> Automaton:
    """Return the automaton of two robots obeying the same broadcasts.

    The joint state of a in x and b in y is x * len(b) + y, and it counts as
    sheltered only when both robots are.
    """
    size_b = len(b)
    transitions = tuple(
        tuple(x * size_b + y for x, y in zip(row_a, row_b))
        for row_a in a.transitions
        for row_b in b.transitions
    )
    sheltered = tuple(sa and sb for sa in a.sheltered for sb in b.sheltered)
    return Automaton(transitions, sheltered)


def _instructions_to_shelter(automaton: Automaton) -> list[float]:
    """Return the fewest instructions from each state to a sheltered state.

    Run a reverse BFS from every sheltered state; states that can never be
    sheltered stay infinite.
    """
    predecessors: list[list[int]] = [[] for _ in range(len(automaton))]
    for state, row in enumerate(automaton.transitions):
        for target in row:
            predecessors[target].append(state)
    distances = [0 if s else math.inf for s in automaton.sheltered]
    queue = deque(i for i, s in enumerate(automaton.sheltered) if s)
    while queue:
        state = queue.popleft()
        for previous in predecessors[state]:
            if distances[previous] == math.inf:
                distances[previous] = distances[state] + 1
                queue.append(previous)
    return distances


def _solve_broadcast(region: Region) -> int:
    """Return the fewest broadcast instructions to shelter every robot.

    A state holds each robot's automaton state. The heuristic is the largest
    exact distance to shelter over every single robot and every pair of
    robots, each solved alone: sheltering everyone shelters each of them, so
    it is admissible, and one instruction changes each distance by at most
    one, so it is consistent.

    Raises:
        ValueError: If two robots share a walled area, since collisions
            between broadcast robots are not modelled.
    """
    automata: list[Automaton] = []
    start: list[int] = []
    claimed: set[Cell] = set()
    for robot in sorted(region.robots):
        cells = list(_bfs_distances(robot, region.open_cells))
        if claimed.intersection(cells):
            raise ValueError("Expected each robot in its own walled area.")
        claimed.update(cells)
        automata.append(_build_automaton(cells, region.shelters))
        start.append(cells.index(robot))

    singles = [_instructions_to_shelter(a) for a in automata]
    pairs = [
        (i, j, _instructions_to_shelter(_pair_automaton(automata[i], automata[j])))
        for i, j in combinations(range(len(automata)), 2)
    ]

    def heuristic(state: tuple[int, ...]) -> float:
        single_bound = max(
            (distances[s] for distances, s in zip(singles, state)), default=0
        )
        pair_bound = max(
            (
                distances[state[i] * len(automata[j]) + state[j]]
                for i, j, distances in pairs
            ),
            default=0,
        )
        return max(single_bound, pair_bound)

    def successors(state: tuple[int, ...]) -> Iterator[tuple[int, ...]]:
        for direction in range(len(DIRECTIONS)):
            yield tuple(a.transitions[s][direction] for a, s in zip(automata, state))

    return _a_star(
        tuple(start),
        successors,
        heuristic,
        lambda state: all(a.sheltered[s] for a, s in zip(automata, state)),
    )


def part_two(text: str) -> int:
    """Return the product of the minimum broadcast instructions per region."""
    return math.prod(_solve_broadcast(region) for region in parse_regions(text))


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    data = Path(path).read_text()
    print(f"Part 1: {part_one(data)}")
    print(f"Part 2: {part_two(data)}")
