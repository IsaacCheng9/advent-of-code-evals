"""Solve Advent of Code 2026 Day 10, Icy Expanse."""

from collections import defaultdict, deque
from collections.abc import Iterator
from itertools import combinations, groupby, product
from math import inf, prod
from operator import getitem
from pathlib import Path
from typing import NamedTuple

type State = tuple[int, ...]
type Predecessors = list[list[list[int]]]
type PairDistances = list[list[int | float]]

# Limit the cost of each optional pair table. Larger pairs use single distances.
_MAX_PAIR_STATES = 200_000


class _Maze(NamedTuple):
    """Store one connected maze with the first robot at cell zero."""

    starts: frozenset[int]
    shelters: frozenset[int]
    moves: list[tuple[int, ...]]


def _regions(text: str) -> Iterator[list[_Maze]]:
    for nonempty, rows in groupby(map(str.strip, text.splitlines()), bool):
        if nonempty:
            yield list(_mazes("\n".join(rows)))


def _mazes(grid: str) -> Iterator[_Maze]:
    """Index each robot's component and make blocked moves stay in place.

    Args:
        grid: Rectangular region with newlines separating rows.

    Yields:
        Each maze containing at least one robot, in reading order.

    Raises:
        ValueError: If a maze has too few reachable shelters.
    """
    # Keep the newline as a wall to prevent horizontal moves wrapping around.
    stride = len(grid.partition("\n")[0]) + 1
    offsets = (-stride, stride, -1, 1)
    unvisited = {i for i, tile in enumerate(grid) if tile in ".@S"}
    for start, tile in enumerate(grid):
        if tile != "@" or start not in unvisited:
            continue

        # Number cells on discovery so each move can refer to its target
        # before that target's own moves have been built.
        cells = [start]
        index = {start: 0}
        unvisited.remove(start)
        moves = []
        for i, cell in enumerate(cells):
            destinations = []
            for offset in offsets:
                neighbour = cell + offset
                if neighbour in unvisited:
                    unvisited.remove(neighbour)
                    index[neighbour] = len(cells)
                    cells.append(neighbour)
                destinations.append(index.get(neighbour, i))
            moves.append(tuple(destinations))

        starts = frozenset(i for cell, i in index.items() if grid[cell] == "@")
        shelters = frozenset(i for cell, i in index.items() if grid[cell] == "S")
        if len(shelters) < len(starts):
            raise ValueError("Too few reachable shelters for the robots")
        yield _Maze(starts, shelters, moves)


def _distances(maze: _Maze) -> list[int]:
    """Find the distance from every cell to its nearest shelter by BFS."""
    distance = [-1] * len(maze.moves)
    queue = deque(maze.shelters)
    for cell in maze.shelters:
        distance[cell] = 0
    while queue:
        cell = queue.popleft()
        for neighbour in maze.moves[cell]:
            if distance[neighbour] == -1:
                distance[neighbour] = distance[cell] + 1
                queue.append(neighbour)
    return distance


def _individual_moves(maze: _Maze) -> int:
    """Count single-robot instructions, treating robots as interchangeable.

    Args:
        maze: Connected maze with enough shelters for its robots.

    Returns:
        The shortest distance to a shelter for one robot, or the minimum
        total moves between sets of occupied cells for a shared maze.
    """
    if len(maze.starts) == 1:
        return _distances(maze)[0]

    queue = deque([(maze.starts, 0)])
    seen = {maze.starts}
    while queue:
        occupied, steps = queue.popleft()
        if occupied <= maze.shelters:
            return steps
        for cell in occupied:
            for target in maze.moves[cell]:
                if target in occupied:
                    continue
                following = (occupied - {cell}) | {target}
                if following not in seen:
                    seen.add(following)
                    queue.append((following, steps + 1))
    raise ValueError("No reachable shelter assignment")


def _predecessors(maze: _Maze) -> Predecessors:
    """List cells that reach each destination under each direction."""
    reverse: Predecessors = [[[] for _ in moves] for moves in maze.moves]
    for cell, moves in enumerate(maze.moves):
        for direction, target in enumerate(moves):
            reverse[target][direction].append(cell)
    return reverse


