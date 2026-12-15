"""Advent of Code 2026 Day 9: Peaceful Parlor."""

from collections import deque
from enum import IntEnum
from pathlib import Path

OBSTRUCTION = "#"
DAMAGED = "."
COL_POSITION_WEIGHT = 1000


class Direction(IntEnum):
    """Cardinal directions ordered clockwise from up."""

    UP = 0
    RIGHT = 1
    DOWN = 2
    LEFT = 3


class EdgeState(IntEnum):
    """Constraint state for a single cell boundary."""

    UNKNOWN = -1
    BLOCKED = 0
    CONNECTED = 1


DIRECTION_DELTAS: tuple[tuple[int, int], ...] = (
    (-1, 0),
    (0, 1),
    (1, 0),
    (0, -1),
)
DELTA_TO_DIRECTION: dict[tuple[int, int], Direction] = {
    delta: Direction(idx) for idx, delta in enumerate(DIRECTION_DELTAS)
}
OPPOSITE_DIRECTION: tuple[Direction, ...] = (
    Direction.DOWN,
    Direction.LEFT,
    Direction.UP,
    Direction.RIGHT,
)

# Trace edge signatures ordered as (up, right, down, left).
TRACE_EDGES: dict[str, tuple[int, int, int, int]] = {
    "|": (1, 0, 1, 0),
    "-": (0, 1, 0, 1),
    "F": (0, 1, 1, 0),
    "7": (0, 0, 1, 1),
    "L": (1, 1, 0, 0),
    "J": (1, 0, 0, 1),
}
EDGES_TO_TRACE: dict[tuple[int, int, int, int], str] = {
    edges: char for char, edges in TRACE_EDGES.items()
}
BASE_PRINT_TIME: dict[str, int] = {
    "|": 2,
    "-": 3,
    "F": 5,
    "7": 7,
    "L": 11,
    "J": 13,
}


class ContradictionError(Exception):
    """Raised when edge constraints cannot be satisfied consistently."""


