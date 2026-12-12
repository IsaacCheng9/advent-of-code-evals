"""Advent of Code 2026 Day 12: Unfathomable Workshop."""

import heapq
import re
from collections import deque
from dataclasses import dataclass
from pathlib import Path

NORTH, SOUTH, WEST, EAST = 0, 1, 2, 3
NUM_SIDES = 4
NUM_PAIRS = 6

# Map ordered side pairs (s1, s2) to an undirected pair index in 0..5.
PAIR_INDEX: tuple[tuple[int, ...], ...] = (
    (-1, 0, 1, 2),
    (0, -1, 3, 4),
    (1, 3, -1, 5),
    (2, 4, 5, -1),
)
WEST_EAST_PAIR = PAIR_INDEX[WEST][EAST]
ROOM_HEADER_RE = re.compile(r'Room "(.)":')
UNREACHABLE_DISTS: tuple[int, ...] = (-1,) * NUM_PAIRS


@dataclass(frozen=True, slots=True)
class Schematic:
    """Parsed workshop schematic with integer-indexed room types."""

    size: int
    start_room: int
    recursive_grids: tuple[tuple[int, ...], ...]
    mundane_grids: tuple[tuple[str, ...], ...]


@dataclass(frozen=True, slots=True)
class PortalGrid:
    """Shared doorway portal indices for an S x S grid of sub-rooms.

    Portals 0..3 are the four center outer doorways (N, S, W, E),
    4..num_boundary - 1 are the remaining outer boundary doorways, and
    num_boundary..num_portals - 1 are interior doorways shared by adjacent
    sub-rooms.
    """

    cell_portals: tuple[tuple[int, int, int, int], ...]
    num_boundary: int
    num_portals: int


@dataclass(frozen=True, slots=True)
class RoomTopology:
    """Dead-end-pruned portal adjacency graph for one room type.

    Each adjacency entry is (neighbor_node, dist_key), where dist_key indexes
    the flattened level-k door distances (room_id * NUM_PAIRS + pair_index).
    """

    adj: tuple[tuple[tuple[int, int], ...], ...]
    live_terminals: tuple[int, ...]


def _parse_schematic(text: str) -> Schematic:
    """Parse room definitions into integer-indexed recursive and mundane grids.

    Args:
        text: Raw puzzle schematic text.

    Returns:
        Parsed Schematic containing uniform square grids and start room index.

    Raises:
        ValueError: If room headers, grid dimensions, or room 'T' are invalid.
    """
    raw_rooms: dict[str, tuple[list[str], list[str]]] = {}
    blocks = re.split(r"\n\s*\n(?=Room )", text.strip())
    expected_size: int | None = None

    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        match = ROOM_HEADER_RE.fullmatch(lines[0])
        if match is None:
            msg = f"Unexpected room header: {lines[0]!r}"
            raise ValueError(msg)
        name = match.group(1)
        grid_lines = lines[1:]
        if not grid_lines or len(grid_lines) % 2 != 0:
            msg = f"Room {name!r} has invalid grid line count: {len(grid_lines)}"
            raise ValueError(msg)
        size = len(grid_lines) // 2
        if expected_size is None:
            expected_size = size
        elif size != expected_size:
            msg = f"Room {name!r} has size {size}, expected {expected_size}"
            raise ValueError(msg)
        if any(len(row) != size for row in grid_lines):
            msg = f"Room {name!r} grids are not {size}x{size} squares"
            raise ValueError(msg)
        raw_rooms[name] = (grid_lines[:size], grid_lines[size:])

    if expected_size is None or "T" not in raw_rooms:
        msg = "Schematic must define start room 'T'"
        raise ValueError(msg)

    names = tuple(raw_rooms)
    name_to_id = {name: idx for idx, name in enumerate(names)}
    recursive_grids: list[tuple[int, ...]] = []
    mundane_grids: list[tuple[str, ...]] = []
    for name in names:
        rec_grid, mun_grid = raw_rooms[name]
        try:
            flat_rec = tuple(name_to_id[ch] for row in rec_grid for ch in row)
        except KeyError as exc:
            msg = f"Room {name!r} references unknown room {exc.args[0]!r}"
            raise ValueError(msg) from exc
        recursive_grids.append(flat_rec)
        mundane_grids.append(tuple(mun_grid))

    return Schematic(
        size=expected_size,
        start_room=name_to_id["T"],
        recursive_grids=tuple(recursive_grids),
        mundane_grids=tuple(mundane_grids),
    )


