"""Solve Advent of Code 2026 day 12 part 1."""

import re
from collections import defaultdict, deque
from heapq import heappop, heappush
from pathlib import Path

EXPANSIONS = 8

# A port is a (side, offset) pair, where the offset is the index of the
# mundane room along that side of the enclosing room.
type Port = tuple[str, int]
type Distances = dict[Port, dict[Port, int]]


def parse(text: str) -> dict[str, tuple[list[str], list[str]]]:
    """Return the recursive and mundane diagrams of each room."""
    pattern = r'Room "(.)":\s+(\S+(?:\n\S+)*)\n\s*\n(\S+(?:\n\S+)*)'
    return {
        name: (names.split(), tiles.split())
        for name, names, tiles in re.findall(pattern, text)
    }


def mundane_distances(tiles: list[str]) -> Distances:
    """Return the steps between each connected pair of doors."""
    last = len(tiles) - 1
    doors: dict[tuple[int, int], Port] = {}
    for i in range(last + 1):
        for side, r, c in (
            ("N", 0, i),
            ("S", last, i),
            ("W", i, 0),
            ("E", i, last),
        ):
            if tiles[r][c] == ".":
                doors[r, c] = (side, 0)

    result: Distances = {}
    for start, port in doors.items():
        seen = {start: 0}
        queue = deque([start])
        while queue:
            r, c = queue.popleft()
            for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if (
                    0 <= nr <= last
                    and 0 <= nc <= last
                    and tiles[nr][nc] == "."
                    and (nr, nc) not in seen
                ):
                    seen[nr, nc] = seen[r, c] + 1
                    queue.append((nr, nc))
        reachable = {doors[p]: d for p, d in seen.items() if p in doors and p != start}
        if reachable:
            result[port] = reachable
    return result


def combine(names: list[str], rooms: dict[str, Distances], width: int) -> Distances:
    """Return port distances for a grid of rooms, each `width` rooms wide.

    Only ports that connect to another port are kept, since the others can
    never be part of a path that crosses the room.
    """
    size = len(names)
    neighbours = {
        "N": (-1, 0, "S"),
        "S": (1, 0, "N"),
        "W": (0, -1, "E"),
        "E": (0, 1, "W"),
    }
    outer: dict[tuple[int, int, Port], Port] = {}
    for r, row in enumerate(names):
        for c, name in enumerate(row):
            for side, offset in rooms[name]:
                dr, dc, _ = neighbours[side]
                if not (0 <= r + dr < size and 0 <= c + dc < size):
                    along = c if side in "NS" else r
                    outer[r, c, (side, offset)] = (
                        side,
                        along * width + offset,
                    )

    result: Distances = {}
    for start, start_port in outer.items():
        # Each state is a port through which a room has just been entered.
        best = {start: 0}
        heap = [(0, start)]
        reached: dict[Port, int] = defaultdict(lambda: 1 << 62)
        while heap:
            dist, state = heappop(heap)
            if dist > best[state]:
                continue
            r, c, port = state
            for exit_port, steps in rooms[names[r][c]][port].items():
                total = dist + steps
                exit_state = (r, c, exit_port)
                if exit_state in outer:
                    target = outer[exit_state]
                    reached[target] = min(reached[target], total)
                    continue
                side, offset = exit_port
                dr, dc, opposite = neighbours[side]
                entry = (opposite, offset)
                if entry not in rooms[names[r + dr][c + dc]]:
                    continue
                new_state = (r + dr, c + dc, entry)
                if total + 1 < best.get(new_state, 1 << 62):
                    best[new_state] = total + 1
                    heappush(heap, (total + 1, new_state))
        reached.pop(start_port, None)
        if reached:
            result[start_port] = dict(reached)
    return result


def solve(text: str, expansions: int) -> int:
    """Return the fewest steps across room T after the given expansions."""
    schematic = parse(text)
    rooms = {name: mundane_distances(tiles) for name, (_, tiles) in schematic.items()}
    width = 1
    for _ in range(expansions):
        rooms = {
            name: combine(names, rooms, width) for name, (names, _) in schematic.items()
        }
        width *= len(schematic["T"][0])
    final = combine(schematic["T"][0], rooms, width)
    return min(
        steps
        for (side, _), targets in final.items()
        if side == "W"
        for (target_side, _), steps in targets.items()
        if target_side == "E"
    )


def part_one(text: str) -> int | str:
    """Return the fewest steps across the workshop after 8 expansions."""
    return solve(text, EXPANSIONS)


def part_two(text: str) -> int | str | None:
    """Return None until part two is available."""
    return None


if __name__ == "__main__":
    puzzle = Path(__file__).resolve().parents[2] / "input.txt"
    print(part_one(puzzle.read_text()))
