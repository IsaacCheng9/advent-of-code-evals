"""Solve Advent of Code 2026 Day 10: Icy Expanse."""

from collections import deque
from heapq import heappop, heappush
from math import inf, prod
from pathlib import Path

type Position = tuple[int, int]

DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def parse_regions(text: str) -> list[list[str]]:
    """Split the puzzle input into one list of grid rows per region."""
    return [region.splitlines() for region in text.strip().split("\n\n")]


def find_tiles(grid: list[str], tile: str) -> list[Position]:
    """Return the positions of every matching tile in reading order."""
    return [
        (row, col)
        for row, line in enumerate(grid)
        for col, char in enumerate(line)
        if char == tile
    ]


def distances_from(grid: list[str], starts: list[Position]) -> dict[Position, int]:
    """Return each reachable tile's walking distance from its nearest start."""
    distances = dict.fromkeys(starts, 0)
    queue = deque(starts)
    while queue:
        row, col = queue.popleft()
        for row_step, col_step in DIRECTIONS:
            # Regions are fully walled, so neighbours never leave the grid.
            neighbour = (row + row_step, col + col_step)
            if grid[neighbour[0]][neighbour[1]] != "#" and neighbour not in distances:
                distances[neighbour] = distances[row, col] + 1
                queue.append(neighbour)
    return distances


def min_assignment_cost(costs: list[list[float]]) -> float:
    """Return the cheapest way to give every row its own column.

    Process one row at a time, keeping the cheapest cost for each bitmask of
    columns used so far. This takes O(rows * columns * 2^columns) time.
    """
    best: dict[int, float] = {0: 0}
    for row in costs:
        following: dict[int, float] = {}
        for used, total in best.items():
            for col, cost in enumerate(row):
                bit = 1 << col
                if used & bit or cost == inf:
                    continue
                candidate = total + cost
                if candidate < following.get(used | bit, inf):
                    following[used | bit] = candidate
        best = following
    return min(best.values(), default=inf)


def min_instructions(grid: list[str]) -> int:
    """Return the fewest instructions that shelter every robot in a region.

    Robots are interchangeable, so blocking never adds instructions: when one
    robot is in another's way, they can swap targets and the blocking robot
    finishes the journey instead. The answer is therefore the cheapest
    assignment of robots to shelters by walking distance.

    Raises:
        ValueError: If the robots cannot all reach separate shelters.
    """
    shelters = find_tiles(grid, "S")
    costs: list[list[float]] = []
    for robot in find_tiles(grid, "@"):
        distances = distances_from(grid, [robot])
        costs.append([distances.get(shelter, inf) for shelter in shelters])

    total = min_assignment_cost(costs)
    if total == inf:
        raise ValueError("Robots cannot all reach separate shelters.")
    return int(total)


def broadcast_moves(grid: list[str]) -> list[dict[Position, Position]]:
    """Return, per direction, where a robot on each open tile ends up."""
    open_tiles = [
        (row, col)
        for row, line in enumerate(grid)
        for col, char in enumerate(line)
        if char != "#"
    ]
    moves: list[dict[Position, Position]] = []
    for row_step, col_step in DIRECTIONS:
        destinations: dict[Position, Position] = {}
        for row, col in open_tiles:
            target = (row + row_step, col + col_step)
            blocked = grid[target[0]][target[1]] == "#"
            destinations[row, col] = (row, col) if blocked else target
        moves.append(destinations)
    return moves


def min_broadcasts(grid: list[str]) -> int:
    """Return the fewest broadcasts that shelter every robot at once.

    Run A* over the joint positions of all robots. Each broadcast moves a
    robot at most one tile, so the largest distance from any robot to its
    nearest shelter never overestimates the broadcasts remaining. That bound
    also changes by at most one per broadcast, so the first time a state is
    popped its cost is already minimal.

    Every robot must have a walled-off area to itself, as in all puzzle
    regions. Robots then never collide, and never compete for a shelter.

    Raises:
        ValueError: If robots share an area, or cannot all be sheltered.
    """
    robots = find_tiles(grid, "@")
    for robot in robots:
        reachable = distances_from(grid, [robot])
        if sum(other in reachable for other in robots) > 1:
            raise ValueError("Robots must be isolated from each other.")

    shelter_distances = distances_from(grid, find_tiles(grid, "S"))
    if any(robot not in shelter_distances for robot in robots):
        raise ValueError("Robots cannot all reach shelters.")

    moves = broadcast_moves(grid)
    start = tuple(robots)
    bound = max(shelter_distances[robot] for robot in start)
    # Order by estimated total, then by bound to prefer states nearer the end.
    queue = [(bound, bound, start)]
    best_costs = {start: 0}
    visited: set[tuple[Position, ...]] = set()
    while queue:
        estimate, bound, positions = heappop(queue)
        if bound == 0:
            return estimate
        if positions in visited:
            continue
        visited.add(positions)

        cost = estimate - bound + 1
        for destinations in moves:
            following = tuple([destinations[position] for position in positions])
            if cost < best_costs.get(following, inf):
                best_costs[following] = cost
                bound = max([shelter_distances[position] for position in following])
                heappush(queue, (cost + bound, bound, following))
    raise ValueError("Robots cannot all be sheltered at once.")


def part_one(text: str) -> int | str:
    """Return the product of the fewest instructions for each region."""
    return prod(min_instructions(grid) for grid in parse_regions(text))


def part_two(text: str) -> int | str | None:
    """Return the product of the fewest broadcasts for each region."""
    return prod(min_broadcasts(grid) for grid in parse_regions(text))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
