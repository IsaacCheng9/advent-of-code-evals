"""Advent of Code 2026 Day 12: Unfathomable Workshop."""

import heapq
import math
import re
from collections import deque
from dataclasses import dataclass
from pathlib import Path

NORTH, SOUTH, WEST, EAST = 0, 1, 2, 3

# Canonical ordering of the 6 undirected doorway pairs for a 4-door room.
DOOR_PAIRS: tuple[tuple[int, int], ...] = (
    (NORTH, SOUTH),
    (NORTH, WEST),
    (NORTH, EAST),
    (SOUTH, WEST),
    (SOUTH, EAST),
    (WEST, EAST),
)
NUM_PAIRS = len(DOOR_PAIRS)
PAIR_INDEX: dict[tuple[int, int], int] = {
    pair: idx for idx, pair in enumerate(DOOR_PAIRS)
}


@dataclass(frozen=True, slots=True)
class _DijkstraQuery:
    """Single-source shortest-path query between center doorways of a room."""

    start: int
    targets: frozenset[int]
    target_pairs: tuple[tuple[int, int], ...]


@dataclass(frozen=True, slots=True)
class _RoomTopology:
    """Pruned doorway-vertex graph for one room's recursive layout."""

    centers: tuple[int, int, int, int]
    adjacency: tuple[tuple[tuple[int, int], ...], ...]
    queries: tuple[_DijkstraQuery, ...]


def _parse_schematic(
    text: str,
) -> dict[str, tuple[list[str], list[str]]]:
    """Parse room definitions into recursive and mundane square grids.

    Args:
        text: Raw puzzle schematic text.

    Returns:
        Mapping from single-character room name to a (recursive_grid,
        mundane_grid) tuple.

    Raises:
        ValueError: If any room header or grid dimensions are malformed.
    """
    rooms: dict[str, tuple[list[str], list[str]]] = {}
    for block in re.split(r"\n\s*\n(?=Room )", text.strip()):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        match = re.fullmatch(r'Room "(.)":', lines[0])
        if not match:
            msg = f"Unexpected room header: {lines[0]!r}"
            raise ValueError(msg)
        name = match.group(1)
        grid_lines = lines[1:]
        if not grid_lines or len(grid_lines) % 2 != 0:
            msg = f"Room {name!r} has invalid grid line count"
            raise ValueError(msg)
        size = len(grid_lines) // 2
        recursive, mundane = grid_lines[:size], grid_lines[size:]
        if any(len(row) != size for row in recursive) or any(
            len(row) != size for row in mundane
        ):
            msg = f"Room {name!r} grids must be {size}x{size}"
            raise ValueError(msg)
        rooms[name] = (recursive, mundane)
    return rooms


def _find_mundane_doors(grid: list[str]) -> tuple[int, int, int, int]:
    """Locate the unique outer doorway cell on each of the four walls.

    Args:
        grid: Square mundane grid of walls ('#') and open spaces ('.').

    Returns:
        Flat cell indices for (NORTH, SOUTH, WEST, EAST) doorways.

    Raises:
        ValueError: If any outer wall does not have exactly one opening.
    """
    size = len(grid)
    wall_openings = (
        ("N", [c for c in range(size) if grid[0][c] == "."]),
        (
            "S",
            [(size - 1) * size + c for c in range(size) if grid[-1][c] == "."],
        ),
        ("W", [r * size for r in range(size) if grid[r][0] == "."]),
        (
            "E",
            [r * size + size - 1 for r in range(size) if grid[r][-1] == "."],
        ),
    )
    found: list[int] = []
    for side, cells in wall_openings:
        if len(cells) != 1:
            msg = f"Expected 1 opening on side {side}, found {len(cells)}"
            raise ValueError(msg)
        found.append(cells[0])
    return (found[0], found[1], found[2], found[3])


