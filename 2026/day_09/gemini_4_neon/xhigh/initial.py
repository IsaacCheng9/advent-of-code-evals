"""Solve Advent of Code 2026 Day 9: Peaceful Parlor."""

from collections import deque
from pathlib import Path

NORTH = 1
SOUTH = 2
WEST = 4
EAST = 8
ALL_DIRS = NORTH | SOUTH | WEST | EAST

# Each entry is (row_delta, col_delta, outgoing_bit, neighbour_incoming_bit).
DIRECTIONS: tuple[tuple[int, int, int, int], ...] = (
    (-1, 0, NORTH, SOUTH),
    (1, 0, SOUTH, NORTH),
    (0, -1, WEST, EAST),
    (0, 1, EAST, WEST),
)

TILE_TO_MASK: dict[str, int] = {
    "|": NORTH | SOUTH,
    "-": WEST | EAST,
    "F": SOUTH | EAST,
    "7": SOUTH | WEST,
    "L": NORTH | EAST,
    "J": NORTH | WEST,
}

MASK_TO_TILE: dict[int, str] = {mask: tile for tile, mask in TILE_TO_MASK.items()}

BASE_PRINT_TIME: dict[str, int] = {
    "|": 2,
    "-": 3,
    "F": 5,
    "7": 7,
    "L": 11,
    "J": 13,
}


def _deduce_traces(text: str) -> list[list[str]]:
    """Deduce damaged trace shapes via local degree-2 constraint propagation.

    Repeatedly inspects damaged tiles using a worklist queue. Because every
    trace connects in exactly two directions, a damaged tile is uniquely
    determined once two neighbouring directions are forced connected or two
    are blocked by board edges, obstructions, or non-connecting traces.

    Args:
        text: Raw puzzle grid containing traces, obstructions, and damaged
            tiles.

    Returns:
        Grid after propagating all locally deducible damaged traces to a fixed
        point.
    """
    grid = [list(line.strip()) for line in text.splitlines() if line.strip()]
    if not grid:
        return []

    rows = len(grid)
    cols = len(grid[0])
    in_queue = [[False] * cols for _ in range(rows)]
    queue: deque[tuple[int, int]] = deque()

    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == ".":
                queue.append((r, c))
                in_queue[r][c] = True

    while queue:
        r, c = queue.popleft()
        in_queue[r][c] = False
        if grid[r][c] != ".":
            continue

        connected = 0
        blocked = 0
        for dr, dc, bit, opp in DIRECTIONS:
            nr = r + dr
            nc = c + dc
            if not (0 <= nr < rows and 0 <= nc < cols):
                blocked |= bit
                continue
            neighbour = grid[nr][nc]
            if neighbour == "#":
                blocked |= bit
            elif neighbour != ".":
                if TILE_TO_MASK[neighbour] & opp:
                    connected |= bit
                else:
                    blocked |= bit

        if connected.bit_count() == 2:
            mask = connected
        elif blocked.bit_count() == 2:
            mask = ALL_DIRS ^ blocked
        else:
            continue

        grid[r][c] = MASK_TO_TILE[mask]
        for dr, dc, _, _ in DIRECTIONS:
            nr = r + dr
            nc = c + dc
            if (
                0 <= nr < rows
                and 0 <= nc < cols
                and grid[nr][nc] == "."
                and not in_queue[nr][nc]
            ):
                queue.append((nr, nc))
                in_queue[nr][nc] = True

    return grid


def _total_print_time(grid: list[list[str]]) -> int:
    """Compute total print time in microseconds across all known traces.

    Args:
        grid: Mainboard grid containing traces, obstructions, and possibly
            undetermined damaged tiles.

    Returns:
        Sum of base print time multiplied by position factor across all known
        trace tiles.
    """
    total = 0
    for r, row in enumerate(grid):
        for c, tile in enumerate(row):
            base = BASE_PRINT_TIME.get(tile)
            if base is not None:
                total += base * (1 + r + 1000 * c)
    return total


