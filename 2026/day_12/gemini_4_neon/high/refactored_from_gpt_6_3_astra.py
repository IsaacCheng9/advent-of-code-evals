import math
import re
import sys
from collections import deque
from dataclasses import dataclass
from enum import IntEnum
from heapq import heappop, heappush
from itertools import batched
from pathlib import Path


class Side(IntEnum):
    """Outer wall of a square room."""

    TOP = 0
    BOTTOM = 1
    LEFT = 2
    RIGHT = 3

    @property
    def is_horizontal(self) -> bool:
        """Return True for TOP and BOTTOM walls."""
        return self <= Side.BOTTOM


type Portal = tuple[Side, int]
type PortalPath = tuple[Portal, Portal, int]
type RoomEdge = tuple[Side, int, Side, int, int]
type BoundaryMeta = tuple[int, Side, int, int]
type TopologyKey = tuple[int, int, tuple[tuple[str, tuple[RoomEdge, ...]], ...]]


@dataclass(frozen=True, slots=True)
class _Component:
    """Pruned connected component of a template graph with >= 2 portals."""

    adjacency: list[list[tuple[int, int]]]
    boundary: list[BoundaryMeta]


def _parse_schematic(
    text: str,
) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """Parse room definitions into recursive templates and mundane grids.

    Args:
        text: Raw puzzle schematic text.

    Returns:
        A pair `(templates, mundane_rooms)` mapping each room name to its
        recursive template grid and its mundane wall/floor grid.
    """
    templates: dict[str, list[str]] = {}
    mundane_rooms: dict[str, list[str]] = {}
    blocks = re.split(r"\n\s*\n", text.strip())
    for header, recursive, mundane in batched(blocks, 3, strict=True):
        name = header.split('"')[1]
        templates[name] = recursive.splitlines()
        mundane_rooms[name] = mundane.splitlines()
    return templates, mundane_rooms


def _mundane_room_paths(grid: list[str]) -> list[PortalPath]:
    """Compute shortest cell counts between perimeter openings of a room.

    Each distance counts the cells traversed from entry opening to exit
    opening (inclusive of both endpoints) so sub-room costs add directly
    when composed into larger grids.

    Args:
        grid: Square grid of walls (`#`) and empty floor cells (`.`).

    Returns:
        Canonically sorted shortest paths between distinct reachable perimeter
        portals.
    """
    size = len(grid)
    openings: list[tuple[Portal, int]] = []
    for col in range(size):
        if grid[0][col] == ".":
            openings.append(((Side.TOP, col), col))
        if grid[size - 1][col] == ".":
            openings.append(((Side.BOTTOM, col), (size - 1) * size + col))
    for row in range(size):
        if grid[row][0] == ".":
            openings.append(((Side.LEFT, row), row * size))
        if grid[row][size - 1] == ".":
            openings.append(((Side.RIGHT, row), row * size + size - 1))

    cell_to_openings: dict[int, list[int]] = {}
    for idx, (_, cell) in enumerate(openings):
        cell_to_openings.setdefault(cell, []).append(idx)

    flat = "".join(grid)
    paths: list[PortalPath] = []
    exhausted: set[int] = set()

    for start_idx, (start_portal, start_cell) in enumerate(openings):
        if start_idx in exhausted:
            continue

        dist = [-1] * (size * size)
        dist[start_cell] = 1
        queue = deque([start_cell])
        found: list[tuple[int, int]] = []

        while queue:
            cell = queue.popleft()
            cells_walked = dist[cell]
            if cell in cell_to_openings:
                for target_idx in cell_to_openings[cell]:
                    if target_idx > start_idx:
                        found.append((target_idx, cells_walked))

            row, col = divmod(cell, size)
            next_dist = cells_walked + 1
            if row > 0 and flat[cell - size] == "." and dist[cell - size] == -1:
                dist[cell - size] = next_dist
                queue.append(cell - size)
            if row + 1 < size and flat[cell + size] == "." and dist[cell + size] == -1:
                dist[cell + size] = next_dist
                queue.append(cell + size)
            if col > 0 and flat[cell - 1] == "." and dist[cell - 1] == -1:
                dist[cell - 1] = next_dist
                queue.append(cell - 1)
            if col + 1 < size and flat[cell + 1] == "." and dist[cell + 1] == -1:
                dist[cell + 1] = next_dist
                queue.append(cell + 1)

        for target_idx, cells_walked in found:
            a, b = start_portal, openings[target_idx][0]
            if a > b:
                a, b = b, a
            paths.append((a, b, cells_walked))

        # In a two-opening component, the partner has no higher-index peers.
        if len(found) == 1:
            exhausted.add(found[0][0])

    paths.sort()
    return paths


