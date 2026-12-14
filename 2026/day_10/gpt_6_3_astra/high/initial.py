from collections import deque
from heapq import heappop, heappush
from math import prod

type Point = tuple[int, int]
type Moves = dict[Point, tuple[Point, ...]]


def _parse(region: str) -> tuple[Moves, tuple[Point, ...], set[Point]]:
    """Precompute destinations in a fixed direction order, including waits."""
    tiles = {
        (x, y): tile
        for y, row in enumerate(region.splitlines())
        for x, tile in enumerate(row)
        if tile != "#"
    }
    moves = {}
    for x, y in tiles:
        neighbours = ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
        moves[x, y] = tuple(p if p in tiles else (x, y) for p in neighbours)
    robots = tuple(p for p, tile in tiles.items() if tile == "@")
    shelters = {p for p, tile in tiles.items() if tile == "S"}
    return moves, robots, shelters


def _distances(moves: Moves, starts: set[Point]) -> dict[Point, int]:
    """Find the distance from each reachable tile to its nearest start."""
    distances = dict.fromkeys(starts, 0)
    queue = deque(starts)
    while queue:
        point = queue.popleft()
        for step in moves[point]:
            if step not in distances:
                distances[step] = distances[point] + 1
                queue.append(step)
    return distances


def _minimum_moves(region: str) -> int:
    """Find the shortest paths and assign each robot a distinct shelter."""
    moves, robots, shelters = _parse(region)
    costs: dict[frozenset[Point], int] = {frozenset(): 0}
    for start in robots:
        # Keep only the cheapest assignment for each set of used shelters.
        # In isolated mazes each robot has just one reachable shelter.
        next_costs = {}
        for shelter, distance in _distances(moves, {start}).items():
            if shelter not in shelters:
                continue
            for used, cost in costs.items():
                if shelter in used:
                    continue
                assigned = used | {shelter}
                total = cost + distance
                if assigned not in next_costs or total < next_costs[assigned]:
                    next_costs[assigned] = total
        costs = next_costs

    return min(costs.values())


def part_one(text: str) -> int | str:
    """Multiply the minimum instruction counts for all regions."""
    return prod(_minimum_moves(region) for region in text.strip().split("\n\n"))


def _minimum_broadcasts(region: str) -> int:
    """Use A* to find the shortest broadcast sequence for a region."""
    moves, robots, shelters = _parse(region)
    distances = _distances(moves, shelters)

    # A broadcast can reduce each robot's distance by at most one. Use the
    # largest distance as a lower bound, breaking ties in favour of progress.
    remaining = max(distances[p] for p in robots)
    queue = [(remaining, remaining, robots)]
    best = {robots: 0}
    while queue:
        estimate, remaining, state = heappop(queue)
        steps = estimate - remaining
        if steps != best[state]:
            continue
        if remaining == 0:
            return steps

        # Each robot has its own maze. Apply the same direction to all of
        # them, including robots currently on shelters.
        for target in zip(*(moves[p] for p in state)):
            if target in best and best[target] <= steps + 1:
                continue
            best[target] = steps + 1
            bound = max(distances[p] for p in target)
            heappush(queue, (steps + 1 + bound, bound, target))

    raise ValueError("No broadcast sequence reaches all shelters")


def part_two(text: str) -> int | str:
    """Multiply the minimum broadcast counts for all regions."""
    return prod(_minimum_broadcasts(region) for region in text.strip().split("\n\n"))
