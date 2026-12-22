"""Solve Advent of Code 2026 Day 10: Icy Expanse.

Every robot in the puzzle input has a walled-off area to itself, holding
exactly one shelter. Robots therefore never collide or compete for a shelter.
"""

from collections import Counter, defaultdict
from math import prod
from pathlib import Path


def parse_regions(text: str) -> list[str]:
    """Split the puzzle input into one newline-separated grid per region."""
    return text.strip().split("\n\n")


def find_tiles(region: str, tile: str) -> list[int]:
    """Return the string index of every matching tile."""
    return [position for position, char in enumerate(region) if char == tile]


def direction_offsets(region: str) -> tuple[int, int, int, int]:
    """Return the string index offsets for moving up, down, left, and right."""
    stride = region.index("\n") + 1
    return -stride, stride, -1, 1


def distances_from(region: str, start: int) -> dict[int, int]:
    """Return the walking distance from the start to each reachable tile."""
    offsets = direction_offsets(region)
    distances = {start: 0}
    queue = [start]
    for position in queue:
        for offset in offsets:
            # Regions are fully walled, so neighbours never leave the grid.
            neighbour = position + offset
            if region[neighbour] != "#" and neighbour not in distances:
                distances[neighbour] = distances[position] + 1
                queue.append(neighbour)
    return distances


def shelter_distances(region: str) -> dict[int, int]:
    """Return the walking distance from each tile to its area's shelter.

    Raises:
        ValueError: If a shelter's area does not hold exactly one robot and one
            shelter.
    """
    distances: dict[int, int] = {}
    for shelter in find_tiles(region, "S"):
        area = distances_from(region, shelter)
        contents = Counter(region[position] for position in area)
        if contents["@"] != 1 or contents["S"] != 1:
            raise ValueError("Each area must hold one robot and one shelter.")
        distances |= area
    return distances


def min_instructions(region: str) -> int:
    """Return the fewest single-robot instructions that shelter every robot."""
    distances = shelter_distances(region)
    return sum(distances[robot] for robot in find_tiles(region, "@"))


def min_broadcasts(region: str) -> int:
    """Return the fewest broadcasts that shelter every robot at once.

    Run A* over the joint positions of all robots. A broadcast moves each robot
    at most one tile, so the largest distance from any robot to its shelter
    never overestimates the broadcasts remaining, and changes by at most one
    per broadcast. The first visit to a state is therefore along a shortest
    path.

    Raises:
        ValueError: If the robots can never all be sheltered at once.
    """
    distances = shelter_distances(region)

    # Number tiles by distance, so the highest-numbered robot is the farthest.
    tiles = sorted(distances, key=distances.__getitem__)
    tile_ids = {position: tile_id for tile_id, position in enumerate(tiles)}
    tile_distances = [distances[position] for position in tiles]

    # List where each direction leads from each tile. Walls have no tile ID, so
    # a blocked robot falls back to the tile it is already on.
    offsets = direction_offsets(region)
    moves = [
        tuple([tile_ids.get(position + offset, tile_id) for offset in offsets])
        for tile_id, position in enumerate(tiles)
    ]

    start = tuple([tile_ids[robot] for robot in find_tiles(region, "@")])
    estimate = tile_distances[max(start)]
    # Estimates are small integers that never decrease along a path, so buckets
    # of states keyed by estimated total broadcasts replace a priority queue.
    buckets = defaultdict(list, {estimate: [start]})
    visited: set[tuple[int, ...]] = set()
    while buckets:
        bucket = buckets.pop(estimate, [])
        while bucket:
            state = bucket.pop()
            if state in visited:
                continue
            visited.add(state)

            remaining = tile_distances[max(state)]
            if remaining == 0:
                return estimate
            next_cost = estimate - remaining + 1
            # Transpose each robot's four moves into four joint states.
            for next_state in zip(*[moves[tile_id] for tile_id in state]):
                if next_state in visited:
                    continue
                next_estimate = next_cost + tile_distances[max(next_state)]
                if next_estimate == estimate:
                    bucket.append(next_state)
                else:
                    buckets[next_estimate].append(next_state)
        estimate += 1
    raise ValueError("Robots cannot all be sheltered at once.")


def part_one(text: str) -> int:
    """Return the product of the fewest instructions for each region."""
    return prod(min_instructions(region) for region in parse_regions(text))


def part_two(text: str) -> int:
    """Return the product of the fewest broadcasts for each region."""
    return prod(min_broadcasts(region) for region in parse_regions(text))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
