"""Solve Advent of Code 2026 Day 10: Icy Expanse."""

from collections import deque
from itertools import combinations
from math import prod
from pathlib import Path


def shelter_distances(
    grid: list[str], start: tuple[int, int]
) -> dict[tuple[int, int], int]:
    """Return the shortest distance from start to each reachable shelter."""
    distances = {start: 0}
    queue = deque([start])
    while queue:
        row, col = position = queue.popleft()
        for neighbour in (
            (row - 1, col),
            (row + 1, col),
            (row, col - 1),
            (row, col + 1),
        ):
            if neighbour not in distances and grid[neighbour[0]][neighbour[1]] != "#":
                distances[neighbour] = distances[position] + 1
                queue.append(neighbour)
    return {
        (row, col): distance
        for (row, col), distance in distances.items()
        if grid[row][col] == "S"
    }


def min_instructions(region: str) -> int:
    """Return the fewest moves that place every robot in its own shelter.

    Robots are interchangeable, so whenever one blocks another they can swap
    targets without adding moves. Collisions therefore never cost anything and
    the answer is the minimum-cost matching of robots to shelters.

    Raises:
        ValueError: If the robots cannot all reach separate shelters.
    """
    grid = region.splitlines()
    robots = [
        (row, col)
        for row, line in enumerate(grid)
        for col, tile in enumerate(line)
        if tile == "@"
    ]
    # Map each set of occupied shelters to the cheapest cost of filling it,
    # assigning one robot at a time.
    costs: dict[frozenset[tuple[int, int]], int] = {frozenset(): 0}
    for robot in robots:
        distances = shelter_distances(grid, robot)
        next_costs: dict[frozenset[tuple[int, int]], int] = {}
        for occupied, cost in costs.items():
            for shelter, distance in distances.items():
                if shelter in occupied:
                    continue
                key = occupied | {shelter}
                total = cost + distance
                if total < next_costs.get(key, total + 1):
                    next_costs[key] = total
        costs = next_costs
    if not costs:
        raise ValueError("Not every robot can reach its own shelter.")
    return min(costs.values())


def part_one(raw_input: str) -> int | str:
    """Return the product of the minimum instructions for each region."""
    return prod(map(min_instructions, raw_input.strip().split("\n\n")))


def broadcast(
    robots: frozenset[int], step: int, walls: frozenset[int]
) -> frozenset[int]:
    """Return the robot positions after broadcasting one instruction.

    A robot stays put if the next tile is a crystal or holds a robot that is
    itself unable to move, so blocked robots propagate backwards.
    """
    stationary = set()
    for robot in robots:
        if robot + step in walls:
            # Hold this robot and the unbroken line of robots behind it.
            while robot in robots:
                stationary.add(robot)
                robot -= step
    return frozenset(robot if robot in stationary else robot + step for robot in robots)


def split_robots(region: str, width: int) -> list[frozenset[int]]:
    """Group the robots by the walled-off compartment they start in."""
    groups = []
    seen: set[int] = set()
    for start, tile in enumerate(region):
        if tile != "@" or start in seen:
            continue
        compartment = {start}
        stack = [start]
        while stack:
            position = stack.pop()
            for step in (-width, width, -1, 1):
                neighbour = position + step
                if region[neighbour] != "#" and neighbour not in compartment:
                    compartment.add(neighbour)
                    stack.append(neighbour)
        seen |= compartment
        groups.append(frozenset(i for i in compartment if region[i] == "@"))
    return groups


def build_automaton(
    start: frozenset[int],
    width: int,
    walls: frozenset[int],
    shelters: frozenset[int],
) -> tuple[list[list[int]], list[int]]:
    """Return the transitions and sheltered states for one compartment.

    States are numbered in discovery order, so the start is state 0, and
    transitions[state][instruction] is the state after that instruction.
    """
    ids = {start: 0}
    states = [start]
    transitions = []
    # The list grows while it is iterated, which makes it the search queue.
    for robots in states:
        row = []
        for step in (-width, width, -1, 1):
            moved = broadcast(robots, step, walls)
            if moved not in ids:
                ids[moved] = len(states)
                states.append(moved)
            row.append(ids[moved])
        transitions.append(row)
    return transitions, [i for i, robots in enumerate(states) if robots <= shelters]


