"""Advent of Code 2026 Day 12: Unfathomable Workshop.

Solve shortest-path traversal across recursively expanded rooms by computing
bottom-up shortest distances between each room's four center doorways.
"""

import heapq
import re
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

type Side = Literal["N", "S", "W", "E"]
type Grid = tuple[str, ...]
type Position = tuple[int, int]
type DoorState = tuple[int, int, Side]
type DoorGraph = dict[Side, list[tuple[Side, int]]]

SIDES: tuple[Side, ...] = ("N", "S", "W", "E")
OPPOSITE: dict[Side, Side] = {"N": "S", "S": "N", "W": "E", "E": "W"}
DELTAS: dict[Side, tuple[int, int]] = {
    "N": (-1, 0),
    "S": (1, 0),
    "W": (0, -1),
    "E": (0, 1),
}

OPEN_CELL = "."
ROOT_ROOM = "T"
PART_ONE_EXPANSIONS = 8
ROOM_HEADER_RE = re.compile(r'Room "(.)":')


@dataclass(frozen=True, slots=True)
class Room:
    """Recursive template and mundane floor plan for one room type."""

    name: str
    recursive: Grid
    mundane: Grid

    @property
    def size(self) -> int:
        """Return the side length of the square room grids."""
        return len(self.recursive)


def _parse_schematic(text: str) -> dict[str, Room]:
    """Parse room definitions into validated recursive and mundane grids.

    Args:
        text: Raw puzzle schematic text.

    Returns:
        Mapping from single-character room name to its parsed Room definition.

    Raises:
        ValueError: If the schematic is empty, malformed, has duplicate room
            names, references an undefined room, or contains non-square or
            even-sized room grids.
    """
    stripped = text.strip()
    if not stripped:
        raise ValueError("Schematic text is empty")

    rooms: dict[str, Room] = {}
    blocks = re.split(r"\n\s*\n(?=Room )", stripped)
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        match = ROOM_HEADER_RE.fullmatch(lines[0])
        if not match:
            msg = f"Unexpected room header: {lines[0]!r}"
            raise ValueError(msg)

        name = match.group(1)
        if name in rooms:
            msg = f"Duplicate room definition: {name!r}"
            raise ValueError(msg)

        grid_lines = lines[1:]
        if not grid_lines or len(grid_lines) % 2 != 0:
            msg = f"Room {name!r} must have two equal-sized grids"
            raise ValueError(msg)

        size = len(grid_lines) // 2
        if size % 2 == 0:
            msg = f"Room {name!r} grid size must be odd, got {size}"
            raise ValueError(msg)

        recursive = tuple(grid_lines[:size])
        mundane = tuple(grid_lines[size:])
        if any(len(row) != size for row in recursive) or any(
            len(row) != size for row in mundane
        ):
            msg = f"Room {name!r} grids must be {size}x{size} squares"
            raise ValueError(msg)

        rooms[name] = Room(name=name, recursive=recursive, mundane=mundane)

    for room in rooms.values():
        unknown = {cell for row in room.recursive for cell in row if cell not in rooms}
        if unknown:
            msg = f"Room {room.name!r} references unknown rooms: {sorted(unknown)}"
            raise ValueError(msg)

    return rooms


def _center_doors(size: int) -> dict[Side, DoorState]:
    """Return the four center outer-boundary doorway states for a square grid.

    Args:
        size: Side length of the square grid (must be odd).

    Returns:
        Mapping from each side to its center (row, col, side) doorway state.
    """
    mid = size // 2
    return {
        "N": (0, mid, "N"),
        "S": (size - 1, mid, "S"),
        "W": (mid, 0, "W"),
        "E": (mid, size - 1, "E"),
    }


def _mundane_doors(grid: Grid) -> dict[Side, Position]:
    """Locate and validate the single center doorway on each outer wall.

    Args:
        grid: Square mundane grid of walls ('#') and open spaces ('.').

    Returns:
        Mapping from each side to its doorway (row, col) position.

    Raises:
        ValueError: If any outer wall does not have exactly one opening at its
            midpoint.
    """
    size = len(grid)
    mid = size // 2
    expected: dict[Side, Position] = {
        "N": (0, mid),
        "S": (size - 1, mid),
        "W": (mid, 0),
        "E": (mid, size - 1),
    }
    openings: dict[Side, list[Position]] = {
        "N": [(0, c) for c in range(size) if grid[0][c] == OPEN_CELL],
        "S": [(size - 1, c) for c in range(size) if grid[size - 1][c] == OPEN_CELL],
        "W": [(r, 0) for r in range(size) if grid[r][0] == OPEN_CELL],
        "E": [(r, size - 1) for r in range(size) if grid[r][size - 1] == OPEN_CELL],
    }
    doors: dict[Side, Position] = {}
    for side, cells in openings.items():
        if cells != [expected[side]]:
            msg = (
                f"Expected a single center opening at {expected[side]} on side "
                f"{side}, found {cells}"
            )
            raise ValueError(msg)
        doors[side] = cells[0]
    return doors


