"""Solve Advent of Code 2026 Day 10: Icy Expanse."""

import heapq
import math
import sys
from collections import deque
from pathlib import Path

Position = tuple[int, int]


def shelter_distances(grid: list[str], start: Position) -> dict[Position, int]:
    """Return the shortest distance from start to each reachable shelter."""
    distances = {start: 0}
    queue = deque([start])
    while queue:
        row, col = queue.popleft()
        for neighbour in (
            (row - 1, col),
            (row + 1, col),
            (row, col - 1),
            (row, col + 1),
        ):
            r, c = neighbour
            if (
                0 <= r < len(grid)
                and 0 <= c < len(grid[r])
                and grid[r][c] != "#"
                and neighbour not in distances
            ):
                distances[neighbour] = distances[row, col] + 1
                queue.append(neighbour)
    return {(r, c): d for (r, c), d in distances.items() if grid[r][c] == "S"}


def fewest_instructions(region: str) -> int:
    """Return the fewest instructions that move every robot onto a shelter.

    Robots are interchangeable, so whenever one blocks another's shortest path
    the two can swap targets without increasing the total. Collisions therefore
    never add cost, and the answer is the minimum-cost assignment of robots to
    shelters.

    Args:
        region: The map of a single region.

    Returns:
        The minimum total number of instructions.

    Raises:
        ValueError: If the robots cannot all reach separate shelters.
    """
    grid = region.splitlines()
    robots = [
        (r, c)
        for r, row in enumerate(grid)
        for c, tile in enumerate(row)
        if tile == "@"
    ]
    shelter_bits: dict[Position, int] = {}

    # Assign robots one at a time, keeping the cheapest cost for each set of
    # occupied shelters.
    costs = {0: 0}
    for robot in robots:
        options = [
            (shelter_bits.setdefault(shelter, 1 << len(shelter_bits)), distance)
            for shelter, distance in shelter_distances(grid, robot).items()
        ]
        next_costs: dict[int, int] = {}
        for occupied, cost in costs.items():
            for bit, distance in options:
                if occupied & bit:
                    continue
                key = occupied | bit
                total = cost + distance
                if total < next_costs.get(key, total + 1):
                    next_costs[key] = total
        costs = next_costs

    if not costs:
        raise ValueError("Robots cannot all reach separate shelters.")
    return min(costs.values())


def part_one(text: str) -> int | str:
    """Return the product of the fewest instructions for each region."""
    return math.prod(
        fewest_instructions(region) for region in text.strip().split("\n\n")
    )


def robot_moves(
    grid: list[str], start: Position
) -> tuple[list[tuple[int, ...]], list[int]]:
    """Number the tiles a robot can reach and tabulate its moves.

    Args:
        grid: The rows of the region's map.
        start: The robot's starting position, which becomes tile 0.

    Returns:
        The tile reached from each tile by moving up, down, left, or right
        (staying put when blocked), and each tile's distance to a shelter.

    Raises:
        ValueError: If the robot shares its area or cannot reach a shelter.
    """
    ids = {start: 0}
    tiles = [start]
    moves = []
    # The list grows during iteration, so this visits every reachable tile.
    for row, col in tiles:
        targets = []
        for r, c in (
            (row - 1, col),
            (row + 1, col),
            (row, col - 1),
            (row, col + 1),
        ):
            if not (0 <= r < len(grid) and 0 <= c < len(grid[r])) or grid[r][c] == "#":
                r, c = row, col
            if (r, c) not in ids:
                ids[r, c] = len(tiles)
                tiles.append((r, c))
            targets.append(ids[r, c])
        moves.append(tuple(targets))

    if any(grid[r][c] == "@" for r, c in tiles[1:]):
        raise ValueError("Robots must be isolated from each other.")

    # Moves are reversible, so search outwards from the shelters.
    queue = [ids[r, c] for r, c in tiles if grid[r][c] == "S"]
    if not queue:
        raise ValueError("Robot cannot reach a shelter.")
    distances = dict.fromkeys(queue, 0)
    for tile in queue:
        for target in moves[tile]:
            if target not in distances:
                distances[target] = distances[tile] + 1
                queue.append(target)
    return moves, [distances[tile] for tile in range(len(tiles))]


def fewest_broadcasts(region: str) -> int:
    """Return the fewest broadcasts that put every robot on a shelter.

    Walls separate the robots in every region, so they can never collide and
    each one moves independently. Run A* over the joint state of all robots,
    using the distance of the robot furthest from its shelter as the lower
    bound on the broadcasts remaining.

    Args:
        region: The map of a single region.

    Returns:
        The minimum number of broadcast instructions.

    Raises:
        ValueError: If robots share an area or cannot all be sheltered at once.
    """
    grid = region.splitlines()
    robots = [
        robot_moves(grid, (r, c))
        for r, row in enumerate(grid)
        for c, tile in enumerate(row)
        if tile == "@"
    ]
    tables = [moves for moves, _ in robots]
    distances = [tile_distances for _, tile_distances in robots]

    def lower_bound(state: tuple[int, ...]) -> int:
        return max(map(list.__getitem__, distances, state))

    start = (0,) * len(robots)
    # Order by estimated total, then prefer states with the most steps taken.
    heap = [(lower_bound(start), 0, start)]
    visited = set()
    while heap:
        estimate, negative_steps, state = heapq.heappop(heap)
        if estimate == -negative_steps:
            return estimate
        if state in visited:
            continue
        visited.add(state)
        steps = 1 - negative_steps
        # Look up each robot's four targets, then regroup by direction.
        for successor in zip(*map(list.__getitem__, tables, state)):
            if successor not in visited:
                heapq.heappush(
                    heap, (steps + lower_bound(successor), -steps, successor)
                )
    raise ValueError("Robots cannot all be sheltered at once.")


def part_two(text: str) -> int | str | None:
    """Return the product of the fewest broadcasts for each region."""
    return math.prod(fewest_broadcasts(region) for region in text.strip().split("\n\n"))


if __name__ == "__main__":
    default_path = Path(__file__).resolve().parents[2] / "input.txt"
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_path
    puzzle_input = input_path.read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
