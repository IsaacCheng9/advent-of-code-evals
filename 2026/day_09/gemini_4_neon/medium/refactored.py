"""Advent of Code 2026 Day 9: Peaceful Parlor."""

from pathlib import Path

# Edge direction bitmasks.
UP = 1
RIGHT = 2
DOWN = 4
LEFT = 8
ALL_DIRS = UP | RIGHT | DOWN | LEFT

# Opposite direction bitmask, indexed by single-direction bit (1, 2, 4, 8).
OPP_BIT: tuple[int, ...] = (0, DOWN, LEFT, 0, UP, 0, 0, 0, RIGHT)

# Popcount for 4-bit masks (0..15).
POPCOUNT: tuple[int, ...] = (0, 1, 1, 2, 1, 2, 2, 3, 1, 2, 2, 3, 2, 3, 3, 4)

CHAR_TO_MASK: dict[str, int] = {
    "|": UP | DOWN,
    "-": RIGHT | LEFT,
    "F": RIGHT | DOWN,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}

# Base print time in microseconds indexed by 4-bit connected-edge mask.
# Unresolved cells (popcount < 2) and walls (mask 0) map to 0.
MASK_TO_SCORE: tuple[int, ...] = (
    0,  # 0000.
    0,  # 0001.
    0,  # 0010.
    11,  # 0011: L (UP | RIGHT).
    0,  # 0100.
    2,  # 0101: | (UP | DOWN).
    5,  # 0110: F (RIGHT | DOWN).
    0,  # 0111.
    0,  # 1000.
    13,  # 1001: J (UP | LEFT).
    3,  # 1010: - (RIGHT | LEFT).
    0,  # 1011.
    7,  # 1100: 7 (DOWN | LEFT).
    0,  # 1101.
    0,  # 1110.
    0,  # 1111.
)


