"""Advent of Code 2026 Day 9: Peaceful Parlor."""

import sys
from collections import deque
from pathlib import Path

# Directions are indexed up, right, down, left.
DELTAS = ((-1, 0), (0, 1), (1, 0), (0, -1))
SHAPES = {
    "|": (0, 2),
    "-": (1, 3),
    "F": (1, 2),
    "7": (2, 3),
    "L": (0, 1),
    "J": (0, 3),
}
SHAPE_BY_DIRS = {frozenset(dirs): ch for ch, dirs in SHAPES.items()}
PRINT_TIME = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}


def deduce(grid: list[str]) -> list[list[str]]:
    """Deduce damaged trace shapes by propagating edge constraints.

    Each non-obstruction cell has exactly two connected edges, and an edge
    is connected from both sides or neither. Edges off the board or into an
    obstruction are disconnected, and undamaged traces fix all four of their
    edges. A damaged cell with two connected edges has its other edges
    disconnected, and one with two disconnected edges has its other edges
    connected. Propagate these rules to a fixpoint.

    Args:
        grid: Board rows.

    Returns:
        The board with every deducible damaged trace filled in.
    """
    rows, cols = len(grid), len(grid[0])
    # state[r][c][d] is True (connected), False (not connected) or None.
    state = [[[None] * 4 for _ in range(cols)] for _ in range(rows)]
    queue: deque[tuple[int, int]] = deque()

    def set_edge(r: int, c: int, d: int, value: bool) -> None:
        if state[r][c][d] is not None:
            if state[r][c][d] != value:
                raise ValueError(f"Contradiction at {(r, c, d)}")
            return
        state[r][c][d] = value
        queue.append((r, c))
        dr, dc = DELTAS[d]
        nr, nc = r + dr, c + dc
        if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#":
            nd = (d + 2) % 4
            if state[nr][nc][nd] is None:
                state[nr][nc][nd] = value
                queue.append((nr, nc))
            elif state[nr][nc][nd] != value:
                raise ValueError(f"Contradiction at {(nr, nc, nd)}")

    for r in range(rows):
        for c in range(cols):
            ch = grid[r][c]
            if ch == "#":
                continue
            for d, (dr, dc) in enumerate(DELTAS):
                nr, nc = r + dr, c + dc
                if not (0 <= nr < rows and 0 <= nc < cols) or grid[nr][nc] == "#":
                    set_edge(r, c, d, False)
            if ch in SHAPES:
                for d in range(4):
                    set_edge(r, c, d, d in SHAPES[ch])

    while queue:
        r, c = queue.popleft()
        if grid[r][c] != ".":
            continue
        edges = state[r][c]
        yes = edges.count(True)
        no = edges.count(False)
        if yes == 2 and no < 2:
            for d in range(4):
                if edges[d] is None:
                    set_edge(r, c, d, False)
        elif no == 2 and yes < 2:
            for d in range(4):
                if edges[d] is None:
                    set_edge(r, c, d, True)

    result = [list(row) for row in grid]
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "." and None not in state[r][c]:
                dirs = frozenset(d for d in range(4) if state[r][c][d])
                result[r][c] = SHAPE_BY_DIRS[dirs]
    return result


def part_one(text: str) -> int | str:
    """Sum print times of all known and deducible traces."""
    grid = [line for line in text.splitlines() if line]
    board = deduce(grid)
    total = 0
    for r, row in enumerate(board):
        for c, ch in enumerate(row):
            if ch in PRINT_TIME:
                total += PRINT_TIME[ch] * (1 + r + 1000 * c)
    return total


