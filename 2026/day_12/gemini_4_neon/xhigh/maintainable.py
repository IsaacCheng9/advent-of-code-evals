"""Solve Advent of Code 2026 Day 12: Unfathomable Workshop.

Contract each room bottom-up into the pairwise shortest-path distances between
its four outer center doorways. After verifying that non-center outer doorways
cannot reach any other outer doorway, each recursive expansion replaces every
subroom with its contracted 4-port summary and contracts the resulting grid
again. Finally, run multi-source Dijkstra from the leftmost column to the
rightmost column of the root room.
"""

import heapq
import re
import sys
from collections import deque
from collections.abc import Iterable
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path
from typing import NamedTuple

ROOT_ROOM = "T"
DEFAULT_EXPANSIONS = 8

_ROOM_HEADER_RE = re.compile(r'Room "(.)":')
_CARDINAL_DELTAS = ((-1, 0), (1, 0), (0, -1), (0, 1))

type WeightedAdjacency = list[list[tuple[int, int]]]


class Side(IntEnum):
    """Cardinal side of a square room."""

    NORTH = 0
    SOUTH = 1
    WEST = 2
    EAST = 3


_ALL_SIDES = tuple(Side)


class DoorEdge(NamedTuple):
    """Undirected shortest-path distance between two doorways of a room."""

    start: Side
    end: Side
    steps: int


class DoorOpenings(NamedTuple):
    """Positions of the single doorway on each outer wall of a mundane room."""

    north_col: int
    south_col: int
    west_row: int
    east_row: int

    def coords(self, size: int) -> dict[Side, tuple[int, int]]:
        """Return ``(row, col)`` coordinates for all four doorways."""
        last = size - 1
        return {
            Side.NORTH: (0, self.north_col),
            Side.SOUTH: (last, self.south_col),
            Side.WEST: (self.west_row, 0),
            Side.EAST: (self.east_row, last),
        }


