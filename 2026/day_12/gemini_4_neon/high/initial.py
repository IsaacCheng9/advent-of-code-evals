"""Advent of Code 2026 Day 12: Unfathomable Workshop."""

import heapq
import re
from collections import deque
from pathlib import Path

SIDES = ("N", "S", "W", "E")
OPPOSITE = {"N": "S", "S": "N", "W": "E", "E": "W"}
DELTAS = {"N": (-1, 0), "S": (1, 0), "W": (0, -1), "E": (0, 1)}


def _parse_schematic(
    text: str,
) -> dict[str, tuple[list[str], list[str]]]:
    """Parse room definitions into recursive and mundane square grids.

    Args:
        text: Raw puzzle schematic text.

    Returns:
        Mapping from single-character room name to a (recursive_grid,
        mundane_grid) tuple.
    """
    rooms: dict[str, tuple[list[str], list[str]]] = {}
    blocks = re.split(r"\n\s*\n(?=Room )", text.strip())
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        match = re.fullmatch(r'Room "(.)":', lines[0])
        if not match:
            msg = f"Unexpected room header: {lines[0]!r}"
            raise ValueError(msg)
        name = match.group(1)
        grid_lines = lines[1:]
        if len(grid_lines) % 2 != 0:
            msg = f"Room {name!r} has an odd number of grid lines"
            raise ValueError(msg)
        size = len(grid_lines) // 2
        recursive = grid_lines[:size]
        mundane = grid_lines[size:]
        rooms[name] = (recursive, mundane)
    return rooms


def _mundane_door_distances(
    grid: list[str],
) -> dict[tuple[str, str], int]:
    """Compute shortest-path step counts between the four outer doorways.

    Args:
        grid: Square mundane grid of walls ('#') and open spaces ('.').

    Returns:
        Mapping from ordered (side_a, side_b) pairs to shortest step counts.
    """
    size = len(grid)
    openings = {
        "N": [(0, c) for c in range(size) if grid[0][c] == "."],
        "S": [(size - 1, c) for c in range(size) if grid[size - 1][c] == "."],
        "W": [(r, 0) for r in range(size) if grid[r][0] == "."],
        "E": [(r, size - 1) for r in range(size) if grid[r][size - 1] == "."],
    }
    doors: dict[str, tuple[int, int]] = {}
    for side, cells in openings.items():
        if len(cells) != 1:
            msg = f"Expected 1 opening on side {side}, found {len(cells)}"
            raise ValueError(msg)
        doors[side] = cells[0]

    distances: dict[tuple[str, str], int] = {}
    for start_side, start_pos in doors.items():
        queue: deque[tuple[int, int]] = deque([start_pos])
        dist = {start_pos: 0}
        while queue:
            r, c = queue.popleft()
            next_dist = dist[(r, c)] + 1
            for dr, dc in DELTAS.values():
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < size
                    and 0 <= nc < size
                    and grid[nr][nc] == "."
                    and (nr, nc) not in dist
                ):
                    dist[(nr, nc)] = next_dist
                    queue.append((nr, nc))
        for end_side, end_pos in doors.items():
            if end_side != start_side and end_pos in dist:
                distances[(start_side, end_side)] = dist[end_pos]
    return distances


def _verify_center_door_invariant(
    rec_grid: list[str],
    prev_dists: dict[str, dict[tuple[str, str], int]],
    center_doors: set[tuple[int, int, str]],
) -> None:
    """Verify no non-center outer doorway connects to another outer doorway.

    When every room satisfies this invariant at level k, any simple path
    between distinct boundary cells of a level-(k+1) room can enter and exit
    each sub-room only through its four center doorways, making the 4-door
    distance summary exact at all recursion levels.

    Args:
        rec_grid: Square recursive grid of sub-room names.
        prev_dists: Door-to-door distances for each room at the previous level.
        center_doors: The four center outer-boundary (row, col, side) states.

    Raises:
        ValueError: If any non-center outer doorway reaches another outer
            doorway.
    """
    size = len(rec_grid)
    boundary = (
        [(0, c, "N") for c in range(size)]
        + [(size - 1, c, "S") for c in range(size)]
        + [(r, 0, "W") for r in range(size)]
        + [(r, size - 1, "E") for r in range(size)]
    )
    boundary_set = set(boundary)
    visited_boundary: set[tuple[int, int, str]] = set()

    for start in boundary:
        if start in visited_boundary:
            continue
        queue = deque([start])
        seen = {start}
        reached_boundary: list[tuple[int, int, str]] = []
        while queue:
            r, c, side = queue.popleft()
            if (r, c, side) in boundary_set:
                reached_boundary.append((r, c, side))
            room_dists = prev_dists[rec_grid[r][c]]
            for next_side in SIDES:
                if (side, next_side) in room_dists:
                    nxt = (r, c, next_side)
                    if nxt not in seen:
                        seen.add(nxt)
                        queue.append(nxt)
            dr, dc = DELTAS[side]
            nr, nc = r + dr, c + dc
            if 0 <= nr < size and 0 <= nc < size:
                nxt = (nr, nc, OPPOSITE[side])
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
        visited_boundary.update(reached_boundary)
        if len(reached_boundary) > 1:
            for node in reached_boundary:
                if node not in center_doors:
                    msg = (
                        "Non-center boundary doorway connected across room: "
                        f"{reached_boundary}"
                    )
                    raise ValueError(msg)


