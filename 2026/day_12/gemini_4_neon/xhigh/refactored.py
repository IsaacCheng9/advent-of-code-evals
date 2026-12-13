"""Solve Advent of Code 2026 Day 12: Unfathomable Workshop."""

import re
import sys
from collections import deque
from dataclasses import dataclass
from heapq import heappop, heappush
from pathlib import Path
from typing import NamedTuple

NORTH = 0
SOUTH = 1
WEST = 2
EAST = 3

DOOR_PAIRS = (
    (NORTH, SOUTH),
    (NORTH, WEST),
    (NORTH, EAST),
    (SOUTH, WEST),
    (SOUTH, EAST),
    (WEST, EAST),
)
PAIR_INDEX = {pair: idx for idx, pair in enumerate(DOOR_PAIRS)}
NUM_PAIRS = len(DOOR_PAIRS)

ROOT_ROOM = "T"
DEFAULT_EXPANSIONS = 8


@dataclass(frozen=True, slots=True)
class _PortalLayout:
    """Index geometry for shared wall portals of a square recursive room.

    Horizontal walls occupy ``[0, h_count)`` and vertical walls occupy
    ``[h_count, 2 * h_count)`` where ``h_count = (size + 1) * size``. Merging
    each shared wall between adjacent subrooms into one portal halves the graph
    and removes cross-wall bridge edges when subroom weights store
    cell-inclusive distances (``steps + 1``).
    """

    size: int
    num_portals: int
    center_portals: tuple[int, int, int, int]
    west_portals: tuple[int, ...]
    east_portals: tuple[int, ...]
    outer_portals: tuple[int, ...]

    @classmethod
    def for_size(cls, size: int) -> _PortalLayout:
        """Build portal index tables for a ``size x size`` recursive grid."""
        h_count = (size + 1) * size
        mid = size // 2
        west_center = h_count + mid * (size + 1)
        west_portals = tuple(h_count + r * (size + 1) for r in range(size))
        east_portals = tuple(p + size for p in west_portals)
        return cls(
            size=size,
            num_portals=2 * h_count,
            center_portals=(
                mid,
                size * size + mid,
                west_center,
                west_center + size,
            ),
            west_portals=west_portals,
            east_portals=east_portals,
            outer_portals=(
                tuple(range(size))
                + tuple(range(size * size, size * size + size))
                + west_portals
                + east_portals
            ),
        )


class _SearchTask(NamedTuple):
    """Single center-doorway shortest-path query on a compiled room graph."""

    pair_id: int
    start: int
    target: int
    hop_dists: list[int]


class _CompiledRoom(NamedTuple):
    """Static portal topology and precomputed A* tasks for one room."""

    adj: list[list[tuple[int, int]]]
    tasks: list[_SearchTask]


def _validate_uniform_grids(
    rooms: dict[str, tuple[list[str], list[str]]],
) -> None:
    """Verify that all recursive and mundane room grids are uniform squares."""
    if not rooms:
        raise ValueError("No rooms parsed from input")
    first_rec, first_mun = next(iter(rooms.values()))
    rec_size, mun_size = len(first_rec), len(first_mun)
    for name, (rec_grid, mun_grid) in rooms.items():
        if len(rec_grid) != rec_size or any(len(row) != rec_size for row in rec_grid):
            raise ValueError(f"Non-uniform recursive grid in room {name!r}")
        if len(mun_grid) != mun_size or any(len(row) != mun_size for row in mun_grid):
            raise ValueError(f"Non-uniform mundane grid in room {name!r}")


