"""Solve Advent of Code 2026 Day 12: Unfathomable Workshop.

Every mundane room has one door in the middle of each side, so for routing it
is fully described by its door-to-door step counts. The puzzle's templates are
built so that a recursively deployed room behaves the same way: the only
boundary doors that connect to one another are the middle ones. Each recursive
expansion therefore just maps one table of door-to-door step counts to the
next, and the huge map never has to be built. The property is checked at every
level rather than assumed.
"""

from collections import deque
from heapq import heappop, heappush
from itertools import product
from pathlib import Path

type Point = tuple[int, int]
type Grid = list[str]
# Map each door of a room to the doors reachable from it and their step counts.
type DoorSteps = dict[Point, dict[Point, int]]

START_ROOM = "T"
EXPANSIONS = 8

# Name doors by their position on a room whose corners are (0, 0) and (2, 2).
# The same scheme places the doors of room (r, c) in a grid at (2r, 2c) + door,
# which gives the door shared by two neighbouring rooms a single position.
LEFT, RIGHT, TOP, BOTTOM = (1, 0), (1, 2), (0, 1), (2, 1)
DOORS = (LEFT, RIGHT, TOP, BOTTOM)


def parse_rooms(text: str) -> dict[str, tuple[Grid, Grid]]:
    """Parse the schematic into each room's recursive and mundane diagrams."""
    rooms = {}
    for section in text.split('Room "')[1:]:
        rows = section[section.index(":") + 1 :].split()
        size = len(rows) // 2
        rooms[section[0]] = rows[:size], rows[size:]
    return rooms


def mundane_steps(walls: Grid) -> DoorSteps:
    """Count the steps between the doors of a room in mundane mode.

    Raises:
        ValueError: If a side has an opening anywhere but in its middle.
    """
    size = len(walls)
    middle = size // 2
    cells = {(y * middle, x * middle): (y, x) for y, x in DOORS}
    for y, x in product(range(size), repeat=2):
        on_edge = y in (0, size - 1) or x in (0, size - 1)
        if on_edge and (walls[y][x] == ".") != ((y, x) in cells):
            raise ValueError("Each side needs one opening, in its middle")

    steps: DoorSteps = {}
    for start, door in cells.items():
        distances = {start: 0}
        queue = deque([start])
        while queue:
            y, x = queue.popleft()
            for cell in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if (
                    0 <= cell[0] < size
                    and 0 <= cell[1] < size
                    and walls[cell[0]][cell[1]] == "."
                    and cell not in distances
                ):
                    distances[cell] = distances[y, x] + 1
                    queue.append(cell)
        steps[door] = {
            other: distances[cell]
            for cell, other in cells.items()
            if cell in distances and other != door
        }
    return steps


def recursive_steps(template: Grid, steps: dict[str, DoorSteps]) -> DoorSteps:
    """Count the steps between the middle doors of a grid of rooms.

    Args:
        template: Names of the rooms that fill the grid.
        steps: Door-to-door step counts of each of those rooms.

    Returns:
        The door-to-door step counts of the whole grid.

    Raises:
        ValueError: If a boundary door other than the four middle ones leads
            to another boundary door, as the grid then cannot be summarised by
            its middle doors.
    """
    size = len(template)
    # The grid spans (0, 0) to (2 * size, 2 * size), so its middle doors are
    # the unit-room doors scaled up by its size.
    middles = {(y * size, x * size): (y, x) for y, x in DOORS}
    offsets = range(1, 2 * size, 2)
    boundary = {(y, x) for y in offsets for x in (0, 2 * size)}
    boundary |= {(y, x) for y in (0, 2 * size) for x in offsets}

    result: DoorSteps = {}
    for start in boundary:
        # Charge every room for the step out of it. The last room's step out
        # would leave the grid, so begin one step in credit.
        distances = {start: -1}
        heap = [(-1, start)]
        while heap:
            distance, (y, x) = heappop(heap)
            if distance > distances[y, x]:
                continue
            # A door has an odd coordinate along its wall and an even one
            # across it, so this yields the room on either side of it.
            for r, c in {((y - 1) // 2, (x - 1) // 2), (y // 2, x // 2)}:
                if not (0 <= r < size and 0 <= c < size):
                    continue
                room = steps[template[r][c]]
                for door, cost in room[y - 2 * r, x - 2 * c].items():
                    position = (2 * r + door[0], 2 * c + door[1])
                    new_distance = distance + cost + 1
                    if new_distance < distances.get(position, new_distance + 1):
                        distances[position] = new_distance
                        heappush(heap, (new_distance, position))

        reached = (distances.keys() & boundary) - {start}
        if reached and not (reached | {start}) <= middles.keys():
            raise ValueError("Rooms connect through more than middle doors")
        if start in middles:
            result[middles[start]] = {middles[end]: distances[end] for end in reached}
    return result


def fewest_steps(text: str, expansions: int) -> int:
    """Count the fewest steps across the workshop from left to right.

    Args:
        text: Schematic of the workshop.
        expansions: Number of recursive expansions to perform before deploying
            every room in mundane mode.

    Returns:
        The fewest steps from the leftmost to the rightmost column.

    Raises:
        ValueError: If the rightmost column is unreachable, or if the rooms
            cannot be summarised by their middle doors.
    """
    rooms = parse_rooms(text)
    steps = {name: mundane_steps(walls) for name, (_, walls) in rooms.items()}
    # The starting template is itself one level of rooms before any expansion.
    for _ in range(expansions + 1):
        steps = {
            name: recursive_steps(template, steps)
            for name, (template, _) in rooms.items()
        }
    if RIGHT not in steps[START_ROOM][LEFT]:
        raise ValueError("The receiving department is unreachable")
    return steps[START_ROOM][LEFT][RIGHT]


def part_one(text: str) -> int | str:
    """Return the fewest steps across the workshop after eight expansions."""
    return fewest_steps(text, EXPANSIONS)


def part_two(text: str) -> int | str | None:
    """Return None until Part 2 is available."""
    return None


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
