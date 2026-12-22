"""Solve Advent of Code 2026 Day 10: Icy Expanse.

Regions stay as flat strings, newlines included, so a position is a string
index and an instruction is a fixed offset to add to it.
"""

from collections import defaultdict
from itertools import combinations
from math import inf, prod
from pathlib import Path
from typing import NamedTuple


class Automaton(NamedTuple):
    """Describe how one compartment's robots respond to each instruction.

    States are numbered from 0, the starting arrangement, and
    transitions[state][instruction] is the state after that instruction.
    """

    transitions: list[tuple[int, ...]]
    sheltered: list[int]


# A compartment without robots, which never constrains the others.
IDLE = Automaton(transitions=[(0, 0, 0, 0)], sheltered=[0])


def instruction_steps(region: str) -> tuple[int, int, int, int]:
    """Return the index offsets for moving up, down, left, and right."""
    width = region.index("\n") + 1
    return -width, width, -1, 1


def walking_distances(region: str, start: int) -> dict[int, int]:
    """Return the shortest distance from start to each reachable tile."""
    steps = instruction_steps(region)
    distances = {start: 0}
    queue = [start]
    # The list grows while it is iterated, which makes it the search queue.
    for position in queue:
        for step in steps:
            neighbour = position + step
            if region[neighbour] != "#" and neighbour not in distances:
                distances[neighbour] = distances[position] + 1
                queue.append(neighbour)
    return distances


def min_instructions(region: str) -> int:
    """Return the fewest moves that place every robot in its own shelter.

    Robots are interchangeable, so whenever one blocks another they can swap
    targets without adding moves. Collisions therefore never cost anything and
    the answer is the minimum-cost matching of robots to shelters.

    Raises:
        ValueError: If the robots cannot all reach separate shelters.
    """
    # Map each set of occupied shelters to the cheapest cost of filling it,
    # assigning one robot at a time.
    costs: dict[frozenset[int], int] = {frozenset(): 0}
    for robot, tile in enumerate(region):
        if tile != "@":
            continue
        shelters = {
            position: distance
            for position, distance in walking_distances(region, robot).items()
            if region[position] == "S"
        }
        next_costs: dict[frozenset[int], int] = {}
        for occupied, cost in costs.items():
            for shelter in shelters.keys() - occupied:
                key = occupied | {shelter}
                total = cost + shelters[shelter]
                next_costs[key] = min(total, next_costs.get(key, total))
        costs = next_costs
    if not costs:
        raise ValueError("Not every robot can reach its own shelter.")
    return min(costs.values())


def split_robots(region: str) -> list[frozenset[int]]:
    """Group the robots by the walled-off compartment they start in."""
    ungrouped = {i for i, tile in enumerate(region) if tile == "@"}
    groups = []
    while ungrouped:
        compartment = walking_distances(region, min(ungrouped))
        groups.append(frozenset(ungrouped & compartment.keys()))
        ungrouped -= compartment.keys()
    return groups


def broadcast(region: str, robots: frozenset[int], step: int) -> frozenset[int]:
    """Return the robot positions after broadcasting one instruction.

    A robot stays put if the next tile is a crystal or holds a robot that is
    itself unable to move, so blocked robots propagate backwards.
    """
    stationary = set()
    for robot in robots:
        if region[robot + step] == "#":
            # Hold this robot and the unbroken line of robots behind it.
            while robot in robots:
                stationary.add(robot)
                robot -= step
    return frozenset(robot if robot in stationary else robot + step for robot in robots)


def build_automaton(region: str, start: frozenset[int]) -> Automaton:
    """Enumerate every arrangement reachable by the robots in start."""
    steps = instruction_steps(region)
    ids = {start: 0}
    states = [start]
    transitions = []
    for robots in states:
        row = []
        for step in steps:
            moved = broadcast(region, robots, step)
            if moved not in ids:
                ids[moved] = len(states)
                states.append(moved)
            row.append(ids[moved])
        transitions.append(tuple(row))
    sheltered = [
        state
        for state, robots in enumerate(states)
        if all(region[robot] == "S" for robot in robots)
    ]
    return Automaton(transitions, sheltered)


