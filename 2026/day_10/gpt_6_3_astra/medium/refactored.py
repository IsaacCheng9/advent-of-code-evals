from collections import defaultdict, deque
from math import prod
from typing import NamedTuple

type State = tuple[int, ...]


class _Maze(NamedTuple):
    start: State
    moves: list[list[int]]
    distance: list[int]


def _parse(region: str) -> _Maze:
    """Precompute each broadcast move and the shortest routes to shelters."""
    # Keep newlines as walls so horizontal moves cannot wrap between rows.
    stride = len(region.splitlines()[0]) + 1
    tiles = {i for i, tile in enumerate(region) if tile in ".@S"}
    start = tuple(i for i, tile in enumerate(region) if tile == "@")
    queue = deque(i for i, tile in enumerate(region) if tile == "S")

    moves = []
    for offset in (stride, 1, -stride, -1):
        move = list(range(len(region)))
        for pos in tiles:
            if pos + offset in tiles:
                move[pos] = pos + offset
        moves.append(move)

    # Walk backwards from all shelters at once. Each robot has its own maze.
    distance = [-1] * len(region)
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
    return _Maze(start, moves, distance)


def _broadcast(maze: _Maze) -> int:
    """Find the shortest broadcast sequence with A*."""
    start, moves, distance = maze
    # One command reduces the maximum distance by at most one. The estimated
    # total therefore never decreases, so process integer priorities in order.
    estimate = max(distance[pos] for pos in start)
    pending = defaultdict(list)
    pending[estimate].append((start, 0))
    best = {start: 0}
    while pending:
        estimate = min(pending)
        bucket = pending[estimate]
        while bucket:
            state, steps = bucket.pop()
            if best[state] != steps:
                continue
            # A zero remaining distance puts every robot in a shelter.
            if steps == estimate:
                return steps

            next_steps = steps + 1
            for move in moves:
                successor = tuple([move[pos] for pos in state])
                if successor in best and best[successor] <= next_steps:
                    continue
                best[successor] = next_steps
                remaining = max(distance[pos] for pos in successor)
                pending[next_steps + remaining].append((successor, next_steps))
        del pending[estimate]
    raise ValueError("No broadcast sequence reaches all shelters")


def part_one(text: str) -> int:
    """Multiply the sums of independent route lengths across regions."""
    return prod(
        sum(maze.distance[pos] for pos in maze.start)
        for maze in map(_parse, text.strip().split("\n\n"))
    )


def part_two(text: str) -> int:
    """Multiply the shortest broadcast lengths across regions."""
    return prod(_broadcast(_parse(region)) for region in text.strip().split("\n\n"))