class _BoardPropagator:
    """Propagate degree-2 and optional single-loop constraints on a board."""

    def __init__(
        self, grid: list[str], *, forbid_premature_loops: bool = False
    ) -> None:
        """Initialise propagation state for a rectangular mainboard.

        Args:
            grid: Non-empty rectangular board of '#', '.', and trace chars.
            forbid_premature_loops: Whether to block edges that would close
                a loop shorter than all trace tiles.
        """
        self._grid = grid
        self._rows = len(grid)
        self._cols = len(grid[0])
        self._forbid_premature_loops = forbid_premature_loops

        cell_count = self._rows * self._cols
        self._is_wall = [
            grid[i // self._cols][i % self._cols] == OBSTRUCTION
            for i in range(cell_count)
        ]
        self._resolved = [
            grid[i // self._cols][i % self._cols] != DAMAGED for i in range(cell_count)
        ]
        self._total_traces = sum(not wall for wall in self._is_wall)

        # Store per-cell edge states and known counts for O(1) readiness.
        self._edges = [[EdgeState.UNKNOWN] * 4 for _ in range(cell_count)]
        self._connected_count = [0] * cell_count
        self._blocked_count = [0] * cell_count

        # Track open path endpoints and lengths to detect premature loops.
        self._other_end = list(range(cell_count))
        self._path_len = [1] * cell_count

        self._cell_queue: deque[int] = deque()
        self._edge_queue: deque[tuple[int, Direction, EdgeState]] = deque()

    def deduce(self) -> list[str]:
        """Run constraint propagation to a fixed point and render the board.

        Returns:
            Board lines with all deducible damaged traces filled in.

        Raises:
            ContradictionError: If the board violates trace or loop rules.
        """
        self._seed_initial_constraints()
        self._propagate()
        return self._render()

    def _seed_initial_constraints(self) -> None:
        """Queue border, obstruction, and known-trace edge constraints."""
        for row in range(self._rows):
            for col in range(self._cols):
                cell = row * self._cols + col
                if row == 0:
                    self._edge_queue.append((cell, Direction.UP, EdgeState.BLOCKED))
                if row == self._rows - 1:
                    self._edge_queue.append((cell, Direction.DOWN, EdgeState.BLOCKED))
                if col == 0:
                    self._edge_queue.append((cell, Direction.LEFT, EdgeState.BLOCKED))
                if col == self._cols - 1:
                    self._edge_queue.append((cell, Direction.RIGHT, EdgeState.BLOCKED))

                tile = self._grid[row][col]
                if tile == OBSTRUCTION:
                    for direction in Direction:
                        self._edge_queue.append((cell, direction, EdgeState.BLOCKED))
                elif tile in TRACE_EDGES:
                    for direction, val in zip(
                        Direction, TRACE_EDGES[tile], strict=True
                    ):
                        self._edge_queue.append((cell, direction, EdgeState(val)))

    def _propagate(self) -> None:
        """Drain edge and cell queues until no further deductions remain."""
        while self._cell_queue or self._edge_queue:
            while self._edge_queue:
                cell, direction, state = self._edge_queue.popleft()
                self._set_edge(cell, direction, state)
            if self._cell_queue:
                cell = self._cell_queue.popleft()
                if self._resolved[cell]:
                    continue
                fill_state = (
                    EdgeState.BLOCKED
                    if self._connected_count[cell] == 2
                    else EdgeState.CONNECTED
                )
                self._resolved[cell] = True
                for direction in Direction:
                    if self._edges[cell][direction] == EdgeState.UNKNOWN:
                        self._edge_queue.append((cell, direction, fill_state))

    def _set_edge(self, cell: int, direction: Direction, state: EdgeState) -> None:
        """Apply an edge state to a cell, its neighbour, and path tracking."""
        if not self._record_cell_edge(cell, direction, state):
            return

        neighbor = self._neighbor(cell, direction)
        if neighbor is None:
            return

        self._record_cell_edge(neighbor, OPPOSITE_DIRECTION[direction], state)
        if state == EdgeState.CONNECTED and self._forbid_premature_loops:
            self._merge_paths(cell, neighbor)

    def _record_cell_edge(
        self, cell: int, direction: Direction, state: EdgeState
    ) -> bool:
        """Record one side of an edge and validate local degree limits.

        Returns:
            True if the edge transitioned from UNKNOWN, False if already set.

        Raises:
            ContradictionError: If the edge conflicts with existing state or
                exceeds valid degree/blocked counts.
        """
        current = self._edges[cell][direction]
        if current != EdgeState.UNKNOWN:
            if current != state:
                raise ContradictionError(
                    f"Conflicting edge at cell {cell}, dir {direction.name}"
                )
            return False

        self._edges[cell][direction] = state
        if state == EdgeState.CONNECTED:
            self._connected_count[cell] += 1
            if self._is_wall[cell] or self._connected_count[cell] > 2:
                raise ContradictionError(f"Degree exceeded at cell {cell}")
        else:
            self._blocked_count[cell] += 1
            if not self._is_wall[cell] and self._blocked_count[cell] > 2:
                raise ContradictionError(f"Too many blocked edges at cell {cell}")

        if not self._resolved[cell] and (
            self._connected_count[cell] == 2 or self._blocked_count[cell] == 2
        ):
            self._cell_queue.append(cell)
        return True

    def _neighbor(self, cell: int, direction: Direction) -> int | None:
        """Return adjacent cell index in direction, or None if out of bounds."""
        row, col = divmod(cell, self._cols)
        d_row, d_col = DIRECTION_DELTAS[direction]
        next_row, next_col = row + d_row, col + d_col
        if 0 <= next_row < self._rows and 0 <= next_col < self._cols:
            return next_row * self._cols + next_col
        return None

    def _direction_between(self, cell_a: int, cell_b: int) -> Direction | None:
        """Return direction from cell_a to cell_b if orthogonally adjacent."""
        row_a, col_a = divmod(cell_a, self._cols)
        row_b, col_b = divmod(cell_b, self._cols)
        return DELTA_TO_DIRECTION.get((row_b - row_a, col_b - col_a))

    def _merge_paths(self, cell_a: int, cell_b: int) -> None:
        """Merge open path endpoints and forbid premature loop closures.

        When a newly merged open path has length strictly between 2 and
        ``_total_traces``, its two endpoints cannot be joined directly without
        forming a cycle that excludes other trace tiles.
        """
        end_a = self._other_end[cell_a]
        end_b = self._other_end[cell_b]
        if end_a == cell_b:
            if self._path_len[cell_a] < self._total_traces:
                raise ContradictionError("Premature closed loop")
            return

        merged_len = self._path_len[cell_a] + self._path_len[cell_b]
        self._other_end[end_a] = end_b
        self._other_end[end_b] = end_a
        self._path_len[end_a] = merged_len
        self._path_len[end_b] = merged_len

        # Skip length 2 (endpoints are cell_a and cell_b, just connected) and
        # full-board length (endpoints must connect to close the final loop).
        if 2 < merged_len < self._total_traces:
            direction = self._direction_between(end_a, end_b)
            if direction is not None:
                edge_state = self._edges[end_a][direction]
                if edge_state == EdgeState.UNKNOWN:
                    self._edge_queue.append((end_a, direction, EdgeState.BLOCKED))
                elif edge_state == EdgeState.CONNECTED:
                    raise ContradictionError("Premature loop edge")

    def _render(self) -> list[str]:
        """Convert deduced edge states back into board strings."""
        rendered: list[str] = []
        for row in range(self._rows):
            row_chars: list[str] = []
            for col in range(self._cols):
                cell = row * self._cols + col
                if self._is_wall[cell]:
                    row_chars.append(OBSTRUCTION)
                elif self._resolved[cell]:
                    edges = self._edges[cell]
                    signature = (edges[0], edges[1], edges[2], edges[3])
                    row_chars.append(EDGES_TO_TRACE[signature])
                else:
                    row_chars.append(DAMAGED)
            rendered.append("".join(row_chars))
        return rendered


def _parse_grid(text: str) -> list[str]:
    """Parse raw puzzle text into non-empty stripped board rows."""
    return [line.strip() for line in text.splitlines() if line.strip()]


def _find_first_damaged(grid: list[str]) -> tuple[int, int] | None:
    """Return (row, col) of the first unresolved trace tile, or None."""
    for row_idx, row in enumerate(grid):
        col_idx = row.find(DAMAGED)
        if col_idx != -1:
            return (row_idx, col_idx)
    return None


def _solve_single_loop(grid: list[str]) -> list[str]:
    """Resolve all damaged traces into a single closed loop.

    Applies degree-2 and premature-loop propagation first, then backtracks on
    the first remaining damaged tile if propagation leaves tiles unresolved.

    Args:
        grid: Rectangular mainboard lines made of '#', '.', and trace chars.

    Returns:
        Fully repaired mainboard forming a single closed loop.

    Raises:
        ContradictionError: If no valid single-loop solution exists.
    """
    deduced = _BoardPropagator(grid, forbid_premature_loops=True).deduce()
    unresolved = _find_first_damaged(deduced)
    if unresolved is None:
        return deduced

    row_idx, col_idx = unresolved
    row = deduced[row_idx]
    for trace in TRACE_EDGES:
        candidate = list(deduced)
        candidate[row_idx] = row[:col_idx] + trace + row[col_idx + 1 :]
        try:
            return _solve_single_loop(candidate)
        except ContradictionError:
            continue
    raise ContradictionError(f"No valid trace for ({row_idx}, {col_idx})")


def _score_board(grid: list[str]) -> int:
    """Compute total print time in microseconds for all known traces."""
    total = 0
    for row_idx, row in enumerate(grid):
        for col_idx, tile in enumerate(row):
            base_time = BASE_PRINT_TIME.get(tile)
            if base_time is not None:
                position_factor = 1 + row_idx + COL_POSITION_WEIGHT * col_idx
                total += base_time * position_factor
    return total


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
    deduced = _BoardPropagator(grid).deduce()
    return _score_board(deduced)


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
    repaired = _solve_single_loop(grid)
    return _score_board(repaired)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
