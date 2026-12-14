"""Solve Icy Expanse using the isolated maze of each robot."""

from itertools import batched, product
from math import prod
from typing import NamedTuple

type State = tuple[int, ...]


class Region(NamedTuple):
    """Store the transition table for individual robots or disjoint pairs."""

    robots: State
    shelters: State
    moves: list[State]
    distances: list[int]


def _parse(region: str) -> Region:
    """Number tiles in BFS order from all shelters, recording blocked moves."""
    stride = len(region.partition("\n")[0]) + 1
    offsets = (1, stride, -1, -stride)
    tiles = {p for p, c in enumerate(region) if c in ".@S"}
    queue = [p for p, c in enumerate(region) if c == "S"]
    ids = {p: i for i, p in enumerate(queue)}
    roots = list(range(len(queue)))
    distances = [0] * len(queue)
    moves: list[State] = []

    for i, p in enumerate(queue):
        row = []
        for offset in offsets:
            q = p + offset
            if q not in tiles:
                row.append(i)
                continue
            if q not in ids:
                ids[q] = len(queue)
                queue.append(q)
                roots.append(roots[i])
                distances.append(distances[i] + 1)
            row.append(ids[q])
        moves.append(tuple(row))

    robots = tuple(ids[p] for p, c in enumerate(region) if c == "@")
    return Region(robots, tuple(roots[i] for i in robots), moves, distances)


def part_one(text: str) -> int | str:
    """Multiply the sums of independent shortest paths in each region.

    Each connected maze contains one robot and one shelter, so no two
    robots can compete for the same shelter or block each other.
    """
    regions = map(_parse, text.strip().split("\n\n"))
    return prod(sum(r.distances[i] for i in r.robots) for r in regions)


def _pair_robots(region: Region) -> Region:
    """Compute exact broadcast distances for disjoint pairs by reverse BFS."""
    predecessors: list[list[list[int]]] = [[[] for _ in row] for row in region.moves]
    for tile, row in enumerate(region.moves):
        for direction, target in enumerate(row):
            predecessors[target][direction].append(tile)

    # Reverse the same instruction on both robots. A blocked move can
    # have two predecessors, the tile itself and the tile behind it.
    queue: list[State] = list(batched(region.shelters, 2))
    ids = {pair: i for i, pair in enumerate(queue)}
    distances = [0] * len(queue)
    for i, pair in enumerate(queue):
        for sources in zip(*(predecessors[p] for p in pair), strict=True):
            for previous in product(*sources):
                if previous not in ids:
                    ids[previous] = len(queue)
                    queue.append(previous)
                    distances.append(distances[i] + 1)

    # Reserve the largest ID for states that cannot reach both shelters.
    dead = len(queue)
    moves = [
        tuple(
            ids.get(target, dead)
            for target in zip(*(region.moves[p] for p in pair), strict=True)
        )
        for pair in queue
    ]
    robots = tuple(ids.get(pair, dead) for pair in batched(region.robots, 2))
    if dead in robots:
        raise ValueError("A pair cannot reach its shelters together")
    return Region(robots, tuple(range(len(robots))), moves, distances)


def _two_robots(region: Region) -> int:
    """Search two mazes using dense rows of visited position pairs."""
    start, _, moves, distances = region
    seen = [bytearray(len(moves)) for _ in moves]
    buckets: list[list[State]] = [[], [], []]
    buckets[0].append(start)
    estimate = distances[max(start)]

    # Each move changes the furthest distance by at most one. Including
    # the move itself, the estimate can only increase by zero, one or two.
    while any(buckets):
        current = buckets[0]
        while current:
            x, y = current.pop()
            if seen[x][y]:
                continue
            seen[x][y] = 1
            remaining = distances[max(x, y)]
            if not remaining:
                return estimate
            for a, b in zip(moves[x], moves[y], strict=True):
                if not seen[a][b]:
                    increase = 1 + distances[max(a, b)] - remaining
                    buckets[increase].append((a, b))
        estimate += 1
        buckets = [buckets[1], buckets[2], []]
    raise ValueError("No broadcast sequence reaches both shelters")


def _broadcasts(region: Region) -> int:
    """Search joint positions with A* and integer priority buckets."""
    if len(region.robots) == 2:
        return _two_robots(region)

    # Pair robots to account for conflicting instructions. For three
    # robots the cost of preparing pairs can outweigh the search savings.
    if len(region.robots) >= 4:
        region = _pair_robots(region)
    start, _, moves, distances = region
    dead = len(moves)

    # BFS numbering makes the largest ID a robot (or pair) with the
    # highest remaining cost. That cost is a consistent lower bound.
    buckets: list[list[State]] = [[] for _ in range(distances[max(start)] + 1)]
    buckets[-1].append(start)
    seen: set[State] = set()

    # Consistency lets us finalise states on first removal and append
    # new buckets as we go without revisiting lower priorities.
    for estimate, bucket in enumerate(buckets):
        while bucket:
            state = bucket.pop()
            if state in seen:
                continue
            seen.add(state)
            remaining = distances[max(state)]
            if not remaining:
                return estimate
            steps = estimate - remaining + 1
            for target in zip(*(moves[p] for p in state), strict=True):
                if target in seen:
                    continue
                furthest = max(target)
                if furthest == dead:
                    continue
                priority = steps + distances[furthest]
                while len(buckets) <= priority:
                    buckets.append([])
                buckets[priority].append(target)
    raise ValueError("No broadcast sequence reaches all shelters")


def part_two(text: str) -> int | str:
    """Multiply the shortest broadcast lengths across regions."""
    return prod(_broadcasts(_parse(r)) for r in text.strip().split("\n\n"))