def _mundane_door_distances(grid: tuple[str, ...]) -> tuple[int, ...]:
    """Compute shortest-path step counts between the four outer doorways.

    Args:
        grid: Square mundane grid of walls ('#') and open spaces ('.').

    Returns:
        Six-element tuple of pairwise distances ordered by PAIR_INDEX, with -1
        for disconnected doorway pairs.

    Raises:
        ValueError: If any outer wall does not have exactly one opening.
    """
    size = len(grid)
    side_openings = (
        [c for c in range(size) if grid[0][c] == "."],
        [(size - 1) * size + c for c in range(size) if grid[size - 1][c] == "."],
        [r * size for r in range(size) if grid[r][0] == "."],
        [r * size + size - 1 for r in range(size) if grid[r][size - 1] == "."],
    )
    doors: list[int] = []
    for side, cells in enumerate(side_openings):
        if len(cells) != 1:
            msg = f"Expected 1 opening on side {side}, found {len(cells)}"
            raise ValueError(msg)
        doors.append(cells[0])

    flat = "".join(grid)
    total_cells = size * size
    dists = [-1] * NUM_PAIRS

    # Search from N, S, W (0, 1, 2) toward higher-indexed doorways only.
    for start_side in range(NUM_SIDES - 1):
        start = doors[start_side]
        targets = {
            doors[end_side]: end_side for end_side in range(start_side + 1, NUM_SIDES)
        }
        seen_dist = [-1] * total_cells
        seen_dist[start] = 0
        queue = deque([start])
        remaining = len(targets)

        while queue and remaining:
            cell = queue.popleft()
            next_dist = seen_dist[cell] + 1
            r, c = divmod(cell, size)
            neighbors = (
                cell - size if r > 0 else -1,
                cell + size if r + 1 < size else -1,
                cell - 1 if c > 0 else -1,
                cell + 1 if c + 1 < size else -1,
            )
            for nxt in neighbors:
                if nxt >= 0 and flat[nxt] == "." and seen_dist[nxt] == -1:
                    seen_dist[nxt] = next_dist
                    if nxt in targets:
                        dists[PAIR_INDEX[start_side][targets[nxt]]] = next_dist
                        remaining -= 1
                    queue.append(nxt)

    return tuple(dists)


def _build_portal_grid(size: int) -> PortalGrid:
    """Assign shared doorway portal indices across an S x S sub-room grid."""
    mid = size // 2
    raw = [[-1, -1, -1, -1] for _ in range(size * size)]

    # Center outer doorways occupy portal indices 0..3 (N, S, W, E).
    raw[mid][NORTH] = NORTH
    raw[(size - 1) * size + mid][SOUTH] = SOUTH
    raw[mid * size][WEST] = WEST
    raw[mid * size + size - 1][EAST] = EAST
    next_id = NUM_SIDES

    # Non-center outer boundary doorways occupy 4..num_boundary - 1.
    for idx in range(size):
        if idx != mid:
            raw[idx][NORTH] = next_id
            raw[(size - 1) * size + idx][SOUTH] = next_id + 1
            raw[idx * size][WEST] = next_id + 2
            raw[idx * size + size - 1][EAST] = next_id + 3
            next_id += 4
    num_boundary = next_id

    # Interior doorways are shared by the two adjacent cells.
    for r in range(size):
        row_base = r * size
        for c in range(size):
            cell = row_base + c
            if r + 1 < size:
                raw[cell][SOUTH] = raw[cell + size][NORTH] = next_id
                next_id += 1
            if c + 1 < size:
                raw[cell][EAST] = raw[cell + 1][WEST] = next_id
                next_id += 1

    cell_portals = tuple((p[0], p[1], p[2], p[3]) for p in raw)
    return PortalGrid(
        cell_portals=cell_portals,
        num_boundary=num_boundary,
        num_portals=next_id,
    )


