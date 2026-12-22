"""Solve Advent of Code 2026 Day 10: Icy Expanse.

Crystals wall each robot into an area of its own, so robots can never block
each other or compete for a shelter. Both parts rely on this, and parsing
rejects any region where it does not hold.
"""

import heapq
import math
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path

type Position = tuple[int, int]

DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))


@dataclass(frozen=True)
class Robot:
    """Describe a robot and the area it can reach.

    Attributes:
        start: The robot's starting position.
        moves: The position reached from each position by moving in each of
            DIRECTIONS, which is the same position when the way is blocked.
        shelter_distances: The fewest moves from each position to a shelter.
    """

    start: Position
    moves: dict[Position, tuple[Position, ...]]
    shelter_distances: dict[Position, int]


def parse_regions(text: str) -> list[list[Robot]]:
    """Return the robots in each region of the puzzle input."""
    return [parse_robots(region) for region in text.strip().split("\n\n")]


def parse_robots(region: str) -> list[Robot]:
    """Return the robots in a region.

    Args:
        region: The map of a single region.

    Returns:
        Every robot in the region, along with the area it can reach.

    Raises:
        ValueError: If a robot can reach another robot or has no shelter.
    """
    tiles = {
        (row, col): tile
        for row, line in enumerate(region.splitlines())
        for col, tile in enumerate(line)
        if tile != "#"
    }
    return [build_robot(tiles, start) for start, tile in tiles.items() if tile == "@"]


def build_robot(tiles: dict[Position, str], start: Position) -> Robot:
    """Explore the area around a robot's starting position.

    Args:
        tiles: The region's tiles by position, excluding crystals.
        start: The robot's starting position.

    Returns:
        The robot, along with the area it can reach.

    Raises:
        ValueError: If the robot can reach another robot or has no shelter.
    """
    moves: dict[Position, tuple[Position, ...]] = {}
    unexplored = [start]
    while unexplored:
        position = unexplored.pop()
        if position not in moves:
            moves[position] = moves_from(tiles, position)
            unexplored.extend(moves[position])

    if any(tiles[position] == "@" for position in moves if position != start):
        raise ValueError(f"Robot at {start} can reach another robot.")
    shelters = [position for position in moves if tiles[position] == "S"]
    if not shelters:
        raise ValueError(f"Robot at {start} cannot reach a shelter.")
    return Robot(start, moves, distances_to_nearest(shelters, moves))


def moves_from(tiles: dict[Position, str], position: Position) -> tuple[Position, ...]:
    """Return where a robot ends up after moving in each of DIRECTIONS."""
    row, col = position
    targets = ((row + d_row, col + d_col) for d_row, d_col in DIRECTIONS)
    return tuple(target if target in tiles else position for target in targets)


def distances_to_nearest(
    targets: list[Position], moves: dict[Position, tuple[Position, ...]]
) -> dict[Position, int]:
    """Return the fewest moves from each position to its nearest target.

    Every move can be reversed, so a single breadth-first search outwards from
    all the targets finds the distance from every position.
    """
    distances = dict.fromkeys(targets, 0)
    queue = deque(targets)
    while queue:
        position = queue.popleft()
        for neighbour in moves[position]:
            if neighbour not in distances:
                distances[neighbour] = distances[position] + 1
                queue.append(neighbour)
    return distances


def fewest_instructions(robots: list[Robot]) -> int:
    """Return the fewest individual instructions that shelter every robot."""
    return sum(robot.shelter_distances[robot.start] for robot in robots)


def fewest_broadcasts(robots: list[Robot]) -> int:
    """Return the fewest broadcasts that shelter every robot at once.

    Run A* over the joint positions of the robots. A broadcast moves each robot
    at most one step, so the robot furthest from a shelter gives a lower bound
    on the broadcasts remaining. The bound is zero only once every robot is
    sheltered.

    Args:
        robots: The robots in a single region.

    Returns:
        The minimum number of broadcast instructions.

    Raises:
        ValueError: If the robots cannot all be sheltered at once.
    """

    def min_remaining(positions: tuple[Position, ...]) -> int:
        return max(
            robot.shelter_distances[position]
            for robot, position in zip(robots, positions)
        )

    start = tuple(robot.start for robot in robots)
    # Order by the estimated total, breaking ties in favour of fewer remaining
    # broadcasts so that the search heads straight for a solution.
    remaining = min_remaining(start)
    heap = [(remaining, remaining, start)]
    visited = set()
    while heap:
        total, remaining, positions = heapq.heappop(heap)
        if remaining == 0:
            return total
        if positions in visited:
            continue
        visited.add(positions)

        sent = total - remaining + 1
        # Look up each robot's possible moves, then regroup them by direction.
        robot_moves = (
            robot.moves[position] for robot, position in zip(robots, positions)
        )
        for successor in zip(*robot_moves):
            if successor not in visited:
                remaining = min_remaining(successor)
                heapq.heappush(heap, (sent + remaining, remaining, successor))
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