def invert_transitions(automaton: Automaton) -> list[list[list[int]]]:
    """Return a table of source states, indexed by instruction then target."""
    sources: list[list[list[int]]] = [
        [[] for _ in automaton.transitions] for _ in range(4)
    ]
    for state, row in enumerate(automaton.transitions):
        for instruction, target in enumerate(row):
            sources[instruction][target].append(state)
    return sources


def pair_costs(first: Automaton, second: Automaton) -> list[float]:
    """Return the fewest broadcasts that shelter two compartments together.

    Search backwards from every jointly sheltered state. The entry for states
    (a, b) is at index a * len(second.transitions) + b, and is infinite if the
    pair can never be sheltered from there.
    """
    size = len(second.transitions)
    sources = list(zip(invert_transitions(first), invert_transitions(second)))
    costs = [inf] * (len(first.transitions) * size)
    queue = [(a, b) for a in first.sheltered for b in second.sheltered]
    for a, b in queue:
        costs[a * size + b] = 0
    for a, b in queue:
        cost = costs[a * size + b] + 1
        for first_sources, second_sources in sources:
            for source_a in first_sources[a]:
                for source_b in second_sources[b]:
                    index = source_a * size + source_b
                    if costs[index] == inf:
                        costs[index] = cost
                        queue.append((source_a, source_b))
    return costs


def min_broadcasts(region: str) -> int:
    """Return the fewest broadcasts that leave every robot in a shelter.

    Compartments never interact except by sharing instructions, so run A* over
    their joint states. The exact cost of sheltering a subset of compartments
    is a lower bound for all of them, and the largest such cost guides the
    search.

    Raises:
        ValueError: If no broadcast sequence shelters every robot.
    """
    automata = [build_automaton(region, group) for group in split_robots(region)]
    if len(automata) > 2:
        pairs = list(combinations(range(len(automata)), 2))
    else:
        # A table for the only pair would solve the whole problem without A*,
        # but visit far more states. Bound each compartment alone instead.
        pairs = [(i, len(automata)) for i in range(len(automata))]
        automata.append(IDLE)
    bounds = [
        (i, j, len(automata[j].transitions), pair_costs(automata[i], automata[j]))
        for i, j in pairs
    ]

    def lower_bound(state: tuple[int, ...]) -> float:
        """Return the largest pair cost, which is infinite if hopeless."""
        return max([costs[state[i] * size + state[j]] for i, j, size, costs in bounds])

    transitions = [automaton.transitions for automaton in automata]
    start = (0,) * len(automata)
    # Bucket states by estimated total cost. The bound drops by at most one
    # per instruction, so totals never decrease, and a state first expanded in
    # the lowest bucket has been reached by a shortest path.
    buckets = defaultdict(list, {lower_bound(start): [(start, 0)]})
    expanded = set()
    while (total := min(buckets, default=inf)) < inf:
        bucket = buckets[total]
        while bucket:
            state, used = bucket.pop()
            if state in expanded:
                continue
            if used == total:
                return used
            expanded.add(state)
            used += 1
            rows = [table[s] for table, s in zip(transitions, state)]
            for moved in zip(*rows):
                if moved not in expanded:
                    buckets[used + lower_bound(moved)].append((moved, used))
        del buckets[total]
    raise ValueError("No broadcast sequence shelters every robot.")


def part_one(raw_input: str) -> int:
    """Return the product of the minimum instructions for each region."""
    return prod(map(min_instructions, raw_input.strip().split("\n\n")))


def part_two(raw_input: str) -> int:
    """Return the product of the minimum broadcasts for each region."""
    return prod(map(min_broadcasts, raw_input.strip().split("\n\n")))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