def _mundane_door_graph(grid: Grid) -> DoorGraph:
    """Compute shortest-path step counts between a mundane room's four doors.

    Args:
        grid: Square mundane grid of walls ('#') and open spaces ('.').

    Returns:
        Adjacency list mapping each side to (other_side, steps) pairs.
    """
    size = len(grid)
    doors = _mundane_doors(grid)
    graph: DoorGraph = {side: [] for side in SIDES}

    # Undirected shortest paths are symmetric; three sources cover all pairs.
    for idx, start_side in enumerate(SIDES[:-1]):
        start_pos = doors[start_side]
        queue: deque[Position] = deque([start_pos])
        dist: dict[Position, int] = {start_pos: 0}
        while queue:
            row, col = queue.popleft()
            next_dist = dist[(row, col)] + 1
            for dr, dc in DELTAS.values():
                nr, nc = row + dr, col + dc
                if (
                    0 <= nr < size
                    and 0 <= nc < size
                    and grid[nr][nc] == OPEN_CELL
                    and (nr, nc) not in dist
                ):
                    dist[(nr, nc)] = next_dist
                    queue.append((nr, nc))

        for end_side in SIDES[idx + 1 :]:
            end_pos = doors[end_side]
            if end_pos in dist:
                steps = dist[end_pos]
                graph[start_side].append((end_side, steps))
                graph[end_side].append((start_side, steps))
    return graph


def _verify_center_door_invariant(
    grid: Grid,
    subroom_graphs: dict[str, DoorGraph],
    center_doors: set[DoorState],
) -> None:
    """Verify no non-center outer doorway connects to another outer doorway.

    When every room satisfies this invariant at level k, any simple path
    between distinct boundary cells of a level-(k+1) room enters and exits
    each sub-room only through its four center doorways, making the 4-door
    distance summary exact at all recursion levels.

    Args:
        grid: Square recursive grid of sub-room names.
        subroom_graphs: Doorway adjacency lists for each room at level k.
        center_doors: The four center outer-boundary (row, col, side) states.

    Raises:
        ValueError: If any non-center outer doorway reaches another outer
            doorway.
    """
    size = len(grid)
    boundary: list[DoorState] = (
        [(0, c, "N") for c in range(size)]
        + [(size - 1, c, "S") for c in range(size)]
        + [(r, 0, "W") for r in range(size)]
        + [(r, size - 1, "E") for r in range(size)]
    )
    boundary_set = set(boundary)
    visited_boundary: set[DoorState] = set()

    for start in boundary:
        if start in visited_boundary:
            continue
        queue: deque[DoorState] = deque([start])
        seen: set[DoorState] = {start}
        reached_boundary: set[DoorState] = set()
        while queue:
            row, col, side = queue.popleft()
            state = (row, col, side)
            if state in boundary_set:
                reached_boundary.add(state)

            for next_side, _ in subroom_graphs[grid[row][col]][side]:
                nxt = (row, col, next_side)
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)

            dr, dc = DELTAS[side]
            nr, nc = row + dr, col + dc
            if 0 <= nr < size and 0 <= nc < size:
                nxt = (nr, nc, OPPOSITE[side])
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)

        visited_boundary.update(reached_boundary)
        if len(reached_boundary) > 1 and not reached_boundary.issubset(center_doors):
            msg = (
                "Non-center boundary doorway connected across room: "
                f"{sorted(reached_boundary)}"
            )
            raise ValueError(msg)


def _shortest_paths_from_door(
    grid: Grid,
    subroom_graphs: dict[str, DoorGraph],
    start: DoorState,
) -> dict[DoorState, int]:
    """Run Dijkstra across a recursive room's sub-room doorway graph.

    Args:
        grid: Square recursive grid of sub-room names.
        subroom_graphs: Doorway adjacency lists for each sub-room type.
        start: Starting (row, col, side) doorway state.

    Returns:
        Shortest step counts from start to every reachable doorway state.
    """
    size = len(grid)
    heap: list[tuple[int, DoorState]] = [(0, start)]
    dist: dict[DoorState, int] = {start: 0}

    while heap:
        cur_dist, state = heapq.heappop(heap)
        if cur_dist > dist[state]:
            continue
        row, col, side = state

        # Traverse inside the current sub-room to its other reachable doors.
        for next_side, weight in subroom_graphs[grid[row][col]][side]:
            nxt = (row, col, next_side)
            next_dist = cur_dist + weight
            if nxt not in dist or next_dist < dist[nxt]:
                dist[nxt] = next_dist
                heapq.heappush(heap, (next_dist, nxt))

        # Step across the shared outer wall into the adjacent sub-room.
        dr, dc = DELTAS[side]
        nr, nc = row + dr, col + dc
        if 0 <= nr < size and 0 <= nc < size:
            nxt = (nr, nc, OPPOSITE[side])
            next_dist = cur_dist + 1
            if nxt not in dist or next_dist < dist[nxt]:
                dist[nxt] = next_dist
                heapq.heappush(heap, (next_dist, nxt))

    return dist


