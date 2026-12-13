"""Solve Advent of Code 2026 Day 12: Unfathomable Workshop."""

from __future__ import annotations

import heapq
import re
import sys
from collections import deque
from pathlib import Path

NORTH = 0
SOUTH = 1
WEST = 2
EAST = 3

ROOT_ROOM = "T"
DEFAULT_EXPANSIONS = 8


def _parse_rooms(text: str) -> dict[str, tuple[list[str], list[str]]]:
    """Parse room schematics into recursive and mundane square grids.

    Args:
        text: Raw puzzle input containing room definitions.

    Returns:
        Mapping from single-character room name to ``(recursive_grid,
        mundane_grid)``.

    Raises:
        ValueError: If the schematic format or grid dimensions are invalid.
    """
    blocks = [
        [line.strip() for line in chunk.splitlines() if line.strip()]
        for chunk in re.split(r"\n\s*\n", text.strip())
        if chunk.strip()
    ]
    rooms: dict[str, tuple[list[str], list[str]]] = {}
    idx = 0
    while idx < len(blocks):
        header_block = blocks[idx]
        header = header_block[0]
        if not (header.startswith('Room "') and header.endswith('":')):
            raise ValueError(f"Expected room header, got: {header!r}")
        name = header[6:-2]
        if len(name) != 1:
            raise ValueError(f"Expected single-character room name: {name!r}")

        if len(header_block) > 1:
            rec_grid = header_block[1:]
            idx += 1
        else:
            if idx + 1 >= len(blocks):
                raise ValueError(f"Missing recursive grid for room {name!r}")
            rec_grid = blocks[idx + 1]
            idx += 2

        if idx >= len(blocks):
            raise ValueError(f"Missing mundane grid for room {name!r}")
        mun_grid = blocks[idx]
        idx += 1

        rooms[name] = (rec_grid, mun_grid)

    if not rooms:
        raise ValueError("No rooms parsed from input")

    rec_size = len(next(iter(rooms.values()))[0])
    mun_size = len(next(iter(rooms.values()))[1])
    for name, (rec_grid, mun_grid) in rooms.items():
        if len(rec_grid) != rec_size or any(len(row) != rec_size for row in rec_grid):
            raise ValueError(f"Non-uniform recursive grid in room {name!r}")
        if len(mun_grid) != mun_size or any(len(row) != mun_size for row in mun_grid):
            raise ValueError(f"Non-uniform mundane grid in room {name!r}")

    return rooms


def _mundane_distances(
    grid: list[str],
) -> tuple[list[list[tuple[int, int]]], tuple[int, int, int, int]]:
    """Compute pairwise shortest-path distances between a room's four doorways.

    Args:
        grid: Square mundane grid of '#' walls and '.' empty cells.

    Returns:
        Tuple of ``(door_adj, openings)``, where ``door_adj[side]`` lists
        ``(other_side, steps)`` edges and ``openings`` is
        ``(north_col, south_col, west_row, east_row)``.

    Raises:
        ValueError: If a wall does not have a single non-corner doorway.
    """
    size = len(grid)
    north_cols = [c for c in range(size) if grid[0][c] == "."]
    south_cols = [c for c in range(size) if grid[size - 1][c] == "."]
    west_rows = [r for r in range(size) if grid[r][0] == "."]
    east_rows = [r for r in range(size) if grid[r][size - 1] == "."]
    if (
        len(north_cols) != 1
        or len(south_cols) != 1
        or len(west_rows) != 1
        or len(east_rows) != 1
    ):
        raise ValueError("Each mundane outer wall must have one opening")

    openings = (north_cols[0], south_cols[0], west_rows[0], east_rows[0])
    if any(pos in (0, size - 1) for pos in openings):
        raise ValueError("Mundane doorway cannot lie on a corner")

    door_coords = (
        (0, openings[0]),
        (size - 1, openings[1]),
        (openings[2], 0),
        (openings[3], size - 1),
    )
    door_adj: list[list[tuple[int, int]]] = [[] for _ in range(4)]

    # Run unweighted BFS from N, S, W to recover all six undirected door pairs.
    for d1 in (NORTH, SOUTH, WEST):
        start = door_coords[d1]
        dists = {start: 0}
        queue = deque([start])
        while queue:
            r, c = queue.popleft()
            next_dist = dists[(r, c)] + 1
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < size
                    and 0 <= nc < size
                    and grid[nr][nc] == "."
                    and (nr, nc) not in dists
                ):
                    dists[(nr, nc)] = next_dist
                    queue.append((nr, nc))
        for d2 in range(d1 + 1, 4):
            end = door_coords[d2]
            if end in dists:
                steps = dists[end]
                door_adj[d1].append((d2, steps))
                door_adj[d2].append((d1, steps))

    return door_adj, openings


