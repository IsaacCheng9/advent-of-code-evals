"""Advent of Code 2026 Day 12: Unfathomable Workshop.

Each room type defines a square recursive template and a square mundane wall
grid with a single opening on each outer wall. Provided no non-center outer
doorway of an expanded room connects to any other outer doorway, every simple
path across a room enters and leaves each sub-room solely through its four
center doorways. Each expansion level can therefore be summarized as a 4-node
weighted door graph per room type, lifted inductively from level 0 (mundane)
through ``expansions + 1`` levels.
"""

import heapq
import re
from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import NamedTuple

START_ROOM = "T"
DEFAULT_EXPANSIONS = 8
OPEN_CELL = "."
ROOM_HEADER_RE = re.compile(r'Room "(.)":')


class Side(StrEnum):
    """Cardinal side of a square room."""

    NORTH = "N"
    SOUTH = "S"
    WEST = "W"
    EAST = "E"


OPPOSITE_SIDE: dict[Side, Side] = {
    Side.NORTH: Side.SOUTH,
    Side.SOUTH: Side.NORTH,
    Side.WEST: Side.EAST,
    Side.EAST: Side.WEST,
}

SIDE_DELTA: dict[Side, tuple[int, int]] = {
    Side.NORTH: (-1, 0),
    Side.SOUTH: (1, 0),
    Side.WEST: (0, -1),
    Side.EAST: (0, 1),
}

# Undirected symmetry lets 3 single-source runs recover all 6 unordered pairs.
SYMMETRIC_SOURCE_SIDES: tuple[Side, ...] = tuple(Side)[:-1]

type DoorGraph = dict[Side, dict[Side, int]]
type DoorConnectivity = dict[str, dict[Side, frozenset[Side]]]


@dataclass(frozen=True, slots=True)
class Room:
    """Recursive template and mundane wall layout for one room type."""

    name: str
    recursive: tuple[str, ...]
    mundane: tuple[str, ...]


class DoorNode(NamedTuple):
    """Doorway on one outer side of the sub-room at ``(row, col)``."""

    row: int
    col: int
    side: Side


def _parse_square_grid(section: str, label: str) -> tuple[str, ...]:
    """Parse and validate a non-empty square character grid."""
    rows = tuple(line.strip() for line in section.splitlines() if line.strip())
    size = len(rows)
    if size == 0 or any(len(row) != size for row in rows):
        msg = f"{label} must be a non-empty square grid"
        raise ValueError(msg)
    return rows


def _parse_schematic(text: str) -> dict[str, Room]:
    """Parse room definitions into validated ``Room`` objects.

    Args:
        text: Raw puzzle schematic text.

    Returns:
        Mapping from single-character room name to its ``Room`` definition.

    Raises:
        ValueError: If the schematic is malformed, has duplicate or unknown
            room names, or has mismatched or even-sized recursive grids.
    """
    stripped = text.strip()
    if not stripped:
        msg = "Schematic text is empty"
        raise ValueError(msg)

    rooms: dict[str, Room] = {}
    for block in re.split(r"\n\s*\n(?=Room )", stripped):
        sections = re.split(r"\n\s*\n", block.strip())
        if len(sections) != 3:
            msg = f"Expected header and two grids in room block: {block!r}"
            raise ValueError(msg)

        header = sections[0].strip()
        match = ROOM_HEADER_RE.fullmatch(header)
        if not match:
            msg = f"Unexpected room header: {header!r}"
            raise ValueError(msg)

        name = match.group(1)
        if name in rooms:
            msg = f"Duplicate definition for room {name!r}"
            raise ValueError(msg)

        recursive = _parse_square_grid(sections[1], f"Room {name!r} recursive grid")
        mundane = _parse_square_grid(sections[2], f"Room {name!r} mundane grid")
        rooms[name] = Room(name=name, recursive=recursive, mundane=mundane)

    rec_sizes = {len(room.recursive) for room in rooms.values()}
    if len(rec_sizes) != 1:
        msg = f"Expected uniform recursive grid size, found {sorted(rec_sizes)}"
        raise ValueError(msg)
    rec_size = next(iter(rec_sizes))
    if rec_size % 2 == 0:
        msg = f"Recursive grid size must be odd for center doorways: {rec_size}"
        raise ValueError(msg)

    mundane_sizes = {len(room.mundane) for room in rooms.values()}
    if len(mundane_sizes) != 1:
        msg = f"Expected uniform mundane grid size, found {sorted(mundane_sizes)}"
        raise ValueError(msg)

    for room in rooms.values():
        unknown = {ch for row in room.recursive for ch in row if ch not in rooms}
        if unknown:
            msg = f"Room {room.name!r} references unknown rooms: {sorted(unknown)}"
            raise ValueError(msg)

    return rooms


