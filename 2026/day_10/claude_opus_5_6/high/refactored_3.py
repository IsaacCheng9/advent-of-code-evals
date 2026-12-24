"""Solve Advent of Code 2026 Day 10: Icy Expanse."""

import math
import sys
from collections import defaultdict
from collections.abc import Callable, Hashable, Iterable
from operator import getitem
from pathlib import Path
from typing import NamedTuple

# Merge machines only while the merged one stays cheap to tabulate.
MAX_MERGED_STATES = 20_000


class Machine(NamedTuple):
    """Tabulate how one or more robots respond to broadcasts.

    States are numbered from 0, which is the starting state.

    Attributes:
        moves: The state reached from each state by each of the four
            instructions.
        distances: The fewest instructions from each state to a sheltered
            state, or infinity if there is no way to reach one.
    """

    moves: list[tuple[int, ...]]
    distances: list[float]


def build_machine[State: Hashable](
    start: State,
    step: Callable[[State], Iterable[State]],
    is_sheltered: Callable[[State], bool],
) -> Machine:
    """Tabulate every state reachable from the start.

    Args:
        start: The starting state.
        step: Return the state that each instruction leads to, in a fixed
            order of instructions.
        is_sheltered: Return whether every robot is on a shelter.

    Returns:
        The tabulated machine.

    Raises:
        ValueError: If no sheltered state is reachable.
    """
    ids = {start: 0}
    states = [start]
    moves = []
    predecessors: list[list[int]] = [[]]
    # The list grows during iteration, so this visits every reachable state.
    for state_id, state in enumerate(states):
        targets = []
        for target in step(state):
            target_id = ids.setdefault(target, len(states))
            if target_id == len(states):
                states.append(target)
                predecessors.append([])
            predecessors[target_id].append(state_id)
            targets.append(target_id)
        moves.append(tuple(targets))

    # Search backwards from all sheltered states at once.
    distances = [math.inf] * len(states)
    queue = [i for i, state in enumerate(states) if is_sheltered(state)]
    for state_id in queue:
        distances[state_id] = 0
    for state_id in queue:
        for previous in predecessors[state_id]:
            if distances[previous] == math.inf:
                distances[previous] = distances[state_id] + 1
                queue.append(previous)

    if distances[0] == math.inf:
        raise ValueError("The robots cannot all be sheltered.")
    return Machine(moves, distances)


def parse_robots(region: str) -> list[Machine]:
    """Build a machine for each robot in a region.

    Args:
        region: The map of a single region, enclosed by crystals.

    Returns:
        One machine per robot, whose states are the tiles it can reach.

    Raises:
        ValueError: If robots share an area or a robot cannot reach a shelter.
    """
    # Index the map as a flat string, where each row also holds a newline.
    width = region.index("\n") + 1
    offsets = (-width, width, -1, 1)

    def build_robot(start: int) -> Machine:
        def step(tile: int) -> list[int]:
            if region[tile] == "@" and tile != start:
                raise ValueError("Robots must be isolated from each other.")
            return [
                tile if region[tile + offset] == "#" else tile + offset
                for offset in offsets
            ]

        return build_machine(start, step, lambda tile: region[tile] == "S")

    return [build_robot(i) for i, tile in enumerate(region) if tile == "@"]


def merge(left: Machine, right: Machine) -> Machine:
    """Combine two machines that receive the same broadcasts into one."""
    return build_machine(
        (0, 0),
        lambda pair: zip(left.moves[pair[0]], right.moves[pair[1]]),
        lambda pair: left.distances[pair[0]] == right.distances[pair[1]] == 0,
    )


def fewest_broadcasts(machines: list[Machine]) -> int:
    """Return the fewest broadcasts that shelter every robot at once.

    Run A* over the joint state of all machines. The machine furthest from
    being sheltered gives a lower bound on the broadcasts remaining. Merging
    small machines first tightens that bound, since a merged machine knows the
    exact distance for all of its robots together.

    Args:
        machines: The machines that receive each broadcast.

    Returns:
        The minimum number of broadcasts.

    Raises:
        ValueError: If the robots cannot all be sheltered at once.
    """
    machines = sorted(machines, key=lambda machine: len(machine.moves))
    while (
        len(machines) > 1
        and len(machines[0].moves) * len(machines[1].moves) <= MAX_MERGED_STATES
    ):
        first, second, *rest = machines
        machines = sorted(
            [*rest, merge(first, second)], key=lambda machine: len(machine.moves)
        )

    moves = [machine.moves for machine in machines]
    distances = [machine.distances for machine in machines]

    # Bucket states by estimated total (broadcasts sent plus lower bound).
    # Totals are small integers, so this avoids the cost of a heap. The bound
    # drops by at most one per broadcast, so estimates never decrease and the
    # first visit to a state is by a shortest route.
    start = (0,) * len(machines)
    buckets = defaultdict(list, {max(map(getitem, distances, start)): [start]})
    visited = set()
    while (estimate := min(buckets)) < math.inf:
        bucket = buckets[estimate]
        while bucket:
            state = bucket.pop()
            if state in visited:
                continue
            visited.add(state)
            remaining = max(map(getitem, distances, state))
            if remaining == 0:
                return int(estimate)
            sent = estimate - remaining + 1
            # Look up each machine's four targets, then regroup them by
            # instruction to get the four joint successors.
            for successor in zip(*map(getitem, moves, state)):
                if successor not in visited:
                    bound = max(map(getitem, distances, successor))
                    buckets[sent + bound].append(successor)
        del buckets[estimate]
    raise ValueError("The robots cannot all be sheltered at once.")


def parse_regions(text: str) -> list[list[Machine]]:
    """Return the machines for the robots in each region."""
    return [parse_robots(region) for region in text.strip().split("\n\n")]


def part_one(text: str) -> int:
    """Return the product of the fewest individual instructions per region.

    Each robot has an area to itself, so its nearest shelter is always free
    and a region's total is the sum of its robots' distances.
    """
    return math.prod(
        sum(int(robot.distances[0]) for robot in robots)
        for robots in parse_regions(text)
    )


def part_two(text: str) -> int:
    """Return the product of the fewest broadcasts per region."""
    return math.prod(map(fewest_broadcasts, parse_regions(text)))


if __name__ == "__main__":
    default_path = Path(__file__).resolve().parents[2] / "input.txt"
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_path
    puzzle_input = input_path.read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
