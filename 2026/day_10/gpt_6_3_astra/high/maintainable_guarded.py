from collections import deque
from heapq import heappop, heappush
from math import inf, prod

type Positions = tuple[int, ...]
type Moves = dict[int, Positions]


def _parse(region: str) -> tuple[Moves, Positions, set[int]]:
    """Index tiles by their position in the map and precompute legal moves."""
    rows = region.splitlines()
    # Separate rows with a wall so horizontal moves cannot wrap around.
    grid = "#".join(rows)
    stride = len(rows[0]) + 1
    tiles = {i: tile for i, tile in enumerate(grid) if tile != "#"}
    robots = tuple(i for i, tile in tiles.items() if tile == "@")
    shelters = {i for i, tile in tiles.items() if tile == "S"}

    moves = {}
    for pos in tiles:
        # Keep the same direction order even when a wall forces a robot to wait.
        neighbours = (pos - 1, pos + 1, pos - stride, pos + stride)
        moves[pos] = tuple(step if step in tiles else pos for step in neighbours)
    return moves, robots, shelters


def _distances(moves: Moves, starts: set[int]) -> dict[int, int]:
    """Find the distance to the nearest start with multi-source BFS."""
    distances = dict.fromkeys(starts, 0)
    queue = deque(starts)
    while queue:
        pos = queue.popleft()
        for neighbour in moves[pos]:
            if neighbour not in distances:
                distances[neighbour] = distances[pos] + 1
                queue.append(neighbour)
    return distances


def _minimum_moves(region: str) -> int:
    """Assign distinct shelters at minimum total walking distance."""
    moves, robots, shelters = _parse(region)
    # Track the cheapest way to occupy each set of shelters so far.
    costs: dict[frozenset[int], int] = {frozenset(): 0}
    for robot in robots:
        distances = _distances(moves, {robot})
        reachable = shelters.intersection(distances)
        next_costs: dict[frozenset[int], int] = {}
        for used, cost in costs.items():
            for shelter in reachable - used:
                assigned = used | {shelter}
                total = cost + distances[shelter]
                if total < next_costs.get(assigned, inf):
                    next_costs[assigned] = total
        costs = next_costs
    return min(costs.values())


def _minimum_broadcasts(region: str) -> int:
    """Find the shortest broadcast sequence with A* over robot positions."""
    moves, robots, shelters = _parse(region)
    distances = _distances(moves, shelters)

    def lower_bound(state: Positions) -> int:
        # One broadcast can bring each robot at most one step closer.
        return max(distances[pos] for pos in state)

    # Break ties on estimated total cost in favour of less remaining work.
    remaining = lower_bound(robots)
    queue = [(remaining, remaining, robots)]
    best = {robots: 0}
    while queue:
        estimate, remaining, state = heappop(queue)
        steps = estimate - remaining
        if steps != best[state]:
            continue
        if remaining == 0:
            return steps

        # Each robot has its own maze. Zip their moves by direction so even
        # robots already in shelters follow the same instruction.
        next_steps = steps + 1
        for target in zip(*(moves[pos] for pos in state)):
            if next_steps >= best.get(target, inf):
                continue
            best[target] = next_steps
            bound = lower_bound(target)
            heappush(queue, (next_steps + bound, bound, target))

    raise ValueError("No broadcast sequence reaches all shelters")


def part_one(text: str) -> int:
    """Multiply the minimum individual instruction counts across regions."""
    return prod(_minimum_moves(region) for region in text.strip().split("\n\n"))


def part_two(text: str) -> int:
    """Multiply the minimum broadcast counts across regions."""
    return prod(_minimum_broadcasts(region) for region in text.strip().split("\n\n"))