def _encode_level(
    rooms: dict[str, list[PortalPath]],
) -> tuple[
    TopologyKey,
    dict[str, list[RoomEdge]],
    list[int],
    list[int],
    list[int],
]:
    """Separate a level's room paths into reusable topology and edge weights.

    Args:
        rooms: Shortest portal paths for each room type at the current level.

    Returns:
        A tuple `(topology_key, room_edges, weights, h_offsets, v_offsets)`
        where `room_edges` replaces wall offsets with compact rank indices and
        edge costs with indices into `weights`.
    """
    h_offsets = sorted(
        {
            offset
            for paths in rooms.values()
            for (s1, o1), (s2, o2), _ in paths
            for side, offset in ((s1, o1), (s2, o2))
            if side.is_horizontal
        }
    )
    v_offsets = sorted(
        {
            offset
            for paths in rooms.values()
            for (s1, o1), (s2, o2), _ in paths
            for side, offset in ((s1, o1), (s2, o2))
            if not side.is_horizontal
        }
    )
    h_rank = {offset: idx for idx, offset in enumerate(h_offsets)}
    v_rank = {offset: idx for idx, offset in enumerate(v_offsets)}

    room_edges: dict[str, list[RoomEdge]] = {}
    weights: list[int] = []
    key_entries: list[tuple[str, tuple[RoomEdge, ...]]] = []

    for name in sorted(rooms):
        edges: list[RoomEdge] = []
        for (s1, o1), (s2, o2), cost in rooms[name]:
            weight_id = len(weights)
            weights.append(cost)
            r1 = h_rank[o1] if s1.is_horizontal else v_rank[o1]
            r2 = h_rank[o2] if s2.is_horizontal else v_rank[o2]
            edges.append((s1, r1, s2, r2, weight_id))
        room_edges[name] = edges
        key_entries.append((name, tuple(edges)))

    topology_key: TopologyKey = (
        len(h_offsets),
        len(v_offsets),
        tuple(key_entries),
    )
    return topology_key, room_edges, weights, h_offsets, v_offsets


def _prune_component(
    adj: list[list[tuple[int, int]]],
    nodes: list[int],
    comp_boundary: list[int],
    boundary_meta: dict[int, tuple[Side, int, int]],
) -> _Component:
    """Prune degree-1 dead-end branches and compact vertex IDs.

    Args:
        adj: Full template graph adjacency list.
        nodes: Vertex IDs belonging to this connected component.
        comp_boundary: Perimeter portal vertex IDs in this component.
        boundary_meta: Mapping from perimeter vertex ID to `(side, cell, rank)`.

    Returns:
        A compact `_Component` containing only vertices reachable on simple
        paths between perimeter portals.
    """
    comp_boundary.sort(key=boundary_meta.__getitem__)
    comp_boundary_set = set(comp_boundary)

    # Prune degree-1 interior vertices; shortest paths never enter them.
    degree = {u: len(adj[u]) for u in nodes}
    removed: set[int] = set()
    prune_stack = [u for u in nodes if u not in comp_boundary_set and degree[u] <= 1]
    while prune_stack:
        u = prune_stack.pop()
        if u in removed:
            continue
        removed.add(u)
        for v, _ in adj[u]:
            if v not in removed:
                degree[v] -= 1
                if v not in comp_boundary_set and degree[v] <= 1:
                    prune_stack.append(v)

    kept = [u for u in nodes if u not in removed]
    remap = {u: idx for idx, u in enumerate(kept)}
    comp_adj: list[list[tuple[int, int]]] = [[] for _ in kept]
    for u in kept:
        nu = remap[u]
        for v, weight_id in adj[u]:
            if v not in removed:
                comp_adj[nu].append((remap[v], weight_id))

    comp_meta = [(remap[u], *boundary_meta[u]) for u in comp_boundary]
    return _Component(comp_adj, comp_meta)


