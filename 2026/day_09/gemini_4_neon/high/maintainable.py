"""Solve Advent of Code 2026 Day 9: Peaceful Parlor."""

from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple, Self

UP = 1
RIGHT = 2
DOWN = 4
LEFT = 8
ALL_DIRS = UP | RIGHT | DOWN | LEFT

OBSTRUCTION_TILE = "#"
DAMAGED_TILE = "."
COL_POSITION_FACTOR = 1000


class Direction(NamedTuple):
    """Cardinal step with its 4-bit connection mask and opposite mask."""

    dr: int
    dc: int
    bit: int
    opposite: int


DIR_UP = Direction(-1, 0, UP, DOWN)
DIR_RIGHT = Direction(0, 1, RIGHT, LEFT)
DIR_DOWN = Direction(1, 0, DOWN, UP)
DIR_LEFT = Direction(0, -1, LEFT, RIGHT)
DIRECTIONS = (DIR_UP, DIR_RIGHT, DIR_DOWN, DIR_LEFT)

SHAPE_TO_MASK: dict[str, int] = {
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}

MASK_TO_PRINT_TIME: dict[int, int] = {
    UP | DOWN: 2,
    LEFT | RIGHT: 3,
    DOWN | RIGHT: 5,
    DOWN | LEFT: 7,
    UP | RIGHT: 11,
    UP | LEFT: 13,
}

VALID_TILES = frozenset({OBSTRUCTION_TILE, DAMAGED_TILE, *SHAPE_TO_MASK})


@dataclass(frozen=True, slots=True)
class BoardLayout:
    """Immutable geometry and obstruction map of a mainboard grid."""

    rows: int
    cols: int
    is_obstruction: tuple[bool, ...]
    trace_count: int

    def neighbor(self, cell: int, direction: Direction) -> int | None:
        """Return the adjacent cell index, or None if stepping off-board."""
        row, col = divmod(cell, self.cols)
        next_row = row + direction.dr
        next_col = col + direction.dc
        if 0 <= next_row < self.rows and 0 <= next_col < self.cols:
            return next_row * self.cols + next_col
        return None

    def direction_between(self, u: int, v: int) -> Direction | None:
        """Return the cardinal direction from cell u to adjacent cell v."""
        r1, c1 = divmod(u, self.cols)
        r2, c2 = divmod(v, self.cols)
        if r1 == r2:
            if c2 == c1 + 1:
                return DIR_RIGHT
            if c2 == c1 - 1:
                return DIR_LEFT
        elif c1 == c2:
            if r2 == r1 + 1:
                return DIR_DOWN
            if r2 == r1 - 1:
                return DIR_UP
        return None


