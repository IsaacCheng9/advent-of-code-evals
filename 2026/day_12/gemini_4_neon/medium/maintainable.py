"""Advent of Code 2026 Day 12: Unfathomable Workshop."""

import heapq
import re
from collections import deque
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

ROOT_ROOM = "T"
RECURSIVE_EXPANSIONS = 8
FLOOR = "."
_ROOM_HEADER_RE = re.compile(r'^Room "(.)":$')


class Side(StrEnum):
    """Cardinal doorway sides on a square room."""

    UP = "U"
    DOWN = "D"
    LEFT = "L"
    RIGHT = "R"


STEP_DELTAS: dict[Side, tuple[int, int]] = {
    Side.UP: (-1, 0),
    Side.DOWN: (1, 0),
    Side.LEFT: (0, -1),
    Side.RIGHT: (0, 1),
}

OPPOSITE_SIDE: dict[Side, Side] = {
    Side.UP: Side.DOWN,
    Side.DOWN: Side.UP,
    Side.LEFT: Side.RIGHT,
    Side.RIGHT: Side.LEFT,
}

type Grid = tuple[str, ...]
type Cell = tuple[int, int]
type PortNode = tuple[int, int, Side]
type PortDistances = dict[tuple[Side, Side], int]


@dataclass(frozen=True, slots=True)
class Room:
    """Recursive and mundane square layouts for a single room type."""

    recursive_grid: Grid
    mundane_grid: Grid


def _parse_rooms(text: str) -> dict[str, Room]:
    """Parse room schematics into recursive and mundane square grids.

    Args:
        text: Raw puzzle input containing room definitions.

    Returns:
        Mapping from single-character room name to its Room grids.

    Raises:
        ValueError: If a room block is malformed or missing a grid.
    """
    paragraphs = [
        block.strip().splitlines()
        for block in text.strip().split("\n\n")
        if block.strip()
    ]
    if len(paragraphs) % 3 != 0:
        raise ValueError(
            f"Expected 3 sections per room, got {len(paragraphs)} sections."
        )

    rooms: dict[str, Room] = {}
    for idx in range(0, len(paragraphs), 3):
        header_lines, rec_lines, mundane_lines = paragraphs[idx : idx + 3]
        if len(header_lines) != 1:
            raise ValueError(f"Invalid room header block: {header_lines!r}")
        match = _ROOM_HEADER_RE.match(header_lines[0].strip())
        if match is None:
            raise ValueError(f"Malformed room header: {header_lines[0]!r}")
        rooms[match.group(1)] = Room(
            recursive_grid=tuple(rec_lines),
            mundane_grid=tuple(mundane_lines),
        )
    return rooms


def _find_mundane_ports(grid: Grid) -> dict[Side, Cell]:
    """Locate the single outer doorway on each side of a mundane room."""
    size = len(grid)
    last = size - 1
    return {
        Side.UP: (0, next(c for c in range(size) if grid[0][c] == FLOOR)),
        Side.DOWN: (last, next(c for c in range(size) if grid[last][c] == FLOOR)),
        Side.LEFT: (next(r for r in range(size) if grid[r][0] == FLOOR), 0),
        Side.RIGHT: (next(r for r in range(size) if grid[r][last] == FLOOR), last),
    }


def _bfs_distances(grid: Grid, start: Cell) -> dict[Cell, int]:
    """Compute shortest-path distances from start across walkable floor cells."""
    size = len(grid)
    distances: dict[Cell, int] = {start: 0}
    queue: deque[Cell] = deque([start])

    while queue:
        row, col = queue.popleft()
        next_dist = distances[(row, col)] + 1
        for dr, dc in STEP_DELTAS.values():
            nr, nc = row + dr, col + dc
            if (
                0 <= nr < size
                and 0 <= nc < size
                and grid[nr][nc] == FLOOR
                and (nr, nc) not in distances
            ):
                distances[(nr, nc)] = next_dist
                queue.append((nr, nc))
    return distances


def _mundane_port_distances(grid: Grid) -> PortDistances:
    """Compute shortest-path distances between the four outer doorways."""
    ports = _find_mundane_ports(grid)
    distances: PortDistances = {}
    for src_side, start in ports.items():
        reached = _bfs_distances(grid, start)
        for dst_side, end in ports.items():
            if src_side != dst_side and end in reached:
                distances[(src_side, dst_side)] = reached[end]
    return distances