def _side_components(dists: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    """Group a room's four sides into connected doorway equivalence classes."""
    seen = 0
    comps: list[tuple[int, ...]] = []
    for side in range(NUM_SIDES):
        if seen & (1 << side):
            continue
        group = [side]
        seen |= 1 << side
        for other in range(side + 1, NUM_SIDES):
            if dists[PAIR_INDEX[side][other]] >= 0:
                group.append(other)
                seen |= 1 << other
        comps.append(tuple(group))
    return tuple(comps)


def _find_root(parent: list[int], node: int) -> int:
    """Find the Union-Find root of node with path halving."""
    while parent[node] != node:
        parent[node] = parent[parent[node]]
        node = parent[node]
    return node


def _check_boundary_invariant(
    rec_grid: tuple[int, ...],
    portal_grid: PortalGrid,
    room_comps: tuple[tuple[tuple[int, ...], ...], ...],
) -> tuple[list[int], tuple[int, ...]]:
    """Verify the center-door boundary invariant and find live terminals.

    When no non-center outer doorway reaches any other outer doorway, every
    path through a sub-room enters and leaves via its four center doorways,
    making the 4-door summary exact at all recursion levels.

    Raises:
        ValueError: If any non-center outer doorway reaches another outer
            doorway.
    """
    cell_portals = portal_grid.cell_portals
    parent = list(range(portal_grid.num_portals))

    for cell_idx, room_id in enumerate(rec_grid):
        portals = cell_portals[cell_idx]
        for sides in room_comps[room_id]:
            if len(sides) >= 2:
                root = _find_root(parent, portals[sides[0]])
                for side in sides[1:]:
                    other_root = _find_root(parent, portals[side])
                    if other_root != root:
                        parent[other_root] = root

    boundary_roots: dict[int, int] = {}
    for boundary_portal in range(portal_grid.num_boundary):
        root = _find_root(parent, boundary_portal)
        prev_portal = boundary_roots.get(root)
        if prev_portal is not None:
            if boundary_portal >= NUM_SIDES or prev_portal >= NUM_SIDES:
                msg = (
                    "Non-center boundary doorway connected across room "
                    f"(portals {prev_portal} and {boundary_portal})"
                )
                raise ValueError(msg)
        else:
            boundary_roots[root] = boundary_portal

    term_roots = [_find_root(parent, side) for side in range(NUM_SIDES)]
    live_terminals = tuple(
        side for side in range(NUM_SIDES) if term_roots.count(term_roots[side]) >= 2
    )
    return parent, live_terminals


def _compile_room_topology(
    rec_grid: tuple[int, ...],
    portal_grid: PortalGrid,
    room_comps: tuple[tuple[tuple[int, ...], ...], ...],
) -> RoomTopology:
    """Verify invariants and build a dead-end-pruned portal adjacency graph.

    Any interior doorway touched by only one surviving component cannot lie on
    a simple shortest path (re-entering the same sub-room is strictly longer
    than taking its direct intra-room edge). Peeling dead ends to a fixed point
    leaves only the core graph connecting live center terminals.

    Args:
        rec_grid: Flat room-id grid for this room's recursive layout.
        portal_grid: Shared portal indexing for the grid size.
        room_comps: Connected side components per sub-room type at level k.

    Returns:
        Compiled RoomTopology ready for repeated shortest-path evaluation.
    """
    parent, live_terminals = _check_boundary_invariant(
        rec_grid, portal_grid, room_comps
    )
    if not live_terminals:
        return RoomTopology(adj=(), live_terminals=())

    cell_portals = portal_grid.cell_portals
    num_boundary = portal_grid.num_boundary
    num_portals = portal_grid.num_portals
    live_roots = {_find_root(parent, side) for side in live_terminals}

    comp_cell: list[int] = []
    comp_room: list[int] = []
    comp_mask: list[int] = []
    portal_inc: list[list[tuple[int, int]]] = [[] for _ in range(num_portals)]

    for cell_idx, room_id in enumerate(rec_grid):
        portals = cell_portals[cell_idx]
        for sides in room_comps[room_id]:
            if (
                len(sides) < 2
                or _find_root(parent, portals[sides[0]]) not in live_roots
            ):
                continue
            cid = len(comp_cell)
            mask = 0
            for side in sides:
                portal = portals[side]
                if portal < NUM_SIDES or portal >= num_boundary:
                    mask |= 1 << side
                    portal_inc[portal].append((cid, side))
            comp_cell.append(cell_idx)
            comp_room.append(room_id)
            comp_mask.append(mask)

    for portal in range(num_boundary, num_portals):
        incident = portal_inc[portal]
        if len(incident) == 1:
            cid, side = incident[0]
            comp_mask[cid] &= ~(1 << side)

    peel_queue = deque(
        cid for cid, mask in enumerate(comp_mask) if mask.bit_count() == 1
    )
    while peel_queue:
        cid = peel_queue.popleft()
        mask = comp_mask[cid]
        if mask.bit_count() != 1:
            continue
        side = (mask & -mask).bit_length() - 1
        portal = cell_portals[comp_cell[cid]][side]
        if portal < NUM_SIDES:
            continue
        comp_mask[cid] = 0
        for nb_cid, nb_side in portal_inc[portal]:
            if nb_cid != cid and (comp_mask[nb_cid] & (1 << nb_side)):
                comp_mask[nb_cid] &= ~(1 << nb_side)
                if comp_mask[nb_cid].bit_count() == 1:
                    peel_queue.append(nb_cid)

    # Keep terminal indices fixed at 0..3 and compact surviving portal indices.
    node_map = {side: side for side in range(NUM_SIDES)}
    adj: list[list[tuple[int, int]]] = [[] for _ in range(NUM_SIDES)]

    for cid, mask in enumerate(comp_mask):
        if mask.bit_count() < 2:
            continue
        portals = cell_portals[comp_cell[cid]]
        room_offset = comp_room[cid] * NUM_PAIRS
        sides = [side for side in range(NUM_SIDES) if mask & (1 << side)]
        for i, s1 in enumerate(sides):
            p1 = portals[s1]
            u = node_map.get(p1)
            if u is None:
                u = len(adj)
                node_map[p1] = u
                adj.append([])
            for s2 in sides[i + 1 :]:
                p2 = portals[s2]
                v = node_map.get(p2)
                if v is None:
                    v = len(adj)
                    node_map[p2] = v
                    adj.append([])
                dist_key = room_offset + PAIR_INDEX[s1][s2]
                adj[u].append((v, dist_key))
                adj[v].append((u, dist_key))

    return RoomTopology(
        adj=tuple(tuple(neighbors) for neighbors in adj),
        live_terminals=live_terminals,
    )


def _evaluate_topology(
    topology: RoomTopology,
    step_dists: list[int],
) -> tuple[int, ...]:
    """Evaluate terminal-to-terminal shortest paths on a compiled topology.

    Each sub-room edge uses weight (door_distance + 1) to include the boundary
    crossing between adjacent sub-rooms; subtracting 1 on arrival at a target
    terminal yields sum(w_i) + k - 1 for a path spanning k sub-rooms.

    Args:
        topology: Compiled portal graph for one room type.
        step_dists: Flattened (distance + 1) values indexed by
            room_id * NUM_PAIRS + pair_index.

    Returns:
        Six-element tuple of level-(k + 1) pairwise doorway distances.
    """
    live = topology.live_terminals
    if not live:
        return UNREACHABLE_DISTS

    adj = topology.adj
    num_nodes = len(adj)
    out = [-1] * NUM_PAIRS

    for idx, start in enumerate(live[:-1]):
        targets = set(live[idx + 1 :])
        dist = [-1] * num_nodes
        dist[start] = 0
        heap: list[tuple[int, int]] = [(0, start)]

        while heap and targets:
            cur_d, node = heapq.heappop(heap)
            if cur_d > dist[node]:
                continue
            if node in targets:
                out[PAIR_INDEX[start][node]] = cur_d - 1
                targets.remove(node)
                if not targets:
                    break
            for nxt, dist_key in adj[node]:
                nd = cur_d + step_dists[dist_key]
                if dist[nxt] == -1 or nd < dist[nxt]:
                    dist[nxt] = nd
                    heapq.heappush(heap, (nd, nxt))

    return tuple(out)


def solve(text: str, expansions: int = 8) -> int:
    """Find the shortest path from leftmost to rightmost column of room 'T'.

    Args:
        text: Raw puzzle schematic text.
        expansions: Number of recursive expansions before mundane deployment.

    Returns:
        Fewest steps from any leftmost-column opening to any rightmost-column
        opening.

    Raises:
        ValueError: If expansions is negative or room 'T' has no west-to-east
            path.
    """
    if expansions < 0:
        msg = f"expansions must be non-negative, got {expansions}"
        raise ValueError(msg)

    schematic = _parse_schematic(text)
    dists = [_mundane_door_distances(grid) for grid in schematic.mundane_grids]
    portal_grid = _build_portal_grid(schematic.size)

    prev_conn: tuple[tuple[bool, ...], ...] | None = None
    topologies: list[RoomTopology] = []

    # Level 0 is mundane; level 1 is room T with 0 recursive expansions;
    # level (expansions + 1) applies the requested recursive expansions.
    for level in range(expansions + 1):
        cur_conn = tuple(tuple(d >= 0 for d in room_d) for room_d in dists)
        if cur_conn != prev_conn:
            room_comps = tuple(_side_components(room_d) for room_d in dists)
            topologies = [
                _compile_room_topology(rec_grid, portal_grid, room_comps)
                for rec_grid in schematic.recursive_grids
            ]
            prev_conn = cur_conn

        step_dists = [d + 1 for room_d in dists for d in room_d]
        if level == expansions:
            answer = _evaluate_topology(topologies[schematic.start_room], step_dists)[
                WEST_EAST_PAIR
            ]
            if answer < 0:
                msg = "No path between leftmost and rightmost columns of room 'T'"
                raise ValueError(msg)
            return answer
        dists = [_evaluate_topology(topology, step_dists) for topology in topologies]

    raise AssertionError("Unreachable")


def part_one(text: str) -> int | str:
    """Solve Part 1: shortest path across room 'T' after 8 expansions.

    Args:
        text: Raw puzzle schematic text.

    Returns:
        Minimum number of steps from leftmost column to rightmost column.
    """
    return solve(text, expansions=8)


def part_two(text: str) -> int | str | None:
    """Return None because Day 12 has no Part 2 coding puzzle.

    Args:
        text: Raw puzzle schematic text.

    Returns:
        None.
    """
    return None


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