def _room_door_graph(
    grid: Grid,
    subroom_graphs: dict[str, DoorGraph],
    center_doors: dict[Side, DoorState],
) -> DoorGraph:
    """Compute shortest distances between the four center doors of one room.

    Args:
        grid: Square recursive grid of sub-room names.
        subroom_graphs: Doorway adjacency lists for each sub-room type.
        center_doors: Mapping from side to center outer-boundary doorway state.

    Returns:
        Symmetric door-to-door adjacency list for the expanded room.
    """
    graph: DoorGraph = {side: [] for side in SIDES}
    # Undirected shortest paths are symmetric; three sources cover all pairs.
    for idx, start_side in enumerate(SIDES[:-1]):
        reached = _shortest_paths_from_door(
            grid, subroom_graphs, center_doors[start_side]
        )
        for end_side in SIDES[idx + 1 :]:
            end_state = center_doors[end_side]
            if end_state in reached:
                steps = reached[end_state]
                graph[start_side].append((end_side, steps))
                graph[end_side].append((start_side, steps))
    return graph


def _expand_level(
    rooms: dict[str, Room],
    prev_graphs: dict[str, DoorGraph],
    *,
    verify_invariant: bool = True,
) -> dict[str, DoorGraph]:
    """Compute center-doorway shortest paths for one higher expansion level.

    Args:
        rooms: Parsed room definitions.
        prev_graphs: Doorway adjacency lists for each room at level k.
        verify_invariant: Whether to verify the center-door boundary invariant.

    Returns:
        Doorway adjacency lists for each room at level k + 1.
    """
    next_graphs: dict[str, DoorGraph] = {}
    for name, room in rooms.items():
        center_doors = _center_doors(room.size)
        if verify_invariant:
            _verify_center_door_invariant(
                room.recursive, prev_graphs, set(center_doors.values())
            )
        next_graphs[name] = _room_door_graph(room.recursive, prev_graphs, center_doors)
    return next_graphs


def _connectivity_signature(
    graphs: dict[str, DoorGraph],
) -> dict[str, dict[Side, frozenset[Side]]]:
    """Extract unweighted doorway connectivity for each room."""
    return {
        name: {
            side: frozenset(target for target, _ in edges)
            for side, edges in graph.items()
        }
        for name, graph in graphs.items()
    }


def solve(text: str, expansions: int = PART_ONE_EXPANSIONS) -> int:
    """Find the shortest path from leftmost to rightmost column of room 'T'.

    Args:
        text: Raw puzzle schematic text.
        expansions: Number of recursive expansions before mundane deployment.

    Returns:
        Fewest steps from any leftmost-column opening to any rightmost-column
        opening.

    Raises:
        ValueError: If expansions is negative, room 'T' is missing, or no path
            crosses it from west to east.
    """
    if expansions < 0:
        msg = f"Number of expansions must be non-negative, got {expansions}"
        raise ValueError(msg)

    rooms = _parse_schematic(text)
    if ROOT_ROOM not in rooms:
        msg = f"Missing root room {ROOT_ROOM!r} in schematic"
        raise ValueError(msg)

    graphs: dict[str, DoorGraph] = {
        name: _mundane_door_graph(room.mundane) for name, room in rooms.items()
    }

    # Level 0 is mundane; level 1 is room T with 0 recursive expansions;
    # level (expansions + 1) applies the requested recursive expansions.
    prev_conn: dict[str, dict[Side, frozenset[Side]]] | None = None
    for _ in range(expansions + 1):
        # Once connectivity stabilizes, the boundary invariant holds by
        # induction for all deeper levels.
        cur_conn = _connectivity_signature(graphs)
        should_verify = prev_conn is None or cur_conn != prev_conn
        graphs = _expand_level(rooms, graphs, verify_invariant=should_verify)
        prev_conn = cur_conn

    west_to_east = dict(graphs[ROOT_ROOM]["W"]).get("E")
    if west_to_east is None:
        raise ValueError("No path connects the leftmost and rightmost columns")
    return west_to_east


def part_one(text: str) -> int:
    """Solve Part 1: shortest path across room 'T' after 8 expansions.

    Args:
        text: Raw puzzle schematic text.

    Returns:
        Minimum number of steps from leftmost column to rightmost column.
    """
    return solve(text, expansions=PART_ONE_EXPANSIONS)


def part_two(text: str) -> None:
    """Return None because Day 12 Part 2 is a story epilogue with no puzzle.

    Args:
        text: Raw puzzle schematic text (unused).

    Returns:
        None.
    """
    del text


if __name__ == "__main__":
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parent / "input.txt"
    )
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
