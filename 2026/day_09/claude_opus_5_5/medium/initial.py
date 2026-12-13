"""Advent of Code 2026 Day 9: Peaceful Parlor."""

import sys
from pathlib import Path

# Directions: up, down, left, right as (dr, dc).
UP, DOWN, LEFT, RIGHT = (-1, 0), (1, 0), (0, -1), (0, 1)
OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}
SHAPES = {
    "|": frozenset({UP, DOWN}),
    "-": frozenset({LEFT, RIGHT}),
    "F": frozenset({DOWN, RIGHT}),
    "7": frozenset({DOWN, LEFT}),
    "L": frozenset({UP, RIGHT}),
    "J": frozenset({UP, LEFT}),
}
COST = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}


def solve_grid(text: str) -> list[list[str]]:
    """Deduce damaged traces via arc-consistency propagation.

    Each non-obstruction tile has a domain of possible shapes. A shape
    survives only if, for each direction, some shape in the neighbour's
    domain agrees on whether the shared edge exists (out-of-bounds and
    obstructions never connect).
    """
    grid = [list(line) for line in text.strip().splitlines()]
    h, w = len(grid), len(grid[0])
    dom: dict[tuple[int, int], set[str]] = {}
    for r in range(h):
        for c in range(w):
            ch = grid[r][c]
            if ch == ".":
                dom[(r, c)] = set(SHAPES)
            elif ch in SHAPES:
                dom[(r, c)] = {ch}

    def ok(cell: tuple[int, int], s: str) -> bool:
        r, c = cell
        for d in (UP, DOWN, LEFT, RIGHT):
            nb = (r + d[0], c + d[1])
            want = d in SHAPES[s]
            if nb not in dom:
                if want:
                    return False
                continue
            back = OPPOSITE[d]
            if not any((back in SHAPES[t]) == want for t in dom[nb]):
                return False
        return True

    queue = list(dom)
    queued = set(queue)
    while queue:
        cell = queue.pop()
        queued.discard(cell)
        keep = {s for s in dom[cell] if ok(cell, s)}
        if keep != dom[cell]:
            if not keep:
                raise ValueError(f"Contradiction at {cell}")
            dom[cell] = keep
            r, c = cell
            for d in (UP, DOWN, LEFT, RIGHT):
                nb = (r + d[0], c + d[1])
                if nb in dom and nb not in queued:
                    queued.add(nb)
                    queue.append(nb)
    for (r, c), d in dom.items():
        grid[r][c] = next(iter(d)) if len(d) == 1 else "."
    return grid


