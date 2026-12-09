"""Advent of Code 2026 Day 9: Peaceful Parlor."""

import sys
from collections import deque
from pathlib import Path

# Direction offsets: up, right, down, left.
DIRS = [(-1, 0), (0, 1), (1, 0), (0, -1)]
SHAPES = {
    "|": frozenset({0, 2}),
    "-": frozenset({1, 3}),
    "F": frozenset({1, 2}),
    "7": frozenset({2, 3}),
    "L": frozenset({0, 1}),
    "J": frozenset({0, 3}),
}
COST = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}


def solve_domains(grid: list[str]) -> dict[tuple[int, int], set[str]]:
    """Run arc consistency over trace shapes and return remaining domains.

    Each non-obstruction tile has a domain of possible shapes. A shape is
    removed when it connects towards an edge or obstruction, or when no shape
    in the neighbouring domain agrees on whether the shared side connects.
    """
    domains: dict[tuple[int, int], set[str]] = {}
    for r, line in enumerate(grid):
        for c, ch in enumerate(line):
            if ch == "#":
                continue
            domains[(r, c)] = {ch} if ch in SHAPES else set(SHAPES)

    def supported(cell: tuple[int, int], shape: str) -> bool:
        r, c = cell
        for d, (dr, dc) in enumerate(DIRS):
            nb = (r + dr, c + dc)
            wants = d in SHAPES[shape]
            if nb not in domains:
                if wants:
                    return False
                continue
            back = (d + 2) % 4
            if not any((back in SHAPES[s]) == wants for s in domains[nb]):
                return False
        return True

    queue = deque(domains)
    queued = set(domains)
    while queue:
        cell = queue.popleft()
        queued.discard(cell)
        keep = {s for s in domains[cell] if supported(cell, s)}
        if keep == domains[cell]:
            continue
        domains[cell] = keep
        r, c = cell
        for dr, dc in DIRS:
            nb = (r + dr, c + dc)
            if nb in domains and nb not in queued:
                queue.append(nb)
                queued.add(nb)
    return domains


def part_one(text: str) -> int | str:
    grid = [line for line in text.strip("\n").splitlines() if line]
    width = max(len(line) for line in grid)
    grid = [line.ljust(width, ".") for line in grid]
    domains = solve_domains(grid)
    total = 0
    for (r, c), dom in domains.items():
        if len(dom) == 1:
            (shape,) = dom
            total += COST[shape] * (1 + r + 1000 * c)
    return total


def part_two(text: str) -> int | str:
    grid = [line for line in text.strip("\n").splitlines() if line]
    width = max(len(line) for line in grid)
    grid = [line.ljust(width, ".") for line in grid]
    loop = solve_loop(grid)
    total = 0
    for (r, c), shape in loop.items():
        total += COST[shape] * (1 + r + 1000 * c)
    return total


UNKNOWN, ON, OFF = 0, 1, 2


class Contradiction(Exception):
    """Signal that the current partial assignment cannot be completed."""


