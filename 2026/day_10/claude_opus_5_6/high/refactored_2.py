"""Solve Advent of Code 2026 Day 10: Icy Expanse."""

import math
import sys
from collections import defaultdict
from collections.abc import Callable, Hashable, Iterable
from operator import getitem
from pathlib import Path
from typing import NamedTuple

type Position = tuple[int, int]
type Grid = dict[Position, str]

# Merge two machines only if their combined state count stays below this, so
# that tabulating the pair costs less than the search time it saves.
MERGE_LIMIT = 20_000


class Machine(NamedTuple):
    """Describe how one or more robots respond to broadcasts.

    States are numbered from 0, the starting state.

    Attributes:
        moves: The state reached from each state by each of the four
            directions.
        distances: The fewest broadcasts from each state to a sheltered one,
            or infinity if there is no way to get there.
    """

    moves: list[tuple[int, ...]]
    distances: list[float]


def parse_regions(text: str) -> list[Grid]:
    """Map the position of every open tile to its symbol in each region."""
    return [
        {
            (row, col): tile
            for row, line in enumerate(region.splitlines())
            for col, tile in enumerate(line)
            if tile != "#"
        }
        for region in text.strip().split("\n\n")
    ]


def find_robots(grid: Grid) -> list[Position]:
    """Return the starting position of every robot."""
    return [position for position, tile in grid.items() if tile == "@"]


def neighbours(position: Position) -> tuple[Position, ...]:
    """Return the positions above, below, left, and right of a position."""
    row, col = position
    return (row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1)


def distances_from(grid: Grid, start: Position) -> dict[Position, int]:
    """Return the shortest distance from start to each reachable tile."""
    distances = {start: 0}
    queue = [start]
    # The queue grows during iteration, so this visits every reachable tile.
    for position in queue:
        for neighbour in neighbours(position):
            if neighbour in grid and neighbour not in distances:
                distances[neighbour] = distances[position] + 1
                queue.append(neighbour)
    return distances


def fewest_instructions(grid: Grid) -> int:
    """Return the fewest instructions that move every robot onto a shelter.

    Robots are interchangeable, so whenever one blocks another's shortest path
    the two can swap targets without increasing the total. Collisions therefore
    never add cost, and the answer is the minimum-cost assignment of robots to
    shelters.

    Raises:
        ValueError: If the robots cannot all reach separate shelters.
    """
    # Assign robots one at a time, keeping the cheapest cost for each set of
    # occupied shelters.
    costs: dict[frozenset[Position], int] = {frozenset(): 0}
    for robot in find_robots(grid):
        shelters = [
            (position, distance)
            for position, distance in distances_from(grid, robot).items()
            if grid[position] == "S"
        ]
        next_costs: dict[frozenset[Position], int] = {}
        for occupied, cost in costs.items():
            for shelter, distance in shelters:
                if shelter not in occupied:
                    key = occupied | {shelter}
                    total = cost + distance
                    next_costs[key] = min(total, next_costs.get(key, total))
        costs = next_costs

    if not costs:
        raise ValueError("Robots cannot all reach separate shelters.")
    return min(costs.values())


def build_machine[State: Hashable](
    start: State,
    successors: Callable[[State], Iterable[State]],
    is_sheltered: Callable[[State], bool],
) -> Machine:
    """Tabulate every state reachable from start.

    Args:
        start: The initial state, which becomes state 0.
        successors: Return the state reached by each direction in turn.
        is_sheltered: Return whether every robot is on a shelter.

    Returns:
        The moves and shelter distances of the numbered states.
    """
    ids = {start: 0}
    states = [start]
    moves = []
    predecessors: list[list[int]] = [[]]
    # The list grows during iteration, so this visits every reachable state.
    for source, state in enumerate(states):
        targets = []
        for successor in successors(state):
            target = ids.setdefault(successor, len(states))
            if target == len(states):
                states.append(successor)
                predecessors.append([])
            predecessors[target].append(source)
            targets.append(target)
        moves.append(tuple(targets))

    # Search backwards from all of the sheltered states at once.
    queue = [i for i, state in enumerate(states) if is_sheltered(state)]
    distances = [math.inf] * len(states)
    for i in queue:
        distances[i] = 0
    for target in queue:
        for source in predecessors[target]:
            if distances[source] == math.inf:
                distances[source] = distances[target] + 1
                queue.append(source)
    return Machine(moves, distances)


