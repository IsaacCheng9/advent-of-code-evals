"""Solve Advent of Code 2026 Day 12: Unfathomable Workshop.

Every mundane room has one door in the middle of each side, so all that matters
about it is the number of steps between each pair of doors. The schematic is
built so that recursive rooms are just as simple:

- Only the middle doors of a recursive room connect to one another.
- Templates have no loops, so there is only one route between two such doors.

The routes therefore depend on which doors each inner room connects, not on
how many steps it takes to cross. Those connections settle almost immediately,
so each further expansion only has to total the steps along known routes, and
the huge map never has to be built. Both properties are checked, so a schematic
without them raises an error.
"""

from collections import defaultdict, deque
from pathlib import Path

type Grid = list[str]
type Point = tuple[int, int]
# Identify a side of a room by the offset to the neighbour on that side.
type Side = tuple[int, int]
# Describe a trip through a room by its name, entry side, and exit side.
type Crossing = tuple[str, Side, Side]

START_ROOM = "T"
EXPANSIONS = 8

LEFT, RIGHT, TOP, BOTTOM = (0, -1), (0, 1), (-1, 0), (1, 0)
SIDES = (LEFT, RIGHT, TOP, BOTTOM)


def parse_rooms(text: str) -> dict[str, tuple[Grid, Grid]]:
    """Parse the schematic into each room's recursive and mundane diagrams."""
    rooms = {}
    for section in text.split('Room "')[1:]:
        header, *rows = section.split()
        size = len(rows) // 2
        rooms[header[0]] = rows[:size], rows[size:]
    return rooms


def border_cells(size: int) -> list[tuple[Side, Point]]:
    """List the cells along each side of a square grid."""
    last = size - 1
    return [
        border_cell
        for i in range(size)
        for border_cell in (
            (LEFT, (i, 0)),
            (RIGHT, (i, last)),
            (TOP, (0, i)),
            (BOTTOM, (last, i)),
        )
    ]


def middle_cells(size: int) -> dict[Side, Point]:
    """Map each side of a square grid to the cell in its middle."""
    middle = size // 2
    return {(y, x): (middle + y * middle, middle + x * middle) for y, x in SIDES}


def measure_crossings(name: str, walls: Grid) -> dict[Crossing, int]:
    """Count the steps between each pair of connected doors in a mundane room.

    Raises:
        ValueError: If a side has an opening anywhere but in its middle.
    """
    floor = {
        (y, x)
        for y, row in enumerate(walls)
        for x, tile in enumerate(row)
        if tile == "."
    }
    doors = middle_cells(len(walls))
    if {cell for _, cell in border_cells(len(walls))} & floor != set(doors.values()):
        raise ValueError(f"Room {name} needs one door in the middle of each side")

    steps = {}
    for entry, start in doors.items():
        distances = {start: 0}
        queue = deque([start])
        while queue:
            y, x = cell = queue.popleft()
            for dy, dx in SIDES:
                neighbour = (y + dy, x + dx)
                if neighbour in floor and neighbour not in distances:
                    distances[neighbour] = distances[cell] + 1
                    queue.append(neighbour)
        for exit_side, end in doors.items():
            if end in distances and end != start:
                steps[name, entry, exit_side] = distances[end]
    return steps


def find_routes(
    name: str, template: Grid, exits: dict[tuple[str, Side], list[Side]]
) -> dict[Crossing, list[Crossing]]:
    """Find the route through a recursive room for each way of crossing it.

    Args:
        name: Name of the recursive room.
        template: Names of the rooms that fill it.
        exits: Sides that can be reached from each side of each inner room.

    Returns:
        The crossings of inner rooms that make up each crossing of this room.

    Raises:
        ValueError: If the inner rooms form a loop, as routes may then not be
            unique, or if a route enters or leaves the room anywhere but in
            the middle of a side.
    """
    size = len(template)
    doors = middle_cells(size)
    routes = {}
    # Start from the whole border, not just the middles, to prove that the
    # other border doors are dead ends.
    for entry, start in border_cells(size):
        seen = set()
        stack: list[tuple[Point, Side, list[Crossing]]] = [(start, entry, [])]
        while stack:
            cell, inner_entry, route = stack.pop()
            # The walk never turns back, so only a loop can repeat a state.
            if (cell, inner_entry) in seen:
                raise ValueError(f"Room {name} contains a loop")
            seen.add((cell, inner_entry))

            y, x = cell
            inner_name = template[y][x]
            for side in exits[inner_name, inner_entry]:
                dy, dx = side
                next_y, next_x = y + dy, x + dx
                next_route = [*route, (inner_name, inner_entry, side)]
                if 0 <= next_y < size and 0 <= next_x < size:
                    # Leaving through one side enters the next room through
                    # its opposite side.
                    stack.append(((next_y, next_x), (-dy, -dx), next_route))
                elif start == doors[entry] and cell == doors[side]:
                    routes[name, entry, side] = next_route
                else:
                    raise ValueError(f"Room {name} connects outside its middles")
    return routes


def find_all_routes(
    rooms: dict[str, tuple[Grid, Grid]], crossings: set[Crossing]
) -> dict[Crossing, list[Crossing]]:
    """Find the routes through every room, given the possible crossings."""
    exits = defaultdict(list)
    for name, entry, exit_side in crossings:
        exits[name, entry].append(exit_side)

    routes = {}
    for name, (template, _) in rooms.items():
        routes |= find_routes(name, template, exits)
    return routes


def fewest_steps(text: str, expansions: int) -> int:
    """Count the fewest steps across the workshop from left to right.

    Args:
        text: Schematic of the workshop.
        expansions: Number of recursive expansions to perform before deploying
            every room in mundane mode.

    Returns:
        The fewest steps from the leftmost to the rightmost column.
    """
    rooms = parse_rooms(text)
    steps: dict[Crossing, int] = {}
    for name, (_, walls) in rooms.items():
        steps |= measure_crossings(name, walls)

    routes: dict[Crossing, list[Crossing]] = {}
    routed_crossings: set[Crossing] = set()
    # The starting template is itself one level of rooms before any expansion.
    for _ in range(expansions + 1):
        # Routes stay valid for as long as the same crossings are possible.
        if steps.keys() != routed_crossings:
            routed_crossings = set(steps)
            routes = find_all_routes(rooms, routed_crossings)
        # Add the single step between each pair of consecutive rooms.
        steps = {
            crossing: sum(steps[inner] for inner in route) + len(route) - 1
            for crossing, route in routes.items()
        }
    return steps[START_ROOM, LEFT, RIGHT]


def part_one(text: str) -> int | str:
    """Return the fewest steps across the workshop after eight expansions."""
    return fewest_steps(text, EXPANSIONS)


def part_two(text: str) -> int | str | None:
    """Return None, as Part 2 has no puzzle to solve."""
    return None


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
