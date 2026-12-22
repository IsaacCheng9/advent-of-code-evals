"""Solve Advent of Code 2026 Day 10: Icy Expanse."""

from collections import deque
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import combinations
from math import inf, prod
from pathlib import Path

# Tiles are indices into the region text, newlines included, so moving by a
# fixed offset always means moving in the same direction.
type Tiles = frozenset[int]


@dataclass(frozen=True)
class Region:
    """Hold the layout of one region.

    Attributes:
        crystals: Tiles that robots can never enter.
        shelters: Tiles where robots need to finish.
        robots: Starting tiles of the robots.
        steps: Tile offsets for the up, down, left, and right instructions.
    """

    crystals: Tiles
    shelters: Tiles
    robots: Tiles
    steps: tuple[int, int, int, int]

    @classmethod
    def parse(cls, text: str) -> Region:
        """Build a region from its map."""

        def find(symbol: str) -> Tiles:
            return frozenset(i for i, tile in enumerate(text) if tile == symbol)

        row_length = text.index("\n") + 1
        return cls(
            crystals=find("#"),
            shelters=find("S"),
            robots=find("@"),
            steps=(-row_length, row_length, -1, 1),
        )

    def distances_from(self, start: int) -> dict[int, int]:
        """Return the shortest distance from start to each reachable tile."""
        distances = {start: 0}
        queue = deque([start])
        while queue:
            tile = queue.popleft()
            for step in self.steps:
                neighbour = tile + step
                if neighbour not in self.crystals and neighbour not in distances:
                    distances[neighbour] = distances[tile] + 1
                    queue.append(neighbour)
        return distances


@dataclass(frozen=True)
class Automaton:
    """Describe how one group of robots responds to broadcasts.

    States are numbered from 0, which is the starting arrangement.

    Attributes:
        transitions: The next state, indexed by state and then instruction.
        sheltered: States in which every robot is in a shelter.
    """

    transitions: list[list[int]]
    sheltered: list[int]


def parse_regions(raw_input: str) -> list[Region]:
    """Parse the blank-line-separated regions."""
    return [Region.parse(text) for text in raw_input.strip().split("\n\n")]


def min_instructions(region: Region) -> int:
    """Return the fewest moves that place every robot in its own shelter.

    Robots are interchangeable, so whenever one blocks another they can swap
    targets without adding moves. Collisions therefore never cost anything and
    the answer is the minimum-cost matching of robots to shelters.

    Raises:
        ValueError: If the robots cannot all reach separate shelters.
    """
    # Map each set of occupied shelters to the cheapest cost of filling it,
    # assigning one robot at a time.
    costs: dict[Tiles, int] = {frozenset(): 0}
    for robot in region.robots:
        distances = region.distances_from(robot)
        reachable_shelters = region.shelters.intersection(distances)
        next_costs: dict[Tiles, int] = {}
        for occupied, cost in costs.items():
            for shelter in reachable_shelters - occupied:
                filled = occupied | {shelter}
                total = cost + distances[shelter]
                next_costs[filled] = min(total, next_costs.get(filled, total))
        costs = next_costs
    if not costs:
        raise ValueError("Not every robot can reach its own shelter.")
    return min(costs.values())


def broadcast(robots: Tiles, step: int, crystals: Tiles) -> Tiles:
    """Return the robot positions after broadcasting one instruction.

    A robot stays put if the next tile is a crystal or holds a robot that is
    itself unable to move, so blocked robots propagate backwards.
    """
    blocked = set()
    for robot in robots:
        if robot + step in crystals:
            # Hold this robot and the unbroken line of robots behind it.
            while robot in robots:
                blocked.add(robot)
                robot -= step
    return frozenset(robot if robot in blocked else robot + step for robot in robots)


def group_connected_robots(region: Region) -> list[Tiles]:
    """Group the robots that share a walled-off compartment."""
    groups = []
    ungrouped = region.robots
    while ungrouped:
        group = ungrouped.intersection(region.distances_from(min(ungrouped)))
        groups.append(group)
        ungrouped -= group
    return groups


