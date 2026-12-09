"""Solve Advent of Code 2026 Day 9: Peaceful Parlor."""

from collections import deque
from pathlib import Path

UP = 1
RIGHT = 2
DOWN = 4
LEFT = 8
ALL_DIRS = UP | RIGHT | DOWN | LEFT

# Each tuple is (row_delta, col_delta, dir_bit, opposite_dir_bit).
DIRECTIONS = (
    (-1, 0, UP, DOWN),
    (0, 1, RIGHT, LEFT),
    (1, 0, DOWN, UP),
    (0, -1, LEFT, RIGHT),
)

SHAPE_TO_MASK = {
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}

MASK_TO_WEIGHT = {
    UP | DOWN: 2,
    LEFT | RIGHT: 3,
    DOWN | RIGHT: 5,
    DOWN | LEFT: 7,
    UP | RIGHT: 11,
    UP | LEFT: 13,
}

OBSTRUCTION = -2
UNKNOWN = -1


def deduce_board(lines: list[str]) -> list[list[int]]:
    """Deduce trace shapes iteratively using degree-2 local propagation.

    Args:
        lines: Non-empty grid lines representing the mainboard.

    Returns:
        A 2D grid of tile states: positive 4-bit connection masks for known or
        deduced traces, OBSTRUCTION for '#', and UNKNOWN for unresolved '.'.
    """
    rows = len(lines)
    cols = len(lines[0])

    state = [[UNKNOWN] * cols for _ in range(rows)]
    must = [[0] * cols for _ in range(rows)]
    cant = [[0] * cols for _ in range(rows)]

    for r, row in enumerate(lines):
        for c, ch in enumerate(row):
            if ch == "#":
                state[r][c] = OBSTRUCTION
            elif ch in SHAPE_TO_MASK:
                state[r][c] = SHAPE_TO_MASK[ch]

    queue: deque[tuple[int, int]] = deque()

    # Seed initial constraints from borders, obstructions, and known traces.
    for r in range(rows):
        for c in range(cols):
            if state[r][c] != UNKNOWN:
                continue
            m = 0
            k = 0
            for dr, dc, bit, opp_bit in DIRECTIONS:
                nr, nc = r + dr, c + dc
                if not (0 <= nr < rows and 0 <= nc < cols):
                    k |= bit
                else:
                    nbr = state[nr][nc]
                    if nbr == OBSTRUCTION:
                        k |= bit
                    elif nbr > 0:
                        if nbr & opp_bit:
                            m |= bit
                        else:
                            k |= bit
            must[r][c] = m
            cant[r][c] = k

            if m.bit_count() == 2:
                state[r][c] = m
                queue.append((r, c))
            elif k.bit_count() == 2:
                state[r][c] = ALL_DIRS ^ k
                queue.append((r, c))

    # Propagate newly deduced traces to adjacent unknown tiles.
    while queue:
        r, c = queue.popleft()
        mask = state[r][c]
        for dr, dc, bit, opp_bit in DIRECTIONS:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue
            if state[nr][nc] != UNKNOWN:
                continue
            if mask & bit:
                must[nr][nc] |= opp_bit
            else:
                cant[nr][nc] |= opp_bit

            if must[nr][nc].bit_count() == 2:
                state[nr][nc] = must[nr][nc]
                queue.append((nr, nc))
            elif cant[nr][nc].bit_count() == 2:
                state[nr][nc] = ALL_DIRS ^ cant[nr][nc]
                queue.append((nr, nc))

    return state