def _mundane_door_distances(grid: list[str]) -> list[int]:
    """Compute shortest step counts between the four outer doorways.

    Args:
        grid: Square mundane grid of walls ('#') and open spaces ('.').

    Returns:
        Six-element list ordered by DOOR_PAIRS; unreachable pairs hold -1.
    """
    size = len(grid)
    flat = "".join(grid)
    doors = _find_mundane_doors(grid)
    door_by_cell = {cell: side for side, cell in enumerate(doors)}

    distances = [-1] * NUM_PAIRS
    component = [-1, -1, -1, -1]
    next_comp = 0
    cell_count = size * size

    for start in range(3):
        discover = component[start] == -1
        if discover:
            targets = [e for e in range(start + 1, 4) if component[e] == -1]
        else:
            cid = component[start]
            targets = [e for e in range(start + 1, 4) if component[e] == cid]
        if not targets:
            continue

        if discover:
            cid = next_comp
            next_comp += 1
            component[start] = cid

        target_pairs = {doors[e]: PAIR_INDEX[(start, e)] for e in targets}
        remaining = len(target_pairs)

        dist = [-1] * cell_count
        start_cell = doors[start]
        dist[start_cell] = 0
        queue: deque[int] = deque([start_cell])

        while queue:
            u = queue.popleft()
            next_d = dist[u] + 1
            row, col = divmod(u, size)
            for v in (
                u - size if row > 0 else -1,
                u + size if row + 1 < size else -1,
                u - 1 if col > 0 else -1,
                u + 1 if col + 1 < size else -1,
            ):
                if v < 0 or dist[v] != -1 or flat[v] != ".":
                    continue
                dist[v] = next_d
                if discover and v in door_by_cell:
                    component[door_by_cell[v]] = cid
                if v in target_pairs:
                    distances[target_pairs[v]] = next_d
                    remaining -= 1
                    if remaining == 0:
                        queue.clear()
                        break
                queue.append(v)

    return distances


def _label_and_verify_boundary(
    raw_adj: list[list[tuple[int, int]]],
    boundary: list[int],
    center_set: set[int],
) -> list[int]:
    """Label connected components of boundary doorways and verify invariant.

    Every connected component containing more than one outer boundary doorway
    must consist solely of center doorways. When this holds at level k, any
    simple path traversing a level-(k+1) room enters and exits sub-rooms only
    through their center doorways.

    Args:
        raw_adj: Unpruned doorway-vertex adjacency lists.
        boundary: All outer boundary doorway vertex indices.
        center_set: The four center outer doorway vertex indices.

    Returns:
        Component ID per vertex (-1 for vertices unreachable from the border).

    Raises:
        ValueError: If a non-center outer doorway reaches another outer
            doorway.
    """
    boundary_set = set(boundary)
    comp_id = [-1] * len(raw_adj)
    next_cid = 0

    for start in boundary:
        if comp_id[start] != -1:
            continue
        cid = next_cid
        next_cid += 1
        comp_id[start] = cid
        if not raw_adj[start]:
            continue

        queue: deque[int] = deque([start])
        reached_boundary: list[int] = []
        while queue:
            u = queue.popleft()
            if u in boundary_set:
                reached_boundary.append(u)
            for v, _ in raw_adj[u]:
                if comp_id[v] == -1:
                    comp_id[v] = cid
                    queue.append(v)

        if len(reached_boundary) > 1 and any(
            node not in center_set for node in reached_boundary
        ):
            msg = "Non-center boundary doorway connected across room"
            raise ValueError(msg)

    return comp_id


def _prune_and_compact(
    raw_adj: list[list[tuple[int, int]]],
    comp_id: list[int],
    active_cids: set[int],
    center_set: set[int],
) -> tuple[list[int], tuple[tuple[tuple[int, int], ...], ...]]:
    """Strip inactive components and degree-1 dead ends, then reindex densely.

    Args:
        raw_adj: Unpruned doorway-vertex adjacency lists.
        comp_id: Component ID per vertex from boundary traversal.
        active_cids: Component IDs linking at least two center doorways.
        center_set: The four center outer doorway vertex indices.

    Returns:
        Tuple of (old_to_new_vertex_map, compacted_adjacency).
    """
    total_verts = len(raw_adj)
    keep = [comp_id[u] in active_cids for u in range(total_verts)]
    degree = [len(raw_adj[u]) if keep[u] else 0 for u in range(total_verts)]

    # Dead ends (degree <= 1 non-center vertices) cannot lie on simple paths.
    prune_queue: deque[int] = deque(
        u
        for u in range(total_verts)
        if keep[u] and degree[u] <= 1 and u not in center_set
    )
    while prune_queue:
        u = prune_queue.popleft()
        if not keep[u]:
            continue
        keep[u] = False
        for v, _ in raw_adj[u]:
            if keep[v]:
                degree[v] -= 1
                if degree[v] == 1 and v not in center_set:
                    prune_queue.append(v)

    remap = [-1] * total_verts
    next_id = 0
    for u in range(total_verts):
        if keep[u]:
            remap[u] = next_id
            next_id += 1

    adjacency: list[tuple[tuple[int, int], ...]] = [()] * next_id
    for u in range(total_verts):
        ru = remap[u]
        if ru != -1:
            adjacency[ru] = tuple(
                (remap[v], w_idx) for v, w_idx in raw_adj[u] if remap[v] != -1
            )
    return remap, tuple(adjacency)


