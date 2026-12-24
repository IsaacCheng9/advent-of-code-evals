"""Advent of Code 2026 Day 12: Unfathomable Workshop."""

import heapq
import math
import re
from collections import deque
from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

NORTH, SOUTH, WEST, EAST = 0, 1, 2, 3
SIDE_PAIRS = (
    (NORTH, SOUTH),
    (NORTH, WEST),
    (NORTH, EAST),
    (SOUTH, WEST),
    (SOUTH, EAST),
    (WEST, EAST),
)
# Map each ordered pair of distinct sides to its index in SIDE_PAIRS.
PAIR_INDEX = (
    (-1, 0, 1, 2),
    (0, -1, 3, 4),
    (1, 3, -1, 5),
    (2, 4, 5, -1),
)
UNREACHABLE = -1


class _RoomLayout(NamedTuple):
    """Static merged-doorway geometry for a room's recursive grid."""

    node_count: int
    centers: tuple[int, int, int, int]
    boundary: tuple[int, ...]
    cells: tuple[tuple[int, int, int, int, int], ...]


class _Component(NamedTuple):
    """Pruned connected component containing at least two center doorways."""

    node_count: int
    adj: list[list[tuple[int, int]]]
    centers: tuple[tuple[int, int], ...]


def _parse_schematic(
    text: str,
) -> tuple[list[str], list[list[list[int]]], list[list[str]]]:
    """Parse room definitions into indexed recursive grids and mundane grids.

    Args:
        text: Raw puzzle schematic text.

    Returns:
        Tuple of (room_names, recursive_grids, mundane_grids), where each
        recursive grid stores integer room indices.

    Raises:
        ValueError: If any room block is malformed or references an unknown
            room.
    """
    names: list[str] = []
    raw_recursive: list[list[str]] = []
    mundane_grids: list[list[str]] = []

    blocks = re.split(r"\n\s*\n(?=Room )", text.strip())
    for block in blocks:
        sections = [
            [line.strip() for line in part.splitlines() if line.strip()]
            for part in re.split(r"\n\s*\n", block.strip())
            if part.strip()
        ]
        if len(sections) != 3 or len(sections[0]) != 1:
            msg = f"Malformed room block starting with: {block[:40]!r}"
            raise ValueError(msg)
        match = re.fullmatch(r'Room "(.)":', sections[0][0])
        if not match:
            msg = f"Unexpected room header: {sections[0][0]!r}"
            raise ValueError(msg)

        name = match.group(1)
        if name in names:
            msg = f"Duplicate room definition: {name!r}"
            raise ValueError(msg)
        rec_grid, mun_grid = sections[1], sections[2]
        if any(len(row) != len(rec_grid) for row in rec_grid):
            msg = f"Recursive grid for room {name!r} is not square"
            raise ValueError(msg)
        if any(len(row) != len(mun_grid) for row in mun_grid):
            msg = f"Mundane grid for room {name!r} is not square"
            raise ValueError(msg)

        names.append(name)
        raw_recursive.append(rec_grid)
        mundane_grids.append(mun_grid)

    name_to_id = {name: i for i, name in enumerate(names)}
    recursive_grids: list[list[list[int]]] = []
    for name, grid in zip(names, raw_recursive, strict=True):
        try:
            recursive_grids.append([[name_to_id[ch] for ch in row] for row in grid])
        except KeyError as exc:
            msg = f"Room {name!r} references unknown room {exc.args[0]!r}"
            raise ValueError(msg) from exc

    return names, recursive_grids, mundane_grids


def _find_mundane_doors(grid: list[str]) -> tuple[tuple[int, int], ...]:
    """Locate the single outer doorway on each side of a mundane room grid.

    Args:
        grid: Square mundane grid of walls ('#') and open spaces ('.').

    Returns:
        Four (row, col) coordinates ordered (NORTH, SOUTH, WEST, EAST).

    Raises:
        ValueError: If any outer side does not have exactly one opening.
    """
    size = len(grid)
    side_openings = (
        ("N", [(0, c) for c in range(size) if grid[0][c] == "."]),
        (
            "S",
            [(size - 1, c) for c in range(size) if grid[size - 1][c] == "."],
        ),
        ("W", [(r, 0) for r in range(size) if grid[r][0] == "."]),
        (
            "E",
            [(r, size - 1) for r in range(size) if grid[r][size - 1] == "."],
        ),
    )
    doors: list[tuple[int, int]] = []
    for label, cells in side_openings:
        if len(cells) != 1:
            msg = f"Expected 1 opening on side {label}, found {len(cells)}"
            raise ValueError(msg)
        doors.append(cells[0])
    return tuple(doors)


