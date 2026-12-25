"""Solve Advent of Code 2026 Day 10: Icy Expanse."""

import heapq
import math
import sys
from pathlib import Path
from typing import NamedTuple


class Region(NamedTuple):
    """Hold the map of one group of robots, which crystals must enclose.

    A tile is identified by its index in the grid text, so moving up or down
    changes the index by the length of a line.
    """

    grid: str
    robots: list[int]
    # Map each tile that can reach a shelter to its distance from the nearest.
    shelter_distances: dict[int, int]


def direction_offsets(grid: str) -> tuple[int, int, int, int]:
    """Return the index offsets for moving up, down, left, and right."""
    line_length = grid.index("\n") + 1
    return -line_length, line_length, -1, 1


def walking_distances(grid: str, sources: list[int]) -> dict[int, int]:
    """Return the distance to each reachable tile from its nearest source."""
    offsets = direction_offsets(grid)
    distances = dict.fromkeys(sources, 0)
    queue = sources.copy()
    # The list grows during iteration, so this visits every reachable tile.
    for tile in queue:
        for offset in offsets:
            target = tile + offset
            if grid[target] != "#" and target not in distances:
                distances[target] = distances[tile] + 1
                queue.append(target)
    return distances


def parse_region(grid: str) -> Region:
    """Locate a region's robots and measure the distances to its shelters.

    Args:
        grid: The map of a single region.

    Returns:
        The parsed region.

    Raises:
        ValueError: If robots share an area or a robot cannot reach a shelter.
    """
    robots = [tile for tile, symbol in enumerate(grid) if symbol == "@"]
    shelters = [tile for tile, symbol in enumerate(grid) if symbol == "S"]

    # Both parts rely on robots never being able to meet.
    for robot in robots:
        reachable = walking_distances(grid, [robot])
        if any(other in reachable for other in robots if other != robot):
            raise ValueError("Robots must be isolated from each other.")

    shelter_distances = walking_distances(grid, shelters)
    if any(robot not in shelter_distances for robot in robots):
        raise ValueError("Every robot must be able to reach a shelter.")
    return Region(grid, robots, shelter_distances)


def parse_regions(text: str) -> list[Region]:
    """Parse the blank-line-separated regions."""
    return [parse_region(grid) for grid in text.strip().split("\n\n")]


def fewest_instructions(region: Region) -> int:
    """Return the fewest single-robot instructions that shelter every robot.

    Robots are isolated, so each one simply walks to its nearest shelter.
    """
    return sum(region.shelter_distances[robot] for robot in region.robots)


def fewest_broadcasts(region: Region) -> int:
    """Return the fewest broadcasts that put every robot on a shelter at once.

    Run A* over the joint positions of all robots. Each broadcast moves a robot
    at most one tile, so the distance of the robot furthest from a shelter is a
    lower bound on the broadcasts remaining.

    Args:
        region: The region to solve.

    Returns:
        The minimum number of broadcast instructions.

    Raises:
        ValueError: If the robots cannot all be sheltered at once.
    """
    grid, robots, shelter_distances = region
    offsets = direction_offsets(grid)
    # Tabulate where each move leads; a blocked robot stays where it is.
    moves = {
        tile: tuple(
            tile if grid[tile + offset] == "#" else tile + offset for offset in offsets
        )
        for tile in shelter_distances
    }

    moves_from = moves.__getitem__
    distance_from = shelter_distances.__getitem__

    start = tuple(robots)
    remaining = max(map(distance_from, start))
    # Order by estimated total, then by the lower bound on what remains.
    heap = [(remaining, remaining, start)]
    visited = set()
    while heap:
        estimate, remaining, positions = heapq.heappop(heap)
        if remaining == 0:
            return estimate
        if positions in visited:
            continue
        visited.add(positions)

        steps = estimate - remaining + 1
        # Look up each robot's four targets, then regroup them by direction.
        for successor in zip(*map(moves_from, positions)):
            if successor not in visited:
                remaining = max(map(distance_from, successor))
                heapq.heappush(heap, (steps + remaining, remaining, successor))
    raise ValueError("Robots cannot all be sheltered at once.")


def part_one(text: str) -> int:
    """Return the product of the fewest instructions for each region."""
    return math.prod(map(fewest_instructions, parse_regions(text)))


def part_two(text: str) -> int:
    """Return the product of the fewest broadcasts for each region."""
    return math.prod(map(fewest_broadcasts, parse_regions(text)))


if __name__ == "__main__":
    default_path = Path(__file__).resolve().parents[2] / "input.txt"
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_path
    puzzle_input = input_path.read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