def _find_mundane_doors(grid: tuple[str, ...]) -> dict[Side, tuple[int, int]]:
    """Locate the unique opening on each outer wall of a mundane grid."""
    size = len(grid)
    last = size - 1
    candidates: dict[Side, list[tuple[int, int]]] = {
        Side.NORTH: [(0, c) for c in range(size) if grid[0][c] == OPEN_CELL],
        Side.SOUTH: [(last, c) for c in range(size) if grid[last][c] == OPEN_CELL],
        Side.WEST: [(r, 0) for r in range(size) if grid[r][0] == OPEN_CELL],
        Side.EAST: [(r, last) for r in range(size) if grid[r][last] == OPEN_CELL],
    }

    doors: dict[Side, tuple[int, int]] = {}
    for side, cells in candidates.items():
        if len(cells) != 1:
            msg = f"Expected 1 opening on side {side}, found {len(cells)}"
            raise ValueError(msg)
        doors[side] = cells[0]
    return doors


def _mundane_door_graph(
    grid: tuple[str, ...],
    doors: dict[Side, tuple[int, int]],
) -> DoorGraph:
    """Compute shortest step counts between the four outer mundane doorways."""
    size = len(grid)
    graph: DoorGraph = {side: {} for side in Side}

    for start_side in SYMMETRIC_SOURCE_SIDES:
        start_pos = doors[start_side]
        queue: deque[tuple[int, int]] = deque([start_pos])
        dist = {start_pos: 0}

        while queue:
            row, col = queue.popleft()
            next_dist = dist[(row, col)] + 1
            for dr, dc in SIDE_DELTA.values():
                nr, nc = row + dr, col + dc
                if (
                    0 <= nr < size
                    and 0 <= nc < size
                    and grid[nr][nc] == OPEN_CELL
                    and (nr, nc) not in dist
                ):
                    dist[(nr, nc)] = next_dist
                    queue.append((nr, nc))

        for end_side, end_pos in doors.items():
            if end_side != start_side and end_pos in dist:
                steps = dist[end_pos]
                graph[start_side][end_side] = steps
                graph[end_side][start_side] = steps

    return graph


def _build_mundane_graphs(rooms: dict[str, Room]) -> dict[str, DoorGraph]:
    """Build level-0 door graphs and verify doorway alignment across rooms.

    Adjacent mundane rooms connect across a shared edge only when opposing
    doorways sit at the same coordinate along that edge.

    Args:
        rooms: Parsed room definitions.

    Returns:
        Level-0 (mundane) door graph for each room name.

    Raises:
        ValueError: If any room lacks a unique doorway per wall or has
            misaligned doorway coordinates relative to other rooms.
    """
    graphs: dict[str, DoorGraph] = {}
    expected_alignment: tuple[int, int] | None = None

    for name, room in rooms.items():
        doors = _find_mundane_doors(room.mundane)
        north_col = doors[Side.NORTH][1]
        south_col = doors[Side.SOUTH][1]
        west_row = doors[Side.WEST][0]
        east_row = doors[Side.EAST][0]
        if north_col != south_col or west_row != east_row:
            msg = f"Room {name!r} has misaligned opposing mundane doorways"
            raise ValueError(msg)

        alignment = (north_col, west_row)
        if expected_alignment is None:
            expected_alignment = alignment
        elif alignment != expected_alignment:
            msg = (
                f"Room {name!r} doorway offsets {alignment} do not match "
                f"{expected_alignment}"
            )
            raise ValueError(msg)

        graphs[name] = _mundane_door_graph(room.mundane, doors)

    return graphs