def _bfs_mundane_room(
    grid: list[str],
    doors: tuple[tuple[int, int], ...],
) -> list[int]:
    """Compute pairwise doorway shortest-path lengths inside one mundane room.

    Args:
        grid: Square mundane grid of walls ('#') and open spaces ('.').
        doors: Four (row, col) coordinates ordered (NORTH, SOUTH, WEST, EAST).

    Returns:
        6-element distance list matching SIDE_PAIRS, with UNREACHABLE for
        disconnected pairs.
    """
    size = len(grid)
    room_dists = [UNREACHABLE] * 6
    for s1 in range(3):
        sr, sc = doors[s1]
        targets = {doors[s2]: s2 for s2 in range(s1 + 1, 4)}
        if (sr, sc) in targets:
            room_dists[PAIR_INDEX[s1][targets.pop((sr, sc))]] = 0
        remaining = len(targets)
        visited = [[False] * size for _ in range(size)]
        visited[sr][sc] = True
        queue: deque[tuple[int, int, int]] = deque([(sr, sc, 0)])

        while queue and remaining:
            r, c, dist = queue.popleft()
            nd = dist + 1
            for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if (
                    0 <= nr < size
                    and 0 <= nc < size
                    and not visited[nr][nc]
                    and grid[nr][nc] == "."
                ):
                    visited[nr][nc] = True
                    if (nr, nc) in targets:
                        s2 = targets[(nr, nc)]
                        room_dists[PAIR_INDEX[s1][s2]] = nd
                        remaining -= 1
                    queue.append((nr, nc, nd))
    return room_dists


def _mundane_door_distances(mundane_grids: list[list[str]]) -> list[list[int]]:
    """Compute pairwise doorway shortest paths for every mundane room.

    Args:
        mundane_grids: Square mundane grids indexed by room ID.

    Returns:
        List of 6-element distance lists (matching SIDE_PAIRS), using
        UNREACHABLE when two doorways are disconnected.

    Raises:
        ValueError: If doorway positions do not align across adjacent rooms.
    """
    expected_alignment: tuple[int, int, int] | None = None
    all_dists: list[list[int]] = []

    for grid in mundane_grids:
        doors = _find_mundane_doors(grid)
        ns_col, s_col = doors[NORTH][1], doors[SOUTH][1]
        we_row, e_row = doors[WEST][0], doors[EAST][0]
        if ns_col != s_col or we_row != e_row:
            msg = f"Opposite mundane doorways do not align: {doors}"
            raise ValueError(msg)
        alignment = (len(grid), ns_col, we_row)
        if expected_alignment is None:
            expected_alignment = alignment
        elif alignment != expected_alignment:
            msg = (
                f"Inconsistent mundane doorway alignment: {alignment} "
                f"!= {expected_alignment}"
            )
            raise ValueError(msg)

        all_dists.append(_bfs_mundane_room(grid, doors))
    return all_dists


def _build_room_layout(rec_grid: list[list[int]]) -> _RoomLayout:
    """Build static merged-doorway indices for a recursive grid.

    Each shared horizontal or vertical wall opening between two adjacent
    sub-rooms maps to a single graph node. Combining each 1-step boundary
    crossing with its preceding sub-room traversal (weight = steps + 1)
    halves the graph size and removes all explicit crossing edges; shortest
    paths then equal path_weight - 1 because the final sub-room needs no
    exit crossing.

    Args:
        rec_grid: Square grid of integer sub-room IDs.

    Returns:
        Static _RoomLayout describing nodes, center doors, outer boundary,
        and per-cell door indices.
    """
    size = len(rec_grid)
    mid = size // 2
    # Horizontal doorways occupy [0, (size + 1) * size); vertical doorways
    # follow immediately in [(size + 1) * size, 2 * size * (size + 1)).
    v_offset = (size + 1) * size
    node_count = 2 * size * (size + 1)

    centers = (
        mid,
        size * size + mid,
        v_offset + mid * (size + 1),
        v_offset + mid * (size + 1) + size,
    )
    boundary = (
        tuple(range(size))
        + tuple(range(size * size, size * size + size))
        + tuple(v_offset + r * (size + 1) for r in range(size))
        + tuple(v_offset + r * (size + 1) + size for r in range(size))
    )
    cells = tuple(
        (
            r * size + c,
            (r + 1) * size + c,
            v_offset + r * (size + 1) + c,
            v_offset + r * (size + 1) + c + 1,
            rec_grid[r][c],
        )
        for r in range(size)
        for c in range(size)
    )
    return _RoomLayout(node_count, centers, boundary, cells)


