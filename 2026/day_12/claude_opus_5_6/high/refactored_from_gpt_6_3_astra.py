import re
from collections import defaultdict
from itertools import batched
from pathlib import Path

type Grid = list[str]
# A room name with the sides used to enter and leave it.
type Crossing = tuple[str, int, int]

EXPANSIONS = 8

# Index sides clockwise from the top, so `side ^ 2` is the opposite side.
OFFSETS = ((-1, 0), (0, 1), (1, 0), (0, -1))
RIGHT, LEFT = 1, 3


def _parse_rooms(text: str) -> tuple[dict[str, Grid], dict[str, Grid]]:
    """Return the recursive and mundane grids keyed by room name."""
    recursive, mundane = {}, {}
    blocks = re.split(r"\n\s*\n", text.strip())
    for header, template, floor_plan in batched(blocks, 3, strict=True):
        name = header.split('"')[1]
        recursive[name] = template.split()
        mundane[name] = floor_plan.split()
    return recursive, mundane


def _middle_cells(size: int) -> list[tuple[int, int]]:
    """Return the middle cell of each side, in side order."""
    middle, last = size // 2, size - 1
    return [(0, middle), (middle, last), (last, middle), (middle, 0)]


def _measure_crossings(name: str, grid: Grid) -> dict[Crossing, int]:
    """Count the cells on the shortest path between each pair of doors."""
    doors = _middle_cells(len(grid))
    floor = {
        (row, col)
        for row, line in enumerate(grid)
        for col, cell in enumerate(line)
        if cell == "."
    }

    lengths = {}
    for entry, door in enumerate(doors):
        # Extend the queue while iterating to flood outwards from the door.
        distances = {door: 1}
        queue = [door]
        for row, col in queue:
            length = distances[row, col] + 1
            for d_row, d_col in OFFSETS:
                cell = row + d_row, col + d_col
                if cell in floor and cell not in distances:
                    distances[cell] = length
                    queue.append(cell)

        for leave, other in enumerate(doors):
            if leave != entry and other in distances:
                lengths[name, entry, leave] = distances[other]
    return lengths


def _trace_routes(
    name: str, grid: Grid, exits: dict[tuple[str, int], list[int]]
) -> dict[Crossing, list[Crossing]]:
    """List the inner crossings that make up each crossing of a template.

    Args:
        name: Name of the room being traced.
        grid: Recursive template of the room.
        exits: Sides reachable from each room name and entry side.

    Returns:
        The inner crossings on the route between each connected pair of sides.

    Raises:
        ValueError: If there is more than one route, as the shortest could then
            change between expansions, or if a route misses a middle door.
    """
    cells = {
        (row, col): inner
        for row, line in enumerate(grid)
        for col, inner in enumerate(line)
    }
    middle = len(grid) // 2
    routes = {}
    for entry, (row, col) in enumerate(_middle_cells(len(grid))):
        visited = set()
        stack = [(row, col, entry, [])]
        while stack:
            row, col, side, route = stack.pop()
            if (row, col, side) in visited:
                raise ValueError(f"Room {name!r} has more than one route")
            visited.add((row, col, side))

            inner = cells.get((row, col))
            if inner is None:
                if middle not in (row, col):
                    raise ValueError(f"Room {name!r} has an off-centre exit")
                # Stepping off the grid enters the neighbouring room, so the
                # side left through is opposite the side entered.
                routes[name, entry, side ^ 2] = route
                continue
            for leave in exits[inner, side]:
                d_row, d_col = OFFSETS[leave]
                extended = [*route, (inner, side, leave)]
                stack.append((row + d_row, col + d_col, leave ^ 2, extended))
    return routes


def _count_steps(text: str, expansions: int) -> int:
    """Return the fewest steps across room T after the given expansions.

    Every template joins the same sides as its mundane room, by a single route.
    Trace each route once, then find its length at each expansion by summing
    the lengths of its inner crossings at the previous one.
    """
    recursive, mundane = _parse_rooms(text)
    lengths = {}
    for name, grid in mundane.items():
        lengths |= _measure_crossings(name, grid)

    exits = defaultdict(list)
    for name, entry, leave in lengths:
        exits[name, entry].append(leave)

    routes = {}
    for name, grid in recursive.items():
        routes |= _trace_routes(name, grid, exits)
    if routes.keys() != lengths.keys():
        raise ValueError("Recursive and mundane rooms join different sides")

    # The initial deployment of room T adds one level to the expansions.
    for _ in range(expansions + 1):
        lengths = {
            crossing: sum(lengths[step] for step in route)
            for crossing, route in routes.items()
        }

    # Exclude the starting cell to convert the cell count to steps.
    return lengths["T", LEFT, RIGHT] - 1


def part_one(text: str) -> int:
    """Return the fewest steps across the fully expanded workshop."""
    return _count_steps(text, EXPANSIONS)


def part_two(text: str) -> None:
    """Return nothing, as the final day has no second puzzle."""


if __name__ == "__main__":
    print(part_one(Path(__file__).with_name("input.txt").read_text()))