def _build_room_graph(
    rec_grid: list[str],
    sub_adj: dict[str, list[list[tuple[int, int]]]],
) -> list[list[tuple[int, int]]]:
    """Build the doorway graph for a recursive room from subroom distances.

    Each subroom ``(r, c)`` contributes four doorway nodes indexed as
    ``((r * size + c) << 2) | side``. Adjacent subrooms connect with weight 1.
    """
    size = len(rec_grid)
    adj: list[list[tuple[int, int]]] = [[] for _ in range(4 * size * size)]

    for r in range(size):
        row = rec_grid[r]
        row_base = r * size
        for c in range(size):
            cell_base = (row_base + c) << 2
            local_adj = sub_adj[row[c]]
            for side in range(4):
                node = cell_base | side
                edges = adj[node]
                for other_side, weight in local_adj[side]:
                    edges.append((cell_base | other_side, weight))
            if r + 1 < size:
                south_node = cell_base | SOUTH
                north_node = ((row_base + size + c) << 2) | NORTH
                adj[south_node].append((north_node, 1))
                adj[north_node].append((south_node, 1))
            if c + 1 < size:
                east_node = cell_base | EAST
                west_node = ((row_base + c + 1) << 2) | WEST
                adj[east_node].append((west_node, 1))
                adj[west_node].append((east_node, 1))

    return adj


def _verify_center_boundary_invariant(
    adj: list[list[tuple[int, int]]],
    size: int,
    room_name: str,
) -> None:
    """Verify that only the four center outer doorways connect across a room.

    If no non-center outer doorway connects to any other outer doorway at level
    ``d``, then by induction every simple path crossing a level ``d + 1`` room
    can only enter and leave each subroom via its four center doorways.
    """
    mid = size // 2
    center_doors = {
        (mid << 2) | NORTH,
        (((size - 1) * size + mid) << 2) | SOUTH,
        ((mid * size) << 2) | WEST,
        ((mid * size + (size - 1)) << 2) | EAST,
    }
    externals = (
        [(c << 2) | NORTH for c in range(size)]
        + [(((size - 1) * size + c) << 2) | SOUTH for c in range(size)]
        + [((r * size) << 2) | WEST for r in range(size)]
        + [((r * size + (size - 1)) << 2) | EAST for r in range(size)]
    )
    ext_set = set(externals)
    visited = bytearray(len(adj))

    for start in externals:
        if visited[start]:
            continue
        visited[start] = 1
        stack = [start]
        comp_externals = [start]
        while stack:
            node = stack.pop()
            for nxt, _ in adj[node]:
                if not visited[nxt]:
                    visited[nxt] = 1
                    stack.append(nxt)
                    if nxt in ext_set:
                        comp_externals.append(nxt)
        if len(comp_externals) > 1 and not set(comp_externals).issubset(center_doors):
            raise ValueError(f"Non-center boundary connection in room {room_name!r}")


def _dijkstra_targets(
    adj: list[list[tuple[int, int]]],
    start: int,
    targets: set[int],
) -> dict[int, int]:
    """Find shortest-path distances from ``start`` to each node in ``targets``.

    Stops early once every reachable target has been settled.
    """
    dists: dict[int, int] = {start: 0}
    heap: list[tuple[int, int]] = [(0, start)]
    found: dict[int, int] = {}

    while heap:
        dist, node = heapq.heappop(heap)
        if dist > dists[node]:
            continue
        if node in targets:
            found[node] = dist
            if len(found) == len(targets):
                break
        for nxt, weight in adj[node]:
            next_dist = dist + weight
            if next_dist < dists.get(nxt, next_dist + 1):
                dists[nxt] = next_dist
                heapq.heappush(heap, (next_dist, nxt))

    return found