def _parse_rooms(text: str) -> dict[str, tuple[list[str], list[str]]]:
    """Parse room schematics into recursive and mundane square grids.

    Args:
        text: Raw puzzle input containing room definitions.

    Returns:
        Mapping from single-character room name to ``(recursive_grid,
        mundane_grid)``.

    Raises:
        ValueError: If headers, room names, or grid dimensions are invalid.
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
        if name in rooms:
            raise ValueError(f"Duplicate definition for room {name!r}")

        if len(header_block) > 1:
            rec_grid = header_block[1:]
            idx += 1
        elif idx + 1 < len(blocks):
            rec_grid = blocks[idx + 1]
            idx += 2
        else:
            raise ValueError(f"Missing recursive grid for room {name!r}")

        if idx >= len(blocks):
            raise ValueError(f"Missing mundane grid for room {name!r}")
        rooms[name] = (rec_grid, blocks[idx])
        idx += 1

    _validate_uniform_grids(rooms)
    return rooms


def _mundane_weights(
    grid: list[str],
) -> tuple[list[int], tuple[int, int, int, int]]:
    """Compute cell-inclusive pairwise doorway distances for a mundane room.

    Each connected doorway pair stores ``steps + 1`` (0 if disconnected).
    Summing ``steps_i + 1`` across ``k`` subrooms along a path yields
    ``sum(steps_i) + (k - 1) + 1 = total_steps + 1``, which preserves the
    invariant across recursive levels without explicit cross-wall edges.

    Args:
        grid: Square mundane grid of ``#`` walls and ``.`` empty cells.

    Returns:
        Tuple of ``(pair_weights, openings)``, where ``pair_weights`` has
        length 6 indexed by ``PAIR_INDEX`` and ``openings`` is
        ``(north_col, south_col, west_row, east_row)``.

    Raises:
        ValueError: If any outer wall lacks a unique non-corner opening.
    """
    size = len(grid)
    walls = (
        [c for c in range(size) if grid[0][c] == "."],
        [c for c in range(size) if grid[size - 1][c] == "."],
        [r for r in range(size) if grid[r][0] == "."],
        [r for r in range(size) if grid[r][size - 1] == "."],
    )
    if any(len(wall_openings) != 1 for wall_openings in walls):
        raise ValueError("Each mundane outer wall must have one opening")

    openings = (walls[0][0], walls[1][0], walls[2][0], walls[3][0])
    if any(pos in (0, size - 1) for pos in openings):
        raise ValueError("Mundane doorway cannot lie on a corner")

    # Pad with a wall border so interior BFS steps need no bounds checks.
    width = size + 2
    wall_row = "#" * width
    padded = wall_row + "".join(f"#{row}#" for row in grid) + wall_row
    door_pos = (
        width + openings[0] + 1,
        size * width + openings[1] + 1,
        (openings[2] + 1) * width + 1,
        (openings[3] + 1) * width + size,
    )
    offsets = (-width, width, -1, 1)
    pair_weights = [0] * NUM_PAIRS

    for d1 in (NORTH, SOUTH, WEST):
        start = door_pos[d1]
        dists = [-1] * len(padded)
        dists[start] = 1
        queue = deque([start])
        targets = {door_pos[d2]: d2 for d2 in range(d1 + 1, 4)}
        remaining = len(targets)

        while queue and remaining:
            cell = queue.popleft()
            next_dist = dists[cell] + 1
            for offset in offsets:
                nxt = cell + offset
                if padded[nxt] == "." and dists[nxt] == -1:
                    dists[nxt] = next_dist
                    d2 = targets.get(nxt)
                    if d2 is not None:
                        pair_weights[PAIR_INDEX[(d1, d2)]] = next_dist
                        remaining -= 1
                        if remaining == 0:
                            break
                    queue.append(nxt)

    return pair_weights, openings


def _initial_weights(
    rooms: dict[str, tuple[list[str], list[str]]],
    names: list[str],
) -> list[int]:
    """Compute level-0 doorway weights and validate alignment across rooms."""
    weights = [0] * (NUM_PAIRS * len(names))
    reference_openings: tuple[int, int, int, int] | None = None

    for room_id, name in enumerate(names):
        pair_weights, openings = _mundane_weights(rooms[name][1])
        if openings[0] != openings[1] or openings[2] != openings[3]:
            raise ValueError(f"Misaligned doorways in room {name!r}")
        if reference_openings is None:
            reference_openings = openings
        elif openings != reference_openings:
            raise ValueError(f"Inconsistent doorway alignment in {name!r}")
        base = room_id * NUM_PAIRS
        weights[base : base + NUM_PAIRS] = pair_weights

    return weights


def _encode_recursive_grids(
    rooms: dict[str, tuple[list[str], list[str]]],
    names: list[str],
) -> list[list[list[int]]]:
    """Encode recursive room grids as integer room IDs."""
    name_to_id = {name: idx for idx, name in enumerate(names)}
    grids: list[list[list[int]]] = []
    for name in names:
        try:
            grids.append([[name_to_id[ch] for ch in row] for row in rooms[name][0]])
        except KeyError as exc:
            raise ValueError(f"Unknown room {exc.args[0]!r} in room {name!r}") from None
    return grids


def _subroom_edges(
    weights: list[int],
    num_rooms: int,
    *,
    by_index: bool,
) -> list[list[tuple[int, int, int]]]:
    """Return active ``(side1, side2, value)`` doorway edges per subroom."""
    edges: list[list[tuple[int, int, int]]] = []
    for room_id in range(num_rooms):
        base = room_id * NUM_PAIRS
        room_edges: list[tuple[int, int, int]] = []
        for pair_id, (d1, d2) in enumerate(DOOR_PAIRS):
            idx = base + pair_id
            if weights[idx]:
                room_edges.append((d1, d2, idx if by_index else weights[idx]))
        edges.append(room_edges)
    return edges


def _build_portal_graph(
    grid: list[list[int]],
    sub_edges: list[list[tuple[int, int, int]]],
    layout: _PortalLayout,
) -> list[list[tuple[int, int]]]:
    """Build the merged-portal adjacency list for one recursive room."""
    size = layout.size
    h_count = layout.num_portals // 2
    adj: list[list[tuple[int, int]]] = [[] for _ in range(layout.num_portals)]

    for r in range(size):
        row = grid[r]
        north_row = r * size
        south_row = north_row + size
        west_row = h_count + r * (size + 1)
        for c in range(size):
            edges = sub_edges[row[c]]
            if not edges:
                continue
            west = west_row + c
            portals = (north_row + c, south_row + c, west, west + 1)
            for d1, d2, edge_val in edges:
                u, v = portals[d1], portals[d2]
                adj[u].append((v, edge_val))
                adj[v].append((u, edge_val))

    return adj


def _hop_distances(
    adj: list[list[tuple[int, int]]],
    target: int,
) -> list[int]:
    """Compute unweighted shortest-path hop counts from all nodes to target."""
    num_nodes = len(adj)
    hops = [num_nodes] * num_nodes
    hops[target] = 0
    queue = deque([target])

    while queue:
        node = queue.popleft()
        next_hops = hops[node] + 1
        for nbr, _ in adj[node]:
            if hops[nbr] == num_nodes:
                hops[nbr] = next_hops
                queue.append(nbr)

    return hops


def _find_center_groups(
    adj: list[list[tuple[int, int]]],
    layout: _PortalLayout,
    room_name: str,
) -> list[list[int]]:
    """Verify center-boundary invariant and group connected center doorways.

    Checks via one DFS over outer portals that no non-center outer portal
    connects to any other outer portal. By induction, any path crossing a
    higher-level room can only enter and exit subrooms at their four center
    doorways.

    Args:
        adj: Merged-portal adjacency list for the room.
        layout: Portal index geometry for the room.
        room_name: Single-character room name for error messages.

    Returns:
        Sorted doorway side groups of size at least 2 that lie in the same
        connected component.

    Raises:
        ValueError: If any non-center outer portal connects to another outer
            portal.
    """
    outer_set = set(layout.outer_portals)
    center_side = {p: side for side, p in enumerate(layout.center_portals)}
    visited = bytearray(layout.num_portals)
    center_groups: list[list[int]] = []

    for start in layout.outer_portals:
        if visited[start] or not adj[start]:
            continue
        visited[start] = 1
        stack = [start]
        comp_outer = [start]
        while stack:
            node = stack.pop()
            for nbr, _ in adj[node]:
                if not visited[nbr]:
                    visited[nbr] = 1
                    stack.append(nbr)
                    if nbr in outer_set:
                        comp_outer.append(nbr)
        if len(comp_outer) > 1:
            if any(portal not in center_side for portal in comp_outer):
                raise ValueError(
                    f"Non-center boundary connection in room {room_name!r}"
                )
            center_groups.append(sorted(center_side[p] for p in comp_outer))

    return center_groups


def _build_search_tasks(
    adj: list[list[tuple[int, int]]],
    center_groups: list[list[int]],
    layout: _PortalLayout,
) -> list[_SearchTask]:
    """Build per-pair A* tasks with cached target hop distances."""
    hop_cache: dict[int, list[int]] = {}
    tasks: list[_SearchTask] = []
    for group in center_groups:
        for i in range(len(group) - 1):
            d1 = group[i]
            start = layout.center_portals[d1]
            for j in range(i + 1, len(group)):
                d2 = group[j]
                target = layout.center_portals[d2]
                hops = hop_cache.get(target)
                if hops is None:
                    hops = _hop_distances(adj, target)
                    hop_cache[target] = hops
                tasks.append(_SearchTask(PAIR_INDEX[(d1, d2)], start, target, hops))
    return tasks


def _compile_rooms(
    rec_grids: list[list[list[int]]],
    names: list[str],
    weights: list[int],
    layout: _PortalLayout,
) -> list[_CompiledRoom]:
    """Verify boundary invariants and compile static room graphs for A*."""
    sub_edges = _subroom_edges(weights, len(names), by_index=True)
    compiled: list[_CompiledRoom] = []
    for room_id, name in enumerate(names):
        adj = _build_portal_graph(rec_grids[room_id], sub_edges, layout)
        groups = _find_center_groups(adj, layout, name)
        compiled.append(_CompiledRoom(adj, _build_search_tasks(adj, groups, layout)))
    return compiled


def _astar_distance(
    adj: list[list[tuple[int, int]]],
    weights: list[int],
    task: _SearchTask,
    min_weight: int,
    inf: int,
) -> int:
    """Find shortest distance for ``task`` using hop-count A*.

    Every edge weight is at least ``min_weight`` and ``task.hop_dists`` is the
    exact unweighted distance to ``task.target``, so ``hop_dists[u] *
    min_weight`` is both admissible and consistent.
    """
    hop_dists = task.hop_dists
    start = task.start
    target = task.target
    dists = [inf] * len(adj)
    dists[start] = 0
    heap: list[tuple[int, int, int]] = [(hop_dists[start] * min_weight, 0, start)]

    while heap:
        _, dist, node = heappop(heap)
        if node == target:
            return dist
        if dist > dists[node]:
            continue
        for nbr, weight_idx in adj[node]:
            next_dist = dist + weights[weight_idx]
            if next_dist < dists[nbr]:
                dists[nbr] = next_dist
                heappush(
                    heap,
                    (next_dist + hop_dists[nbr] * min_weight, next_dist, nbr),
                )

    raise ValueError("Unreachable center doorway pair")


def _advance_level(
    compiled_rooms: list[_CompiledRoom],
    weights: list[int],
    num_portals: int,
) -> list[int]:
    """Compute next-level pairwise center-doorway weights for all rooms."""
    next_weights = [0] * len(weights)
    positive_weights = [w for w in weights if w > 0]
    if not positive_weights:
        return next_weights

    min_weight = min(positive_weights)
    inf = max(positive_weights) * num_portals + 1

    for room_id, room in enumerate(compiled_rooms):
        if not room.tasks:
            continue
        base = room_id * NUM_PAIRS
        for task in room.tasks:
            next_weights[base + task.pair_id] = _astar_distance(
                room.adj, weights, task, min_weight, inf
            )

    return next_weights


def _shortest_west_to_east(
    root_grid: list[list[int]],
    weights: list[int],
    num_rooms: int,
    layout: _PortalLayout,
) -> int:
    """Find minimum steps from any West outer doorway to any East doorway."""
    sub_edges = _subroom_edges(weights, num_rooms, by_index=False)
    adj = _build_portal_graph(root_grid, sub_edges, layout)

    inf = max(weights, default=0) * layout.num_portals + 1
    dists = [inf] * layout.num_portals
    heap: list[tuple[int, int]] = []
    for start in layout.west_portals:
        dists[start] = 0
        heap.append((0, start))
    targets = set(layout.east_portals)

    while heap:
        dist, node = heappop(heap)
        if dist > dists[node]:
            continue
        if node in targets:
            return dist - 1
        for nbr, weight in adj[node]:
            next_dist = dist + weight
            if next_dist < dists[nbr]:
                dists[nbr] = next_dist
                heappush(heap, (next_dist, nbr))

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
        ValueError: If schematics fail structural invariants or no path exists.
    """
    if expansions < 0:
        raise ValueError("Number of expansions must be non-negative")

    rooms = _parse_rooms(text)
    if ROOT_ROOM not in rooms:
        raise ValueError(f"Root room {ROOT_ROOM!r} not found in schematic")

    names = list(rooms)
    weights = _initial_weights(rooms, names)
    rec_grids = _encode_recursive_grids(rooms, names)
    rec_size = len(rec_grids[0])
    layout = _PortalLayout.for_size(rec_size)

    if expansions > 0:
        if rec_size % 2 == 0:
            raise ValueError("Recursive room grid size must be odd")
        prev_sig: tuple[bool, ...] | None = None
        compiled: list[_CompiledRoom] = []
        for _ in range(expansions):
            sig = tuple(w > 0 for w in weights)
            if sig != prev_sig:
                compiled = _compile_rooms(rec_grids, names, weights, layout)
                prev_sig = sig
            weights = _advance_level(compiled, weights, layout.num_portals)

    root_id = names.index(ROOT_ROOM)
    return _shortest_west_to_east(rec_grids[root_id], weights, len(names), layout)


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
    """Solve Part 2 (Day 12 is the Part 1-only Advent of Code finale).

    Args:
        text: Raw puzzle input text.

    Returns:
        ``None`` because Day 12 has no computational Part 2.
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