def build_automaton(region: Region, robots: Tiles) -> Automaton:
    """Explore every arrangement that broadcasts can put the robots in."""
    state_ids = {robots: 0}
    arrangements = [robots]
    transitions = []
    # The list grows while it is iterated, which makes it the search queue.
    for arrangement in arrangements:
        next_states = []
        for step in region.steps:
            moved = broadcast(arrangement, step, region.crystals)
            if moved not in state_ids:
                state_ids[moved] = len(arrangements)
                arrangements.append(moved)
            next_states.append(state_ids[moved])
        transitions.append(next_states)
    sheltered = [
        state
        for state, arrangement in enumerate(arrangements)
        if arrangement <= region.shelters
    ]
    return Automaton(transitions, sheltered)


def invert_transitions(automaton: Automaton) -> list[list[list[int]]]:
    """Return the previous states, indexed by instruction and then state."""
    inverted = []
    for next_states in zip(*automaton.transitions):
        sources: list[list[int]] = [[] for _ in next_states]
        for state, next_state in enumerate(next_states):
            sources[next_state].append(state)
        inverted.append(sources)
    return inverted


def pair_distances(first: Automaton, second: Automaton) -> list[list[float]]:
    """Return the fewest broadcasts that shelter two groups together.

    Search backwards from every jointly sheltered pair of states. The result
    is indexed by the first group's state and then the second's, and is
    infinite where the pair can never be sheltered.
    """
    distances = [[inf] * len(second.transitions) for _ in first.transitions]
    queue = deque((a, b) for a in first.sheltered for b in second.sheltered)
    for a, b in queue:
        distances[a][b] = 0

    sources_by_instruction = list(
        zip(invert_transitions(first), invert_transitions(second))
    )
    while queue:
        a, b = queue.popleft()
        distance = distances[a][b] + 1
        for first_sources, second_sources in sources_by_instruction:
            for source_a in first_sources[a]:
                row = distances[source_a]
                for source_b in second_sources[b]:
                    if row[source_b] == inf:
                        row[source_b] = distance
                        queue.append((source_a, source_b))
    return distances


def min_broadcasts(region: Region) -> int:
    """Return the fewest broadcasts that leave every robot in a shelter.

    Groups in separate compartments only interact by sharing instructions, so
    run A* over their joint states. The exact cost of sheltering any two groups
    is a lower bound for all of them, and the largest such cost guides the
    search.

    Raises:
        ValueError: If no broadcast sequence shelters every robot.
    """
    automata = [
        build_automaton(region, robots) for robots in group_connected_robots(region)
    ]
    # Pair a lone group with itself so that it still has a bound.
    pairs = list(combinations(range(len(automata)), 2)) or [(0, 0)]
    pair_tables = [(i, j, pair_distances(automata[i], automata[j])) for i, j in pairs]

    def lower_bound(state: tuple[int, ...]) -> float:
        return max(distances[state[i]][state[j]] for i, j, distances in pair_tables)

    # Order by estimated total, then by fewest broadcasts remaining. The bound
    # drops by at most one per broadcast, so a state's first expansion is
    # always along a shortest path.
    start = (0,) * len(automata)
    bound = lower_bound(start)
    frontier = [(bound, bound, 0, start)]
    expanded = set()
    while frontier:
        _, bound, used, state = heappop(frontier)
        if bound == 0:
            return used
        if state in expanded:
            continue
        expanded.add(state)
        next_states_by_group = [
            automaton.transitions[group_state]
            for automaton, group_state in zip(automata, state)
        ]
        # Transpose to get one joint state per instruction.
        for next_state in zip(*next_states_by_group):
            if next_state in expanded:
                continue
            bound = lower_bound(next_state)
            if bound < inf:
                entry = (used + 1 + bound, bound, used + 1, next_state)
                heappush(frontier, entry)
    raise ValueError("No broadcast sequence shelters every robot.")


def part_one(raw_input: str) -> int | str:
    """Return the product of the minimum instructions for each region."""
    return prod(map(min_instructions, parse_regions(raw_input)))


def part_two(raw_input: str) -> int | str | None:
    """Return the product of the minimum broadcasts for each region."""
    return prod(map(min_broadcasts, parse_regions(raw_input)))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
