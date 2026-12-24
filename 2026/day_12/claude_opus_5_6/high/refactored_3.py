"""Solve Advent of Code 2026 Day 12: Unfathomable Workshop.

Every mundane room has one door in the middle of each side. The puzzle's
templates also only connect the middle doors of an expanded block, so a block
of any size is described by the steps between its four doors. Each expansion
adds up the previous level's costs along a few routes through every template,
and the full map is never built.
"""

from collections import defaultdict, deque
from pathlib import Path

type Position = tuple[int, int]
# Identify a way through a room by its name, entry side, and exit side.
type Crossing = tuple[str, str, str]
# Count the steps of a crossing, including the last one into the next room, so
# that the costs of consecutive crossings can simply be added together.
type Costs = dict[Crossing, int]
type Route = tuple[Crossing, ...]

SIDES = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}
OPPOSITE = {"U": "D", "D": "U", "L": "R", "R": "L"}
EXPANSIONS = 8


def parse_rooms(text: str) -> dict[str, tuple[list[str], list[str]]]:
    """Return the recursive and mundane diagrams for each room name."""
    rooms = {}
    for section in text.split("Room ")[1:]:
        header, *rows = section.split()
        size = len(rows) // 2
        rooms[header[1]] = (rows[:size], rows[size:])
    return rooms


def middle_doors(size: int) -> dict[str, Position]:
    """Return the middle position along each side of a square grid."""
    middle, last = size // 2, size - 1
    return {
        "U": (0, middle),
        "D": (last, middle),
        "L": (middle, 0),
        "R": (middle, last),
    }


def mundane_costs(name: str, diagram: list[str]) -> Costs:
    """Measure every crossing of a room deployed in mundane mode."""
    floor = {
        (row, col)
        for row, line in enumerate(diagram)
        for col, cell in enumerate(line)
        if cell == "."
    }
    doors = middle_doors(len(diagram))

    costs = {}
    for entry, start in doors.items():
        steps = {start: 0}
        queue = deque([start])
        while queue:
            row, col = position = queue.popleft()
            for row_step, col_step in SIDES.values():
                neighbour = (row + row_step, col + col_step)
                if neighbour in floor and neighbour not in steps:
                    steps[neighbour] = steps[position] + 1
                    queue.append(neighbour)
        for exit_side, door in doors.items():
            if exit_side != entry and door in steps:
                costs[name, entry, exit_side] = steps[door] + 1
    return costs


def find_routes(
    name: str, template: list[str], exits: dict[tuple[str, str], list[str]]
) -> dict[Crossing, list[Route]]:
    """Find every loop-free route between the doors of a room's template.

    The templates are mazes with very few loops, so there are only a handful of
    routes and listing them all is cheap.

    Args:
        name: Name of the room that the template belongs to.
        template: Grid of inner room names.
        exits: Exit sides reachable from each inner room name and entry side.

    Returns:
        The inner crossings along each route, grouped by the outer crossing
        that they make up.

    Raises:
        ValueError: If a route leaves the template away from a middle door.
    """
    size = len(template)
    doors = middle_doors(size)
    routes = defaultdict(list)
    path: list[Crossing] = []
    entered: set[tuple[Position, str]] = set()

    def explore(position: Position, entry: str) -> None:
        """Extend the current path through the room at a position."""
        entered.add((position, entry))
        row, col = position
        room = template[row][col]
        for side in exits.get((room, entry), ()):
            # Do not go back through a doorway that is already on the path.
            if (position, side) in entered:
                continue
            path.append((room, entry, side))
            next_row, next_col = row + SIDES[side][0], col + SIDES[side][1]
            if 0 <= next_row < size and 0 <= next_col < size:
                next_state = ((next_row, next_col), OPPOSITE[side])
                if next_state not in entered:
                    explore(*next_state)
            elif position == doors[side]:
                routes[name, path_entry, side].append(tuple(path))
            else:
                raise ValueError(f"Room {name} has a route to a non-middle door")
            path.pop()
        entered.remove((position, entry))

    for path_entry, start in doors.items():
        explore(start, path_entry)
    return routes


def fewest_steps(text: str, expansions: int) -> int:
    """Return the fewest steps across room T after recursive expansions."""
    rooms = parse_rooms(text)
    costs: Costs = {}
    for name, (_, diagram) in rooms.items():
        costs |= mundane_costs(name, diagram)

    # Each pass wraps every room in one more level of its recursive template.
    # The starting map is itself one template deep, hence the extra pass.
    routes: dict[Crossing, list[Route]] = {}
    known_crossings = None
    for _ in range(expansions + 1):
        # Routes depend only on which crossings exist, not on their costs, so
        # search again only when wrapping has opened or closed a crossing.
        if costs.keys() != known_crossings:
            known_crossings = costs.keys()
            exits = defaultdict(list)
            for name, entry, exit_side in costs:
                exits[name, entry].append(exit_side)
            routes = {}
            for name, (template, _) in rooms.items():
                routes |= find_routes(name, template, exits)

        costs = {
            crossing: min(sum(costs[step] for step in route) for route in options)
            for crossing, options in routes.items()
        }

    # Drop the final step, which would leave the workshop.
    return costs["T", "L", "R"] - 1


def part_one(text: str) -> int:
    """Return the fewest steps across the workshop after eight expansions."""
    return fewest_steps(text, EXPANSIONS)


def part_two(text: str) -> None:
    """Return None because the finale has no second puzzle."""


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