def _center_doors(size: int) -> dict[Side, DoorNode]:
    """Return the four center outer-boundary doorway nodes for a grid."""
    mid = size // 2
    return {
        Side.NORTH: DoorNode(0, mid, Side.NORTH),
        Side.SOUTH: DoorNode(size - 1, mid, Side.SOUTH),
        Side.WEST: DoorNode(mid, 0, Side.WEST),
        Side.EAST: DoorNode(mid, size - 1, Side.EAST),
    }


def _iter_grid_neighbors(
    node: DoorNode,
    rec_grid: tuple[str, ...],
    sub_graphs: dict[str, DoorGraph],
) -> Iterator[tuple[DoorNode, int]]:
    """Yield ``(neighbor_node, step_cost)`` edges leaving ``node``.

    Transitions either cross the sub-room at ``(node.row, node.col)`` using
    its summarized door graph, or take a 1-step crossing across ``node.side``
    into the adjacent sub-room.
    """
    row, col, side = node
    for next_side, weight in sub_graphs[rec_grid[row][col]][side].items():
        yield DoorNode(row, col, next_side), weight

    size = len(rec_grid)
    dr, dc = SIDE_DELTA[side]
    nr, nc = row + dr, col + dc
    if 0 <= nr < size and 0 <= nc < size:
        yield DoorNode(nr, nc, OPPOSITE_SIDE[side]), 1


def _verify_center_door_invariant(
    rec_grid: tuple[str, ...],
    sub_graphs: dict[str, DoorGraph],
) -> None:
    """Verify no non-center outer doorway connects to another outer doorway.

    When every room satisfies this invariant at level k, no simple path
    between distinct outer doorways of a level-(k+1) room can enter, exit, or
    cross any sub-room through a non-center doorway. The 4-door summary is
    therefore exact at all higher levels.

    Args:
        rec_grid: Square recursive template of sub-room names.
        sub_graphs: Door graphs for each room at level k.

    Raises:
        ValueError: If any non-center outer doorway reaches another outer
            doorway.
    """
    size = len(rec_grid)
    boundary: list[DoorNode] = [
        *(DoorNode(0, c, Side.NORTH) for c in range(size)),
        *(DoorNode(size - 1, c, Side.SOUTH) for c in range(size)),
        *(DoorNode(r, 0, Side.WEST) for r in range(size)),
        *(DoorNode(r, size - 1, Side.EAST) for r in range(size)),
    ]
    boundary_set = set(boundary)
    center_set = set(_center_doors(size).values())
    visited_boundary: set[DoorNode] = set()

    for start in boundary:
        if start in visited_boundary:
            continue
        queue: deque[DoorNode] = deque([start])
        seen = {start}
        reached_boundary: set[DoorNode] = set()

        while queue:
            node = queue.popleft()
            if node in boundary_set:
                reached_boundary.add(node)
            for neighbor, _ in _iter_grid_neighbors(node, rec_grid, sub_graphs):
                if neighbor not in seen:
                    seen.add(neighbor)
                    queue.append(neighbor)

        visited_boundary.update(reached_boundary)
        if len(reached_boundary) > 1 and not reached_boundary.issubset(center_set):
            msg = (
                "Non-center boundary doorway connected across room: "
                f"{sorted(reached_boundary)}"
            )
            raise ValueError(msg)


def _shortest_paths_to_targets(
    start: DoorNode,
    targets: set[DoorNode],
    rec_grid: tuple[str, ...],
    sub_graphs: dict[str, DoorGraph],
) -> dict[DoorNode, int]:
    """Run Dijkstra from ``start`` until all reachable ``targets`` settle.

    Args:
        start: Starting doorway node.
        targets: Destination doorway nodes to find shortest paths to.
        rec_grid: Square recursive template of sub-room names.
        sub_graphs: Door graphs for each room at the previous level.

    Returns:
        Mapping from each reachable target node to its minimum step count.
    """
    heap: list[tuple[int, DoorNode]] = [(0, start)]
    dist = {start: 0}
    remaining = set(targets)

    while heap and remaining:
        cur_dist, node = heapq.heappop(heap)
        if cur_dist > dist[node]:
            continue
        remaining.discard(node)
        if not remaining:
            break

        for neighbor, weight in _iter_grid_neighbors(node, rec_grid, sub_graphs):
            next_dist = cur_dist + weight
            if neighbor not in dist or next_dist < dist[neighbor]:
                dist[neighbor] = next_dist
                heapq.heappush(heap, (next_dist, neighbor))

    return {target: dist[target] for target in targets if target in dist}


