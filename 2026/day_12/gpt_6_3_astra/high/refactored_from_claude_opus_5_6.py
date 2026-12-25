"""Solve Advent of Code 2026 Day 12: Unfathomable Workshop."""

from collections import deque
from collections.abc import Iterator
from heapq import heappop, heappush
from pathlib import Path

# Identify a door by its side and offset from the top or left corner.
type Door = tuple[str, int]
type Routes = dict[Door, dict[Door, int]]
type State = tuple[int, int, Door]

DIRECTIONS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}
OPPOSITE = {"U": "D", "D": "U", "L": "R", "R": "L"}


def _boundary(size: int) -> Iterator[tuple[int, int, str, int]]:
    """Yield each boundary cell with its outward side and offset."""
    for i in range(size):
        yield 0, i, "U", i
        yield size - 1, i, "D", i
        yield i, 0, "L", i
        yield i, size - 1, "R", i


def _connect(routes: Routes, source: Door, target: Door, distance: int) -> None:
    """Keep the shortest known path in both directions."""
    exits = routes.setdefault(source, {})
    if target not in exits or distance < exits[target]:
        exits[target] = distance
        routes.setdefault(target, {})[source] = distance


def _mundane_routes(grid: list[str]) -> Routes:
    """Use breadth-first search to connect doors through open cells."""
    doors = {
        (side, offset): (row, col)
        for row, col, side, offset in _boundary(len(grid))
        if grid[row][col] == "."
    }
    floors = {
        (row, col)
        for row, line in enumerate(grid)
        for col, cell in enumerate(line)
        if cell == "."
    }
    routes: Routes = {}
    while len(doors) > 1:
        source, start = doors.popitem()
        steps = {start: 0}
        queue = deque([start])
        while queue:
            row, col = queue.popleft()
            distance = steps[row, col] + 1
            for dr, dc in DIRECTIONS.values():
                cell = row + dr, col + dc
                if cell in floors and cell not in steps:
                    steps[cell] = distance
                    queue.append(cell)

        for target, cell in doors.items():
            if cell in steps:
                _connect(routes, source, target, steps[cell])
    return routes


def _expand(template: list[str], rooms: dict[str, Routes], width: int) -> Routes:
    """Find shortest routes between the outer doors of a template.

    Treat each child room as a set of weighted paths between its doors.
    Discard doors with no path to another boundary door. A trip through
    such a door can only return to its starting point.

    Args:
        template: Grid of child room names.
        rooms: Routes through each child room.
        width: Side length of a child room in floor cells.

    Returns:
        Shortest distances between connected pairs of outer doors.
    """
    size = len(template)
    boundary: dict[State, Door] = {}
    for row, col, side, position in _boundary(size):
        for door in rooms[template[row][col]]:
            if door[0] == side:
                boundary[row, col, door] = side, position * width + door[1]

    # Run Dijkstra from each door to the remaining ones. The reverse paths
    # are already known for doors removed in earlier searches.
    routes: Routes = {}
    while len(boundary) > 1:
        start, source = boundary.popitem()
        best = {start: 0}
        queue = [(0, start)]
        while queue:
            distance, state = heappop(queue)
            if distance != best[state]:
                continue
            row, col, entry = state
            for exit_door, cost in rooms[template[row][col]][entry].items():
                side, offset = exit_door
                dr, dc = DIRECTIONS[side]
                nr, nc = row + dr, col + dc
                total = distance + cost
                if not (0 <= nr < size and 0 <= nc < size):
                    target = boundary.get((row, col, exit_door))
                    if target is not None:
                        _connect(routes, source, target, total)
                    continue

                # Cross the shared wall in one step if the openings align.
                opposite = OPPOSITE[side], offset
                if opposite not in rooms[template[nr][nc]]:
                    continue
                neighbour = nr, nc, opposite
                total += 1
                if neighbour not in best or total < best[neighbour]:
                    best[neighbour] = total
                    heappush(queue, (total, neighbour))
    return routes


def fewest_steps(text: str, expansions: int) -> int:
    """Return the shortest left-to-right path through the workshop.

    Args:
        text: Room schematics.
        expansions: Number of expansions after the initial deployment of T.
    """
    templates = {}
    rooms = {}
    for section in text.split("Room ")[1:]:
        header, *rows = section.split()
        name = header[1]
        size = len(rows) // 2
        templates[name] = rows[:size]
        rooms[name] = _mundane_routes(rows[size:])

    root = templates["T"]
    width = len(root)
    for _ in range(expansions):
        rooms = {
            name: _expand(template, rooms, width)
            for name, template in templates.items()
        }
        width *= len(root)

    # Only the initial deployment of T remains above the expanded rooms.
    workshop = _expand(root, rooms, width)
    return min(
        steps
        for (side, _), exits in workshop.items()
        if side == "L"
        for (other, _), steps in exits.items()
        if other == "R"
    )


def part_one(text: str) -> int:
    """Return the shortest crossing after eight recursive expansions."""
    return fewest_steps(text, 8)


def part_two(text: str) -> None:
    """Return None because Day 12 has no second puzzle."""


if __name__ == "__main__":
    puzzle = Path(__file__).with_name("input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