def _compile_templates(
    templates: dict[str, list[str]],
    room_edges: dict[str, list[RoomEdge]],
    h_count: int,
    v_count: int,
    names: list[str],
) -> dict[str, list[_Component]]:
    """Build and prune weight-independent template graphs for selected rooms.

    Adjacent cells in the `m x m` template share flat integer portal IDs along
    their common horizontal or vertical border. Dead-end components (with fewer
    than two perimeter portals) and degree-1 interior branches are pruned once
    and reused across every expansion that shares the same topology.

    Args:
        templates: Recursive template grids keyed by room name.
        room_edges: Rank-indexed edges with weight IDs for each sub-room type.
        h_count: Number of distinct TOP/BOTTOM portal offsets at this level.
        v_count: Number of distinct LEFT/RIGHT portal offsets at this level.
        names: Room names to compile.

    Returns:
        Mapping from each requested room name to its pruned components.
    """
    m = len(templates[names[0]])
    h_total = (m + 1) * m * h_count
    node_count = h_total + m * (m + 1) * v_count

    boundary_meta: dict[int, tuple[Side, int, int]] = {}
    for col in range(m):
        for idx in range(h_count):
            boundary_meta[col * h_count + idx] = (Side.TOP, col, idx)
            boundary_meta[(m * m + col) * h_count + idx] = (
                Side.BOTTOM,
                col,
                idx,
            )
    for row in range(m):
        row_v = h_total + row * (m + 1) * v_count
        for idx in range(v_count):
            boundary_meta[row_v + idx] = (Side.LEFT, row, idx)
            boundary_meta[row_v + m * v_count + idx] = (Side.RIGHT, row, idx)

    cell_bases = [
        [
            (
                (row * m + col) * h_count,
                ((row + 1) * m + col) * h_count,
                h_total + (row * (m + 1) + col) * v_count,
                h_total + (row * (m + 1) + col + 1) * v_count,
            )
            for col in range(m)
        ]
        for row in range(m)
    ]

    compiled: dict[str, list[_Component]] = {}
    for name in names:
        adj: list[list[tuple[int, int]]] = [[] for _ in range(node_count)]
        for row_str, row_bases in zip(templates[name], cell_bases, strict=True):
            for sub_name, bases in zip(row_str, row_bases, strict=True):
                for s1, r1, s2, r2, weight_id in room_edges[sub_name]:
                    u = bases[s1] + r1
                    v = bases[s2] + r2
                    adj[u].append((v, weight_id))
                    adj[v].append((u, weight_id))

        active_boundary = [u for u in boundary_meta if adj[u]]
        if len(active_boundary) < 2:
            compiled[name] = []
            continue

        visited = bytearray(node_count)
        boundary_set = set(active_boundary)
        components: list[_Component] = []

        for seed in active_boundary:
            if visited[seed]:
                continue
            visited[seed] = 1
            stack = [seed]
            nodes: list[int] = []
            comp_boundary: list[int] = []
            while stack:
                u = stack.pop()
                nodes.append(u)
                if u in boundary_set:
                    comp_boundary.append(u)
                for v, _ in adj[u]:
                    if not visited[v]:
                        visited[v] = 1
                        stack.append(v)

            if len(comp_boundary) >= 2:
                components.append(
                    _prune_component(adj, nodes, comp_boundary, boundary_meta)
                )

        compiled[name] = components

    return compiled


