"""Solve Advent of Code 2026, Day 10: Icy Expanse."""

from collections.abc import Callable, Iterator
from math import inf, prod
from operator import itemgetter

type State = tuple[int, ...]


class _Region:
    """Map each shelter to the walking distances in its connected maze."""

    def __init__(self, grid: str) -> None:
        # Use offsets into the text. Newlines prevent row wraparound.
        stride = len(grid.partition("\n")[0]) + 1
        self.directions = (1, stride, -1, -stride)
        cells = {i for i, tile in enumerate(grid) if tile in ".@S"}
        self.robots = tuple(i for i in cells if grid[i] == "@")
        self.routes = [self._distances(i, cells) for i in cells if grid[i] == "S"]

    def _distances(self, shelter: int, cells: set[int]) -> dict[int, int]:
        """Visit reachable cells in breadth-first order from a shelter."""
        distance = {shelter: 0}
        queue = [shelter]
        for cell in queue:
            steps = distance[cell] + 1
            for delta in self.directions:
                neighbour = cell + delta
                if neighbour in cells and neighbour not in distance:
                    distance[neighbour] = steps
                    queue.append(neighbour)
        return distance

    def minimum_moves(self) -> int:
        """Assign each robot a distinct shelter at minimum total cost."""
        # If one robot blocks another's route, swap their remaining routes.
        # Only the set of assigned shelters matters for the next robot.
        costs = {0: 0}
        for robot in self.robots:
            updated: dict[int, int] = {}
            for index, routes in enumerate(self.routes):
                if robot not in routes:
                    continue
                bit = 1 << index
                for used, cost in costs.items():
                    if not used & bit:
                        mask = used | bit
                        total = cost + routes[robot]
                        if total < updated.get(mask, inf):
                            updated[mask] = total
            costs = updated
        return min(costs.values())

    def minimum_broadcasts(self) -> int:
        """Find the shortest broadcast sequence by A* search."""
        nearest: dict[int, int] = {}
        for routes in self.routes:
            for cell, steps in routes.items():
                nearest[cell] = min(steps, nearest.get(cell, steps))
        if any(robot not in nearest for robot in self.robots):
            raise ValueError("A robot cannot reach any shelter")
        if len(self.robots) <= 1:
            return sum(nearest[robot] for robot in self.robots)

        # Number cells by distance so the largest ID identifies the robot
        # furthest from shelter. A blocked move maps a cell to itself.
        cells = sorted(nearest, key=nearest.__getitem__)
        ids = {cell: i for i, cell in enumerate(cells)}
        distance = [nearest[cell] for cell in cells]
        moves = {
            delta: [ids.get(cell + delta, i) for i, cell in enumerate(cells)]
            for delta in self.directions
        }
        shared = any(
            sum(robot in routes for robot in self.robots) > 1 for routes in self.routes
        )

        def successors(state: State) -> Iterator[State]:
            # In separate mazes, look up all robots' moves in one operation.
            if not shared:
                return map(itemgetter(*state), moves.values())
            return (
                _move_together(state, move, cells, delta)
                for delta, move in moves.items()
            )

        start = tuple(sorted(ids[robot] for robot in self.robots))
        return _search(start, distance, successors)


def _move_together(
    state: State, move: list[int], cells: list[int], delta: int
) -> State:
    """Move front to back so a stationary robot blocks its followers."""
    occupied = set()
    for robot in sorted(state, key=cells.__getitem__, reverse=delta > 0):
        target = move[robot]
        occupied.add(robot if target in occupied else target)
    return tuple(sorted(occupied))


def _search(
    start: State, distance: list[int], successors: Callable[[State], Iterator[State]]
) -> int:
    """Prioritise broadcasts sent plus the furthest robot's distance."""
    # Each broadcast costs one and changes the maximum distance by at most
    # one. The estimated total can only stay the same or rise by one or two.
    estimate = distance[max(start)]
    buckets = [[start], [], []]
    visited: set[State] = set()
    while any(buckets):
        current = buckets[0]
        while current:
            state = current.pop()
            if state in visited:
                continue
            visited.add(state)
            remaining = distance[max(state)]
            if remaining == 0:
                return estimate
            for moved in successors(state):
                if moved not in visited:
                    increase = 1 + distance[max(moved)] - remaining
                    buckets[increase].append(moved)
        buckets = [buckets[1], buckets[2], []]
        estimate += 1
    raise ValueError("Cannot shelter all robots at once")


def _regions(text: str) -> Iterator[_Region]:
    for grid in text.strip().replace("\r\n", "\n").split("\n\n"):
        yield _Region(grid)


def part_one(text: str) -> int:
    """Multiply the minimum individual instruction counts across regions."""
    return prod(region.minimum_moves() for region in _regions(text))


def part_two(text: str) -> int:
    """Multiply the minimum broadcast counts across regions."""
    return prod(region.minimum_broadcasts() for region in _regions(text))
