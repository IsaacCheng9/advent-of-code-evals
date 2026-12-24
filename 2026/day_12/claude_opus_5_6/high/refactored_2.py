"""Solve Advent of Code 2026 Day 12: Unfathomable Workshop.

The final map is far too large to build, but each room only matters for the
steps needed to cross it from one doorway to another. Every expansion follows
the same routes through a room's template, so find those routes once and then
update only their costs at each level.
"""

from collections import defaultdict
from math import inf
from pathlib import Path

# A crossing is a room name, the side it is entered by, and the side it is left
# by. A route is the sequence of crossings that leads through a template.
type Crossing = tuple[str, int, int]
type Route = list[Crossing]

EXPANSIONS = 8

# Number the sides clockwise so that opposite sides differ by two.
UP, RIGHT, DOWN, LEFT = SIDES = range(4)
OFFSETS = ((-1, 0), (0, 1), (1, 0), (0, -1))


def parse_rooms(text: str) -> dict[str, tuple[list[str], list[str]]]:
    """Return the recursive and mundane diagrams for each room name."""
    rooms = {}
    for section in text.split("Room ")[1:]:
        header, *rows = section.split()
        size = len(rows) // 2
        rooms[header[1]] = (rows[:size], rows[size:])
    return rooms


def middle_positions(size: int) -> tuple[tuple[int, int], ...]:
    """Return the middle position on each side of a square, in side order."""
    middle, last = size // 2, size - 1
    return (0, middle), (middle, last), (last, middle), (middle, 0)


def measure_mundane_room(name: str, grid: list[str]) -> dict[Crossing, int]:
    """Return the fewest steps for each possible crossing of a mundane room.

    Hold the grid in one integer with a bit per cell, so that shifting it moves
    the whole search frontier by one step. A blank column after each row stops
    the frontier from wrapping around.
    """
    stride = len(grid) + 1
    open_cells = sum(
        1 << (row * stride + col)
        for row, cells in enumerate(grid)
        for col, cell in enumerate(cells)
        if cell == "."
    )
    doors = [1 << (row * stride + col) for row, col in middle_positions(len(grid))]

    costs = {}
    for entry in SIDES:
        frontier = doors[entry]
        unvisited = open_cells
        steps = 0
        while frontier:
            for side in SIDES:
                if frontier & doors[side] and side != entry:
                    costs[name, entry, side] = steps
            unvisited &= ~frontier
            frontier = unvisited & (
                frontier << 1 | frontier >> 1 | frontier << stride | frontier >> stride
            )
            steps += 1
    return costs


def find_routes(
    template: list[str], exits: dict[tuple[str, int], list[int]], entry: int
) -> dict[int, list[Route]]:
    """Find every route through a template from the middle of one side.

    Args:
        template: Grid of room names that make up the expanded room.
        exits: Sides reachable from each room name and entry side.
        entry: Side by which the expanded room is entered.

    Returns:
        Routes that never repeat a doorway, grouped by the side they leave by.

    Raises:
        ValueError: If a route leaves away from the middle of a side.
    """
    size = len(template)
    middles = middle_positions(size)
    routes = defaultdict(list)
    path: dict[tuple[int, int, int], Crossing] = {}

    def walk(row: int, col: int, side: int) -> None:
        doorway = (row, col, side)
        if doorway in path:
            return
        name = template[row][col]
        for exit_side in exits.get((name, side), ()):
            path[doorway] = (name, side, exit_side)
            row_offset, col_offset = OFFSETS[exit_side]
            next_row, next_col = row + row_offset, col + col_offset
            if 0 <= next_row < size and 0 <= next_col < size:
                walk(next_row, next_col, (exit_side + 2) % 4)
            elif (row, col) == middles[exit_side]:
                routes[exit_side].append(list(path.values()))
            else:
                raise ValueError("Expected routes to leave by the middle of a side")
        path.pop(doorway, None)

    walk(*middles[entry], entry)
    return routes


def fewest_steps(text: str, expansions: int) -> int:
    """Return the fewest steps across room T after recursive expansions.

    Rely on every usable doorway being in the middle of its side, which holds
    for the puzzle input and the example at every level of expansion.
    """
    rooms = parse_rooms(text)
    costs: dict[Crossing, float] = {}
    for name, (_, mundane) in rooms.items():
        costs |= measure_mundane_room(name, mundane)

    exits = defaultdict(list)
    for name, entry, exit_side in costs:
        exits[name, entry].append(exit_side)
    routes = {
        (name, entry, exit_side): found
        for name, (template, _) in rooms.items()
        for entry in SIDES
        for exit_side, found in find_routes(template, exits, entry).items()
    }

    # The starting map is itself one template deep, hence the extra pass. Add
    # one step for each wall between consecutive rooms, and treat crossings
    # that are blocked at the level below as infinitely long.
    for _ in range(expansions + 1):
        costs = {
            crossing: min(
                sum(costs.get(inner, inf) for inner in route) + len(route) - 1
                for route in found
            )
            for crossing, found in routes.items()
        }
    return costs["T", LEFT, RIGHT]


def part_one(text: str) -> int:
    """Return the fewest steps across the workshop after eight expansions."""
    return fewest_steps(text, EXPANSIONS)


def part_two(text: str) -> None:
    """Return None because the final day has no second puzzle."""


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