@dataclass(slots=True)
class CircuitState:
    """Mutable edge-constraint state for degree-2 and single-loop deduction.

    Each non-obstruction cell tracks two 4-bit masks: ``must`` for required
    incident connections and ``cant`` for forbidden ones. When
    ``enforce_single_loop`` is enabled, open trace paths are tracked by
    maintaining ``other_end`` and ``comp_len`` at each path's endpoints.
    """

    layout: BoardLayout
    enforce_single_loop: bool
    must: list[int]
    cant: list[int]
    other_end: list[int]
    comp_len: list[int]

    @classmethod
    def from_lines(cls, lines: list[str], *, enforce_single_loop: bool) -> Self:
        """Build an initial constrained state from parsed board rows.

        Args:
            lines: Non-empty rectangular list of validated board rows.
            enforce_single_loop: Whether to prevent premature subloops while
                adding required edges.

        Returns:
            Initialized state with border, obstruction, and pre-filled trace
            constraints applied.

        Raises:
            ValueError: If pre-filled traces exit the board, hit obstructions,
                or contradict one another.
        """
        rows = len(lines)
        cols = len(lines[0])
        total_cells = rows * cols
        is_obstruction = tuple(ch == OBSTRUCTION_TILE for row in lines for ch in row)
        trace_count = total_cells - sum(is_obstruction)
        layout = BoardLayout(
            rows=rows,
            cols=cols,
            is_obstruction=is_obstruction,
            trace_count=trace_count,
        )

        # Forbid connections off the board or into obstructions.
        cant = [0] * total_cells
        for cell, obs in enumerate(is_obstruction):
            if obs:
                cant[cell] = ALL_DIRS
                continue
            for direction in DIRECTIONS:
                nbr = layout.neighbor(cell, direction)
                if nbr is None or is_obstruction[nbr]:
                    cant[cell] |= direction.bit

        state = cls(
            layout=layout,
            enforce_single_loop=enforce_single_loop,
            must=[0] * total_cells,
            cant=cant,
            other_end=list(range(total_cells)),
            comp_len=[1] * total_cells,
        )

        state._apply_prefilled(lines)
        return state

    def _apply_prefilled(self, lines: list[str]) -> None:
        """Apply edge constraints implied by undamaged pre-filled traces."""
        cols = self.layout.cols
        is_obstruction = self.layout.is_obstruction
        ignored: deque[int] = deque()
        for row_idx, row in enumerate(lines):
            for col_idx, ch in enumerate(row):
                mask = SHAPE_TO_MASK.get(ch)
                if mask is None:
                    continue
                u = row_idx * cols + col_idx
                for direction in DIRECTIONS:
                    has_connection = bool(mask & direction.bit)
                    v = self.layout.neighbor(u, direction)
                    if v is None:
                        if has_connection:
                            raise ValueError("Pre-filled trace exits the board.")
                        continue
                    if is_obstruction[v]:
                        if has_connection:
                            raise ValueError(
                                "Pre-filled trace connects to an obstruction."
                            )
                        continue
                    if not self.set_edge(
                        u, direction, v, require=has_connection, touched=ignored
                    ):
                        raise ValueError("Conflicting pre-filled traces.")

    def copy(self) -> Self:
        """Return a branchable copy sharing the immutable board layout."""
        return type(self)(
            layout=self.layout,
            enforce_single_loop=self.enforce_single_loop,
            must=self.must.copy(),
            cant=self.cant.copy(),
            other_end=self.other_end.copy(),
            comp_len=self.comp_len.copy(),
        )

    def set_edge(
        self,
        u: int,
        direction: Direction,
        v: int,
        *,
        require: bool,
        touched: deque[int],
    ) -> bool:
        """Assign an edge between adjacent trace cells u and v.

        Args:
            u: First trace cell index.
            direction: Cardinal direction from u to v.
            v: Adjacent trace cell index.
            require: True to require the edge, False to forbid it.
            touched: Queue receiving modified cell indices for propagation.

        Returns:
            True if the assignment is consistent, False on contradiction.
        """
        if require:
            return self._require_edge(u, direction, v, touched)
        return self._forbid_edge(u, direction, v, touched)

    def _forbid_edge(
        self,
        u: int,
        direction: Direction,
        v: int,
        touched: deque[int],
    ) -> bool:
        """Mark the edge between trace cells u and v as absent."""
        if self.cant[u] & direction.bit:
            return True
        if self.must[u] & direction.bit:
            return False
        if self.cant[u].bit_count() >= 2 or self.cant[v].bit_count() >= 2:
            return False
        self.cant[u] |= direction.bit
        self.cant[v] |= direction.opposite
        touched.append(u)
        touched.append(v)
        return True

    def _require_edge(
        self,
        u: int,
        direction: Direction,
        v: int,
        touched: deque[int],
    ) -> bool:
        """Mark the edge between trace cells u and v as present."""
        if self.must[u] & direction.bit:
            return True
        if self.cant[u] & direction.bit:
            return False
        if self.must[u].bit_count() >= 2 or self.must[v].bit_count() >= 2:
            return False
        self.must[u] |= direction.bit
        self.must[v] |= direction.opposite
        if self.enforce_single_loop and not self._connect_paths(u, v, touched):
            return False
        touched.append(u)
        touched.append(v)
        return True

    def _connect_paths(
        self,
        u: int,
        v: int,
        touched: deque[int],
    ) -> bool:
        """Merge path segments across (u, v) and block premature subloops."""
        end_u = self.other_end[u]
        end_v = self.other_end[v]
        if end_u == v:
            # Closing a loop is only valid once it spans every trace tile.
            return self.comp_len[u] == self.layout.trace_count

        merged_len = self.comp_len[u] + self.comp_len[v]
        self.other_end[end_u] = end_v
        self.other_end[end_v] = end_u
        self.comp_len[end_u] = merged_len
        self.comp_len[end_v] = merged_len

        # Forbid closing an open path of length 3..trace_count-1 into a
        # subloop. Length 2 has endpoints u and v, which were just joined.
        if 2 < merged_len < self.layout.trace_count:
            closing_dir = self.layout.direction_between(end_u, end_v)
            if closing_dir is not None and not self._forbid_edge(
                end_u, closing_dir, end_v, touched
            ):
                return False
        return True

    def propagate(self, seeds: Iterable[int] | None = None) -> bool:
        """Propagate degree-2 and optional single-loop constraints in place.

        Args:
            seeds: Initial cell indices to inspect. Defaults to all
                non-obstruction cells.

        Returns:
            True if propagation reaches a consistent state, False on
            contradiction.
        """
        if seeds is None:
            queue: deque[int] = deque(
                u for u, obs in enumerate(self.layout.is_obstruction) if not obs
            )
        else:
            queue = deque(seeds)

        while queue:
            u = queue.popleft()
            if self.layout.is_obstruction[u]:
                continue
            must_mask = self.must[u]
            cant_mask = self.cant[u]
            if must_mask & cant_mask:
                return False
            must_count = must_mask.bit_count()
            cant_count = cant_mask.bit_count()
            if must_count > 2 or cant_count > 2:
                return False

            # Once two edges are required, forbid the rest; once two are
            # forbidden, require the rest.
            if must_count == 2 and cant_count < 2:
                require = False
            elif cant_count == 2 and must_count < 2:
                require = True
            else:
                continue

            remaining = ALL_DIRS ^ must_mask ^ cant_mask
            for direction in DIRECTIONS:
                if not (remaining & direction.bit):
                    continue
                v = self.layout.neighbor(u, direction)
                if v is None:
                    return False
                if not self.set_edge(u, direction, v, require=require, touched=queue):
                    return False
        return True

    def pick_branch_edge(self) -> tuple[int, Direction, int] | None:
        """Select an undecided edge on an unresolved trace tile.

        Prefers tiles with one connection already determined (active path
        endpoints) to maximize propagation during search.

        Returns:
            A (u, direction, v) tuple for the chosen undecided edge, or None
            if every trace tile is fully determined.

        Raises:
            RuntimeError: If an unresolved tile has no undecided edges left.
        """
        branch_cell = -1
        for u, obs in enumerate(self.layout.is_obstruction):
            if obs:
                continue
            must_count = self.must[u].bit_count()
            if must_count < 2:
                branch_cell = u
                if must_count == 1:
                    break

        if branch_cell == -1:
            return None

        remaining = ALL_DIRS ^ self.must[branch_cell] ^ self.cant[branch_cell]
        for direction in DIRECTIONS:
            if remaining & direction.bit:
                v = self.layout.neighbor(branch_cell, direction)
                if v is not None:
                    return (branch_cell, direction, v)

        raise RuntimeError("Unresolved trace tile has no undecided incident edges.")