class _BoardSolver:
    """Constraint-propagation solver for mainboard trace reconstruction.

    Represents each cell's edge state as two 4-bit masks: ``conn`` for
    connected edges and ``blocked`` for non-connected edges. Border and wall
    edges are pre-blocked during initialisation so every unknown edge is
    guaranteed to connect two in-bounds non-wall cells.
    """

    __slots__ = (
        "blocked",
        "cols",
        "conn",
        "deltas",
        "forbid_premature_loops",
        "other_end",
        "path_len",
        "ready",
        "rows",
        "total_traces",
    )

    def __init__(
        self,
        rows: int,
        cols: int,
        total_traces: int,
        forbid_premature_loops: bool,
        deltas: tuple[int, ...],
        conn: list[int],
        blocked: list[int],
        other_end: list[int],
        path_len: list[int],
        ready: list[int],
    ) -> None:
        self.rows = rows
        self.cols = cols
        self.total_traces = total_traces
        self.forbid_premature_loops = forbid_premature_loops
        self.deltas = deltas
        self.conn = conn
        self.blocked = blocked
        self.other_end = other_end
        self.path_len = path_len
        self.ready = ready

    @classmethod
    def from_grid(
        cls, grid: list[str], *, forbid_premature_loops: bool = False
    ) -> _BoardSolver:
        """Build a solver state from a rectangular mainboard grid.

        Args:
            grid: Non-empty list of equal-length mainboard rows.
            forbid_premature_loops: Whether to block edges that close loops
                shorter than the total number of trace tiles.

        Returns:
            Initialised solver ready for propagation.

        Raises:
            ValueError: If the initial grid contains an immediate
                contradiction.
        """
        rows = len(grid)
        cols = len(grid[0])
        n = rows * cols
        deltas = (0, -cols, 1, 0, cols, 0, 0, 0, -1)
        conn = [0] * n
        blocked = [0] * n
        other_end = list(range(n)) if forbid_premature_loops else []
        path_len = [1] * n if forbid_premature_loops else []
        ready: list[int] = []

        # Pre-block outer border edges so unknown edges never cross bounds.
        last_row_start = (rows - 1) * cols
        for c in range(cols):
            blocked[c] |= UP
            blocked[last_row_start + c] |= DOWN
        for r in range(rows):
            row_start = r * cols
            blocked[row_start] |= LEFT
            blocked[row_start + cols - 1] |= RIGHT

        # Pre-block walls and all edges incident to them.
        wall_count = 0
        for r, row in enumerate(grid):
            row_start = r * cols
            for c, ch in enumerate(row):
                if ch == "#":
                    wall_count += 1
                    u = row_start + c
                    blocked[u] = ALL_DIRS
                    if r > 0:
                        blocked[u - cols] |= DOWN
                    if r + 1 < rows:
                        blocked[u + cols] |= UP
                    if c > 0:
                        blocked[u - 1] |= RIGHT
                    if c + 1 < cols:
                        blocked[u + 1] |= LEFT

        solver = cls(
            rows=rows,
            cols=cols,
            total_traces=n - wall_count,
            forbid_premature_loops=forbid_premature_loops,
            deltas=deltas,
            conn=conn,
            blocked=blocked,
            other_end=other_end,
            path_len=path_len,
            ready=ready,
        )

        # Seed damaged tiles constrained by borders/walls and apply known
        # traces.
        for r, row in enumerate(grid):
            row_start = r * cols
            for c, ch in enumerate(row):
                u = row_start + c
                if ch == ".":
                    cnt = POPCOUNT[blocked[u]]
                    if cnt > 2:
                        raise ValueError(f"Too many blocked edges at cell {u}")
                    if cnt == 2:
                        ready.append(u)
                elif ch != "#":
                    mask = CHAR_TO_MASK[ch]
                    if mask & blocked[u]:
                        raise ValueError(f"Contradiction at cell {u}")
                    rem = mask
                    while rem:
                        bit = rem & -rem
                        rem ^= bit
                        solver._connect_edge(u, bit)
                    rem = ALL_DIRS ^ mask
                    while rem:
                        bit = rem & -rem
                        rem ^= bit
                        solver._block_edge(u, bit)

        return solver

    def clone(self) -> _BoardSolver:
        """Return an independent copy of the solver state for backtracking."""
        return _BoardSolver(
            rows=self.rows,
            cols=self.cols,
            total_traces=self.total_traces,
            forbid_premature_loops=self.forbid_premature_loops,
            deltas=self.deltas,
            conn=self.conn.copy(),
            blocked=self.blocked.copy(),
            other_end=self.other_end.copy(),
            path_len=self.path_len.copy(),
            ready=self.ready.copy(),
        )

    def _block_edge(self, u: int, bit: int) -> None:
        """Mark the edge from ``u`` in direction ``bit`` as blocked."""
        blocked = self.blocked
        if blocked[u] & bit:
            return
        conn = self.conn
        if conn[u] & bit:
            raise ValueError(f"Contradiction at cell {u}")

        v = u + self.deltas[bit]
        opp = OPP_BIT[bit]
        if conn[v] & opp:
            raise ValueError(f"Contradiction at cell {v}")

        bu = blocked[u] | bit
        blocked[u] = bu
        cu = conn[u]
        bu_cnt = POPCOUNT[bu]
        if bu_cnt > 2:
            raise ValueError(f"Too many blocked edges at cell {u}")
        if bu_cnt == 2 and (cu | bu) != ALL_DIRS:
            self.ready.append(u)

        bv = blocked[v] | opp
        blocked[v] = bv
        cv = conn[v]
        bv_cnt = POPCOUNT[bv]
        if bv_cnt > 2:
            raise ValueError(f"Too many blocked edges at cell {v}")
        if bv_cnt == 2 and (cv | bv) != ALL_DIRS:
            self.ready.append(v)

    def _connect_edge(self, u: int, bit: int) -> None:
        """Mark the edge from ``u`` in direction ``bit`` as connected."""
        conn = self.conn
        if conn[u] & bit:
            return
        blocked = self.blocked
        if blocked[u] & bit:
            raise ValueError(f"Contradiction at cell {u}")

        v = u + self.deltas[bit]
        opp = OPP_BIT[bit]
        if blocked[v] & opp:
            raise ValueError(f"Contradiction at cell {v}")

        cu = conn[u] | bit
        conn[u] = cu
        bu = blocked[u]
        cu_cnt = POPCOUNT[cu]
        if cu_cnt > 2:
            raise ValueError(f"Degree exceeded at cell {u}")
        if cu_cnt == 2 and (cu | bu) != ALL_DIRS:
            self.ready.append(u)

        cv = conn[v] | opp
        conn[v] = cv
        bv = blocked[v]
        cv_cnt = POPCOUNT[cv]
        if cv_cnt > 2:
            raise ValueError(f"Degree exceeded at cell {v}")
        if cv_cnt == 2 and (cv | bv) != ALL_DIRS:
            self.ready.append(v)

        if self.forbid_premature_loops:
            other_end = self.other_end
            path_len = self.path_len
            eu = other_end[u]
            ev = other_end[v]
            if eu == v:
                if path_len[u] < self.total_traces:
                    raise ValueError("Premature closed loop")
                return

            new_len = path_len[u] + path_len[v]
            other_end[eu] = ev
            other_end[ev] = eu
            path_len[eu] = new_len
            path_len[ev] = new_len

            # Block the direct edge between path endpoints if closing it
            # would form a loop shorter than all trace tiles.
            if 2 < new_len < self.total_traces:
                cols = self.cols
                diff = ev - eu
                if diff == cols:
                    self._block_edge(eu, DOWN)
                elif diff == -cols:
                    self._block_edge(eu, UP)
                elif diff == 1 and ev % cols != 0:
                    self._block_edge(eu, RIGHT)
                elif diff == -1 and eu % cols != 0:
                    self._block_edge(eu, LEFT)

    def propagate(self) -> None:
        """Deduce all forced edges until a fixed point is reached."""
        conn = self.conn
        blocked = self.blocked
        ready = self.ready
        block_edge = self._block_edge
        connect_edge = self._connect_edge

        while ready:
            u = ready.pop()
            unknown = ALL_DIRS ^ (conn[u] | blocked[u])
            if not unknown:
                continue
            if POPCOUNT[conn[u]] == 2:
                while unknown:
                    bit = unknown & -unknown
                    unknown ^= bit
                    block_edge(u, bit)
            else:
                while unknown:
                    bit = unknown & -unknown
                    unknown ^= bit
                    connect_edge(u, bit)

    def solve_single_loop(self) -> _BoardSolver:
        """Propagate and backtrack on undecided edges to form a single loop.

        Returns:
            Solved board state with all trace tiles uniquely determined.

        Raises:
            ValueError: If no valid single-loop completion exists.
        """
        self.propagate()

        # Select an unresolved tile with the fewest unknown edges (MRV).
        conn = self.conn
        blocked = self.blocked
        best_u = -1
        best_unknown = 0
        best_cnt = 5
        for u in range(len(conn)):
            unknown = ALL_DIRS ^ (conn[u] | blocked[u])
            if unknown:
                cnt = POPCOUNT[unknown]
                if cnt < best_cnt:
                    best_u = u
                    best_unknown = unknown
                    best_cnt = cnt
                    if cnt == 2:
                        break

        if best_u == -1:
            return self

        bit = best_unknown & -best_unknown
        branch = self.clone()
        try:
            branch._connect_edge(best_u, bit)
            return branch.solve_single_loop()
        except ValueError:
            pass

        self._block_edge(best_u, bit)
        return self.solve_single_loop()

    def score(self) -> int:
        """Compute total print time in microseconds for all resolved traces."""
        conn = self.conn
        cols = self.cols
        total = 0
        for r in range(self.rows):
            offset = r * cols
            row_base = 1 + r
            for c in range(cols):
                if base_time := MASK_TO_SCORE[conn[offset + c]]:
                    total += base_time * (row_base + 1000 * c)
        return total


def _parse_grid(text: str) -> list[str]:
    """Parse non-empty stripped lines from raw puzzle input."""
    return [line.strip() for line in text.splitlines() if line.strip()]


def part_one(text: str) -> int:
    """Compute total print time for all known and locally deduced traces.

    Args:
        text: Raw puzzle input containing the mainboard grid.

    Returns:
        Total print time in microseconds.
    """
    grid = _parse_grid(text)
    if not grid:
        return 0
    solver = _BoardSolver.from_grid(grid, forbid_premature_loops=False)
    solver.propagate()
    return solver.score()


def part_two(text: str) -> int:
    """Compute total print time for the fully repaired single-loop mainboard.

    Args:
        text: Raw puzzle input containing the mainboard grid.

    Returns:
        Total print time in microseconds.
    """
    grid = _parse_grid(text)
    if not grid:
        return 0
    solver = _BoardSolver.from_grid(grid, forbid_premature_loops=True)
    return solver.solve_single_loop().score()


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