def _prune_component(
    adj: list[list[tuple[int, int]]],
    comp_nodes: list[int],
    comp_centers: list[tuple[int, int]],
) -> _Component:
    """Prune non-center dead ends from a component and reindex densely.

    Iteratively removes non-center vertices of degree <= 1, which can never
    lie on a simple shortest path between center doorways.

    Args:
        adj: Full merged-doorway adjacency list for the room.
        comp_nodes: Global node IDs in this connected component.
        comp_centers: Sorted (side, global_node) pairs in this component.

    Returns:
        Densely indexed _Component over the surviving vertices.
    """
    center_nodes = {node for _, node in comp_centers}
    degree = {u: len(adj[u]) for u in comp_nodes}
    alive = set(comp_nodes)
    leaves = [u for u in comp_nodes if u not in center_nodes and degree[u] <= 1]
    while leaves:
        u = leaves.pop()
        if u not in alive:
            continue
        alive.remove(u)
        for v, _ in adj[u]:
            if v in alive:
                degree[v] -= 1
                if v not in center_nodes and degree[v] <= 1:
                    leaves.append(v)

    remap = {u: i for i, u in enumerate(alive)}
    local_adj = [[(remap[v], ek) for v, ek in adj[u] if v in alive] for u in alive]
    local_centers = tuple((side, remap[node]) for side, node in comp_centers)
    return _Component(len(alive), local_adj, local_centers)


def _build_topology_adj(
    layout: _RoomLayout,
    conn: tuple[tuple[bool, ...], ...],
) -> list[list[tuple[int, int]]]:
    """Build merged-doorway adjacency lists for a room's current topology.

    Args:
        layout: Static merged-doorway layout for the room.
        conn: Per-room boolean flags indicating reachable SIDE_PAIRS.

    Returns:
        Adjacency list mapping each node to (neighbor, edge_key) pairs.
    """
    adj: list[list[tuple[int, int]]] = [[] for _ in range(layout.node_count)]
    for hn, hs, vw, ve, sub in layout.cells:
        sub_conn = conn[sub]
        doors = (hn, hs, vw, ve)
        base = sub * 6
        for pair_i, (s1, s2) in enumerate(SIDE_PAIRS):
            if sub_conn[pair_i]:
                u, v = doors[s1], doors[s2]
                edge_key = base + pair_i
                adj[u].append((v, edge_key))
                adj[v].append((u, edge_key))
    return adj


def _compile_room(
    layout: _RoomLayout,
    conn: tuple[tuple[bool, ...], ...],
) -> list[_Component]:
    """Verify the center-door invariant and compile pruned room components.

    When no non-center outer doorway connects to another outer doorway, any
    simple path across a higher-level room enters and leaves every sub-room
    strictly via its four center doorways, making the 4-door summary exact
    across all recursion levels.

    Args:
        layout: Static merged-doorway layout for the room.
        conn: Per-room boolean flags indicating reachable SIDE_PAIRS.

    Returns:
        Pruned, densely indexed connected components containing at least two
        center doorways.

    Raises:
        ValueError: If any non-center outer doorway connects to another outer
            doorway.
    """
    adj = _build_topology_adj(layout, conn)

    center_side = {node: side for side, node in enumerate(layout.centers)}
    boundary_set = set(layout.boundary)
    visited = [False] * layout.node_count
    components: list[_Component] = []

    # Traverse boundary-touching components once to verify the invariant and
    # collect multi-center subgraphs.
    for start in layout.boundary:
        if visited[start]:
            continue
        visited[start] = True
        stack = [start]
        comp_nodes = [start]
        boundary_hits = [start]
        while stack:
            u = stack.pop()
            for v, _ in adj[u]:
                if not visited[v]:
                    visited[v] = True
                    stack.append(v)
                    comp_nodes.append(v)
                    if v in boundary_set:
                        boundary_hits.append(v)

        if len(boundary_hits) < 2:
            continue

        comp_centers: list[tuple[int, int]] = []
        for node in boundary_hits:
            side = center_side.get(node)
            if side is None:
                msg = (
                    "Non-center boundary doorway connected across room: "
                    f"{boundary_hits}"
                )
                raise ValueError(msg)
            comp_centers.append((side, node))
        comp_centers.sort()
        components.append(_prune_component(adj, comp_nodes, comp_centers))

    return components


