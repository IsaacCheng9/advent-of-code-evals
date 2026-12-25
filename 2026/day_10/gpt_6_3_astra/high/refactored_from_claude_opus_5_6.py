"""Solve Advent of Code 2026 Day 10: Icy Expanse."""

import sys
from collections import defaultdict, deque
from math import prod
from pathlib import Path

type State = tuple[int, ...]


class _Region:
    """Index walkable tiles so both searches can use the same move table."""

    def __init__(self, region: str) -> None:
        tiles = {
            (r, c): tile
            for r, row in enumerate(region.splitlines())
            for c, tile in enumerate(row)
            if tile != "#"
        }
        ids = {pos: i for i, pos in enumerate(tiles)}
        self.robots = tuple(ids[pos] for pos, tile in tiles.items() if tile == "@")
        self.shelters = tuple(ids[pos] for pos, tile in tiles.items() if tile == "S")

        # Keep directions in the same order on every tile. A wall means stay.
        self.moves = [
            (
                ids.get((r - 1, c), i),
                ids.get((r + 1, c), i),
                ids.get((r, c - 1), i),
                ids.get((r, c + 1), i),
            )
            for (r, c), i in ids.items()
        ]

    def distances(self, sources: tuple[int, ...]) -> list[int]:
        """Find the distance to the nearest source by breadth-first search.

        Args:
            sources: Tile IDs to start the search from.

        Returns:
            Distances indexed by tile ID, with -1 for unreachable tiles.
        """
        distances = [-1] * len(self.moves)
        queue = deque(sources)
        for tile in sources:
            distances[tile] = 0
        while queue:
            tile = queue.popleft()
            for neighbour in self.moves[tile]:
                if distances[neighbour] == -1:
                    distances[neighbour] = distances[tile] + 1
                    queue.append(neighbour)
        return distances

    def fewest_instructions(self) -> int:
        """Match robots to distinct shelters at minimum total distance.

        If a robot blocks another's route, swap their remaining destinations.
        The robots are interchangeable, so this preserves the total cost.

        Returns:
            The minimum number of individual moves.

        Raises:
            ValueError: If no assignment shelters every robot.
        """
        # Track the lowest cost for each bitmask of already assigned shelters.
        costs = {0: 0}
        for robot in self.robots:
            distances = self.distances((robot,))
            next_costs: dict[int, int] = {}
            for i, shelter in enumerate(self.shelters):
                distance = distances[shelter]
                if distance == -1:
                    continue
                bit = 1 << i
                for occupied, cost in costs.items():
                    if occupied & bit:
                        continue
                    mask = occupied | bit
                    total = cost + distance
                    if mask not in next_costs or total < next_costs[mask]:
                        next_costs[mask] = total
            if not next_costs:
                raise ValueError("Robots cannot all reach separate shelters.")
            costs = next_costs
        return min(costs.values())

    def fewest_broadcasts(self) -> int:
        """Search joint robot positions with A* until all are sheltered.

        A broadcast can reduce the furthest robot's distance by at most one.
        Adding that distance to the steps taken gives a lower bound on the
        total cost that never decreases along a path.

        Returns:
            The minimum number of broadcasts.

        Raises:
            ValueError: If robots share a maze or cannot all reach shelter.
        """
        start = self.robots
        if not start:
            return 0

        # Check each pair once before treating the robots as independent.
        for i, robot in enumerate(start[:-1]):
            reachable = self.distances((robot,))
            if any(reachable[other] != -1 for other in start[i + 1 :]):
                raise ValueError("Broadcast mode requires isolated robots.")

        distances = self.distances(self.shelters)
        if any(distances[robot] == -1 for robot in start):
            raise ValueError("Robot cannot reach a shelter.")

        def lower_bound(state: State) -> int:
            return max(map(distances.__getitem__, state))

        # One move changes the estimated total by 0, 1 or 2. At most three
        # cost buckets are active, so taking the minimum is cheap.
        pending: defaultdict[int, list[tuple[State, int]]] = defaultdict(list)
        pending[lower_bound(start)].append((start, 0))
        best = {start: 0}
        while pending:
            estimate = min(pending)
            bucket = pending[estimate]
            while bucket:
                state, steps = bucket.pop()
                if steps != best[state]:
                    continue
                if steps == estimate:  # Every robot is at distance zero.
                    return steps

                # Transpose the robots' move rows into one state per direction.
                next_steps = steps + 1
                for successor in zip(*map(self.moves.__getitem__, state)):
                    if successor in best and best[successor] <= next_steps:
                        continue
                    best[successor] = next_steps
                    priority = next_steps + lower_bound(successor)
                    pending[priority].append((successor, next_steps))
            del pending[estimate]
        raise ValueError("Robots cannot all be sheltered at once.")


def part_one(text: str) -> int:
    """Return the product of minimum individual move counts across regions."""
    return prod(_Region(r).fewest_instructions() for r in text.strip().split("\n\n"))


def part_two(text: str) -> int:
    """Return the product of minimum broadcast counts across regions."""
    return prod(_Region(r).fewest_broadcasts() for r in text.strip().split("\n\n"))


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).with_name("input.txt")
    )
    puzzle_input = path.read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
