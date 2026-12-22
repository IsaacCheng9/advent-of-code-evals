"""Solve Advent of Code 2026 Day 10: Icy Expanse.

Every robot has a walled-off area to itself, so robots never collide and never
compete for a shelter. Both parts rely on this, and parsing checks it.
"""

from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass
from heapq import heappop, heappush
from math import inf, prod
from pathlib import Path

type Position = tuple[int, int]
# Where one instruction takes a robot from each open tile. A robot facing a
# crystal stays put.
type Move = dict[Position, Position]

DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))


@dataclass(frozen=True, slots=True)
class Region:
    """Describe one group of robots and the area they move in.

    Attributes:
        robots: Starting position of each robot.
        moves: One move per direction.
        shelter_distances: Walking distance to the nearest shelter from each
            tile that can reach one.
    """

    robots: tuple[Position, ...]
    moves: list[Move]
    shelter_distances: dict[Position, int]


def parse_regions(text: str) -> list[Region]:
    """Parse the blank-line-separated regions in the puzzle input."""
    return [parse_region(block) for block in text.strip().split("\n\n")]


def parse_region(block: str) -> Region:
    """Parse one region's map.

    Raises:
        ValueError: If robots share an area, or a robot cannot reach a shelter.
    """
    tiles = {
        (row, col): tile
        for row, line in enumerate(block.splitlines())
        for col, tile in enumerate(line)
        if tile != "#"
    }
    robots = tuple(position for position, tile in tiles.items() if tile == "@")
    shelters = [position for position, tile in tiles.items() if tile == "S"]
    moves = [build_move(set(tiles), direction) for direction in DIRECTIONS]

    for robot in robots:
        reachable = distances_from([robot], moves)
        if any(other in reachable for other in robots if other != robot):
            raise ValueError("Robots must be isolated from each other.")

    shelter_distances = distances_from(shelters, moves)
    if any(robot not in shelter_distances for robot in robots):
        raise ValueError("Every robot must be able to reach a shelter.")
    return Region(robots, moves, shelter_distances)


def build_move(open_tiles: set[Position], direction: tuple[int, int]) -> Move:
    """Map each open tile to where a robot there ends up."""
    row_step, col_step = direction
    move: Move = {}
    for row, col in open_tiles:
        target = (row + row_step, col + col_step)
        move[row, col] = target if target in open_tiles else (row, col)
    return move


def distances_from(
    starts: Iterable[Position], moves: list[Move]
) -> dict[Position, int]:
    """Return each reachable tile's walking distance from its nearest start."""
    distances = dict.fromkeys(starts, 0)
    queue = deque(distances)
    while queue:
        position = queue.popleft()
        for move in moves:
            neighbour = move[position]
            if neighbour not in distances:
                distances[neighbour] = distances[position] + 1
                queue.append(neighbour)
    return distances


def min_individual_instructions(region: Region) -> int:
    """Return the fewest instructions when robots are instructed one by one."""
    return sum(region.shelter_distances[robot] for robot in region.robots)


def min_broadcast_instructions(region: Region) -> int:
    """Return the fewest instructions when every robot obeys each one.

    Run A* over the joint positions of all robots. An instruction moves each
    robot at most one tile, so the furthest robot's distance to its shelter
    never overestimates the instructions remaining. The first fully sheltered
    state to leave the queue is therefore optimal.

    Raises:
        ValueError: If the robots can never all be sheltered at once.
    """

    def remaining_bound(positions: tuple[Position, ...]) -> int:
        return max([region.shelter_distances[position] for position in positions])

    start = region.robots
    bound = remaining_bound(start)
    fewest_sent = {start: 0}
    # Order by estimated total, then by bound to prefer states nearer the end.
    queue = [(bound, bound, start)]
    while queue:
        estimate, bound, positions = heappop(queue)
        if bound == 0:
            return estimate
        sent = estimate - bound
        if sent > fewest_sent[positions]:
            continue  # A shorter sequence has since reached this state.

        for move in region.moves:
            following = tuple([move[position] for position in positions])
            if sent + 1 < fewest_sent.get(following, inf):
                fewest_sent[following] = sent + 1
                next_bound = remaining_bound(following)
                heappush(queue, (sent + 1 + next_bound, next_bound, following))
    raise ValueError("Robots cannot all be sheltered at once.")


def part_one(text: str) -> int:
    """Return the product of each region's fewest individual instructions."""
    return prod(min_individual_instructions(region) for region in parse_regions(text))


def part_two(text: str) -> int:
    """Return the product of each region's fewest broadcast instructions."""
    return prod(min_broadcast_instructions(region) for region in parse_regions(text))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