def _pair_distances(
    left: _Maze, right: _Maze, prev_left: Predecessors, prev_right: Predecessors
) -> PairDistances:
    """Find exact broadcast distances for two robots by reverse BFS.

    Args:
        left: First robot's maze.
        right: Second robot's maze.
        prev_left: First maze's predecessors by cell and direction.
        prev_right: Corresponding predecessors for the second maze.

    Returns:
        Distances indexed by the two cell numbers, or infinity for pairs
        that cannot reach shelters simultaneously.
    """
    distance: PairDistances = [[inf] * len(right.moves) for _ in left.moves]
    queue = deque(product(left.shelters, right.shelters))
    for x, y in queue:
        distance[x][y] = 0

    while queue:
        x, y = queue.popleft()
        steps = distance[x][y] + 1
        # Both robots received the same instruction, even if one stayed put.
        for sources_x, sources_y in zip(prev_left[x], prev_right[y]):
            for u in sources_x:
                for v in sources_y:
                    if distance[u][v] == inf:
                        distance[u][v] = steps
                        queue.append((u, v))
    return distance


def _broadcast_moves(mazes: list[_Maze]) -> int:
    """Find the shortest common instruction sequence using A*.

    Any solution must also solve each individual maze and each pair of
    mazes. Take the maximum of those distances as a lower bound. Each
    distance falls by at most one per instruction, so the bound is consistent.

    Args:
        mazes: All robot-containing components in one region.

    Returns:
        The minimum number of broadcasts to shelter every robot.

    Raises:
        ValueError: If robots share a maze or cannot finish together.
    """
    if any(len(maze.starts) != 1 for maze in mazes):
        raise ValueError("Broadcast mode requires one robot per maze")
    if not mazes:
        return 0

    singles = [_distances(maze) for maze in mazes]
    if len(mazes) == 1:
        return singles[0][0]

    moves = [maze.moves for maze in mazes]
    pairs = []
    # For two robots, search the pair directly to avoid building a full table.
    if len(mazes) > 2:
        reverse = [_predecessors(maze) for maze in mazes]
        for i, j in combinations(range(len(mazes)), 2):
            if len(moves[i]) * len(moves[j]) <= _MAX_PAIR_STATES:
                table = _pair_distances(mazes[i], mazes[j], reverse[i], reverse[j])
                pairs.append((i, j, table))

    def lower_bound(state: State) -> int | float:
        bound: int | float = max(map(getitem, singles, state))
        for i, j, table in pairs:
            bound = max(bound, table[state[i]][state[j]])
        return bound

    start = (0,) * len(mazes)
    best = {start: 0}
    # Group equal A* priorities together. New states can join the current
    # bucket, so exhaust it before selecting the next smallest estimate.
    pending: defaultdict[int | float, list[tuple[State, int]]] = defaultdict(list)
    pending[lower_bound(start)].append((start, 0))
    while pending:
        estimate = min(pending)
        if estimate == inf:
            break
        bucket = pending[estimate]
        while bucket:
            state, steps = bucket.pop()
            if best[state] != steps:
                continue
            if estimate == steps:  # A zero bound puts every robot in a shelter.
                return steps

            # Transpose each robot's four destinations into four joint states.
            next_steps = steps + 1
            destinations = map(getitem, moves, state)
            for following in zip(*destinations):
                if next_steps >= best.get(following, inf):
                    continue
                remaining = lower_bound(following)
                if remaining != inf:
                    best[following] = next_steps
                    pending[next_steps + remaining].append((following, next_steps))
        del pending[estimate]

    raise ValueError("No broadcast sequence shelters all robots")


def part_one(text: str) -> int:
    """Multiply the minimum individual instruction counts across regions.

    Args:
        text: Blank-line-separated region maps.

    Returns:
        The product of the sums of independent maze costs.
    """
    return prod(sum(map(_individual_moves, region)) for region in _regions(text))


def part_two(text: str) -> int:
    """Multiply the minimum broadcast instruction counts across regions.

    Args:
        text: Blank-line-separated region maps.

    Returns:
        The product of the shortest broadcast lengths.
    """
    return prod(_broadcast_moves(region) for region in _regions(text))


if __name__ == "__main__":
    puzzle = Path(__file__).with_name("input.txt").read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")
