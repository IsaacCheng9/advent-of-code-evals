"""Advent of Code 2026 Day 9: Peaceful Parlor."""

from collections import deque
from pathlib import Path

# Direction indices: 0 = up, 1 = right, 2 = down, 3 = left.
DIRS: tuple[tuple[int, int], ...] = ((-1, 0), (0, 1), (1, 0), (0, -1))
OPPOSITE: tuple[int, ...] = (2, 3, 0, 1)

CHAR_TO_EDGES: dict[str, tuple[int, int, int, int]] = {
    "|": (1, 0, 1, 0),
    "-": (0, 1, 0, 1),
    "F": (0, 1, 1, 0),
    "7": (0, 0, 1, 1),
    "L": (1, 1, 0, 0),
    "J": (1, 0, 0, 1),
}
EDGES_TO_CHAR: dict[tuple[int, int, int, int], str] = {
    edges: char for char, edges in CHAR_TO_EDGES.items()
}
BASE_PRINT_TIME: dict[str, int] = {
    "|": 2,
    "-": 3,
    "F": 5,
    "7": 7,
    "L": 11,
    "J": 13,
}


def _deduce_board(
    grid: list[str], *, forbid_premature_loops: bool = False
) -> list[str]:
    """Deduce damaged trace shapes via constraint propagation.

    Each non-obstruction tile connects in exactly two directions. Whenever a
    damaged tile has two known connections or two known non-connections, its
    remaining two edges are uniquely forced and its shape is determined. When
    ``forbid_premature_loops`` is True, open path endpoints are tracked so any
    unknown edge that would close a loop shorter than all trace tiles is also
    blocked.

    Args:
        grid: Rectangular mainboard lines made of '#', '.', and trace chars.
        forbid_premature_loops: Whether to block edges that close premature
            loops.

    Returns:
        Grid with all deducible damaged traces filled in.
    """
    rows = len(grid)
    cols = len(grid[0])
    n = rows * cols
    total_traces = sum(1 for r in range(rows) for c in range(cols) if grid[r][c] != "#")

    # Track per-cell edge states (-1 = unknown, 0 = blocked, 1 = connected)
    # and counts of known 0s and 1s for O(1) readiness checks.
    edges = [[-1, -1, -1, -1] for _ in range(n)]
    ones = [0] * n
    zeros = [0] * n
    is_wall = [grid[i // cols][i % cols] == "#" for i in range(n)]
    resolved = [grid[i // cols][i % cols] != "." for i in range(n)]
    other_end = list(range(n))
    path_len = [1] * n
    cell_queue: deque[int] = deque()
    edge_queue: deque[tuple[int, int, int]] = deque()

    def set_edge(u: int, d: int, val: int) -> None:
        cur = edges[u][d]
        if cur != -1:
            if cur != val:
                raise ValueError(f"Contradiction at cell {u}, dir {d}")
            return
        edges[u][d] = val
        if val == 1:
            ones[u] += 1
            if is_wall[u] or ones[u] > 2:
                raise ValueError(f"Degree exceeded at cell {u}")
        else:
            zeros[u] += 1
            if not is_wall[u] and zeros[u] > 2:
                raise ValueError(f"Too many blocked edges at cell {u}")
        if not resolved[u] and (ones[u] == 2 or zeros[u] == 2):
            cell_queue.append(u)

        r, c = divmod(u, cols)
        dr, dc = DIRS[d]
        nr, nc = r + dr, c + dc
        if 0 <= nr < rows and 0 <= nc < cols:
            v = nr * cols + nc
            od = OPPOSITE[d]
            ncur = edges[v][od]
            if ncur != -1:
                if ncur != val:
                    raise ValueError(f"Contradiction at cell {v}, dir {od}")
            else:
                edges[v][od] = val
                if val == 1:
                    ones[v] += 1
                    if is_wall[v] or ones[v] > 2:
                        raise ValueError(f"Degree exceeded at cell {v}")
                else:
                    zeros[v] += 1
                    if not is_wall[v] and zeros[v] > 2:
                        raise ValueError(f"Too many blocked edges at cell {v}")
                if not resolved[v] and (ones[v] == 2 or zeros[v] == 2):
                    cell_queue.append(v)

            if val == 1 and forbid_premature_loops:
                eu = other_end[u]
                ev = other_end[v]
                if eu == v:
                    if path_len[u] < total_traces:
                        raise ValueError("Premature closed loop")
                else:
                    new_len = path_len[u] + path_len[v]
                    other_end[eu] = ev
                    other_end[ev] = eu
                    path_len[eu] = new_len
                    path_len[ev] = new_len
                    if 2 < new_len < total_traces:
                        er, ec = divmod(eu, cols)
                        fr, fc = divmod(ev, cols)
                        if abs(er - fr) + abs(ec - fc) == 1:
                            for dd, (ddr, ddc) in enumerate(DIRS):
                                if er + ddr == fr and ec + ddc == fc:
                                    if edges[eu][dd] == -1:
                                        edge_queue.append((eu, dd, 0))
                                    elif edges[eu][dd] == 1:
                                        raise ValueError("Premature loop edge")
                                    break

    for r in range(rows):
        for c in range(cols):
            u = r * cols + c
            if r == 0:
                edge_queue.append((u, 0, 0))
            if r == rows - 1:
                edge_queue.append((u, 2, 0))
            if c == 0:
                edge_queue.append((u, 3, 0))
            if c == cols - 1:
                edge_queue.append((u, 1, 0))

            ch = grid[r][c]
            if ch == "#":
                for d in range(4):
                    edge_queue.append((u, d, 0))
            elif ch in CHAR_TO_EDGES:
                for d, val in enumerate(CHAR_TO_EDGES[ch]):
                    edge_queue.append((u, d, val))

    while cell_queue or edge_queue:
        while edge_queue:
            u, d, val = edge_queue.popleft()
            set_edge(u, d, val)
        if cell_queue:
            u = cell_queue.popleft()
            if resolved[u]:
                continue
            fill_val = 0 if ones[u] == 2 else 1
            resolved[u] = True
            for d in range(4):
                if edges[u][d] == -1:
                    edge_queue.append((u, d, fill_val))

    result: list[str] = []
    for r in range(rows):
        row_chars: list[str] = []
        for c in range(cols):
            u = r * cols + c
            if is_wall[u]:
                row_chars.append("#")
            elif resolved[u]:
                e = edges[u]
                row_chars.append(EDGES_TO_CHAR[(e[0], e[1], e[2], e[3])])
            else:
                row_chars.append(".")
        result.append("".join(row_chars))
    return result


def _score_board(grid: list[str]) -> int:
    """Compute total print time in microseconds for all known traces."""
    total = 0
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch in BASE_PRINT_TIME:
                total += BASE_PRINT_TIME[ch] * (1 + r + 1000 * c)
    return total


def _solve_single_loop(grid: list[str]) -> list[str]:
    """Resolve all damaged traces into a single closed loop.

    Applies degree-2 and no-premature-loop propagation first, falling back to
    backtracking on an undecided trace tile if propagation alone leaves
    damaged tiles unresolved.

    Args:
        grid: Rectangular mainboard lines made of '#', '.', and trace chars.

    Returns:
        Fully repaired mainboard forming a single closed loop.

    Raises:
        ValueError: If no valid single-loop solution exists.
    """
    deduced = _deduce_board(grid, forbid_premature_loops=True)
    for r, row in enumerate(deduced):
        c = row.find(".")
        if c != -1:
            for ch in CHAR_TO_EDGES:
                candidate = list(deduced)
                candidate[r] = row[:c] + ch + row[c + 1 :]
                try:
                    return _solve_single_loop(candidate)
                except ValueError:
                    continue
            raise ValueError(f"No valid trace for ({r}, {c})")
    return deduced


def part_one(text: str) -> int | str:
    """Compute total print time for all known and locally deduced traces.

    Args:
        text: Raw puzzle input containing the mainboard grid.

    Returns:
        Total print time in microseconds.
    """
    grid = [line.strip() for line in text.splitlines() if line.strip()]
    if not grid:
        return 0
    return _score_board(_deduce_board(grid))


def part_two(text: str) -> int | str:
    """Compute total print time for the fully repaired single-loop mainboard.

    Args:
        text: Raw puzzle input containing the mainboard grid.

    Returns:
        Total print time in microseconds.
    """
    grid = [line.strip() for line in text.splitlines() if line.strip()]
    if not grid:
        return 0
    return _score_board(_solve_single_loop(grid))


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
