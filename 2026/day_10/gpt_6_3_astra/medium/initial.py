from collections import deque
from heapq import heappop, heappush
from math import prod


def _maze(region: str) -> tuple[tuple[int, ...], list[list[int]], list[int]]:
    """Index open tiles and return starts, moves and distances to shelter."""
    tiles = {
        (r, c): tile
        for r, row in enumerate(region.splitlines())
        for c, tile in enumerate(row)
        if tile != "#"
    }
    indices = {pos: i for i, pos in enumerate(tiles)}
    start = tuple(indices[p] for p in tiles if tiles[p] == "@")
    moves = [
        [indices.get((r + dr, c + dc), i) for (r, c), i in indices.items()]
        for dr, dc in ((1, 0), (0, 1), (-1, 0), (0, -1))
    ]

    # Work backwards from all shelters to find each tile's distance.
    queue = deque(indices[p] for p in tiles if tiles[p] == "S")
    distance = [-1] * len(tiles)
    for pos in queue:
        distance[pos] = 0
    while queue:
        pos = queue.popleft()
        for move in moves:
            dest = move[pos]
            if distance[dest] == -1:
                distance[dest] = distance[pos] + 1
                queue.append(dest)

    if any(distance[pos] < 0 for pos in start):
        raise ValueError("No reachable shelter")
    return start, moves, distance


def _instructions(region: str) -> int:
    """Sum independent routes because crystal walls separate the robots."""
    start, _, distance = _maze(region)
    return sum(distance[pos] for pos in start)


def part_one(text: str) -> int | str:
    """Multiply the minimum instruction counts across all regions."""
    return prod(_instructions(region) for region in text.strip().split("\n\n"))


def _broadcast(region: str) -> int:
    """Use A* to find the shortest broadcast sequence for separate mazes."""
    start, moves, distance = _maze(region)

    # Each broadcast can reduce the furthest robot's distance by at most one.
    best = {start: 0}
    remaining = max(distance[pos] for pos in start)
    heap = [(remaining, remaining, start)]
    while heap:
        estimate, remaining, state = heappop(heap)
        steps = estimate - remaining
        if best[state] != steps:
            continue
        if remaining == 0:
            return steps
        for move in moves:
            nxt = tuple(move[pos] for pos in state)
            if nxt not in best or steps + 1 < best[nxt]:
                best[nxt] = steps + 1
                remaining = max(distance[pos] for pos in nxt)
                heappush(heap, (steps + 1 + remaining, remaining, nxt))
    raise ValueError("No broadcast sequence reaches all shelters")


def part_two(text: str) -> int | str:
    """Multiply the minimum broadcast counts across all regions."""
    return prod(_broadcast(region) for region in text.strip().split("\n\n"))