def _expand_level(
    rooms: dict[str, tuple[list[str], list[str]]],
    prev_dists: dict[str, dict[tuple[str, str], int]],
    verify_invariant: bool = True,
) -> dict[str, dict[tuple[str, str], int]]:
    """Compute center-doorway shortest paths for one higher expansion level.

    Args:
        rooms: Parsed room definitions.
        prev_dists: Door-to-door distances for each room at level k.
        verify_invariant: Whether to verify the center-door boundary invariant.

    Returns:
        Door-to-door distances for each room at level k + 1.
    """
    # Precompute room-local adjacency lists for fast Dijkstra runs.
    room_edges: dict[str, dict[str, list[tuple[str, int]]]] = {}
    for rname, dmap in prev_dists.items():
        adj: dict[str, list[tuple[str, int]]] = {s: [] for s in SIDES}
        for (s1, s2), weight in dmap.items():
            adj[s1].append((s2, weight))
        room_edges[rname] = adj

    next_dists: dict[str, dict[tuple[str, str], int]] = {}
    for name, (rec_grid, _) in rooms.items():
        size = len(rec_grid)
        mid = size // 2
        center_doors = {
            "N": (0, mid, "N"),
            "S": (size - 1, mid, "S"),
            "W": (mid, 0, "W"),
            "E": (mid, size - 1, "E"),
        }
        if verify_invariant:
            _verify_center_door_invariant(
                rec_grid, prev_dists, set(center_doors.values())
            )

        distances: dict[tuple[str, str], int] = {}
        # Compute from the first three sides and mirror by symmetry.
        for start_side in ("N", "S", "W"):
            start_node = center_doors[start_side]
            heap: list[tuple[int, tuple[int, int, str]]] = [(0, start_node)]
            dist = {start_node: 0}
            while heap:
                cur_d, (r, c, side) = heapq.heappop(heap)
                if cur_d > dist[(r, c, side)]:
                    continue
                for next_side, weight in room_edges[rec_grid[r][c]][side]:
                    nxt = (r, c, next_side)
                    nd = cur_d + weight
                    if nxt not in dist or nd < dist[nxt]:
                        dist[nxt] = nd
                        heapq.heappush(heap, (nd, nxt))
                dr, dc = DELTAS[side]
                nr, nc = r + dr, c + dc
                if 0 <= nr < size and 0 <= nc < size:
                    nxt = (nr, nc, OPPOSITE[side])
                    nd = cur_d + 1
                    if nxt not in dist or nd < dist[nxt]:
                        dist[nxt] = nd
                        heapq.heappush(heap, (nd, nxt))

            for end_side, end_node in center_doors.items():
                if end_side != start_side and end_node in dist:
                    distances[(start_side, end_side)] = dist[end_node]
                    distances[(end_side, start_side)] = dist[end_node]

        next_dists[name] = distances
    return next_dists


def solve(text: str, expansions: int = 8) -> int:
    """Find the shortest path from leftmost to rightmost column of room 'T'.

    Args:
        text: Raw puzzle schematic text.
        expansions: Number of recursive expansions before mundane deployment.

    Returns:
        Fewest steps from any leftmost-column opening to any rightmost-column
        opening.
    """
    rooms = _parse_schematic(text)
    dists = {
        name: _mundane_door_distances(mundane) for name, (_, mundane) in rooms.items()
    }
    # Level 0 is mundane; level 1 is room T with 0 recursive expansions;
    # level (expansions + 1) applies the requested recursive expansions.
    prev_conn: dict[str, frozenset[tuple[str, str]]] | None = None
    for _ in range(expansions + 1):
        # Once connectivity stabilizes, invariant holds by induction.
        cur_conn = {name: frozenset(d.keys()) for name, d in dists.items()}
        should_verify = prev_conn is None or cur_conn != prev_conn
        dists = _expand_level(rooms, dists, verify_invariant=should_verify)
        prev_conn = cur_conn
    return dists["T"][("W", "E")]


def part_one(text: str) -> int | str:
    """Solve Part 1: shortest path across room 'T' after 8 expansions.

    Args:
        text: Raw puzzle schematic text.

    Returns:
        Minimum number of steps from leftmost column to rightmost column.
    """
    return solve(text, expansions=8)


def part_two(text: str) -> int | str | None:
    """Placeholder for Part 2.

    Args:
        text: Raw puzzle schematic text.

    Returns:
        None until Part 2 is implemented.
    """
    return None


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
