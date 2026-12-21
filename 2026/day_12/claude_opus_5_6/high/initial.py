"""Solve Advent of Code 2026 Day 12: Unfathomable Workshop."""

from collections import deque
from heapq import heappop, heappush
from pathlib import Path

# A door is a side of a square block plus its offset along that side.
type Door = tuple[str, int]
# Map each useful door to the steps needed to reach every other useful door.
type Distances = dict[Door, dict[Door, int]]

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


def mundane_distances(grid: list[str]) -> Distances:
    """Measure the steps between the doors of a room in mundane mode."""
    size = len(grid)
    doors = {}
    for i in range(size):
        for side, cell in (
            ("U", (0, i)),
            ("D", (size - 1, i)),
            ("L", (i, 0)),
            ("R", (i, size - 1)),
        ):
            if grid[cell[0]][cell[1]] == ".":
                doors[side, i] = cell

    distances: Distances = {}
    for door, start in doors.items():
        steps = {start: 0}
        queue = deque([start])
        while queue:
            row, col = queue.popleft()
            for d_row, d_col in SIDES.values():
                cell = (row + d_row, col + d_col)
                if (
                    0 <= cell[0] < size
                    and 0 <= cell[1] < size
                    and grid[cell[0]][cell[1]] == "."
                    and cell not in steps
                ):
                    steps[cell] = steps[row, col] + 1
                    queue.append(cell)
        reachable = {
            other: steps[cell]
            for other, cell in doors.items()
            if other != door and cell in steps
        }
        if reachable:
            distances[door] = reachable
    return distances


def expand_distances(
    template: list[str], inner: dict[str, Distances], inner_width: int
) -> Distances:
    """Measure the steps between the doors of a block built from a template.

    Run Dijkstra over the doors through which inner blocks are entered, so the
    cost depends on the template size and not on the expanded map size.

    Args:
        template: Grid of room names that make up the block.
        inner: Door distances of each room's block one level down.
        inner_width: Width of the inner blocks in cells.

    Returns:
        Distances between the doors that connect to at least one other door.
    """
    size = len(template)
    distances: Distances = {}
    outer_doors = [
        (row, col, side, offset)
        for row in range(size)
        for col in range(size)
        for side, offset in inner[template[row][col]]
        if not (0 <= row + SIDES[side][0] < size and 0 <= col + SIDES[side][1] < size)
    ]

    for start in outer_doors:
        best = {start: 0}
        reachable: dict[Door, int] = {}
        queue = [(0, start)]
        while queue:
            steps, state = heappop(queue)
            if steps > best[state]:
                continue
            row, col, side, offset = state
            exits = inner[template[row][col]][side, offset]
            for (exit_side, exit_offset), cost in exits.items():
                next_row = row + SIDES[exit_side][0]
                next_col = col + SIDES[exit_side][1]
                total = steps + cost
                if not (0 <= next_row < size and 0 <= next_col < size):
                    door = _outer_door(row, col, exit_side, exit_offset, inner_width)
                    reachable[door] = min(total, reachable.get(door, total))
                    continue

                # Step across the shared wall if the neighbour's matching door
                # leads anywhere.
                entry = (OPPOSITE[exit_side], exit_offset)
                if entry not in inner[template[next_row][next_col]]:
                    continue
                next_state = (next_row, next_col, *entry)
                if total + 1 < best.get(next_state, total + 2):
                    best[next_state] = total + 1
                    heappush(queue, (total + 1, next_state))

        start_door = _outer_door(*start, inner_width)
        reachable.pop(start_door, None)
        if reachable:
            distances[start_door] = reachable
    return distances


def _outer_door(row: int, col: int, side: str, offset: int, inner_width: int) -> Door:
    """Convert an inner block's door to a door of the enclosing block."""
    position = col if side in "UD" else row
    return side, position * inner_width + offset


def fewest_steps(text: str, expansions: int) -> int:
    """Return the fewest steps across room T after recursive expansions."""
    rooms = parse_rooms(text)
    distances = {
        name: mundane_distances(mundane) for name, (_, mundane) in rooms.items()
    }
    width = len(rooms["T"][1])

    # Each pass wraps every room in one more level of its recursive template.
    # The starting map is itself one template deep, hence the extra pass.
    for _ in range(expansions + 1):
        distances = {
            name: expand_distances(template, distances, width)
            for name, (template, _) in rooms.items()
        }
        width *= len(rooms["T"][0])

    return min(
        steps
        for (side, _), reachable in distances["T"].items()
        if side == "L"
        for (other_side, _), steps in reachable.items()
        if other_side == "R"
    )


def part_one(text: str) -> int | str:
    """Return the fewest steps across the workshop after eight expansions."""
    return fewest_steps(text, EXPANSIONS)


def part_two(text: str) -> int | str | None:
    """Return None until Part 2 is available."""
    return None


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
