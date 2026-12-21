"""Solve Advent of Code 2026 Day 12: Unfathomable Workshop.

The expanded map is far too large to build, but a block of any size only
matters through the doors on its boundary. Measure the routes between the
doors of each mundane room, then repeatedly combine those into the routes for
blocks one recursion level larger.
"""

from collections import deque
from heapq import heappop, heappush
from pathlib import Path
from typing import NamedTuple

type Grid = list[str]
# A direction of travel through a door, plus the door's offset along its wall.
# Leaving a block and entering its neighbour are therefore the same crossing.
type Crossing = tuple[str, int]
# Steps from the first cell inside a block to the first cell beyond it, keyed
# by the crossing that enters the block and then the crossing that leaves it.
type Routes = dict[Crossing, dict[Crossing, int]]

MOVES = {"^": (-1, 0), "v": (1, 0), "<": (0, -1), ">": (0, 1)}
REVERSE = {"^": "v", "v": "^", "<": ">", ">": "<"}
START_ROOM = "T"
EXPANSIONS = 8


class Room(NamedTuple):
    """Hold the two diagrams that describe a type of room."""

    recursive: Grid
    mundane: Grid


def parse_rooms(text: str) -> dict[str, Room]:
    """Return each room's diagrams, keyed by its single-character name."""
    rooms = {}
    for section in text.split("Room ")[1:]:
        header, *rows = section.split()
        size = len(rows) // 2
        rooms[header[1]] = Room(rows[:size], rows[size:])
    return rooms


def entry_cell(heading: str, position: int, size: int) -> tuple[int, int]:
    """Return the first cell reached when entering a square grid."""
    match heading:
        case "^":
            return size - 1, position
        case "v":
            return 0, position
        case "<":
            return position, size - 1
        case _:
            return position, 0


def mundane_routes(grid: Grid) -> Routes:
    """Measure the routes through a room deployed in mundane mode."""
    size = len(grid)
    entries = {}
    for heading in MOVES:
        for offset in range(size):
            row, col = entry_cell(heading, offset, size)
            if grid[row][col] == ".":
                entries[heading, offset] = row, col

    routes: Routes = {}
    for entry, start in entries.items():
        steps = steps_from(grid, start)
        # Leaving through a door reverses the heading used to enter by it, and
        # takes one more step than reaching the cell just inside it.
        exits = {
            (REVERSE[heading], offset): steps[cell] + 1
            for (heading, offset), cell in entries.items()
            if (heading, offset) != entry and cell in steps
        }
        if exits:
            routes[entry] = exits
    return routes


def steps_from(grid: Grid, start: tuple[int, int]) -> dict[tuple[int, int], int]:
    """Return the fewest steps from the start to each reachable empty cell."""
    size = len(grid)
    steps = {start: 0}
    queue = deque([start])
    while queue:
        row, col = queue.popleft()
        for d_row, d_col in MOVES.values():
            cell = next_row, next_col = row + d_row, col + d_col
            if (
                0 <= next_row < size
                and 0 <= next_col < size
                and grid[next_row][next_col] == "."
                and cell not in steps
            ):
                steps[cell] = steps[row, col] + 1
                queue.append(cell)
    return steps


def recursive_routes(
    template: Grid, inner_routes: dict[str, Routes], inner_width: int
) -> Routes:
    """Measure the routes through a room deployed in recursive mode.

    Args:
        template: Grid of room names that fill the room.
        inner_routes: Routes through the block that each room name stands for.
        inner_width: Width of those blocks in cells.

    Returns:
        Routes through the whole room, omitting entries that lead nowhere.
    """
    size = len(template)
    blocks = [[inner_routes[name] for name in row] for row in template]
    routes: Routes = {}
    for heading in MOVES:
        for position in range(size):
            row, col = entry_cell(heading, position, size)
            for crossing in blocks[row][col]:
                if crossing[0] != heading:
                    continue
                entry = heading, position * inner_width + crossing[1]
                exits = find_exits(blocks, (row, col, crossing), inner_width)
                # Looping back out of the entry door is not a useful route.
                exits.pop((REVERSE[heading], entry[1]), None)
                if exits:
                    routes[entry] = exits
    return routes


def find_exits(
    blocks: list[list[Routes]],
    start: tuple[int, int, Crossing],
    inner_width: int,
) -> dict[Crossing, int]:
    """Run Dijkstra from one entry to every crossing that leaves the grid.

    Args:
        blocks: Routes through the block at each position in the grid.
        start: Row and column of the first block, and the crossing into it.
        inner_width: Width of each block in cells.

    Returns:
        Fewest steps to each crossing out of the grid.
    """
    size = len(blocks)
    exits: dict[Crossing, int] = {}
    best = {start: 0}
    queue = [(0, start)]
    while queue:
        steps, state = heappop(queue)
        if steps > best[state]:
            continue
        row, col, entry = state
        for crossing, cost in blocks[row][col][entry].items():
            heading, offset = crossing
            d_row, d_col = MOVES[heading]
            next_row, next_col = row + d_row, col + d_col
            total = steps + cost
            if not (0 <= next_row < size and 0 <= next_col < size):
                position = row if d_row == 0 else col
                outer = heading, position * inner_width + offset
                exits[outer] = min(total, exits.get(outer, total))
            elif crossing in blocks[next_row][next_col]:
                next_state = next_row, next_col, crossing
                if next_state not in best or total < best[next_state]:
                    best[next_state] = total
                    heappush(queue, (total, next_state))
    return exits


def fewest_steps(text: str, expansions: int) -> int:
    """Return the fewest steps across the workshop, from left to right."""
    rooms = parse_rooms(text)
    start_room = rooms[START_ROOM]
    size = len(start_room.recursive)
    width = len(start_room.mundane)
    routes = {name: mundane_routes(room.mundane) for name, room in rooms.items()}
    for _ in range(expansions):
        routes = {
            name: recursive_routes(room.recursive, routes, width)
            for name, room in rooms.items()
        }
        width *= size

    workshop = recursive_routes(start_room.recursive, routes, width)
    # Routes include the step out of the workshop, which is not needed here.
    return (
        min(
            steps
            for (entry_heading, _), exits in workshop.items()
            for (exit_heading, _), steps in exits.items()
            if entry_heading == exit_heading == ">"
        )
        - 1
    )


def part_one(text: str) -> int | str:
    """Return the fewest steps across the workshop after eight expansions."""
    return fewest_steps(text, EXPANSIONS)


def part_two(text: str) -> int | str | None:
    """Return None because Part 2 has no puzzle to solve."""
    return None


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
