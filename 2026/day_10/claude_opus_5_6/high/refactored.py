"""Solve Advent of Code 2026 Day 10: Icy Expanse.

Every region is enclosed by crystals, and crystals also wall off each robot in
an area of its own with its own shelter. Robots therefore never collide or
compete for a shelter, and each one simply heads for its nearest shelter.
"""

import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple


class Region(NamedTuple):
    """A region whose tiles are identified by their offset in the map text.

    Attributes:
        robots: The starting tile of each robot.
        moves: The tiles reached from each open tile by moving up, down, left,
            and right, where a blocked move stays put.
        distances: The fewest moves from each open tile to a shelter.
    """

    robots: tuple[int, ...]
    moves: dict[int, tuple[int, ...]]
    distances: dict[int, int]


def parse_region(region_map: str) -> Region:
    """Build the move table and shelter distances for one region."""
    row_stride = region_map.index("\n") + 1
    offsets = (-row_stride, row_stride, -1, 1)
    open_tiles = {tile for tile, symbol in enumerate(region_map) if symbol in ".@S"}
    moves = {
        tile: tuple(
            tile + offset if tile + offset in open_tiles else tile for offset in offsets
        )
        for tile in open_tiles
    }

    # Moves are reversible, so search outwards from all shelters at once.
    queue = [tile for tile in open_tiles if region_map[tile] == "S"]
    distances = dict.fromkeys(queue, 0)
    # The queue grows during iteration, so this visits every reachable tile.
    for tile in queue:
        for neighbour in moves[tile]:
            if neighbour not in distances:
                distances[neighbour] = distances[tile] + 1
                queue.append(neighbour)

    robots = tuple(tile for tile in open_tiles if region_map[tile] == "@")
    return Region(robots, moves, distances)


def parse_regions(text: str) -> list[Region]:
    """Parse the blank-line-separated regions."""
    return [parse_region(block) for block in text.strip().split("\n\n")]


def fewest_instructions(region: Region) -> int:
    """Return the fewest instructions when robots are moved individually."""
    return sum(region.distances[robot] for robot in region.robots)


def fewest_broadcasts(region: Region) -> int:
    """Return the fewest broadcasts that put every robot on a shelter at once.

    Run A* over the joint positions of all robots. The robot furthest from its
    shelter gives a lower bound on the broadcasts remaining, and a broadcast
    changes that bound by at most one. Estimated totals are therefore small
    integers that never decrease, so buckets replace a priority queue.

    Args:
        region: The region to solve.

    Returns:
        The minimum number of broadcast instructions.

    Raises:
        ValueError: If the robots cannot all be sheltered at once.
    """
    moves_from = region.moves.__getitem__
    distance_from = region.distances.__getitem__

    bound = max(map(distance_from, region.robots))
    # Map each estimated total to its pending (positions, bound) states.
    buckets = defaultdict(list, {bound: [(region.robots, bound)]})
    visited = set()
    while buckets:
        estimate = min(buckets)
        # Take the newest state first to follow promising paths to the end.
        pending = buckets[estimate]
        while pending:
            positions, bound = pending.pop()
            if bound == 0:
                return estimate
            if positions in visited:
                continue
            visited.add(positions)
            steps = estimate - bound + 1
            # Regroup each robot's four targets by broadcast direction.
            for successor in zip(*map(moves_from, positions)):
                if successor not in visited:
                    next_bound = max(map(distance_from, successor))
                    buckets[steps + next_bound].append((successor, next_bound))
        del buckets[estimate]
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