def _advance_level(
    rooms: dict[str, tuple[list[str], list[str]]],
    sub_adj: dict[str, list[list[tuple[int, int]]]],
) -> dict[str, list[list[tuple[int, int]]]]:
    """Compute next-level pairwise center-doorway distances for all rooms."""
    size = len(next(iter(rooms.values()))[0])
    if size % 2 == 0:
        raise ValueError("Recursive room grid size must be odd")
    mid = size // 2
    center_nodes = (
        (mid << 2) | NORTH,
        (((size - 1) * size + mid) << 2) | SOUTH,
        ((mid * size) << 2) | WEST,
        ((mid * size + (size - 1)) << 2) | EAST,
    )

    next_adj: dict[str, list[list[tuple[int, int]]]] = {}
    for name, (rec_grid, _) in rooms.items():
        adj = _build_room_graph(rec_grid, sub_adj)
        _verify_center_boundary_invariant(adj, size, name)
        door_adj: list[list[tuple[int, int]]] = [[] for _ in range(4)]

        for d1 in (NORTH, SOUTH, WEST):
            start = center_nodes[d1]
            if not adj[start]:
                continue
            targets = {center_nodes[d2] for d2 in range(d1 + 1, 4)}
            found = _dijkstra_targets(adj, start, targets)
            for d2 in range(d1 + 1, 4):
                target = center_nodes[d2]
                if target in found:
                    steps = found[target]
                    door_adj[d1].append((d2, steps))
                    door_adj[d2].append((d1, steps))

        next_adj[name] = door_adj

    return next_adj


def _shortest_west_to_east(
    adj: list[list[tuple[int, int]]],
    size: int,
) -> int:
    """Find minimum steps from any West outer doorway to any East doorway."""
    starts = [((r * size) << 2) | WEST for r in range(size)]
    targets = {((r * size + (size - 1)) << 2) | EAST for r in range(size)}
    dists: dict[int, int] = {node: 0 for node in starts}
    heap: list[tuple[int, int]] = [(0, node) for node in starts]

    while heap:
        dist, node = heapq.heappop(heap)
        if dist > dists[node]:
            continue
        if node in targets:
            return dist
        for nxt, weight in adj[node]:
            next_dist = dist + weight
            if next_dist < dists.get(nxt, next_dist + 1):
                dists[nxt] = next_dist
                heapq.heappush(heap, (next_dist, nxt))

    raise ValueError("No path from leftmost column to rightmost column")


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
        ValueError: If room schematics fail structural invariants or no path
            exists.
    """
    rooms = _parse_rooms(text)
    if ROOT_ROOM not in rooms:
        raise ValueError(f"Root room {ROOT_ROOM!r} not found in schematic")

    sub_adj: dict[str, list[list[tuple[int, int]]]] = {}
    reference_openings: tuple[int, int, int, int] | None = None
    for name, (_, mun_grid) in rooms.items():
        door_adj, openings = _mundane_distances(mun_grid)
        if openings[0] != openings[1] or openings[2] != openings[3]:
            raise ValueError(f"Misaligned doorways in room {name!r}")
        if reference_openings is None:
            reference_openings = openings
        elif openings != reference_openings:
            raise ValueError(f"Inconsistent doorway alignment in {name!r}")
        sub_adj[name] = door_adj

    for _ in range(expansions):
        sub_adj = _advance_level(rooms, sub_adj)

    root_rec = rooms[ROOT_ROOM][0]
    root_graph = _build_room_graph(root_rec, sub_adj)
    return _shortest_west_to_east(root_graph, len(root_rec))


def part_one(text: str) -> int | str:
    """Solve Part 1: shortest path across the workshop after 8 expansions.

    Args:
        text: Raw puzzle input text.

    Returns:
        Minimum number of steps from the leftmost column to the rightmost
        column.
    """
    return _solve(text, expansions=DEFAULT_EXPANSIONS)


def part_two(text: str) -> int | str | None:
    """Solve Part 2 (not yet implemented).

    Args:
        text: Raw puzzle input text.

    Returns:
        ``None`` until Part 2 is unlocked.
    """
    _ = text
    return None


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