def pair_distances(
    first: tuple[list[list[int]], list[int]],
    second: tuple[list[list[int]], list[int]],
) -> list[int | None]:
    """Return the fewest broadcasts that shelter two compartments together.

    Search backwards from every jointly sheltered state. The entry for states
    (a, b) is at index a * len(second states) + b, and is None if the pair can
    never be sheltered from there.
    """
    size = len(second[0])
    predecessors = []
    for transitions, _ in (first, second):
        table: list[list[list[int]]] = [[[] for _ in transitions] for _ in range(4)]
        for state, row in enumerate(transitions):
            for instruction, target in enumerate(row):
                table[instruction][target].append(state)
        predecessors.append(table)
    moves = list(zip(*predecessors))

    distances: list[int | None] = [None] * (len(first[0]) * size)
    frontier = [a * size + b for a in first[1] for b in second[1]]
    for index in frontier:
        distances[index] = 0
    distance = 0
    while frontier:
        distance += 1
        next_frontier = []
        for index in frontier:
            a, b = divmod(index, size)
            for first_sources, second_sources in moves:
                for source_a in first_sources[a]:
                    for source_b in second_sources[b]:
                        source = source_a * size + source_b
                        if distances[source] is None:
                            distances[source] = distance
                            next_frontier.append(source)
        frontier = next_frontier
    return distances


def min_broadcasts(region: str) -> int:
    """Return the fewest broadcasts that leave every robot in a shelter.

    Compartments never interact except by sharing instructions, so run A* over
    their joint states. The exact cost of sheltering any two compartments is a
    lower bound for all of them, and the largest such cost guides the search.

    Raises:
        ValueError: If no broadcast sequence shelters every robot.
    """
    width = region.index("\n") + 1
    walls = frozenset(i for i, tile in enumerate(region) if tile == "#")
    shelters = frozenset(i for i, tile in enumerate(region) if tile == "S")
    automata = [
        build_automaton(group, width, walls, shelters)
        for group in split_robots(region, width)
    ]
    # Pair a lone compartment with itself so that it still has a bound.
    pairs = list(combinations(range(len(automata)), 2)) or [(0, 0)]
    tables = [
        (i, j, len(automata[j][0]), pair_distances(automata[i], automata[j]))
        for i, j in pairs
    ]

    def lower_bound(state: tuple[int, ...]) -> int | None:
        """Return the largest pair cost, or None if a pair is hopeless."""
        largest = 0
        for i, j, size, distances in tables:
            distance = distances[state[i] * size + state[j]]
            if distance is None:
                return None
            largest = max(largest, distance)
        return largest

    transitions = [automaton[0] for automaton in automata]
    start = (0,) * len(automata)
    bound = lower_bound(start)
    if bound is None:
        raise ValueError("No broadcast sequence shelters every robot.")

    # Bucket states by estimated total cost. The bound drops by at most one
    # per instruction, so totals never decrease, and a state first expanded in
    # the lowest bucket has been reached by a shortest path.
    buckets = {bound: [(start, 0)]}
    expanded = set()
    while buckets:
        total = min(buckets)
        bucket = buckets[total]
        while bucket:
            state, used = bucket.pop()
            if state in expanded:
                continue
            expanded.add(state)
            if used == total:
                return total
            rows = [table[s] for table, s in zip(transitions, state)]
            for moved in zip(*rows):
                if moved in expanded:
                    continue
                bound = lower_bound(moved)
                if bound is not None:
                    buckets.setdefault(used + 1 + bound, []).append((moved, used + 1))
        del buckets[total]
    raise ValueError("No broadcast sequence shelters every robot.")


def part_two(raw_input: str) -> int | str | None:
    """Return the product of the minimum broadcasts for each region."""
    return prod(map(min_broadcasts, raw_input.strip().split("\n\n")))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
