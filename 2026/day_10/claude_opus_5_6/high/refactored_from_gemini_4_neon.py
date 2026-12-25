"""Advent of Code 2026 Day 10: Icy Expanse.

Rely on two properties of the puzzle input: every region is enclosed by
crystals, and every robot is alone in its own walled-off area.
"""

import math
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple


class Region(NamedTuple):
    """Graph of the cells that can reach a shelter.

    Cells are numbered in breadth-first order from the shelters, so a higher
    number never means a shorter distance.

    Attributes:
        robots: Starting cell of each robot.
        distances: Moves from each cell to its nearest shelter.
        moves: Cell reached from each cell by going up, down, left, and right,
            which is the cell itself when a crystal is in the way.
    """

    robots: tuple[int, ...]
    distances: list[int]
    moves: list[tuple[int, ...]]


def _parse_region(grid: str) -> Region:
    """Flood outwards from a region's shelters to number its cells."""
    width = grid.index("\n") + 1
    steps = (-width, width, -1, 1)

    positions = [pos for pos, tile in enumerate(grid) if tile == "S"]
    cells = {pos: cell for cell, pos in enumerate(positions)}
    distances = [0] * len(positions)

    # Extend the list while iterating over it, so it doubles as the queue.
    for cell, pos in enumerate(positions):
        for step in steps:
            neighbour = pos + step
            if grid[neighbour] in ".@S" and neighbour not in cells:
                cells[neighbour] = len(positions)
                positions.append(neighbour)
                distances.append(distances[cell] + 1)

    return Region(
        robots=tuple(cells[pos] for pos, tile in enumerate(grid) if tile == "@"),
        distances=distances,
        moves=[
            tuple(cells.get(pos + step, cell) for step in steps)
            for cell, pos in enumerate(positions)
        ],
    )


def _parse(text: str) -> list[Region]:
    """Parse the blank-line-separated regions."""
    return [_parse_region(grid) for grid in text.strip().split("\n\n")]


def _fewest_broadcasts(region: Region) -> int:
    """Find the fewest broadcasts that put every robot in a shelter at once.

    Run A* over the joint robot positions, using the distance of the robot
    furthest from a shelter as the lower bound on the remaining broadcasts.

    Args:
        region: Region to solve.

    Returns:
        The minimum number of broadcast instructions.

    Raises:
        ValueError: If no sequence of broadcasts shelters every robot.
    """
    robots, distances, moves = region

    # Group states by estimated total (broadcasts sent + lower bound). One
    # broadcast changes the bound by at most one, so estimates never decrease
    # along a path and the first visit to a state is optimal.
    pending = defaultdict(list)
    pending[distances[max(robots)]].append(robots)
    visited: set[tuple[int, ...]] = set()

    while pending:
        estimate = min(pending)
        states = pending[estimate]
        while states:
            state = states.pop()
            if state in visited:
                continue
            visited.add(state)

            # The highest-numbered cell is always the furthest from a shelter.
            remaining = distances[max(state)]
            if remaining == 0:
                return estimate

            sent = estimate - remaining + 1
            # Transpose per-robot moves into one joint state per direction.
            for next_state in zip(*[moves[cell] for cell in state]):
                if next_state not in visited:
                    next_estimate = sent + distances[max(next_state)]
                    pending[next_estimate].append(next_state)
        del pending[estimate]

    raise ValueError("No broadcast sequence shelters every robot")


def part_one(text: str) -> int:
    """Multiply each region's fewest individually addressed instructions.

    Robots never share an area, so each one independently takes the shortest
    path to its nearest shelter.
    """
    return math.prod(
        sum(region.distances[robot] for robot in region.robots)
        for region in _parse(text)
    )


def part_two(text: str) -> int:
    """Multiply each region's fewest broadcast instructions."""
    return math.prod(_fewest_broadcasts(region) for region in _parse(text))


if __name__ == "__main__":
    puzzle_input = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = puzzle_input.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