def solve_loop(grid: list[str]) -> dict[tuple[int, int], str]:
    """Find shapes forming one closed loop through every trace tile.

    Treat each link between adjacent trace tiles as an edge that is ON, OFF
    or UNKNOWN. Propagate degree-two constraints per tile, and forbid any ON
    edge that would close a path segment into a loop before every tile is
    covered (tracked by storing each segment end's partner end). When
    propagation stalls, branch on an undecided edge and backtrack on
    contradiction.
    """
    height, width = len(grid), len(grid[0])
    cells = [(r, c) for r in range(height) for c in range(width) if grid[r][c] != "#"]
    index = {cell: i for i, cell in enumerate(cells)}
    n = len(cells)
    # Per cell, the edge id for each direction (or -1 if blocked).
    cell_edges = [[-1] * 4 for _ in range(n)]
    edge_ends: list[tuple[int, int]] = []
    for i, (r, c) in enumerate(cells):
        for d in (1, 2):
            dr, dc = DIRS[d]
            j = index.get((r + dr, c + dc))
            if j is None:
                continue
            e = len(edge_ends)
            edge_ends.append((i, j))
            cell_edges[i][d] = e
            cell_edges[j][(d + 2) % 4] = e

    state = {
        "edge": [UNKNOWN] * len(edge_ends),
        "end": list(range(n)),
        "on_count": 0,
    }

    def adjacent_edge(a: int, b: int) -> int:
        for e in cell_edges[a]:
            if e >= 0 and b in edge_ends[e]:
                return e
        return -1

    def set_edge(st: dict, e: int, value: int, queue: list[int]) -> None:
        edge = st["edge"]
        if edge[e] == value:
            return
        if edge[e] != UNKNOWN:
            raise Contradiction
        edge[e] = value
        u, v = edge_ends[e]
        queue.append(u)
        queue.append(v)
        if value == OFF:
            return
        end = st["end"]
        st["on_count"] += 1
        if end[u] == v:
            # Closing a loop is only legal once it spans every tile.
            if st["on_count"] != n:
                raise Contradiction
            return
        eu, ev = end[u], end[v]
        end[eu], end[ev] = ev, eu
        if st["on_count"] < n - 1:
            closing = adjacent_edge(eu, ev)
            if closing >= 0 and edge[closing] == UNKNOWN:
                set_edge(st, closing, OFF, queue)

    def propagate(st: dict, queue: list[int]) -> None:
        edge = st["edge"]
        while queue:
            i = queue.pop()
            on = unknown = 0
            for e in cell_edges[i]:
                if e < 0:
                    continue
                if edge[e] == ON:
                    on += 1
                elif edge[e] == UNKNOWN:
                    unknown += 1
            if on > 2 or on + unknown < 2:
                raise Contradiction
            if unknown == 0:
                continue
            fill = OFF if on == 2 else ON if on + unknown == 2 else None
            if fill is None:
                continue
            for e in cell_edges[i]:
                if e >= 0 and edge[e] == UNKNOWN:
                    set_edge(st, e, fill, queue)

    queue: list[int] = list(range(n))
    for i, (r, c) in enumerate(cells):
        ch = grid[r][c]
        if ch not in SHAPES:
            continue
        for d in range(4):
            e = cell_edges[i][d]
            if d in SHAPES[ch]:
                if e < 0:
                    raise ValueError("fixed trace points into obstruction")
                set_edge(state, e, ON, queue)
            elif e >= 0:
                set_edge(state, e, OFF, queue)
    propagate(state, queue)

    def choose(st: dict) -> int:
        edge = st["edge"]
        best, best_score = -1, 99
        for i in range(n):
            on = unknown = 0
            pick = -1
            for e in cell_edges[i]:
                if e < 0:
                    continue
                if edge[e] == ON:
                    on += 1
                elif edge[e] == UNKNOWN:
                    unknown += 1
                    pick = e
            if unknown and unknown - on < best_score:
                best, best_score = pick, unknown - on
        return best

    def search(st: dict) -> dict | None:
        e = choose(st)
        if e < 0:
            return st if st["on_count"] == n else None
        for value in (ON, OFF):
            child = {
                "edge": st["edge"][:],
                "end": st["end"][:],
                "on_count": st["on_count"],
            }
            try:
                q: list[int] = []
                set_edge(child, e, value, q)
                propagate(child, q)
            except Contradiction:
                continue
            found = search(child)
            if found is not None:
                return found
        return None

    solved = search(state)
    if solved is None:
        raise ValueError("no closed loop found")
    names = {dirs: shape for shape, dirs in SHAPES.items()}
    result = {}
    for i, cell in enumerate(cells):
        dirs = frozenset(
            d
            for d in range(4)
            if cell_edges[i][d] >= 0 and solved["edge"][cell_edges[i][d]] == ON
        )
        result[cell] = names[dirs]
    return result


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else (Path(__file__).resolve().parents[2] / "input.txt")
    )
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