class LoopSolver:
    """Complete the board into one closed loop through every open cell.

    Track each edge between adjacent open cells as unknown (0), on (1) or
    off (-1). Propagate the degree-two rule and forbid closing any loop that
    does not cover every cell: path endpoints are linked through `end`, so
    an unknown edge between the two ends of one path must be off unless that
    path already spans the whole board. When propagation stalls, branch on
    the edges leaving the most constrained path endpoint, undoing
    assignments through a trail on backtrack.
    """

    def __init__(self, grid: list[str]) -> None:
        self.rows, self.cols = len(grid), len(grid[0])
        self.grid = grid
        cols = self.cols
        self.open = [
            r * cols + c
            for r in range(self.rows)
            for c in range(cols)
            if grid[r][c] != "#"
        ]
        self.total = len(self.open)
        size = self.rows * cols
        # Edge ids per cell and direction; -1 means no edge.
        self.cell_edge = [[-1] * 4 for _ in range(size)]
        self.ends: list[tuple[int, int]] = []
        for cell in self.open:
            r, c = divmod(cell, cols)
            for d in (1, 2):
                dr, dc = DELTAS[d]
                nr, nc = r + dr, c + dc
                if nr < self.rows and nc < cols and grid[nr][nc] != "#":
                    other = nr * cols + nc
                    eid = len(self.ends)
                    self.ends.append((cell, other))
                    self.cell_edge[cell][d] = eid
                    self.cell_edge[other][(d + 2) % 4] = eid
        self.cell_edges = [
            [e for e in self.cell_edge[cell] if e >= 0] for cell in range(size)
        ]
        self.state = [0] * len(self.ends)
        self.on = [0] * size
        self.off = [0] * size
        self.end = list(range(size))
        self.length = [1] * size
        self.trail: list[tuple[list[int], int, int]] = []
        self.queue: list[int] = []
        self.closed = False

    def _write(self, arr: list[int], idx: int, value: int) -> None:
        self.trail.append((arr, idx, arr[idx]))
        arr[idx] = value

    def _undo(self, mark: int) -> None:
        while len(self.trail) > mark:
            arr, idx, old = self.trail.pop()
            arr[idx] = old
        self.closed = False

    def assign(self, eid: int, value: int) -> bool:
        """Set an edge on or off, returning False on contradiction."""
        current = self.state[eid]
        if current:
            return current == value
        a, b = self.ends[eid]
        self._write(self.state, eid, value)
        if value < 0:
            self._write(self.off, a, self.off[a] + 1)
            self._write(self.off, b, self.off[b] + 1)
            self.queue += (a, b)
            return True
        if self.on[a] >= 2 or self.on[b] >= 2:
            return False
        end_a, end_b = self.end[a], self.end[b]
        self._write(self.on, a, self.on[a] + 1)
        self._write(self.on, b, self.on[b] + 1)
        if end_a == b:
            # This edge closes a loop; it must be the full board.
            if self.length[a] != self.total:
                return False
            self.closed = True
            return True
        joined = self.length[a] + self.length[b]
        self._write(self.end, end_a, end_b)
        self._write(self.end, end_b, end_a)
        self._write(self.length, end_a, joined)
        self._write(self.length, end_b, joined)
        self.queue += (a, b, end_a, end_b)
        return True

    def propagate(self) -> bool:
        """Apply forced deductions until fixpoint, False on contradiction."""
        queue = self.queue
        while queue:
            cell = queue.pop()
            edges = self.cell_edges[cell]
            on = self.on[cell]
            unknown = len(edges) - on - self.off[cell]
            if on > 2 or on + unknown < 2:
                return False
            if not unknown:
                continue
            if on == 2:
                for e in edges:
                    if not self.state[e] and not self.assign(e, -1):
                        return False
            elif on + unknown == 2:
                for e in edges:
                    if not self.state[e] and not self.assign(e, 1):
                        return False
            elif on == 1:
                # Forbid closing a loop that misses some cells.
                other = self.end[cell]
                if self.length[cell] < self.total:
                    for e in edges:
                        if not self.state[e]:
                            a, b = self.ends[e]
                            neighbour = b if a == cell else a
                            if neighbour == other and not self.assign(e, -1):
                                return False
        return True

    def pick_branch(self) -> list[int] | None:
        """Return the unknown edges of the most constrained endpoint."""
        best: list[int] | None = None
        for cell in self.open:
            if self.on[cell] != 1:
                continue
            options = [e for e in self.cell_edges[cell] if not self.state[e]]
            if options and (best is None or len(options) < len(best)):
                best = options
                if len(best) == 2:
                    break
        if best is None:
            for cell in self.open:
                if self.on[cell] == 0:
                    return [e for e in self.cell_edges[cell] if not self.state[e]]
        return best

    def search(self) -> bool:
        """Depth-first search with propagation at every node."""
        if not self.propagate():
            self.queue.clear()
            return False
        if self.closed:
            return True
        options = self.pick_branch()
        if not options:
            return False
        for eid in options:
            mark = len(self.trail)
            if self.assign(eid, 1) and self.search():
                return True
            self.queue.clear()
            self._undo(mark)
        return False

    def solve(self) -> list[list[str]]:
        """Return the fully repaired board."""
        grid = self.grid
        for cell in self.open:
            r, c = divmod(cell, self.cols)
            ch = grid[r][c]
            for d in range(4):
                eid = self.cell_edge[cell][d]
                if ch in SHAPES:
                    if eid < 0:
                        if d in SHAPES[ch]:
                            raise ValueError(f"Bad trace at {(r, c)}")
                        continue
                    if not self.assign(eid, 1 if d in SHAPES[ch] else -1):
                        raise ValueError(f"Contradiction at {(r, c)}")
            self.queue.append(cell)
        if not self.search():
            raise ValueError("No loop found")
        board = [list(row) for row in grid]
        for cell in self.open:
            r, c = divmod(cell, self.cols)
            dirs = frozenset(
                d
                for d in range(4)
                if self.cell_edge[cell][d] >= 0
                and self.state[self.cell_edge[cell][d]] > 0
            )
            board[r][c] = SHAPE_BY_DIRS[dirs]
        return board


def print_time(board: list[list[str]]) -> int:
    """Sum the weighted print time of every trace on the board."""
    total = 0
    for r, row in enumerate(board):
        for c, ch in enumerate(row):
            if ch in PRINT_TIME:
                total += PRINT_TIME[ch] * (1 + r + 1000 * c)
    return total


def part_two(text: str) -> int | str:
    """Sum print times after repairing the board into one closed loop."""
    grid = [line for line in text.splitlines() if line]
    sys.setrecursionlimit(100000)
    return print_time(LoopSolver(grid).solve())


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else (Path(__file__).resolve().parents[2] / "input.txt")
    )
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
