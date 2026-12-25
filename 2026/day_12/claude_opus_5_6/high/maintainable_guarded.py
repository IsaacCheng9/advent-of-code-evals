"""Solve Advent of Code 2026 Day 12: Unfathomable Workshop.

The expanded map is far too large to build, so summarise each room by the steps
between its doors. Laying those summaries out in a room's recursive template
gives the summary of that room one expansion deeper.
"""

from collections import deque
from collections.abc import Callable, Iterator
from functools import partial
from heapq import heappop, heappush
from math import inf
from pathlib import Path
from typing import NamedTuple

type Cell = tuple[int, int]
# A door is a side of a square block plus its offset along that side.
type Door = tuple[str, int]
# Map each useful door to the steps needed to reach every other useful door.
type Distances = dict[Door, dict[Door, int]]
# A door of one inner block, located by the block's cell in the template.
type InnerDoor = tuple[Cell, Door]

SIDES = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}
OPPOSITE = {"U": "D", "D": "U", "L": "R", "R": "L"}
EXPANSIONS = 8


class Room(NamedTuple):
    """Hold the two square diagrams of a room type."""

    template: list[str]
    layout: list[str]


def parse_rooms(text: str) -> dict[str, Room]:
    """Return the recursive template and mundane layout of each room name."""
    rooms = {}
    for section in text.split("Room ")[1:]:
        header, *rows = section.split()
        size = len(rows) // 2
        rooms[header[1]] = Room(template=rows[:size], layout=rows[size:])
    return rooms


def edge_cells(size: int) -> Iterator[tuple[Door, Cell]]:
    """Yield each side and position of a square grid with the cell there."""
    last = size - 1
    for position in range(size):
        yield ("U", position), (0, position)
        yield ("D", position), (last, position)
        yield ("L", position), (position, 0)
        yield ("R", position), (position, last)


def measure_doors[Place](
    doors: dict[Door, Place], steps_from: Callable[[Place], dict[Place, int]]
) -> Distances:
    """Measure the steps between doors, dropping doors that lead nowhere.

    Args:
        doors: Place in the search space where each door is found.
        steps_from: Search returning the steps to every place it can reach.

    Returns:
        Distances between the doors that connect to at least one other door.
    """
    distances: Distances = {}
    for door, start in doors.items():
        steps = steps_from(start)
        reachable = {
            other: steps[place]
            for other, place in doors.items()
            if other != door and place in steps
        }
        if reachable:
            distances[door] = reachable
    return distances


def mundane_distances(layout: list[str]) -> Distances:
    """Measure the steps between the doors of a room in mundane mode."""
    open_cells = {
        (row, col)
        for row, line in enumerate(layout)
        for col, char in enumerate(line)
        if char == "."
    }
    doors = {door: cell for door, cell in edge_cells(len(layout)) if cell in open_cells}
    return measure_doors(doors, partial(walk_cells, open_cells))


def walk_cells(open_cells: set[Cell], start: Cell) -> dict[Cell, int]:
    """Return the fewest steps from the start to each reachable cell."""
    steps = {start: 0}
    queue = deque([start])
    while queue:
        row, col = current = queue.popleft()
        for d_row, d_col in SIDES.values():
            cell = (row + d_row, col + d_col)
            if cell in open_cells and cell not in steps:
                steps[cell] = steps[current] + 1
                queue.append(cell)
    return steps


def recursive_distances(
    template: list[str], inner: dict[str, Distances], inner_width: int
) -> Distances:
    """Measure the steps between the doors of a room in recursive mode.

    Args:
        template: Grid of room names that make up the block.
        inner: Door distances of each room's block one level down.
        inner_width: Width of the inner blocks in cells.

    Returns:
        Distances between the doors that connect to at least one other door.
    """
    blocks = {
        (row, col): inner[name]
        for row, names in enumerate(template)
        for col, name in enumerate(names)
    }
    doors = {
        (side, position * inner_width + offset): (cell, (side, offset))
        for (side, position), cell in edge_cells(len(template))
        for inner_side, offset in blocks[cell]
        if inner_side == side
    }
    return measure_doors(doors, partial(walk_blocks, blocks))


def walk_blocks(
    blocks: dict[Cell, Distances], start: InnerDoor
) -> dict[InnerDoor, int]:
    """Return the fewest steps from the start to each reachable inner door.

    Run Dijkstra from door to door, crossing a whole inner block at a time.
    Record a shared doorway only from the side of the block being entered.
    """
    best = {start: 0}
    queue = [(0, start)]
    while queue:
        steps, current = heappop(queue)
        if steps > best[current]:
            continue
        cell, door = current
        row, col = cell
        for exit_door, cost in blocks[cell][door].items():
            side, offset = exit_door
            d_row, d_col = SIDES[side]
            next_cell = (row + d_row, col + d_col)
            if next_cell in blocks:
                # Step across the shared wall if the neighbour's matching door
                # leads anywhere.
                entry = (OPPOSITE[side], offset)
                if entry not in blocks[next_cell]:
                    continue
                reached = (next_cell, entry)
                total = steps + cost + 1
            else:
                # Stop at a door on the outside of the enclosing block.
                reached = (cell, exit_door)
                total = steps + cost
            if total < best.get(reached, inf):
                best[reached] = total
                heappush(queue, (total, reached))
    return best


def fewest_steps(text: str, expansions: int) -> int:
    """Return the fewest steps across room T after recursive expansions."""
    rooms = parse_rooms(text)
    distances = {name: mundane_distances(room.layout) for name, room in rooms.items()}
    width = len(rooms["T"].layout)

    # Each pass wraps every room in one more level of its recursive template.
    # The starting map is itself one template deep, hence the extra pass.
    for _ in range(expansions + 1):
        distances = {
            name: recursive_distances(room.template, distances, width)
            for name, room in rooms.items()
        }
        width *= len(rooms["T"].template)

    return min(
        steps
        for (start_side, _), reachable in distances["T"].items()
        for (end_side, _), steps in reachable.items()
        if start_side == "L" and end_side == "R"
    )


def part_one(text: str) -> int | str:
    """Return the fewest steps across the workshop after eight expansions."""
    return fewest_steps(text, EXPANSIONS)


def part_two(text: str) -> int | str | None:
    """Return None, as Day 12 has no second puzzle to solve."""
    return None


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