def solve_loop(text: str) -> list[list[str]]:
    """Fill every trace so all traces form one closed loop.

    Model each edge between adjacent non-obstruction tiles as on, off, or
    unknown. Propagate: each tile needs exactly two on edges, and an edge
    that would join the two ends of one path (closing a loop early) is off.
    Track path ends with partner pointers and path sizes. When propagation
    stalls, branch on an unknown edge of the most constrained tile.
    """
    grid = [list(line) for line in text.strip().splitlines()]
    h, w = len(grid), len(grid[0])
    cells = [(r, c) for r in range(h) for c in range(w) if grid[r][c] != "#"]
    idx = {cell: i for i, cell in enumerate(cells)}
    n = len(cells)
    edges: list[tuple[int, int]] = []
    inc: list[list[int]] = [[] for _ in range(n)]
    edge_of: dict[tuple[int, int], int] = {}
    for i, (r, c) in enumerate(cells):
        for nb in ((r, c + 1), (r + 1, c)):
            if nb in idx:
                j = idx[nb]
                e = len(edges)
                edges.append((i, j))
                inc[i].append(e)
                inc[j].append(e)
                edge_of[(i, j)] = edge_of[(j, i)] = e

    # Initial state: -1 unknown, 0 off, 1 on.
    state = [-1] * len(edges)
    forced: list[tuple[int, int]] = []
    for i, (r, c) in enumerate(cells):
        ch = grid[r][c]
        if ch not in SHAPES:
            continue
        for d in (UP, DOWN, LEFT, RIGHT):
            nb = idx.get((r + d[0], c + d[1]))
            want = d in SHAPES[ch]
            if nb is None:
                if want:
                    raise ValueError(f"Bad trace at {(r, c)}")
                continue
            forced.append((edge_of[(i, nb)], int(want)))

    class Contradiction(Exception):
        pass

    def propagate(st, partner, size, pending):
        # Partner[i] is the other end of the path ending at i (i itself if
        # isolated); size is the tile count of that path, stored at ends.
        while pending:
            e, v = pending.pop()
            if st[e] == v:
                continue
            if st[e] != -1:
                raise Contradiction
            st[e] = v
            a, b = edges[e]
            if v == 1:
                pa, pb = partner[a], partner[b]
                if pa == b:
                    if size[a] != n:
                        raise Contradiction
                else:
                    total = size[a] + size[b]
                    partner[pa], partner[pb] = pb, pa
                    size[pa] = size[pb] = total
                    ce = edge_of.get((pa, pb))
                    if ce is not None and st[ce] == -1 and total != n:
                        pending.append((ce, 0))
            for x in (a, b):
                on = unk = 0
                for f in inc[x]:
                    if st[f] == 1:
                        on += 1
                    elif st[f] == -1:
                        unk += 1
                if on > 2 or on + unk < 2:
                    raise Contradiction
                if unk and (on == 2 or on + unk == 2):
                    fill = 0 if on == 2 else 1
                    for f in inc[x]:
                        if st[f] == -1:
                            pending.append((f, fill))
                if unk and v == 1:
                    # Re-check the closing edge for paths ending at x.
                    p = partner[x]
                    ce = edge_of.get((x, p))
                    if ce is not None and st[ce] == -1 and size[x] != n:
                        pending.append((ce, 0))

    st = state
    partner = list(range(n))
    size = [1] * n
    # Seed degree checks for tiles with too few neighbours.
    pending = list(forced)
    for x in range(n):
        if len(inc[x]) == 2:
            pending.extend((f, 1) for f in inc[x])
        elif len(inc[x]) < 2:
            raise ValueError("Tile with fewer than two neighbours")
    propagate(st, partner, size, pending)

    def search(st, partner, size):
        best, best_unk = None, 99
        for x in range(n):
            unk = sum(1 for f in inc[x] if st[f] == -1)
            if unk and unk < best_unk:
                best, best_unk = x, unk
                if unk == 1:
                    break
        if best is None:
            return st
        e = next(f for f in inc[best] if st[f] == -1)
        for v in (1, 0):
            st2, p2, s2 = st[:], partner[:], size[:]
            try:
                propagate(st2, p2, s2, [(e, v)])
            except Contradiction:
                continue
            res = search(st2, p2, s2)
            if res is not None:
                return res
        return None

    result = search(st, partner, size)
    if result is None:
        raise ValueError("No solution")
    for x, (r, c) in enumerate(cells):
        dirs = set()
        for f in inc[x]:
            if result[f] == 1:
                a, b = edges[f]
                o = cells[b if a == x else a]
                dirs.add((o[0] - r, o[1] - c))
        grid[r][c] = next(k for k, s in SHAPES.items() if s == dirs)
    return grid


def board_time(grid: list[list[str]]) -> int:
    return sum(
        COST[ch] * (1 + r + 1000 * c)
        for r, row in enumerate(grid)
        for c, ch in enumerate(row)
        if ch in COST
    )


def part_one(text: str) -> int | str:
    return board_time(solve_grid(text))


def part_two(text: str) -> int | str | None:
    return board_time(solve_loop(text))


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parents[2] / "input.txt"
    data = Path(path).read_text()
    print(part_one(data))
    print(part_two(data))