def _evaluate_room(
    components: list[_Component],
    weights: list[int],
    h_offsets: list[int],
    v_offsets: list[int],
    sub_width: int,
) -> list[PortalPath]:
    """Compute shortest perimeter paths for a room using its compiled graph.

    Args:
        components: Pruned connected components of the room's template graph.
        weights: Edge costs at the current expansion level.
        h_offsets: Horizontal wall offsets at the current expansion level.
        v_offsets: Vertical wall offsets at the current expansion level.
        sub_width: Logical cell width of each sub-room at the current level.

    Returns:
        Canonically sorted shortest paths between distinct perimeter portals.
    """
    paths: list[PortalPath] = []
    for comp in components:
        adj = comp.adjacency
        num_vertices = len(adj)
        portals = [
            (
                vertex,
                (
                    side,
                    cell_idx * sub_width
                    + (
                        h_offsets[off_idx] if side.is_horizontal else v_offsets[off_idx]
                    ),
                ),
            )
            for vertex, side, cell_idx, off_idx in comp.boundary
        ]

        for idx in range(len(portals) - 1):
            start, start_portal = portals[idx]
            targets = dict(portals[idx + 1 :])
            dist: list[int | float] = [math.inf] * num_vertices
            dist[start] = 0
            heap: list[tuple[int, int]] = [(0, start)]
            remaining = len(targets)

            while heap:
                distance, u = heappop(heap)
                if distance > dist[u]:
                    continue
                if u in targets:
                    a, b = start_portal, targets[u]
                    if a > b:
                        a, b = b, a
                    paths.append((a, b, distance))
                    remaining -= 1
                    if remaining == 0:
                        break
                for v, weight_id in adj[u]:
                    new_dist = distance + weights[weight_id]
                    if new_dist < dist[v]:
                        dist[v] = new_dist
                        heappush(heap, (new_dist, v))

    paths.sort()
    return paths


def _solve(text: str, expansions: int) -> int:
    """Return the fewest steps to cross room T after recursive expansions.

    Args:
        text: Raw puzzle schematic text.
        expansions: Number of recursive expansions before mundane deployment.

    Returns:
        Minimum step count from any leftmost floor cell to any rightmost floor
        cell.
    """
    templates, mundane_rooms = _parse_schematic(text)
    rooms = {name: _mundane_room_paths(grid) for name, grid in mundane_rooms.items()}
    sub_width = len(mundane_rooms["T"])
    template_size = len(templates["T"])
    all_names = sorted(templates)

    cached_key: TopologyKey | None = None
    compiled: dict[str, list[_Component]] = {}

    for step in range(expansions + 1):
        only_root = step == expansions
        key, room_edges, weights, h_offsets, v_offsets = _encode_level(rooms)

        if key != cached_key:
            names = ["T"] if only_root else all_names
            compiled = _compile_templates(
                templates, room_edges, len(h_offsets), len(v_offsets), names
            )
            cached_key = None if only_root else key

        if only_root:
            root_paths = _evaluate_room(
                compiled["T"], weights, h_offsets, v_offsets, sub_width
            )
            # Subtract the starting cell to convert cell count to step count.
            return min(
                cost - 1
                for (s1, _), (s2, _), cost in root_paths
                if {s1, s2} == {Side.LEFT, Side.RIGHT}
            )

        rooms = {
            name: _evaluate_room(
                compiled[name], weights, h_offsets, v_offsets, sub_width
            )
            for name in all_names
        }
        sub_width *= template_size

    raise ValueError("No path crosses the workshop from left to right.")


def part_one(text: str) -> int:
    """Return the shortest crossing after eight recursive expansions."""
    return _solve(text, 8)


def part_two(text: str) -> None:
    """Return None because Day 12 has only one computational part."""
    return


if __name__ == "__main__":
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().with_name("input.txt")
    )
    print(part_one(input_path.read_text()))