def _solve_single_loop(text: str) -> list[list[str]]:
    """Deduce all damaged traces so every trace forms one closed loop.

    Models orthogonal adjacencies between non-obstruction tiles as edges that
    are unknown (0), connected (1), or blocked (-1). Propagates degree-2
    constraints and forbids closing any cycle shorter than the total number of
    trace tiles by tracking open path endpoints and lengths, falling back to
    backtracking search if any edges remain undecided.

    Args:
        text: Raw puzzle grid containing traces, obstructions, and damaged
            tiles.

    Returns:
        Completed grid where all non-obstruction tiles form a single closed
        loop.

    Raises:
        ValueError: If no single-loop solution exists for the input grid.
    """
    grid = [list(line.strip()) for line in text.splitlines() if line.strip()]
    if not grid:
        return []

    rows = len(grid)
    cols = len(grid[0])
    vid = [[-1] * cols for _ in range(rows)]
    coords: list[tuple[int, int]] = []
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != "#":
                vid[r][c] = len(coords)
                coords.append((r, c))

    n_verts = len(coords)
    if n_verts == 0:
        return grid

    edges: list[tuple[int, int]] = []
    # Each adjacency entry is (edge_id, neighbour_vertex, direction_bit).
    adj: list[list[tuple[int, int, int]]] = [[] for _ in range(n_verts)]
    for u, (r, c) in enumerate(coords):
        if r + 1 < rows and vid[r + 1][c] != -1:
            v = vid[r + 1][c]
            eid = len(edges)
            edges.append((u, v))
            adj[u].append((eid, v, SOUTH))
            adj[v].append((eid, u, NORTH))
        if c + 1 < cols and vid[r][c + 1] != -1:
            v = vid[r][c + 1]
            eid = len(edges)
            edges.append((u, v))
            adj[u].append((eid, v, EAST))
            adj[v].append((eid, u, WEST))

    state = [0] * len(edges)
    on_cnt = [0] * n_verts
    unk_cnt = [len(adj[u]) for u in range(n_verts)]
    if any(count < 2 for count in unk_cnt):
        raise ValueError("Grid contains a trace tile with fewer than 2 neighbours.")

    # For every vertex currently at the end of a connected path of ON edges,
    # other_end[u] stores the opposite endpoint and path_len[u] stores the
    # number of vertices in that path.
    other_end = list(range(n_verts))
    path_len = [1] * n_verts
    edge_trail: list[int] = []
    merge_trail: list[tuple[int, int, int, int, int, int]] = []

    def undo(edge_mark: int, merge_mark: int) -> None:
        while len(merge_trail) > merge_mark:
            eu, old_eu, old_len_eu, ev, old_ev, old_len_ev = merge_trail.pop()
            other_end[eu] = old_eu
            path_len[eu] = old_len_eu
            other_end[ev] = old_ev
            path_len[ev] = old_len_ev
        while len(edge_trail) > edge_mark:
            eid = edge_trail.pop()
            val = state[eid]
            state[eid] = 0
            u, v = edges[eid]
            unk_cnt[u] += 1
            unk_cnt[v] += 1
            if val == 1:
                on_cnt[u] -= 1
                on_cnt[v] -= 1

    def propagate(
        initial_edges: list[tuple[int, int]],
        initial_verts: list[int],
    ) -> bool:
        e_queue: deque[tuple[int, int]] = deque(initial_edges)
        v_queue: deque[int] = deque(initial_verts)

        while e_queue or v_queue:
            while e_queue:
                eid, val = e_queue.popleft()
                cur = state[eid]
                if cur != 0:
                    if cur != val:
                        return False
                    continue

                u, v = edges[eid]
                if val == 1 and (on_cnt[u] == 2 or on_cnt[v] == 2):
                    return False

                state[eid] = val
                edge_trail.append(eid)
                unk_cnt[u] -= 1
                unk_cnt[v] -= 1

                if val == 1:
                    on_cnt[u] += 1
                    on_cnt[v] += 1
                    eu = other_end[u]
                    ev = other_end[v]
                    if eu == v:
                        if path_len[u] < n_verts:
                            return False
                    else:
                        new_len = path_len[u] + path_len[v]
                        merge_trail.append(
                            (
                                eu,
                                other_end[eu],
                                path_len[eu],
                                ev,
                                other_end[ev],
                                path_len[ev],
                            )
                        )
                        other_end[eu] = ev
                        other_end[ev] = eu
                        path_len[eu] = new_len
                        path_len[ev] = new_len
                        # Forbid an unknown edge directly linking the two ends
                        # of an incomplete path, as it would close a subloop.
                        if new_len < n_verts:
                            for e2, w, _ in adj[eu]:
                                if w == ev and state[e2] == 0:
                                    e_queue.append((e2, -1))

                if on_cnt[u] + unk_cnt[u] < 2 or on_cnt[v] + unk_cnt[v] < 2:
                    return False
                if unk_cnt[u] > 0 and (on_cnt[u] == 2 or on_cnt[u] + unk_cnt[u] == 2):
                    v_queue.append(u)
                if unk_cnt[v] > 0 and (on_cnt[v] == 2 or on_cnt[v] + unk_cnt[v] == 2):
                    v_queue.append(v)

            if v_queue:
                u = v_queue.popleft()
                if unk_cnt[u] == 0:
                    continue
                if on_cnt[u] == 2:
                    for eid, _, _ in adj[u]:
                        if state[eid] == 0:
                            e_queue.append((eid, -1))
                elif on_cnt[u] + unk_cnt[u] == 2:
                    for eid, _, _ in adj[u]:
                        if state[eid] == 0:
                            e_queue.append((eid, 1))

        return True

    def search() -> bool:
        best_u = -1
        best_key = (2, 5)
        for u in range(n_verts):
            uc = unk_cnt[u]
            if uc > 0:
                key = (0 if on_cnt[u] == 1 else 1, uc)
                if key < best_key:
                    best_key = key
                    best_u = u
                    if key == (0, 2):
                        break

        if best_u == -1:
            return True

        branch_eid = next(eid for eid, _, _ in adj[best_u] if state[eid] == 0)
        for val in (1, -1):
            edge_mark = len(edge_trail)
            merge_mark = len(merge_trail)
            if propagate([(branch_eid, val)], []) and search():
                return True
            undo(edge_mark, merge_mark)
        return False

    initial_edges: list[tuple[int, int]] = []
    for u, (r, c) in enumerate(coords):
        tile = grid[r][c]
        mask = TILE_TO_MASK.get(tile)
        if mask is not None:
            connected_count = 0
            for eid, _, bit in adj[u]:
                if mask & bit:
                    initial_edges.append((eid, 1))
                    connected_count += 1
                else:
                    initial_edges.append((eid, -1))
            if connected_count != 2:
                raise ValueError(f"Clue {tile!r} at {(r, c)} connects outside grid.")

    initial_verts = [u for u in range(n_verts) if unk_cnt[u] == 2]
    if not propagate(initial_edges, initial_verts) or not search():
        raise ValueError("No single closed loop solution exists.")

    solved = [["#"] * cols for _ in range(rows)]
    for u, (r, c) in enumerate(coords):
        mask = 0
        for eid, _, bit in adj[u]:
            if state[eid] == 1:
                mask |= bit
        solved[r][c] = MASK_TO_TILE[mask]
    return solved


def part_one(text: str) -> int | str:
    """Compute the print time of all undamaged and locally deduced traces.

    Args:
        text: Raw puzzle input describing the mainboard grid.

    Returns:
        Total print time in microseconds across all known trace tiles.
    """
    return _total_print_time(_deduce_traces(text))


def part_two(text: str) -> int | str:
    """Compute the print time of the fully repaired single-loop mainboard.

    Args:
        text: Raw puzzle input describing the mainboard grid.

    Returns:
        Total print time in microseconds across all trace tiles once every
        damaged trace is deduced to form a single closed loop.
    """
    return _total_print_time(_solve_single_loop(text))


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    p2 = part_two(puzzle_text)
    if p2 is not None:
        print(f"Part 2: {p2}")
