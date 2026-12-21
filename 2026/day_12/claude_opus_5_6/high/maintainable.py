"""Solve Advent of Code 2026 Day 12: Unfathomable Workshop.

The fully expanded map is far too large to build, so summarise each room by the
fewest steps between its doors. A room expanded once more is a small grid of
already summarised rooms, so its own summary follows from theirs.
"""

from collections.abc import Callable, Iterable, Iterator
from heapq import heappop, heappush
from pathlib import Path
from typing import NamedTuple

STARTING_ROOM = "T"
EXPANSIONS = 8

# Map each side of a square to the (row, column) step that leaves through it.
SIDE_STEPS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}
OPPOSITE_SIDE = {"U": "D", "D": "U", "L": "R", "R": "L"}


class Room(NamedTuple):
    """Hold the two diagrams that describe a room type."""

    recursive: list[str]
    mundane: list[str]


class Door(NamedTuple):
    """Locate an opening by its side and its cell offset along that side."""

    side: str
    offset: int


class PlacedDoor(NamedTuple):
    """Locate a door of the room at a given position in a template."""

    row: int
    col: int
    door: Door


# Map each door to the fewest steps to every other door it connects to. Leave
# out doors that lead nowhere, which keeps expanded rooms small.
type DoorDistances = dict[Door, dict[Door, int]]


def parse_rooms(text: str) -> dict[str, Room]:
    """Return the room types in the schematic, keyed by name."""
    rooms = {}
    for section in text.split("Room ")[1:]:
        header, *rows = section.split()
        name = header.strip('":')
        size = len(rows) // 2
        rooms[name] = Room(recursive=rows[:size], mundane=rows[size:])
    return rooms


def shortest_steps[Node: tuple](
    start: Node, neighbours: Callable[[Node], Iterable[tuple[Node, int]]]
) -> dict[Node, int]:
    """Return the fewest steps to each reachable node using Dijkstra.

    Args:
        start: Node to measure from.
        neighbours: Function that yields each adjacent node and its step cost.
    """
    best = {start: 0}
    queue = [(0, start)]
    while queue:
        steps, node = heappop(queue)
        if steps > best[node]:
            continue
        for neighbour, cost in neighbours(node):
            total = steps + cost
            if neighbour not in best or total < best[neighbour]:
                best[neighbour] = total
                heappush(queue, (total, neighbour))
    return best


def measure_doors[Node: tuple](
    doors: dict[Door, Node],
    neighbours: Callable[[Node], Iterable[tuple[Node, int]]],
) -> DoorDistances:
    """Return the distances between connected doors.

    Args:
        doors: Search node at which each door is located.
        neighbours: Function that yields each adjacent node and its step cost.
    """
    distances = {}
    for start_door, start in doors.items():
        steps = shortest_steps(start, neighbours)
        reachable = {
            door: steps[node]
            for door, node in doors.items()
            if door != start_door and node in steps
        }
        if reachable:
            distances[start_door] = reachable
    return distances


def measure_mundane_room(diagram: list[str]) -> DoorDistances:
    """Return the door distances of a room deployed in mundane mode."""
    size = len(diagram)
    last = size - 1
    empty_cells = {
        (row, col)
        for row, line in enumerate(diagram)
        for col, char in enumerate(line)
        if char == "."
    }

    doors = {}
    for offset in range(size):
        border_cells = {
            "U": (0, offset),
            "D": (last, offset),
            "L": (offset, 0),
            "R": (offset, last),
        }
        for side, cell in border_cells.items():
            if cell in empty_cells:
                doors[Door(side, offset)] = cell

    def neighbours(cell: tuple[int, int]) -> Iterator[tuple[tuple[int, int], int]]:
        row, col = cell
        for row_step, col_step in SIDE_STEPS.values():
            neighbour = (row + row_step, col + col_step)
            if neighbour in empty_cells:
                yield neighbour, 1

    return measure_doors(doors, neighbours)


def measure_recursive_room(
    template: list[str], room_distances: dict[str, DoorDistances], room_width: int
) -> DoorDistances:
    """Return the door distances of a template filled with measured rooms.

    Search over the doors of the inner rooms rather than individual cells, so
    the cost does not depend on how many cells those rooms contain.

    Args:
        template: Grid of room names to fill in.
        room_distances: Door distances of each room type used as a filling.
        room_width: Width of each filling in cells.
    """
    positions = {
        (row, col): name
        for row, line in enumerate(template)
        for col, name in enumerate(line)
    }

    outer_doors = {}
    for (row, col), name in positions.items():
        for door in room_distances[name]:
            row_step, col_step = SIDE_STEPS[door.side]
            if (row + row_step, col + col_step) not in positions:
                rooms_before = col if door.side in "UD" else row
                offset = rooms_before * room_width + door.offset
                outer_doors[Door(door.side, offset)] = PlacedDoor(row, col, door)

    def neighbours(placed: PlacedDoor) -> Iterator[tuple[PlacedDoor, int]]:
        row, col, door = placed

        # Walk through the current room to one of its other doors.
        for exit_door, steps in room_distances[positions[row, col]][door].items():
            yield PlacedDoor(row, col, exit_door), steps

        # Step through this door into the adjacent room, if there is one and
        # its matching door leads anywhere.
        row_step, col_step = SIDE_STEPS[door.side]
        next_row, next_col = row + row_step, col + col_step
        entry_door = Door(OPPOSITE_SIDE[door.side], door.offset)
        next_name = positions.get((next_row, next_col))
        if next_name is not None and entry_door in room_distances[next_name]:
            yield PlacedDoor(next_row, next_col, entry_door), 1

    return measure_doors(outer_doors, neighbours)


def fewest_steps(text: str, expansions: int) -> int:
    """Return the fewest steps across the workshop, from left to right.

    Args:
        text: Schematic of the room types.
        expansions: Number of recursive expansions to apply to the starting
            room's template before deploying every room in mundane mode.
    """
    rooms = parse_rooms(text)
    distances = {
        name: measure_mundane_room(room.mundane) for name, room in rooms.items()
    }
    width = len(rooms[STARTING_ROOM].mundane)

    # Work from the innermost rooms outwards, wrapping every room in one more
    # template per pass. The unexpanded map is already one template deep, so it
    # needs a pass of its own.
    for _ in range(expansions + 1):
        distances = {
            name: measure_recursive_room(room.recursive, distances, width)
            for name, room in rooms.items()
        }
        width *= len(rooms[STARTING_ROOM].recursive)

    return min(
        steps
        for start, reachable in distances[STARTING_ROOM].items()
        for end, steps in reachable.items()
        if start.side == "L" and end.side == "R"
    )


def part_one(text: str) -> int:
    """Return the fewest steps across the workshop after eight expansions."""
    return fewest_steps(text, EXPANSIONS)


def part_two(text: str) -> None:
    """Return None because Part Two has no puzzle to solve."""


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