def _shortest_paths_from_port(
    recursive_grid: Grid,
    sub_distances: dict[str, PortDistances],
    start: PortNode,
    targets: dict[PortNode, Side],
) -> dict[Side, int]:
    """Run Dijkstra from one outer port to all reachable target outer ports.

    Args:
        recursive_grid: Square grid of sub-room names for this level.
        sub_distances: Pairwise center-port distances for each sub-room type.
        start: Starting (row, col, side) port node on the outer boundary.
        targets: Mapping of destination outer port nodes to their Side labels.

    Returns:
        Shortest step counts from start to each reachable target side.
    """
    size = len(recursive_grid)
    dist: dict[PortNode, int] = {start: 0}
    heap: list[tuple[int, PortNode]] = [(0, start)]
    found: dict[Side, int] = {}

    def relax(node: PortNode, candidate: int) -> None:
        if candidate < dist.get(node, candidate + 1):
            dist[node] = candidate
            heapq.heappush(heap, (candidate, node))

    while heap:
        cost, node = heapq.heappop(heap)
        if cost > dist[node]:
            continue

        if node in targets:
            found[targets[node]] = cost
            if len(found) == len(targets):
                break

        row, col, side = node
        # Traverse internally from this doorway to other doorways of the same
        # sub-room using precomputed distances from the previous level.
        room_dists = sub_distances[recursive_grid[row][col]]
        for next_side in Side:
            step = room_dists.get((side, next_side))
            if step is not None:
                relax((row, col, next_side), cost + step)

        # Step across the shared boundary into the neighbouring sub-room.
        dr, dc = STEP_DELTAS[side]
        nr, nc = row + dr, col + dc
        if 0 <= nr < size and 0 <= nc < size:
            relax((nr, nc, OPPOSITE_SIDE[side]), cost + 1)

    return found


def _outer_center_ports(size: int) -> dict[Side, PortNode]:
    """Return the four center outer port nodes of an N x N recursive grid."""
    mid = size // 2
    last = size - 1
    return {
        Side.UP: (0, mid, Side.UP),
        Side.DOWN: (last, mid, Side.DOWN),
        Side.LEFT: (mid, 0, Side.LEFT),
        Side.RIGHT: (mid, last, Side.RIGHT),
    }


def _expand_port_distances(
    recursive_grid: Grid,
    sub_distances: dict[str, PortDistances],
) -> PortDistances:
    """Compute center-port distances for one recursive expansion level.

    Every non-center border sub-room has a disconnected outer doorway, so by
    induction only the four center outer ports connect across expansion levels.
    Dijkstra over the N x N grid of sub-room center ports therefore yields
    exact pairwise distances for the next level.
    """
    outer_ports = _outer_center_ports(len(recursive_grid))
    distances: PortDistances = {}
    for src_side, start in outer_ports.items():
        targets = {node: side for side, node in outer_ports.items() if side != src_side}
        for dst_side, cost in _shortest_paths_from_port(
            recursive_grid, sub_distances, start, targets
        ).items():
            distances[(src_side, dst_side)] = cost
    return distances


def _shortest_crossing(text: str, expansions: int) -> int:
    """Return fewest steps across room T after the given recursive expansions.

    Args:
        text: Raw puzzle input schematic.
        expansions: Number of recursive expansions before mundane deployment.

    Returns:
        Minimum steps from the leftmost column to the rightmost column.
    """
    rooms = _parse_rooms(text)
    port_distances = {
        name: _mundane_port_distances(room.mundane_grid) for name, room in rooms.items()
    }
    for _ in range(expansions):
        port_distances = {
            name: _expand_port_distances(room.recursive_grid, port_distances)
            for name, room in rooms.items()
        }

    root_grid = rooms[ROOT_ROOM].recursive_grid
    outer_ports = _outer_center_ports(len(root_grid))
    crossing = _shortest_paths_from_port(
        root_grid,
        port_distances,
        start=outer_ports[Side.LEFT],
        targets={outer_ports[Side.RIGHT]: Side.RIGHT},
    )
    return crossing[Side.RIGHT]


def part_one(text: str) -> int:
    """Return fewest steps from left to right edge after 8 expansions."""
    return _shortest_crossing(text, expansions=RECURSIVE_EXPANSIONS)


def part_two(text: str) -> None:
    """Return None; Day 12 Part 2 has no additional puzzle computation."""
    del text


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