def part_one(text: str) -> int | str:
    """Compute the print time of all known and locally deducible traces.

    Args:
        text: Raw puzzle input containing the damaged mainboard grid.

    Returns:
        Total print time in microseconds for all known and deduced traces.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return 0

    state = deduce_board(lines)
    total = 0
    for r, row in enumerate(state):
        for c, mask in enumerate(row):
            if mask > 0:
                total += MASK_TO_WEIGHT[mask] * (1 + r + 1000 * c)
    return total


def score_board(masks: list[int], cols: int) -> int:
    """Compute the total print time for all determined trace tiles.

    Args:
        masks: Flat list of tile masks (positive 4-bit mask for known traces).
        cols: Grid width used to recover row and column coordinates.

    Returns:
        Total print time in microseconds.
    """
    total = 0
    for idx, mask in enumerate(masks):
        if mask > 0:
            r, c = divmod(idx, cols)
            total += MASK_TO_WEIGHT[mask] * (1 + r + 1000 * c)
    return total


def _apply_edge(
    cols: int,
    non_obs: int,
    must: list[int],
    cant: list[int],
    other_end: list[int],
    comp_len: list[int],
    u: int,
    bit: int,
    opp_bit: int,
    v: int,
    on: bool,
    touched: list[int] | deque[int],
) -> bool:
    """Assign an edge between adjacent tiles and enforce no-subloop closure.

    Args:
        cols: Grid width.
        non_obs: Total number of non-obstruction tiles.
        must: Flat list of required connection bitmasks per tile.
        cant: Flat list of forbidden connection bitmasks per tile.
        other_end: Flat list mapping each path endpoint to its opposite end.
        comp_len: Flat list mapping each path endpoint to its path length.
        u: First tile index.
        bit: Direction bit from u to v.
        opp_bit: Direction bit from v to u.
        v: Second tile index.
        on: True to require the edge, False to forbid it.
        touched: Collection receiving modified tile indices for propagation.

    Returns:
        True if the assignment is consistent, False on contradiction.
    """
    if on:
        if must[u] & bit:
            return True
        if cant[u] & bit:
            return False
        if must[u].bit_count() >= 2 or must[v].bit_count() >= 2:
            return False
        must[u] |= bit
        must[v] |= opp_bit
        eu = other_end[u]
        ev = other_end[v]
        if eu == v:
            if comp_len[u] != non_obs:
                return False
        else:
            new_len = comp_len[u] + comp_len[v]
            other_end[eu] = ev
            other_end[ev] = eu
            comp_len[eu] = new_len
            comp_len[ev] = new_len
            if 2 < new_len < non_obs:
                r1, c1 = divmod(eu, cols)
                r2, c2 = divmod(ev, cols)
                if abs(r1 - r2) + abs(c1 - c2) == 1:
                    for dr, dc, b, ob in DIRECTIONS:
                        if r1 + dr == r2 and c1 + dc == c2:
                            if not _apply_edge(
                                cols,
                                non_obs,
                                must,
                                cant,
                                other_end,
                                comp_len,
                                eu,
                                b,
                                ob,
                                ev,
                                False,
                                touched,
                            ):
                                return False
                            break
        touched.append(u)
        touched.append(v)
        return True

    if cant[u] & bit:
        return True
    if must[u] & bit:
        return False
    cant[u] |= bit
    cant[v] |= opp_bit
    touched.append(u)
    touched.append(v)
    return True


def _propagate_single_loop(
    cols: int,
    non_obs: int,
    is_obs: list[bool],
    must: list[int],
    cant: list[int],
    other_end: list[int],
    comp_len: list[int],
    seed_vertices: list[int],
) -> bool:
    """Propagate degree-2 and no-subloop constraints in place.

    Args:
        cols: Grid width.
        non_obs: Total number of non-obstruction tiles.
        is_obs: Flat boolean list marking obstruction tiles.
        must: Flat list of required connection bitmasks per tile.
        cant: Flat list of forbidden connection bitmasks per tile.
        other_end: Flat list mapping each path endpoint to its opposite end.
        comp_len: Flat list mapping each path endpoint to its path length.
        seed_vertices: Initial vertices to inspect in the propagation queue.

    Returns:
        True if propagation reaches a consistent state, False on contradiction.
    """
    queue: deque[int] = deque(seed_vertices)

    while queue:
        u = queue.popleft()
        if is_obs[u]:
            continue
        mc = must[u].bit_count()
        cc = cant[u].bit_count()
        if mc > 2 or cc > 2 or (must[u] & cant[u]):
            return False
        r, c = divmod(u, cols)
        if mc == 2 and cc < 2:
            rem = ALL_DIRS ^ must[u] ^ cant[u]
            for dr, dc, bit, opp_bit in DIRECTIONS:
                if rem & bit:
                    v = (r + dr) * cols + (c + dc)
                    if not _apply_edge(
                        cols,
                        non_obs,
                        must,
                        cant,
                        other_end,
                        comp_len,
                        u,
                        bit,
                        opp_bit,
                        v,
                        False,
                        queue,
                    ):
                        return False
        elif cc == 2 and mc < 2:
            rem = ALL_DIRS ^ must[u] ^ cant[u]
            for dr, dc, bit, opp_bit in DIRECTIONS:
                if rem & bit:
                    v = (r + dr) * cols + (c + dc)
                    if not _apply_edge(
                        cols,
                        non_obs,
                        must,
                        cant,
                        other_end,
                        comp_len,
                        u,
                        bit,
                        opp_bit,
                        v,
                        True,
                        queue,
                    ):
                        return False
    return True


def _solve_single_loop(
    rows: int,
    cols: int,
    non_obs: int,
    is_obs: list[bool],
    must: list[int],
    cant: list[int],
    other_end: list[int],
    comp_len: list[int],
) -> list[int] | None:
    """Complete a single-loop board via constraint propagation and search.

    Args:
        rows: Grid height.
        cols: Grid width.
        non_obs: Total number of non-obstruction tiles.
        is_obs: Flat boolean list marking obstruction tiles.
        must: Flat list of required connection bitmasks per tile.
        cant: Flat list of forbidden connection bitmasks per tile.
        other_end: Flat list mapping each path endpoint to its opposite end.
        comp_len: Flat list mapping each path endpoint to its path length.

    Returns:
        Flat list of 4-bit connection masks for the solved board, or None if
        the current branch has no valid single-loop completion.
    """
    # Choose an unresolved tile, preferring one with an active path endpoint.
    branch_u = -1
    for u in range(rows * cols):
        if is_obs[u]:
            continue
        mc = must[u].bit_count()
        if mc < 2:
            branch_u = u
            if mc == 1:
                break

    if branch_u == -1:
        return must

    r, c = divmod(branch_u, cols)
    rem = ALL_DIRS ^ must[branch_u] ^ cant[branch_u]
    for dr, dc, bit, opp_bit in DIRECTIONS:
        if rem & bit:
            v = (r + dr) * cols + (c + dc)
            for edge_on in (True, False):
                next_must = must.copy()
                next_cant = cant.copy()
                next_end = other_end.copy()
                next_len = comp_len.copy()
                seeds: list[int] = []
                if not _apply_edge(
                    cols,
                    non_obs,
                    next_must,
                    next_cant,
                    next_end,
                    next_len,
                    branch_u,
                    bit,
                    opp_bit,
                    v,
                    edge_on,
                    seeds,
                ):
                    continue
                if _propagate_single_loop(
                    cols,
                    non_obs,
                    is_obs,
                    next_must,
                    next_cant,
                    next_end,
                    next_len,
                    seeds,
                ):
                    solved = _solve_single_loop(
                        rows,
                        cols,
                        non_obs,
                        is_obs,
                        next_must,
                        next_cant,
                        next_end,
                        next_len,
                    )
                    if solved is not None:
                        return solved
            return None
    return None


def solve_full_board(lines: list[str]) -> list[int]:
    """Deduce every damaged trace so all traces form one closed loop.

    Args:
        lines: Non-empty grid lines representing the mainboard.

    Returns:
        Flat list of solved tile masks (0 for obstructions, positive 4-bit
        masks for traces).

    Raises:
        ValueError: If the board has no valid single-loop solution.
    """
    rows = len(lines)
    cols = len(lines[0])
    total_cells = rows * cols
    is_obs = [False] * total_cells
    must = [0] * total_cells
    cant = [0] * total_cells
    other_end = list(range(total_cells))
    comp_len = [1] * total_cells
    non_obs = 0

    for r, row in enumerate(lines):
        for c, ch in enumerate(row):
            u = r * cols + c
            if ch == "#":
                is_obs[u] = True
                cant[u] = ALL_DIRS
            else:
                non_obs += 1
                for dr, dc, bit, _ in DIRECTIONS:
                    nr, nc = r + dr, c + dc
                    if not (0 <= nr < rows and 0 <= nc < cols) or lines[nr][nc] == "#":
                        cant[u] |= bit

    if non_obs == 0:
        return [0] * total_cells

    # Apply pre-filled trace tiles before starting propagation.
    ignored: list[int] = []
    for r, row in enumerate(lines):
        for c, ch in enumerate(row):
            if ch not in SHAPE_TO_MASK:
                continue
            u = r * cols + c
            mask = SHAPE_TO_MASK[ch]
            for dr, dc, bit, opp_bit in DIRECTIONS:
                nr, nc = r + dr, c + dc
                if not (0 <= nr < rows and 0 <= nc < cols):
                    if mask & bit:
                        raise ValueError("Pre-filled trace exits the board.")
                    continue
                v = nr * cols + nc
                if is_obs[v]:
                    if mask & bit:
                        raise ValueError("Pre-filled trace hits obstruction.")
                    continue
                if not _apply_edge(
                    cols,
                    non_obs,
                    must,
                    cant,
                    other_end,
                    comp_len,
                    u,
                    bit,
                    opp_bit,
                    v,
                    bool(mask & bit),
                    ignored,
                ):
                    raise ValueError("Conflicting pre-filled traces.")

    seeds = [u for u in range(total_cells) if not is_obs[u]]
    if not _propagate_single_loop(
        cols, non_obs, is_obs, must, cant, other_end, comp_len, seeds
    ):
        raise ValueError("No valid single-loop solution exists.")

    solved = _solve_single_loop(
        rows, cols, non_obs, is_obs, must, cant, other_end, comp_len
    )
    if solved is None:
        raise ValueError("No valid single-loop solution exists.")
    return solved


def part_two(text: str) -> int | str:
    """Compute the print time of the fully repaired single-loop mainboard.

    Args:
        text: Raw puzzle input containing the damaged mainboard grid.

    Returns:
        Total print time in microseconds for the complete single-loop board.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return 0

    solved = solve_full_board(lines)
    return score_board(solved, len(lines[0]))


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