def _expanded_door_graph(
    rec_grid: tuple[str, ...],
    sub_graphs: dict[str, DoorGraph],
) -> DoorGraph:
    """Compute center-doorway shortest paths for one room at the next level.

    Args:
        rec_grid: Square recursive template of sub-room names.
        sub_graphs: Door graphs for each room at level k.

    Returns:
        Symmetric 4-door shortest-path graph at level k + 1.
    """
    center_doors = _center_doors(len(rec_grid))
    graph: DoorGraph = {side: {} for side in Side}

    for start_side in SYMMETRIC_SOURCE_SIDES:
        start_node = center_doors[start_side]
        target_sides = {
            node: side
            for side, node in center_doors.items()
            if side != start_side and side not in graph[start_side]
        }
        if not target_sides:
            continue
        reached = _shortest_paths_to_targets(
            start_node, set(target_sides), rec_grid, sub_graphs
        )
        for end_node, steps in reached.items():
            end_side = target_sides[end_node]
            graph[start_side][end_side] = steps
            graph[end_side][start_side] = steps

    return graph


def _expand_level(
    rooms: dict[str, Room],
    sub_graphs: dict[str, DoorGraph],
    *,
    verify_invariant: bool,
) -> dict[str, DoorGraph]:
    """Lift all room door graphs from level k to level k + 1."""
    next_graphs: dict[str, DoorGraph] = {}
    for name, room in rooms.items():
        if verify_invariant:
            _verify_center_door_invariant(room.recursive, sub_graphs)
        next_graphs[name] = _expanded_door_graph(room.recursive, sub_graphs)
    return next_graphs


def _connectivity_signature(graphs: dict[str, DoorGraph]) -> DoorConnectivity:
    """Capture unweighted door reachability across all rooms."""
    return {
        name: {side: frozenset(neighbors) for side, neighbors in graph.items()}
        for name, graph in graphs.items()
    }


def solve(text: str, expansions: int = DEFAULT_EXPANSIONS) -> int:
    """Find the shortest path from leftmost to rightmost column of room 'T'.

    Args:
        text: Raw puzzle schematic text.
        expansions: Number of recursive expansions before mundane deployment.

    Returns:
        Fewest steps from any leftmost-column opening to any rightmost-column
        opening.

    Raises:
        ValueError: If ``expansions`` is negative, room 'T' is missing, or no
            path crosses room 'T' from west to east.
    """
    if expansions < 0:
        msg = f"expansions must be non-negative, got {expansions}"
        raise ValueError(msg)

    rooms = _parse_schematic(text)
    if START_ROOM not in rooms:
        msg = f"Start room {START_ROOM!r} not found in schematic"
        raise ValueError(msg)

    graphs = _build_mundane_graphs(rooms)

    # Level 0 is mundane; level 1 is room T with 0 recursive expansions;
    # level (expansions + 1) applies the requested recursive expansions.
    prev_connectivity: DoorConnectivity | None = None
    for _ in range(expansions + 1):
        # Invariant verification depends only on unweighted connectivity, so
        # once connectivity stabilizes it continues to hold by induction.
        cur_connectivity = _connectivity_signature(graphs)
        should_verify = (
            prev_connectivity is None or cur_connectivity != prev_connectivity
        )
        graphs = _expand_level(rooms, graphs, verify_invariant=should_verify)
        prev_connectivity = cur_connectivity

    west_edges = graphs[START_ROOM][Side.WEST]
    if Side.EAST not in west_edges:
        msg = f"No path connects the west and east sides of room {START_ROOM!r}"
        raise ValueError(msg)
    return west_edges[Side.EAST]


def part_one(text: str) -> int:
    """Solve Part 1: shortest path across room 'T' after 8 expansions.

    Args:
        text: Raw puzzle schematic text.

    Returns:
        Minimum number of steps from the leftmost column to the rightmost
        column.
    """
    return solve(text, expansions=DEFAULT_EXPANSIONS)


def part_two(text: str) -> None:
    """Return None for Part 2, which awards the final star without a puzzle.

    Args:
        text: Raw puzzle schematic text (unused).

    Returns:
        None.
    """
    return


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