def _build_room_topology(
    rec_grid: list[str],
    room_to_idx: dict[str, int],
    active_edges: list[tuple[tuple[int, int, int], ...]],
) -> _RoomTopology:
    """Build the pruned doorway-vertex graph and query plan for one room.

    Each boundary segment between adjacent sub-rooms (or on the outer border)
    is a single vertex. An intra-room traversal of length w becomes an edge of
    weight w + 1 so every internal doorway crossing adds 1; subtracting 1 from
    the path weight recovers the exact step count. By the triangle inequality,
    no shortest path uses two consecutive edges in the same sub-room.

    Args:
        rec_grid: Square recursive grid of sub-room names.
        room_to_idx: Mapping from room name to compact integer index.
        active_edges: Per-room tuples of (side_a, side_b, weight_index) for
            connected doorway pairs at the current level.

    Returns:
        Compacted topology and minimal Dijkstra query plan.
    """
    size = len(rec_grid)
    mid = size // 2
    horiz_count = size * (size + 1)

    raw_adj: list[list[tuple[int, int]]] = [[] for _ in range(2 * horiz_count)]
    for r, row in enumerate(rec_grid):
        h_base = r * size
        v_base = horiz_count + r * (size + 1)
        for c, ch in enumerate(row):
            edges = active_edges[room_to_idx[ch]]
            if not edges:
                continue
            cell_doors = (
                h_base + c,
                h_base + size + c,
                v_base + c,
                v_base + c + 1,
            )
            for s1, s2, w_idx in edges:
                u, v = cell_doors[s1], cell_doors[s2]
                raw_adj[u].append((v, w_idx))
                raw_adj[v].append((u, w_idx))

    centers = (
        mid,
        size * size + mid,
        horiz_count + mid * (size + 1),
        horiz_count + mid * (size + 1) + size,
    )
    center_set = set(centers)
    boundary = (
        list(range(size))
        + [size * size + c for c in range(size)]
        + [horiz_count + r * (size + 1) for r in range(size)]
        + [horiz_count + r * (size + 1) + size for r in range(size)]
    )

    comp_id = _label_and_verify_boundary(raw_adj, boundary, center_set)
    center_cids = [comp_id[c] for c in centers]
    active_cids = {
        center_cids[i]
        for i in range(4)
        for j in range(i + 1, 4)
        if center_cids[i] == center_cids[j]
    }
    remap, adjacency = _prune_and_compact(raw_adj, comp_id, active_cids, center_set)

    mapped_centers = (
        remap[centers[NORTH]],
        remap[centers[SOUTH]],
        remap[centers[WEST]],
        remap[centers[EAST]],
    )
    queries: list[_DijkstraQuery] = []
    for start_side in range(3):
        start_v = mapped_centers[start_side]
        if start_v == -1:
            continue
        target_pairs = tuple(
            (mapped_centers[end_side], pair_idx)
            for pair_idx, (a, end_side) in enumerate(DOOR_PAIRS)
            if a == start_side and center_cids[a] == center_cids[end_side]
        )
        if target_pairs:
            queries.append(
                _DijkstraQuery(
                    start=start_v,
                    targets=frozenset(v for v, _ in target_pairs),
                    target_pairs=target_pairs,
                )
            )

    return _RoomTopology(
        centers=mapped_centers,
        adjacency=adjacency,
        queries=tuple(queries),
    )


def _dijkstra(
    adjacency: tuple[tuple[tuple[int, int], ...], ...],
    edge_weights: list[int],
    start: int,
    targets: frozenset[int],
) -> list[int | float]:
    """Run Dijkstra from start until every vertex in targets is settled.

    Args:
        adjacency: Per-vertex tuples of (neighbor, weight_index).
        edge_weights: Weight table indexed by weight_index (distance + 1).
        start: Source vertex index.
        targets: Target vertex indices to settle before stopping.

    Returns:
        Distance list indexed by vertex (unreached vertices hold math.inf).
    """
    dist: list[int | float] = [math.inf] * len(adjacency)
    dist[start] = 0
    heap: list[tuple[int, int]] = [(0, start)]
    remaining = len(targets)
    heappop = heapq.heappop
    heappush = heapq.heappush

    while heap:
        cur_d, u = heappop(heap)
        if cur_d != dist[u]:
            continue
        if u in targets:
            remaining -= 1
            if remaining == 0:
                break
        for v, w_idx in adjacency[u]:
            next_d = cur_d + edge_weights[w_idx]
            if next_d < dist[v]:
                dist[v] = next_d
                heappush(heap, (next_d, v))

    return dist