def robot_machine(grid: Grid, robot: Position) -> Machine:
    """Build the machine for a single robot, which stays put when blocked.

    Raises:
        ValueError: If another robot shares the area, as they could collide.
    """
    if any(
        grid[position] == "@" and position != robot
        for position in distances_from(grid, robot)
    ):
        raise ValueError("Robots must be isolated from each other.")
    return build_machine(
        robot,
        lambda position: [
            neighbour if neighbour in grid else position
            for neighbour in neighbours(position)
        ],
        lambda position: grid[position] == "S",
    )


def merge(first: Machine, second: Machine) -> Machine:
    """Combine two machines into one that follows the same broadcasts."""
    return build_machine(
        (0, 0),
        lambda state: zip(first.moves[state[0]], second.moves[state[1]]),
        lambda state: first.distances[state[0]] == 0 == second.distances[state[1]],
    )


def merge_small(machines: list[Machine]) -> list[Machine]:
    """Merge the smallest machines together while they fit MERGE_LIMIT."""
    machines = sorted(machines, key=lambda machine: len(machine.moves))
    merged = []
    while len(machines) > 1:
        first, second, *rest = machines
        if len(first.moves) * len(second.moves) > MERGE_LIMIT:
            break
        merged.append(merge(first, second))
        machines = rest
    return merged + machines


def fewest_broadcasts(grid: Grid) -> int:
    """Return the fewest broadcasts that put every robot on a shelter.

    Walls separate the robots, so each one moves independently. Run A* over
    the joint state of all machines, using the largest shelter distance of any
    machine as the lower bound on the broadcasts remaining. Merging small
    machines first tightens that bound, because a merged distance accounts for
    both robots being sheltered at the same time.

    Raises:
        ValueError: If robots share an area or cannot all be sheltered at once.
    """
    machines = merge_small([robot_machine(grid, robot) for robot in find_robots(grid)])
    moves = [machine.moves for machine in machines]
    distances = [machine.distances for machine in machines]

    # Group pending (steps, state) pairs by estimated total. Estimates are
    # small integers that never decrease along a path, so buckets replace a
    # heap, and popping the newest entry favours the deepest paths.
    start = (0,) * len(machines)
    buckets = defaultdict(list)
    buckets[max(map(getitem, distances, start))].append((0, start))
    visited = set()
    while buckets and (estimate := min(buckets)) < math.inf:
        pending = buckets[estimate]
        while pending:
            steps, state = pending.pop()
            if steps == estimate:
                return steps
            if state in visited:
                continue
            visited.add(state)
            steps += 1
            # Look up each machine's four targets, then regroup by direction.
            for successor in zip(*map(getitem, moves, state)):
                if successor not in visited:
                    remaining = max(map(getitem, distances, successor))
                    buckets[steps + remaining].append((steps, successor))
        del buckets[estimate]
    raise ValueError("Robots cannot all be sheltered at once.")


def part_one(text: str) -> int:
    """Return the product of the fewest instructions for each region."""
    return math.prod(map(fewest_instructions, parse_regions(text)))


def part_two(text: str) -> int:
    """Return the product of the fewest broadcasts for each region."""
    return math.prod(map(fewest_broadcasts, parse_regions(text)))


if __name__ == "__main__":
    default_path = Path(__file__).resolve().parents[2] / "input.txt"
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_path
    puzzle_input = input_path.read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
