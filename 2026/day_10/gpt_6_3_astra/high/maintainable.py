"""Solve Day 10: Icy Expanse."""

from collections import deque
from collections.abc import Collection, Iterator
from heapq import heappop, heappush
from math import prod

type Point = tuple[int, int]
type Positions = tuple[Point, ...]


class _Region:
    """Store the starting positions, shelters and legal moves for one map."""

    def __init__(self, block: str) -> None:
        tiles = {
            (x, y): tile
            for y, row in enumerate(block.splitlines())
            for x, tile in enumerate(row)
            if tile != "#"
        }
        self.robots = tuple(p for p, tile in tiles.items() if tile == "@")
        self.shelters = {p for p, tile in tiles.items() if tile == "S"}

        # Keep left, right, up and down in the same order on every tile.
        # Treat a blocked instruction as a move back to the current tile.
        self.moves: dict[Point, tuple[Point, ...]] = {}
        for x, y in tiles:
            neighbours = ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
            self.moves[x, y] = tuple(p if p in tiles else (x, y) for p in neighbours)

    def distances_from(self, sources: Collection[Point]) -> dict[Point, int]:
        """Find the fewest steps to each reachable tile from any source."""
        distances = dict.fromkeys(sources, 0)
        queue = deque(sources)
        while queue:
            point = queue.popleft()
            for neighbour in self.moves[point]:
                if neighbour not in distances:
                    distances[neighbour] = distances[point] + 1
                    queue.append(neighbour)
        return distances

    def broadcasts(self, positions: Positions) -> Iterator[Positions]:
        """Yield one group position per direction, even for sheltered robots."""
        # Transpose the moves by robot into moves by direction. The robots
        # occupy separate mazes in the input, so they cannot block each other.
        return zip(*(self.moves[p] for p in positions), strict=True)


def _regions(text: str) -> Iterator[_Region]:
    for block in text.strip().split("\n\n"):
        yield _Region(block)


def _minimum_moves(region: _Region) -> int:
    """Assign each robot a distinct shelter at minimum total distance."""
    # Keep the cheapest assignment for each set of shelters used so far.
    costs: dict[frozenset[Point], int] = {frozenset(): 0}
    for robot in region.robots:
        distances = region.distances_from([robot])
        reachable = region.shelters.intersection(distances)
        next_costs: dict[frozenset[Point], int] = {}
        for used, cost in costs.items():
            for shelter in reachable - used:
                assigned = used | {shelter}
                total = cost + distances[shelter]
                if assigned not in next_costs or total < next_costs[assigned]:
                    next_costs[assigned] = total
        costs = next_costs

    if not costs:
        raise ValueError("Cannot assign each robot a distinct shelter")
    return min(costs.values())


def _minimum_broadcasts(region: _Region) -> int:
    """Find the shortest sequence of broadcasts with A* search."""
    to_shelter = region.distances_from(region.shelters)

    def lower_bound(positions: Positions) -> int:
        # Allow at least one broadcast per step for the most distant robot.
        return max(to_shelter[p] for p in positions)

    # Prioritise the lowest estimated total, then the least remaining work.
    initial_bound = lower_bound(region.robots)
    queue = [(initial_bound, initial_bound, 0, region.robots)]
    best_steps = {region.robots: 0}
    while queue:
        _, remaining, steps, positions = heappop(queue)
        if steps != best_steps[positions]:
            continue
        if remaining == 0:
            return steps

        next_steps = steps + 1
        for target in region.broadcasts(positions):
            if target in best_steps and best_steps[target] <= next_steps:
                continue
            best_steps[target] = next_steps
            bound = lower_bound(target)
            heappush(queue, (next_steps + bound, bound, next_steps, target))

    raise ValueError("No broadcast sequence reaches all shelters")


def part_one(text: str) -> int:
    """Multiply the minimum individual instruction counts across regions.

    Args:
        text: Region maps separated by blank lines.

    Returns:
        The product of the minimum counts for moving one robot at a time.
    """
    return prod(_minimum_moves(region) for region in _regions(text))


def part_two(text: str) -> int:
    """Multiply the minimum broadcast counts across regions.

    Args:
        text: Region maps separated by blank lines.

    Returns:
        The product of the minimum counts for moving all robots together.
    """
    return prod(_minimum_broadcasts(region) for region in _regions(text))
