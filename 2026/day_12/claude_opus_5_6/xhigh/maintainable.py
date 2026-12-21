"""Solve Advent of Code 2026 Day 12: Unfathomable Workshop.

The workshop is a hierarchy of square grids: rooms are grids of smaller rooms,
down to mundane rooms, which are grids of single cells. The puzzle's diagrams
only let a path cross a grid through the doors in the middle of its sides, so
all that matters about a grid is the cost of crossing it between those doors.
Each expansion turns the crossing costs of one level into those of the next,
and the full map never has to be built. The middle-door property is checked at
every level rather than assumed.
"""

import re
from heapq import heappop, heappush
from itertools import batched
from pathlib import Path
from typing import NamedTuple

type Grid = list[str]
type Position = tuple[int, int]
# Identify a side by the (row, column) step that leaves a tile through it.
type Side = tuple[int, int]
# Identify a door by a tile and the side by which a path enters that tile.
type Door = tuple[Position, Side]
# Map each entry side of a tile to the cost of leaving by each reachable side.
# A cost includes the step out of the tile, so the costs of consecutive tiles
# add up to the cost of the whole path.
type Crossings = dict[Side, dict[Side, int]]

LEFT: Side = (0, -1)
RIGHT: Side = (0, 1)
TOP: Side = (-1, 0)
BOTTOM: Side = (1, 0)
SIDES = (LEFT, RIGHT, TOP, BOTTOM)

# Treat single cells as the smallest tiles: a floor cell can be left by any
# side in one step, and a wall cell cannot be crossed at all.
CELLS: dict[str, Crossings] = {
    ".": {entry_side: dict.fromkeys(SIDES, 1) for entry_side in SIDES},
    "#": {},
}

START_ROOM = "T"
EXPANSIONS = 8


class Room(NamedTuple):
    """Hold the two diagrams of a room type."""

    recursive: Grid
    mundane: Grid


def parse_rooms(text: str) -> dict[str, Room]:
    """Parse the schematic into room types by name."""
    blocks = re.split(r"\n{2,}", text.strip())
    rooms = {}
    for header, recursive, mundane in batched(blocks, 3, strict=True):
        name = header.split('"')[1]
        rooms[name] = Room(recursive.split(), mundane.split())
    return rooms


def other_side(door: Door) -> Door:
    """Return the same door as seen from the tile on its other side."""
    (row, column), (row_step, column_step) = door
    return (row + row_step, column + column_step), (-row_step, -column_step)


def lowest_costs(tiles: dict[Position, Crossings], start: Door) -> dict[Door, int]:
    """Find the lowest cost of reaching each door, using Dijkstra's algorithm.

    Args:
        tiles: Crossing costs of the tile at each position of a grid.
        start: Door through which the path enters its first tile.

    Returns:
        The cost of each reachable door, including those that lead out of the
        grid.
    """
    costs: dict[Door, int] = {}
    queue = [(0, start)]
    while queue:
        cost, door = heappop(queue)
        if door in costs:
            continue
        costs[door] = cost
        position, entry_side = door
        # Stop at walls and outside the grid, as neither has any exits.
        exits = tiles.get(position, {}).get(entry_side, {})
        for exit_side, crossing_cost in exits.items():
            next_door = other_side((position, exit_side))
            heappush(queue, (cost + crossing_cost, next_door))
    return costs


def check_crossable_doors(tiles: dict[Position, Crossings], allowed: set[Door]) -> None:
    """Check that no path crosses a grid through a door that is not allowed.

    Paths can be walked in either direction, so it is enough to check that
    entering by any other outer door only ever leads back out of that door.

    Args:
        tiles: Crossing costs of the tile at each position of the grid.
        allowed: Outer doors through which paths may cross the grid.

    Raises:
        ValueError: If another outer door connects to a different outer door.
    """
    outer_doors = {
        (position, side)
        for position in tiles
        for side in SIDES
        if other_side((position, side))[0] not in tiles
    }
    for entrance in outer_doors - allowed:
        reachable = {other_side(door) for door in lowest_costs(tiles, entrance)}
        if reachable & (outer_doors - {entrance}):
            raise ValueError("A grid can be crossed away from its middle doors")


def grid_crossings(grid: Grid, tile_types: dict[str, Crossings]) -> Crossings:
    """Combine the crossing costs of a grid's tiles into those of the grid.

    Args:
        grid: Names of the tiles that fill the grid.
        tile_types: Crossing costs of each type of tile by name.

    Returns:
        The costs of crossing the grid between the middles of its sides.

    Raises:
        ValueError: If a path can cross the grid through any other door.
    """
    tiles = {
        (row, column): tile_types[name]
        for row, names in enumerate(grid)
        for column, name in enumerate(names)
    }
    last = len(grid) - 1
    middle = len(grid) // 2
    middle_doors: dict[Side, Door] = {
        LEFT: ((middle, 0), LEFT),
        RIGHT: ((middle, last), RIGHT),
        TOP: ((0, middle), TOP),
        BOTTOM: ((last, middle), BOTTOM),
    }
    check_crossable_doors(tiles, set(middle_doors.values()))

    crossings: Crossings = {}
    for entry_side, entrance in middle_doors.items():
        costs = lowest_costs(tiles, entrance)
        crossings[entry_side] = {
            exit_side: costs[other_side(door)]
            for exit_side, door in middle_doors.items()
            if other_side(door) in costs
        }
    return crossings


def fewest_steps(text: str, expansions: int) -> int:
    """Count the fewest steps across the workshop from left to right.

    Args:
        text: Schematic of the workshop.
        expansions: Number of recursive expansions to perform before deploying
            every room in mundane mode.

    Returns:
        The fewest steps from the leftmost to the rightmost column.

    Raises:
        ValueError: If the rightmost column is unreachable, or if a room can be
            crossed other than through the middles of its sides.
    """
    rooms = parse_rooms(text)
    crossings = {
        name: grid_crossings(room.mundane, CELLS) for name, room in rooms.items()
    }
    # Deploying the starting room recursively adds a level of its own.
    for _ in range(expansions + 1):
        crossings = {
            name: grid_crossings(room.recursive, crossings)
            for name, room in rooms.items()
        }

    exits = crossings[START_ROOM][LEFT]
    if RIGHT not in exits:
        raise ValueError("The receiving department is unreachable")
    # Stop in the rightmost column instead of stepping out of the workshop.
    return exits[RIGHT] - 1


def part_one(text: str) -> int:
    """Return the fewest steps across the workshop after eight expansions."""
    return fewest_steps(text, EXPANSIONS)


def part_two(text: str) -> None:
    """Return None, as Part Two has no puzzle to solve."""


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