def _dijkstra_targets(
    comp: _Component,
    weights: list[int],
    start: int,
    target_nodes: set[int],
) -> list[int | float]:
    """Run Dijkstra from start until every target node is settled.

    Args:
        comp: Compiled connected component.
        weights: Flat lookup table mapping edge_key to (steps + 1).
        start: Local start vertex index.
        target_nodes: Local target vertex indices to settle.

    Returns:
        Distance array indexed by local vertex ID.
    """
    dist: list[int | float] = [math.inf] * comp.node_count
    dist[start] = 0
    heap: list[tuple[int, int]] = [(0, start)]
    remaining = len(target_nodes)
    adj = comp.adj
    heappop = heapq.heappop
    heappush = heapq.heappush

    while heap:
        cur_d, u = heappop(heap)
        if cur_d > dist[u]:
            continue
        if u in target_nodes:
            remaining -= 1
            if remaining == 0:
                break
        for v, edge_key in adj[u]:
            nd = cur_d + weights[edge_key]
            if nd < dist[v]:
                dist[v] = nd
                heappush(heap, (nd, v))

    return dist


def _expand_level(
    compiled: list[list[_Component]],
    prev_dists: list[list[int]],
    target_rooms: Sequence[int],
    *,
    only_west_east: bool = False,
) -> list[list[int]]:
    """Compute center-doorway shortest paths for one higher expansion level.

    Args:
        compiled: Compiled components for every room at the current topology.
        prev_dists: Pairwise door distances at level k.
        target_rooms: Room IDs to evaluate at level k + 1.
        only_west_east: Whether to compute only the WEST-to-EAST distance.

    Returns:
        Pairwise door distances at level k + 1.
    """
    # Add 1 to each sub-room distance to fold in the 1-step boundary crossing;
    # subtract 1 from the resulting path total to exclude the final exit step.
    weights = [d + 1 for room_d in prev_dists for d in room_d]
    next_dists = [[UNREACHABLE] * 6 for _ in range(len(compiled))]

    for room_id in target_rooms:
        out = next_dists[room_id]
        for comp in compiled[room_id]:
            if only_west_east:
                center_map = dict(comp.centers)
                if WEST not in center_map or EAST not in center_map:
                    continue
                runs = ((WEST, center_map[WEST], ((EAST, center_map[EAST]),)),)
            else:
                runs = tuple(
                    (comp.centers[i][0], comp.centers[i][1], comp.centers[i + 1 :])
                    for i in range(len(comp.centers) - 1)
                )

            for s1, start_u, targets in runs:
                target_nodes = {u for _, u in targets}
                dist = _dijkstra_targets(comp, weights, start_u, target_nodes)
                for s2, target_u in targets:
                    total = dist[target_u]
                    if isinstance(total, int):
                        out[PAIR_INDEX[s1][s2]] = total - 1

    return next_dists


def solve(text: str, expansions: int = 8) -> int:
    """Find the shortest path from leftmost to rightmost column of room 'T'.

    Args:
        text: Raw puzzle schematic text.
        expansions: Number of recursive expansions before mundane deployment.

    Returns:
        Fewest steps from any leftmost-column opening to any rightmost-column
        opening.

    Raises:
        ValueError: If expansions is negative, room 'T' is missing, or no path
            connects the west and east doorways of room 'T'.
    """
    if expansions < 0:
        msg = f"expansions must be non-negative, got {expansions}"
        raise ValueError(msg)

    names, recursive_grids, mundane_grids = _parse_schematic(text)
    if "T" not in names:
        msg = "Schematic does not define starting room 'T'"
        raise ValueError(msg)
    t_id = names.index("T")

    dists = _mundane_door_distances(mundane_grids)
    layouts = [_build_room_layout(grid) for grid in recursive_grids]

    prev_conn: tuple[tuple[bool, ...], ...] | None = None
    compiled: list[list[_Component]] = []
    all_rooms = range(len(names))

    # Level 0 is mundane; level 1 is room T with 0 recursive expansions;
    # level (expansions + 1) applies the requested recursive expansions.
    for level in range(expansions + 1):
        conn = tuple(tuple(d >= 0 for d in room_d) for room_d in dists)
        if conn != prev_conn:
            # Recompile and re-verify only when doorway connectivity changes;
            # once connectivity stabilizes, the invariant holds by induction.
            compiled = [_compile_room(layout, conn) for layout in layouts]
            prev_conn = conn

        is_last = level == expansions
        dists = _expand_level(
            compiled,
            dists,
            target_rooms=(t_id,) if is_last else all_rooms,
            only_west_east=is_last,
        )

    answer = dists[t_id][PAIR_INDEX[WEST][EAST]]
    if answer == UNREACHABLE:
        msg = "No path connects the west and east doorways of room 'T'"
        raise ValueError(msg)
    return answer


def part_one(text: str) -> int:
    """Solve Part 1: shortest path across room 'T' after 8 expansions.

    Args:
        text: Raw puzzle schematic text.

    Returns:
        Minimum number of steps from leftmost column to rightmost column.
    """
    return solve(text, expansions=8)


def part_two(text: str) -> None:
    """Return None for this Part 1-only finale day.

    Args:
        text: Raw puzzle schematic text.
    """
    del text


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
