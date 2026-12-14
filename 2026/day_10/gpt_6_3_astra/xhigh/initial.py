"""Solve Advent of Code 2026, Day 10: Icy Expanse."""

from collections import deque
from heapq import heappop, heappush
from math import inf, prod

type Position = tuple[int, int]
type Positions = frozenset[Position]
type Tiles = dict[Position, str]

DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _parse_region(region: str) -> tuple[Tiles, Positions, Positions]:
    """Collect traversable tiles, robot positions and shelters."""
    tiles = {
        (row, col): tile
        for row, line in enumerate(region.splitlines())
        for col, tile in enumerate(line)
        if tile != "#"
    }
    robots = frozenset(pos for pos, tile in tiles.items() if tile == "@")
    shelters = frozenset(pos for pos, tile in tiles.items() if tile == "S")
    return tiles, robots, shelters


def _distances(tiles: Tiles, *starts: Position) -> dict[Position, int]:
    """Find distances to the nearest starting tile by breadth-first search."""
    distances = dict.fromkeys(starts, 0)
    queue = deque(starts)
    while queue:
        row, col = queue.popleft()
        steps = distances[row, col] + 1
        for dr, dc in DIRECTIONS:
            neighbour = row + dr, col + dc
            if neighbour in tiles and neighbour not in distances:
                distances[neighbour] = steps
                queue.append(neighbour)
    return distances


def _minimum_moves(region: str) -> int:
    """Minimise the total distance to distinct shelters in one region."""
    tiles, robots, shelters = _parse_region(region)

    # Treat robots as interchangeable. If a robot blocks a route, let it
    # finish that route and give its own destination to the robot behind it.
    # Keep the cheapest assignment for each set of occupied shelters.
    costs = {0: 0}
    for robot in robots:
        distances = _distances(tiles, robot)
        next_costs: dict[int, int] = {}
        for index, shelter in enumerate(shelters):
            if shelter not in distances:
                continue
            bit = 1 << index
            for used, cost in costs.items():
                if used & bit:
                    continue
                total = cost + distances[shelter]
                mask = used | bit
                if mask not in next_costs or total < next_costs[mask]:
                    next_costs[mask] = total
        costs = next_costs
    return min(costs.values())


def _broadcast(robots: Positions, tiles: Tiles, dr: int, dc: int) -> Positions:
    """Move robots from front to back so a blocked robot stops its followers."""
    moved = set()
    for row, col in sorted(robots, reverse=dr + dc > 0):
        dest = row + dr, col + dc
        moved.add(dest if dest in tiles and dest not in moved else (row, col))
    return frozenset(moved)


def _minimum_broadcasts(region: str) -> int:
    """Find the shortest sequence of broadcasts by A* search."""
    tiles, robots, shelters = _parse_region(region)
    distances = _distances(tiles, *shelters)
    if not robots <= distances.keys():
        raise ValueError("A robot cannot reach any shelter")

    def lower_bound(state: Positions) -> int:
        # Each broadcast can reduce each robot's distance by at most one.
        return max((distances[pos] for pos in state), default=0)

    # Break ties on estimated total cost by preferring less work remaining.
    remaining = lower_bound(robots)
    queue = [(remaining, remaining, robots)]
    best = {robots: 0}
    while queue:
        estimate, remaining, current = heappop(queue)
        steps = estimate - remaining
        if steps != best[current]:
            continue
        if remaining == 0:
            return steps

        steps += 1
        for dr, dc in DIRECTIONS:
            moved = _broadcast(current, tiles, dr, dc)
            if steps >= best.get(moved, inf):
                continue
            best[moved] = steps
            remaining = lower_bound(moved)
            heappush(queue, (steps + remaining, remaining, moved))
    raise ValueError("Cannot shelter all robots at once")


def part_one(text: str) -> int | str:
    """Multiply the minimum instruction counts across all regions."""
    regions = text.strip().replace("\r\n", "\n").split("\n\n")
    return prod(_minimum_moves(region) for region in regions)


def part_two(text: str) -> int | str:
    """Multiply the minimum broadcast counts across all regions."""
    regions = text.strip().replace("\r\n", "\n").split("\n\n")
    return prod(_minimum_broadcasts(region) for region in regions)
