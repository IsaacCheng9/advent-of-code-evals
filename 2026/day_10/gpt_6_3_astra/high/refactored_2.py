"""Route robots through the isolated mazes in each region."""

from collections import defaultdict, deque
from math import prod

type State = tuple[int, ...]
type Moves = list[tuple[int, ...]]


def _parse(region: str) -> tuple[Moves, State, State]:
    """Index walkable tiles and precompute moves in a common direction order."""
    paths = [i for i, tile in enumerate(region) if tile in ".@S"]
    index = {pos: i for i, pos in enumerate(paths)}
    robots = tuple(index[pos] for pos in paths if region[pos] == "@")
    shelters = tuple(index[pos] for pos in paths if region[pos] == "S")

    # Include the newline in the stride so horizontal moves cannot wrap.
    stride = len(region.split("\n", 1)[0]) + 1
    offsets = (-1, 1, -stride, stride)
    # Keep a robot in place when its destination is blocked.
    moves = [
        tuple(index.get(pos + offset, i) for offset in offsets)
        for i, pos in enumerate(paths)
    ]
    return moves, robots, shelters


def _distances(moves: Moves, starts: State) -> list[int]:
    """Find the shortest distance to any start, or -1 for unreachable tiles."""
    distances = [-1] * len(moves)
    for start in starts:
        distances[start] = 0
    queue = deque(starts)
    while queue:
        tile = queue.popleft()
        for neighbour in moves[tile]:
            if distances[neighbour] == -1:
                distances[neighbour] = distances[tile] + 1
                queue.append(neighbour)
    return distances


def _minimum_moves(region: str) -> int:
    """Assign distinct shelters at minimum total walking distance."""
    moves, robots, shelters = _parse(region)
    costs: dict[frozenset[int], int] = {frozenset(): 0}
    for robot in robots:
        distances = _distances(moves, (robot,))
        reachable = [s for s in shelters if distances[s] >= 0]

        # Keep only the cheapest assignment per set of occupied shelters.
        # In isolated mazes there is just one choice per robot.
        next_costs: dict[frozenset[int], int] = {}
        for used, cost in costs.items():
            for shelter in reachable:
                if shelter in used:
                    continue
                assigned = used | {shelter}
                total = cost + distances[shelter]
                next_costs[assigned] = min(total, next_costs.get(assigned, total))
        costs = next_costs
    return min(costs.values())


def _minimum_broadcasts(region: str) -> int:
    """Search joint robot positions with A* using integer priority buckets."""
    moves, robots, shelters = _parse(region)
    distances = _distances(moves, shelters)

    moves_from = moves.__getitem__
    distance_to_shelter = distances.__getitem__
    if any(distances[r] < 0 for r in robots):
        raise ValueError("A robot cannot reach any shelter")

    # One broadcast can reduce the largest remaining distance by at most
    # one. Thus steps + that distance never decreases along a path.
    pending: defaultdict[int, list[tuple[int, State]]] = defaultdict(list)
    pending[max(map(distance_to_shelter, robots))].append((0, robots))
    best = {robots: 0}
    while pending:
        # A move changes the estimate by 0, 1 or 2, so at most three
        # priorities are active. Drain each bucket before moving on.
        estimate = min(pending)
        bucket = pending[estimate]
        while bucket:
            steps, state = bucket.pop()
            if steps != best[state]:
                continue
            if steps == estimate:  # All remaining distances are zero.
                return steps

            # Transpose the move tables to get one joint state per direction.
            next_steps = steps + 1
            for target in zip(*map(moves_from, state)):
                if target in best and best[target] <= next_steps:
                    continue
                best[target] = next_steps
                remaining = max(map(distance_to_shelter, target))
                pending[next_steps + remaining].append((next_steps, target))

        del pending[estimate]

    raise ValueError("No broadcast sequence reaches all shelters")


def part_one(text: str) -> int:
    """Multiply the minimum individual instruction counts across regions."""
    return prod(_minimum_moves(region) for region in text.strip().split("\n\n"))


def part_two(text: str) -> int:
    """Multiply the minimum broadcast counts across regions."""
    return prod(_minimum_broadcasts(region) for region in text.strip().split("\n\n"))
