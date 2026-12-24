from collections import defaultdict, deque
from collections.abc import Iterator
from math import prod
from typing import NamedTuple

type State = tuple[int, ...]
type Moves = list[tuple[int, int, int, int]]


class Region(NamedTuple):
    moves: Moves
    robots: State
    shelters: set[int]


def _parse(region: str) -> Region:
    """Number walkable tiles so a search state holds one integer per robot."""
    index = {}
    robots = []
    shelters = set()
    for y, row in enumerate(region.splitlines()):
        for x, tile in enumerate(row):
            if tile == "#":
                continue
            i = len(index)
            index[x, y] = i
            if tile == "@":
                robots.append(i)
            elif tile == "S":
                shelters.add(i)

    # Keep directions aligned across tiles. A blocked move stays in place.
    moves = [
        (
            index.get((x - 1, y), i),
            index.get((x + 1, y), i),
            index.get((x, y - 1), i),
            index.get((x, y + 1), i),
        )
        for (x, y), i in index.items()
    ]
    return Region(moves, tuple(robots), shelters)


def _regions(text: str) -> Iterator[Region]:
    for block in text.strip().split("\n\n"):
        yield _parse(block)


def _distances(moves: Moves, starts: set[int]) -> dict[int, int]:
    """Find the shortest distance to any start by breadth-first search."""
    distance = dict.fromkeys(starts, 0)
    queue = deque(starts)
    while queue:
        tile = queue.popleft()
        for neighbour in moves[tile]:
            if neighbour not in distance:
                distance[neighbour] = distance[tile] + 1
                queue.append(neighbour)
    return distance


def _minimum_moves(region: Region) -> int:
    """Assign each robot a distinct reachable shelter at minimum total cost."""
    costs: dict[frozenset[int], int] = {frozenset(): 0}
    for robot in region.robots:
        distance = _distances(region.moves, {robot})
        reachable = region.shelters.intersection(distance)

        # Keep only the cheapest assignment for each set of used shelters.
        next_costs = {}
        for used, cost in costs.items():
            for shelter in reachable - used:
                assigned = used | {shelter}
                total = cost + distance[shelter]
                if assigned not in next_costs or total < next_costs[assigned]:
                    next_costs[assigned] = total
        costs = next_costs
    return min(costs.values())


def _minimum_broadcasts(region: Region) -> int:
    """Find the shortest sequence of shared moves with A*."""
    moves, robots, shelters = region
    distance = _distances(moves, shelters)
    destinations = moves.__getitem__

    def lower_bound(state: State) -> int:
        # One broadcast can bring the farthest robot at most one tile closer.
        return max(map(distance.__getitem__, state))

    # Group A* entries by estimated total cost. Each move adds one step
    # and changes the bound by at most one, so only three costs can be live.
    pending: dict[int, list[tuple[int, State]]] = defaultdict(list)
    pending[lower_bound(robots)].append((0, robots))
    best = {robots: 0}
    while pending:
        estimate = min(pending)
        bucket = pending[estimate]
        while bucket:
            steps, state = bucket.pop()
            if steps != best[state]:
                continue
            if steps == estimate:  # Every robot is at distance zero.
                return steps

            # Apply each direction to all robots in their separate mazes,
            # including robots already on shelters.
            next_steps = steps + 1
            for target in zip(*map(destinations, state)):
                if target in best and best[target] <= next_steps:
                    continue
                best[target] = next_steps
                priority = next_steps + lower_bound(target)
                pending[priority].append((next_steps, target))
        del pending[estimate]

    raise ValueError("No broadcast sequence reaches all shelters")


def part_one(text: str) -> int:
    """Multiply the minimum individual instruction counts across regions."""
    return prod(_minimum_moves(region) for region in _regions(text))


def part_two(text: str) -> int:
    """Multiply the minimum broadcast counts across regions."""
    return prod(_minimum_broadcasts(region) for region in _regions(text))