@dataclass(frozen=True, slots=True)
class RoomSchematic:
    """Recursive room template and mundane wall layout for one room type."""

    name: str
    recursive_grid: tuple[str, ...]
    mundane_grid: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class RoomGraph:
    """Doorway connectivity graph for a square grid of subrooms.

    Each subroom at ``(row, col)`` owns four doorway nodes indexed as
    ``(row * size + col) * 4 + side``.
    """

    size: int
    adjacency: WeightedAdjacency

    @classmethod
    def empty(cls, size: int) -> RoomGraph:
        """Create an edgeless doorway graph for a ``size x size`` grid."""
        return cls(size=size, adjacency=[[] for _ in range(4 * size * size)])

    def node(self, row: int, col: int, side: Side) -> int:
        """Return the node index for a subroom's doorway on ``side``."""
        return (row * self.size + col) * 4 + side

    def add_edge(self, u: int, v: int, weight: int) -> None:
        """Add an undirected weighted edge between two doorway nodes."""
        self.adjacency[u].append((v, weight))
        self.adjacency[v].append((u, weight))

    def _boundary_node(self, side: Side, offset: int) -> int:
        """Return the outer doorway node at ``offset`` along ``side``."""
        last = self.size - 1
        match side:
            case Side.NORTH:
                return self.node(0, offset, Side.NORTH)
            case Side.SOUTH:
                return self.node(last, offset, Side.SOUTH)
            case Side.WEST:
                return self.node(offset, 0, Side.WEST)
            case Side.EAST:
                return self.node(offset, last, Side.EAST)

    def outer_doors(self, side: Side) -> list[int]:
        """Return all outer doorway node indices along ``side``."""
        return [self._boundary_node(side, offset) for offset in range(self.size)]

    def center_door(self, side: Side) -> int:
        """Return the center outer doorway node index along ``side``."""
        return self._boundary_node(side, self.size // 2)


def _parse_rooms(text: str) -> dict[str, RoomSchematic]:
    """Parse room schematics and validate grid dimensions and references.

    Args:
        text: Raw puzzle input containing room definitions.

    Returns:
        Mapping from single-character room name to its ``RoomSchematic``.

    Raises:
        ValueError: If headers, grids, dimensions, tiles, or room references
            are invalid.
    """
    blocks = [
        [line.strip() for line in chunk.splitlines() if line.strip()]
        for chunk in re.split(r"\n\s*\n", text.strip())
        if chunk.strip()
    ]
    rooms: dict[str, RoomSchematic] = {}
    block_iter = iter(blocks)

    for header_block in block_iter:
        match = _ROOM_HEADER_RE.fullmatch(header_block[0])
        if match is None:
            raise ValueError(f"Expected room header, got: {header_block[0]!r}")
        name = match.group(1)
        if name in rooms:
            raise ValueError(f"Duplicate room definition: {name!r}")

        # Support schematics with or without a blank line after the header.
        if len(header_block) > 1:
            rec_grid = tuple(header_block[1:])
        else:
            rec_block = next(block_iter, None)
            if rec_block is None:
                raise ValueError(f"Missing recursive grid for room {name!r}")
            rec_grid = tuple(rec_block)

        mun_block = next(block_iter, None)
        if mun_block is None:
            raise ValueError(f"Missing mundane grid for room {name!r}")
        mun_grid = tuple(mun_block)

        rooms[name] = RoomSchematic(
            name=name,
            recursive_grid=rec_grid,
            mundane_grid=mun_grid,
        )

    _validate_rooms(rooms)
    return rooms


def _validate_rooms(rooms: dict[str, RoomSchematic]) -> None:
    """Validate uniform square grids, mundane tiles, and room references."""
    if not rooms:
        raise ValueError("No rooms parsed from input")

    first = next(iter(rooms.values()))
    rec_size = len(first.recursive_grid)
    mun_size = len(first.mundane_grid)

    for room in rooms.values():
        if len(room.recursive_grid) != rec_size or any(
            len(row) != rec_size for row in room.recursive_grid
        ):
            raise ValueError(f"Non-uniform recursive grid in room {room.name!r}")
        if len(room.mundane_grid) != mun_size or any(
            len(row) != mun_size for row in room.mundane_grid
        ):
            raise ValueError(f"Non-uniform mundane grid in room {room.name!r}")
        if any(cell not in ".#" for row in room.mundane_grid for cell in row):
            raise ValueError(f"Invalid mundane tile in room {room.name!r}")
        for row in room.recursive_grid:
            for subroom in row:
                if subroom not in rooms:
                    raise ValueError(
                        f"Unknown subroom {subroom!r} in room {room.name!r}"
                    )


def _single_opening(cells: Iterable[str], wall: str, room_name: str) -> int:
    """Return the index of the unique '.' opening along one outer wall."""
    indices = [idx for idx, cell in enumerate(cells) if cell == "."]
    if len(indices) != 1:
        raise ValueError(
            f"Room {room_name!r} {wall} wall must have 1 opening, found {len(indices)}"
        )
    return indices[0]


def _find_mundane_openings(
    grid: tuple[str, ...],
    room_name: str,
) -> DoorOpenings:
    """Locate and validate the four aligned non-corner outer doorways."""
    size = len(grid)
    openings = DoorOpenings(
        north_col=_single_opening(grid[0], "north", room_name),
        south_col=_single_opening(grid[-1], "south", room_name),
        west_row=_single_opening((row[0] for row in grid), "west", room_name),
        east_row=_single_opening((row[-1] for row in grid), "east", room_name),
    )
    if any(pos in (0, size - 1) for pos in openings):
        raise ValueError(
            f"Mundane doorway cannot lie on a corner in room {room_name!r}"
        )
    if (
        openings.north_col != openings.south_col
        or openings.west_row != openings.east_row
    ):
        raise ValueError(f"Misaligned doorways in room {room_name!r}")
    return openings


def _bfs_grid_distances(
    grid: tuple[str, ...],
    start: tuple[int, int],
) -> dict[tuple[int, int], int]:
    """Compute unweighted shortest distances from ``start`` over '.' cells."""
    size = len(grid)
    dists: dict[tuple[int, int], int] = {start: 0}
    queue = deque([start])

    while queue:
        row, col = queue.popleft()
        next_dist = dists[(row, col)] + 1
        for d_row, d_col in _CARDINAL_DELTAS:
            n_row, n_col = row + d_row, col + d_col
            if (
                0 <= n_row < size
                and 0 <= n_col < size
                and grid[n_row][n_col] == "."
                and (n_row, n_col) not in dists
            ):
                dists[(n_row, n_col)] = next_dist
                queue.append((n_row, n_col))

    return dists


def _mundane_door_edges(
    grid: tuple[str, ...],
    openings: DoorOpenings,
) -> tuple[DoorEdge, ...]:
    """Compute pairwise shortest-path distances between a room's four doors."""
    door_coords = openings.coords(len(grid))
    edges: list[DoorEdge] = []

    # Run BFS from N, S, and W to recover all six undirected doorway pairs.
    for idx, start_side in enumerate(_ALL_SIDES[:-1]):
        dists = _bfs_grid_distances(grid, door_coords[start_side])
        for end_side in _ALL_SIDES[idx + 1 :]:
            steps = dists.get(door_coords[end_side])
            if steps is not None:
                edges.append(DoorEdge(start_side, end_side, steps))

    return tuple(edges)


def _build_mundane_level(
    rooms: dict[str, RoomSchematic],
) -> dict[str, tuple[DoorEdge, ...]]:
    """Compute level-0 doorway summaries and verify uniform wall alignment."""
    level_edges: dict[str, tuple[DoorEdge, ...]] = {}
    reference_openings: DoorOpenings | None = None

    for name, room in rooms.items():
        openings = _find_mundane_openings(room.mundane_grid, name)
        if reference_openings is None:
            reference_openings = openings
        elif openings != reference_openings:
            raise ValueError(f"Inconsistent doorway alignment in room {name!r}")
        level_edges[name] = _mundane_door_edges(room.mundane_grid, openings)

    return level_edges


def _build_room_graph(
    recursive_grid: tuple[str, ...],
    subroom_edges: dict[str, tuple[DoorEdge, ...]],
) -> RoomGraph:
    """Build a recursive room's doorway graph from contracted subrooms."""
    size = len(recursive_grid)
    graph = RoomGraph.empty(size)

    for row, line in enumerate(recursive_grid):
        for col, subroom in enumerate(line):
            for edge in subroom_edges[subroom]:
                graph.add_edge(
                    graph.node(row, col, edge.start),
                    graph.node(row, col, edge.end),
                    edge.steps,
                )

            if row + 1 < size:
                graph.add_edge(
                    graph.node(row, col, Side.SOUTH),
                    graph.node(row + 1, col, Side.NORTH),
                    1,
                )

            if col + 1 < size:
                graph.add_edge(
                    graph.node(row, col, Side.EAST),
                    graph.node(row, col + 1, Side.WEST),
                    1,
                )

    return graph


def _verify_center_boundary_invariant(
    graph: RoomGraph,
    room_name: str,
) -> None:
    """Verify that no non-center outer doorway connects to another doorway.

    If every non-center outer doorway at level ``d`` is isolated from all other
    outer doorways of the room, then by induction any simple path crossing a
    level ``d + 1`` room can only enter and exit each subroom via its four
    center doorways.

    Args:
        graph: Doorway graph for the room at the current expansion level.
        room_name: Name of the room for error reporting.

    Raises:
        ValueError: If a non-center outer doorway can reach any other outer
            doorway.
    """
    all_outer = [node for side in Side for node in graph.outer_doors(side)]
    outer_doors = set(all_outer)
    center_doors = {graph.center_door(side) for side in Side}
    visited = bytearray(len(graph.adjacency))

    for start in all_outer:
        if start in center_doors or visited[start]:
            continue
        visited[start] = 1
        stack = [start]
        while stack:
            node = stack.pop()
            for neighbour, _ in graph.adjacency[node]:
                if not visited[neighbour]:
                    if neighbour in outer_doors:
                        raise ValueError(
                            f"Non-center boundary connection in room {room_name!r}"
                        )
                    visited[neighbour] = 1
                    stack.append(neighbour)


def _shortest_paths(
    adjacency: WeightedAdjacency,
    starts: Iterable[int],
    targets: AbstractSet[int],
    *,
    stop_at_first: bool = False,
) -> dict[int, int]:
    """Find shortest-path distances from ``starts`` to nodes in ``targets``.

    Args:
        adjacency: Weighted adjacency list keyed by node index.
        starts: Starting node indices, all initialised at distance 0.
        targets: Target node indices to settle.
        stop_at_first: Stop as soon as the closest reachable target is settled
            rather than settling every reachable target.

    Returns:
        Mapping from settled target node indices to their minimum distances.
    """
    if not targets:
        return {}

    dists: dict[int, int] = {node: 0 for node in starts}
    heap: list[tuple[int, int]] = [(0, node) for node in dists]
    heapq.heapify(heap)
    found: dict[int, int] = {}

    while heap:
        dist, node = heapq.heappop(heap)
        if dist > dists[node]:
            continue
        if node in targets:
            found[node] = dist
            if stop_at_first or len(found) == len(targets):
                break
        for neighbour, weight in adjacency[node]:
            next_dist = dist + weight
            prev_dist = dists.get(neighbour)
            if prev_dist is None or next_dist < prev_dist:
                dists[neighbour] = next_dist
                heapq.heappush(heap, (next_dist, neighbour))

    return found


def _contract_center_doors(graph: RoomGraph) -> tuple[DoorEdge, ...]:
    """Compute pairwise shortest-path distances among the four center doors."""
    center_nodes = {side: graph.center_door(side) for side in _ALL_SIDES}
    edges: list[DoorEdge] = []

    for idx, start_side in enumerate(_ALL_SIDES[:-1]):
        start_node = center_nodes[start_side]
        if not graph.adjacency[start_node]:
            continue
        target_sides = _ALL_SIDES[idx + 1 :]
        targets = {center_nodes[side] for side in target_sides}
        found = _shortest_paths(graph.adjacency, [start_node], targets)
        for end_side in target_sides:
            steps = found.get(center_nodes[end_side])
            if steps is not None:
                edges.append(DoorEdge(start_side, end_side, steps))

    return tuple(edges)


def _advance_level(
    rooms: dict[str, RoomSchematic],
    subroom_edges: dict[str, tuple[DoorEdge, ...]],
) -> dict[str, tuple[DoorEdge, ...]]:
    """Expand and contract every room by one recursive level."""
    next_edges: dict[str, tuple[DoorEdge, ...]] = {}
    for name, room in rooms.items():
        graph = _build_room_graph(room.recursive_grid, subroom_edges)
        _verify_center_boundary_invariant(graph, name)
        next_edges[name] = _contract_center_doors(graph)
    return next_edges


def _shortest_west_to_east(graph: RoomGraph) -> int:
    """Find minimum steps from any West outer doorway to any East doorway."""
    starts = graph.outer_doors(Side.WEST)
    targets = set(graph.outer_doors(Side.EAST))
    found = _shortest_paths(
        graph.adjacency,
        starts,
        targets,
        stop_at_first=True,
    )
    if not found:
        raise ValueError("No path from leftmost column to rightmost column")
    return next(iter(found.values()))


def _solve(text: str, expansions: int = DEFAULT_EXPANSIONS) -> int:
    """Compute fewest steps across the workshop after ``expansions`` steps.

    Args:
        text: Raw puzzle schematic text.
        expansions: Number of recursive expansions after the initial recursive
            deployment of room ``T``.

    Returns:
        Minimum steps from any empty space in the leftmost column to any empty
        space in the rightmost column.

    Raises:
        ValueError: If room schematics fail structural invariants,
            ``expansions`` is negative, or no crossing path exists.
    """
    if expansions < 0:
        raise ValueError(f"Expansion count must be non-negative: {expansions}")

    rooms = _parse_rooms(text)
    if ROOT_ROOM not in rooms:
        raise ValueError(f"Root room {ROOT_ROOM!r} not found in schematic")

    rec_size = len(rooms[ROOT_ROOM].recursive_grid)
    if expansions > 0 and rec_size % 2 == 0:
        raise ValueError(
            f"Recursive grid size must be odd for expansion, got {rec_size}"
        )

    subroom_edges = _build_mundane_level(rooms)
    for _ in range(expansions):
        subroom_edges = _advance_level(rooms, subroom_edges)

    root_graph = _build_room_graph(
        rooms[ROOT_ROOM].recursive_grid,
        subroom_edges,
    )
    return _shortest_west_to_east(root_graph)


def part_one(text: str) -> int:
    """Solve Part 1: shortest path across the workshop after 8 expansions.

    Args:
        text: Raw puzzle input text.

    Returns:
        Minimum number of steps from the leftmost column to the rightmost
        column.
    """
    return _solve(text, expansions=DEFAULT_EXPANSIONS)


def part_two(text: str) -> None:
    """Solve Part 2: Day 12 Part 2 is a story epilogue with no calculation.

    Args:
        text: Raw puzzle input text (unused).

    Returns:
        Always ``None``.
    """
    _ = text


def main() -> None:
    """Run the Day 12 solver against the puzzle input file."""
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    p2 = part_two(text)
    if p2 is not None:
        print(f"Part 2: {p2}")


if __name__ == "__main__":
    main()