def _build_topologies(
    rec_grids: list[list[str]],
    room_to_idx: dict[str, int],
    connectivity: tuple[tuple[int, ...], ...],
) -> list[_RoomTopology]:
    """Build pruned topologies for all rooms given active doorway pairs.

    Args:
        rec_grids: Recursive sub-room grids indexed by room index.
        room_to_idx: Mapping from room name to compact integer index.
        connectivity: Per-room tuples of connected DOOR_PAIRS indices.

    Returns:
        List of room topologies indexed by room index.
    """
    active_edges = [
        tuple(
            (DOOR_PAIRS[p][0], DOOR_PAIRS[p][1], r_idx * NUM_PAIRS + p) for p in pairs
        )
        for r_idx, pairs in enumerate(connectivity)
    ]
    return [_build_room_topology(rec, room_to_idx, active_edges) for rec in rec_grids]


def solve(text: str, expansions: int = 8) -> int:
    """Find the shortest path from leftmost to rightmost column of room 'T'.

    Args:
        text: Raw puzzle schematic text.
        expansions: Number of recursive expansions before mundane deployment.

    Returns:
        Fewest steps from any leftmost-column opening to any rightmost-column
        opening.

    Raises:
        ValueError: If expansions is negative, room 'T' is missing, or room 'T'
            has no west-to-east path.
    """
    if expansions < 0:
        msg = f"expansions must be non-negative, got {expansions}"
        raise ValueError(msg)

    rooms = _parse_schematic(text)
    if "T" not in rooms:
        msg = "Schematic does not define starting room 'T'"
        raise ValueError(msg)

    names = list(rooms)
    room_to_idx = {name: idx for idx, name in enumerate(names)}
    rec_grids = [rooms[name][0] for name in names]

    # Level 0 holds mundane distances; each iteration adds one expansion level.
    dists = [_mundane_door_distances(rooms[name][1]) for name in names]
    prev_connectivity: tuple[tuple[int, ...], ...] | None = None
    topologies: list[_RoomTopology] = []

    def sync_topologies() -> None:
        nonlocal prev_connectivity, topologies
        connectivity = tuple(
            tuple(p for p in range(NUM_PAIRS) if room_d[p] >= 0) for room_d in dists
        )
        # Once connectivity stabilizes, topologies and invariant hold by
        # induction for all subsequent levels.
        if connectivity != prev_connectivity:
            topologies = _build_topologies(rec_grids, room_to_idx, connectivity)
            prev_connectivity = connectivity

    for _ in range(expansions):
        sync_topologies()
        edge_weights = [d + 1 if d >= 0 else 0 for room_d in dists for d in room_d]
        next_dists: list[list[int]] = []
        for topo in topologies:
            room_d = [-1] * NUM_PAIRS
            for query in topo.queries:
                dist = _dijkstra(
                    topo.adjacency,
                    edge_weights,
                    query.start,
                    query.targets,
                )
                for target_v, pair_idx in query.target_pairs:
                    val = dist[target_v]
                    if val != math.inf:
                        room_d[pair_idx] = int(val) - 1
            next_dists.append(room_d)
        dists = next_dists

    # Final level only needs the west-to-east distance across room 'T'.
    sync_topologies()
    edge_weights = [d + 1 if d >= 0 else 0 for room_d in dists for d in room_d]
    topo_t = topologies[room_to_idx["T"]]
    west_v, east_v = topo_t.centers[WEST], topo_t.centers[EAST]
    if west_v == -1 or east_v == -1:
        msg = "No path from west to east doorway of room 'T'"
        raise ValueError(msg)
    dist = _dijkstra(topo_t.adjacency, edge_weights, west_v, frozenset((east_v,)))
    result = dist[east_v]
    if result == math.inf:
        msg = "No path from west to east doorway of room 'T'"
        raise ValueError(msg)
    return int(result) - 1


def part_one(text: str) -> int:
    """Solve Part 1: shortest path across room 'T' after 8 expansions.

    Args:
        text: Raw puzzle schematic text.

    Returns:
        Minimum number of steps from leftmost column to rightmost column.
    """
    return solve(text, expansions=8)


def part_two(text: str) -> None:
    """Return None for Part 2 (Day 12 finale has no second computation).

    Args:
        text: Raw puzzle schematic text.

    Returns:
        None.
    """
    del text


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