def parse_grid(text: str) -> list[str]:
    """Parse and validate non-empty grid rows from puzzle input.

    Args:
        text: Raw puzzle input containing the damaged mainboard grid.

    Returns:
        List of stripped non-empty grid rows of uniform width.

    Raises:
        ValueError: If rows have inconsistent widths or unknown tile symbols.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return []
    width = len(lines[0])
    for row in lines:
        if len(row) != width:
            raise ValueError("Grid rows must all have the same width.")
        for ch in row:
            if ch not in VALID_TILES:
                raise ValueError(f"Unsupported tile character: {ch!r}.")
    return lines


def score_traces(masks: list[int], cols: int) -> int:
    """Compute the total print time of all determined trace tiles.

    Obstructions and unresolved damaged traces (fewer than two required
    connections) contribute zero print time.

    Args:
        masks: Flat list of required-connection 4-bit masks per tile.
        cols: Grid width used to recover row and column coordinates.

    Returns:
        Total print time in microseconds.
    """
    total = 0
    for cell, mask in enumerate(masks):
        print_time = MASK_TO_PRINT_TIME.get(mask)
        if print_time is not None:
            row, col = divmod(cell, cols)
            total += print_time * (1 + row + COL_POSITION_FACTOR * col)
    return total


def _search_single_loop(state: CircuitState) -> list[int] | None:
    """Complete a single-loop board via backtracking with propagation."""
    branch = state.pick_branch_edge()
    if branch is None:
        return state.must

    u, direction, v = branch
    for require in (True, False):
        candidate = state.copy()
        seeds: deque[int] = deque()
        if not candidate.set_edge(u, direction, v, require=require, touched=seeds):
            continue
        if not candidate.propagate(seeds):
            continue
        solved = _search_single_loop(candidate)
        if solved is not None:
            return solved
    return None


def part_one(text: str) -> int:
    """Compute the print time of all known and locally deducible traces.

    Args:
        text: Raw puzzle input containing the damaged mainboard grid.

    Returns:
        Total print time in microseconds for all known and deduced traces.

    Raises:
        ValueError: If the board contains conflicting local trace constraints.
    """
    lines = parse_grid(text)
    if not lines:
        return 0
    state = CircuitState.from_lines(lines, enforce_single_loop=False)
    if not state.propagate():
        raise ValueError("Board has conflicting local trace constraints.")
    return score_traces(state.must, state.layout.cols)


def part_two(text: str) -> int:
    """Compute the print time of the fully repaired single-loop mainboard.

    Args:
        text: Raw puzzle input containing the damaged mainboard grid.

    Returns:
        Total print time in microseconds for the complete single-loop board.

    Raises:
        ValueError: If no valid single-loop completion exists.
    """
    lines = parse_grid(text)
    if not lines:
        return 0
    state = CircuitState.from_lines(lines, enforce_single_loop=True)
    if not state.propagate():
        raise ValueError("No valid single-loop solution exists.")
    solved = _search_single_loop(state)
    if solved is None:
        raise ValueError("No valid single-loop solution exists.")
    return score_traces(solved, state.layout.cols)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
