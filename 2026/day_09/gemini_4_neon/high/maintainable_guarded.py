"""Solve Advent of Code 2026 Day 9: Peaceful Parlor."""

from collections import deque
from pathlib import Path
from typing import Self

UP = 1
RIGHT = 2
DOWN = 4
LEFT = 8
ALL_DIRS = UP | RIGHT | DOWN | LEFT

# Precompute bit counts for every 4-bit direction mask (0..15).
BIT_COUNT = tuple(mask.bit_count() for mask in range(ALL_DIRS + 1))

# Map each trace symbol to its 4-bit connection mask.
SHAPE_TO_MASK = {
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}

# Map each valid 2-bit trace mask to its base print time in microseconds.
MASK_TO_PRINT_TIME = {
    UP | DOWN: 2,
    LEFT | RIGHT: 3,
    DOWN | RIGHT: 5,
    DOWN | LEFT: 7,
    UP | RIGHT: 11,
    UP | LEFT: 13,
}

# Index print time by 4-bit mask (0 for obstructions and unresolved tiles).
PRINT_TIME_BY_MASK = tuple(
    MASK_TO_PRINT_TIME.get(mask, 0) for mask in range(ALL_DIRS + 1)
)

COL_POSITION_FACTOR = 1000


def parse_grid(text: str) -> list[str]:
    """Extract non-empty stripped grid lines from raw puzzle input.

    Args:
        text: Raw puzzle input containing the damaged mainboard grid.

    Returns:
        List of non-empty grid rows.
    """
    return [line.strip() for line in text.splitlines() if line.strip()]


def total_print_time(masks: list[int], rows: int, cols: int) -> int:
    """Compute total print time in microseconds for all determined traces.

    Args:
        masks: Flat list of required connection bitmasks per tile. Only tiles
            with a complete 2-bit trace mask contribute to the total.
        rows: Grid height.
        cols: Grid width.

    Returns:
        Sum of print times across all known and deduced trace tiles.
    """
    total = 0
    for r in range(rows):
        row_start = r * cols
        for c in range(cols):
            weight = PRINT_TIME_BY_MASK[masks[row_start + c]]
            if weight:
                total += weight * (1 + r + COL_POSITION_FACTOR * c)
    return total


class CircuitBoard:
    """Track trace constraints and deduce mainboard wiring.

    Each tile stores two 4-bit masks: ``must`` for required connections and
    ``cant`` for forbidden connections. Because every non-obstruction tile has
    degree 2, a tile with 2 required edges forbids its remaining directions,
    and a tile with 2 forbidden edges requires its remaining directions.

    When ``enforce_single_loop`` is enabled, the board also tracks open path
    endpoints via ``other_end`` and ``comp_len``. For every endpoint ``u`` of a
    current trace chain, ``other_end[u]`` is the opposite endpoint and
    ``comp_len[u]`` is the tile count of that chain. Closing a chain is
    permitted only when it contains all non-obstruction tiles.
    """

    __slots__ = (
        "_steps",
        "cant",
        "cols",
        "comp_len",
        "enforce_single_loop",
        "is_obs",
        "must",
        "non_obs",
        "other_end",
        "rows",
    )

    def __init__(
        self,
        rows: int,
        cols: int,
        non_obs: int,
        is_obs: list[bool],
        enforce_single_loop: bool,
        steps: tuple[tuple[int, int, int], ...],
        must: list[int],
        cant: list[int],
        other_end: list[int],
        comp_len: list[int],
    ) -> None:
        self.rows = rows
        self.cols = cols
        self.non_obs = non_obs
        self.is_obs = is_obs
        self.enforce_single_loop = enforce_single_loop
        self._steps = steps
        self.must = must
        self.cant = cant
        self.other_end = other_end
        self.comp_len = comp_len

    @classmethod
    def from_lines(
        cls,
        lines: list[str],
        *,
        enforce_single_loop: bool,
    ) -> tuple[Self, deque[int]]:
        """Build a board from grid lines and seed initial propagation tiles.

        Args:
            lines: Non-empty grid rows of equal width.
            enforce_single_loop: Whether to forbid premature subloops.

        Returns:
            A tuple of the initialized board and the initial queue of tiles
            ready for degree-2 propagation.

        Raises:
            ValueError: If pre-filled traces or obstructions are inconsistent.
        """
        rows = len(lines)
        cols = len(lines[0])
        total_cells = rows * cols
        is_obs = [False] * total_cells
        must = [0] * total_cells
        cant = [0] * total_cells
        other_end = list(range(total_cells)) if enforce_single_loop else []
        comp_len = [1] * total_cells if enforce_single_loop else []
        steps = (
            (-cols, UP, DOWN),
            (1, RIGHT, LEFT),
            (cols, DOWN, UP),
            (-1, LEFT, RIGHT),
        )

        # Forbid connections crossing the outer board boundary.
        last_row = rows - 1
        last_col = cols - 1
        last_row_start = last_row * cols
        for c in range(cols):
            cant[c] |= UP
            cant[last_row_start + c] |= DOWN
        for r in range(rows):
            row_start = r * cols
            cant[row_start] |= LEFT
            cant[row_start + last_col] |= RIGHT

        # Mark obstructions (and their neighbours) and collect known traces.
        obs_count = 0
        prefilled: list[tuple[int, int]] = []
        for r, row in enumerate(lines):
            row_start = r * cols
            for c, ch in enumerate(row):
                if ch == ".":
                    continue
                u = row_start + c
                if ch == "#":
                    obs_count += 1
                    is_obs[u] = True
                    cant[u] = ALL_DIRS
                    if r > 0:
                        cant[u - cols] |= DOWN
                    if r < last_row:
                        cant[u + cols] |= UP
                    if c > 0:
                        cant[u - 1] |= RIGHT
                    if c < last_col:
                        cant[u + 1] |= LEFT
                elif ch in SHAPE_TO_MASK:
                    prefilled.append((u, SHAPE_TO_MASK[ch]))
                else:
                    raise ValueError(f"Unknown board tile: {ch!r}")

        non_obs = total_cells - obs_count
        queue: deque[int] = deque()
        for u, blocked in enumerate(cant):
            if blocked and not is_obs[u]:
                blocked_count = BIT_COUNT[blocked]
                if blocked_count > 2:
                    raise ValueError("Board has an impossible dead end.")
                if blocked_count == 2:
                    queue.append(u)

        board = cls(
            rows=rows,
            cols=cols,
            non_obs=non_obs,
            is_obs=is_obs,
            enforce_single_loop=enforce_single_loop,
            steps=steps,
            must=must,
            cant=cant,
            other_end=other_end,
            comp_len=comp_len,
        )

        # Require each pre-filled trace's 2 edges; propagation forbids the
        # other 2 directions once the tile reaches degree 2.
        require_edge = board._require_edge
        for u, mask in prefilled:
            if mask & cant[u]:
                raise ValueError(
                    "Pre-filled trace hits a border, obstruction, or conflict."
                )
            for step, bit, opp_bit in steps:
                if mask & bit and not require_edge(u, u + step, bit, opp_bit, queue):
                    raise ValueError("Conflicting pre-filled traces.")

        return board, queue

    def copy(self) -> Self:
        """Clone mutable solver state while sharing immutable grid layout."""
        return type(self)(
            rows=self.rows,
            cols=self.cols,
            non_obs=self.non_obs,
            is_obs=self.is_obs,
            enforce_single_loop=self.enforce_single_loop,
            steps=self._steps,
            must=self.must.copy(),
            cant=self.cant.copy(),
            other_end=self.other_end.copy(),
            comp_len=self.comp_len.copy(),
        )

    def _adjacent_direction(self, u: int, v: int) -> tuple[int, int] | None:
        """Return (dir_bit, opp_bit) from u to v if adjacent, else None."""
        diff = v - u
        if diff == -self.cols:
            return UP, DOWN
        if diff == self.cols:
            return DOWN, UP
        if diff == 1 and v % self.cols != 0:
            return RIGHT, LEFT
        if diff == -1 and u % self.cols != 0:
            return LEFT, RIGHT
        return None

    def _merge_paths(self, u: int, v: int, queue: deque[int]) -> bool:
        """Merge trace chains at endpoints u and v and block short subloops."""
        other_end = self.other_end
        comp_len = self.comp_len
        end_u = other_end[u]
        end_v = other_end[v]
        if end_u == v:
            # Allow closing a loop only when it visits every trace tile.
            return comp_len[u] == self.non_obs

        new_len = comp_len[u] + comp_len[v]
        other_end[end_u] = end_v
        other_end[end_v] = end_u
        comp_len[end_u] = new_len
        comp_len[end_v] = new_len

        # Skip length-2 chains (no parallel grid edges) and full-length chains
        # (which must be allowed to close into the final loop).
        if 2 < new_len < self.non_obs:
            direction = self._adjacent_direction(end_u, end_v)
            if direction is not None:
                bit, opp_bit = direction
                return self._forbid_edge(end_u, end_v, bit, opp_bit, queue)
        return True

    def _require_edge(
        self,
        u: int,
        v: int,
        bit: int,
        opp_bit: int,
        queue: deque[int],
    ) -> bool:
        """Require the edge between adjacent tiles u and v.

        Args:
            u: First tile index.
            v: Second tile index.
            bit: Direction bit from u to v.
            opp_bit: Direction bit from v to u.
            queue: Propagation queue receiving newly constrained tiles.

        Returns:
            True if the board remains consistent, False on contradiction.
        """
        must = self.must
        if must[u] & bit:
            return True
        cant = self.cant
        if cant[u] & bit:
            return False

        mu = must[u] | bit
        mv = must[v] | opp_bit
        if BIT_COUNT[mu] > 2 or BIT_COUNT[mv] > 2:
            return False

        must[u] = mu
        must[v] = mv
        if self.enforce_single_loop and not self._merge_paths(u, v, queue):
            return False

        if BIT_COUNT[mu] == 2 and (mu | cant[u]) != ALL_DIRS:
            queue.append(u)
        if BIT_COUNT[mv] == 2 and (mv | cant[v]) != ALL_DIRS:
            queue.append(v)
        return True

    def _forbid_edge(
        self,
        u: int,
        v: int,
        bit: int,
        opp_bit: int,
        queue: deque[int],
    ) -> bool:
        """Forbid the edge between adjacent tiles u and v.

        Args:
            u: First tile index.
            v: Second tile index.
            bit: Direction bit from u to v.
            opp_bit: Direction bit from v to u.
            queue: Propagation queue receiving newly constrained tiles.

        Returns:
            True if the board remains consistent, False on contradiction.
        """
        cant = self.cant
        if cant[u] & bit:
            return True
        must = self.must
        if must[u] & bit:
            return False

        cu = cant[u] | bit
        cv = cant[v] | opp_bit
        if BIT_COUNT[cu] > 2 or BIT_COUNT[cv] > 2:
            return False

        cant[u] = cu
        cant[v] = cv
        if BIT_COUNT[cu] == 2 and (must[u] | cu) != ALL_DIRS:
            queue.append(u)
        if BIT_COUNT[cv] == 2 and (must[v] | cv) != ALL_DIRS:
            queue.append(v)
        return True

    def propagate(self, queue: deque[int]) -> bool:
        """Propagate degree-2 (and optional no-subloop) constraints.

        Args:
            queue: Queue of tiles that have reached 2 required or 2 forbidden
                directions and can force their remaining incident edges.

        Returns:
            True if propagation reaches a consistent state, False otherwise.
        """
        must = self.must
        cant = self.cant
        steps = self._steps
        require_edge = self._require_edge
        forbid_edge = self._forbid_edge

        while queue:
            u = queue.popleft()
            undecided = ALL_DIRS ^ must[u] ^ cant[u]
            if not undecided:
                continue

            if BIT_COUNT[must[u]] == 2:
                for step, bit, opp_bit in steps:
                    if undecided & bit and not forbid_edge(
                        u, u + step, bit, opp_bit, queue
                    ):
                        return False
            elif BIT_COUNT[cant[u]] == 2:
                for step, bit, opp_bit in steps:
                    if undecided & bit and not require_edge(
                        u, u + step, bit, opp_bit, queue
                    ):
                        return False
        return True

    def _select_branch_tile(self) -> int | None:
        """Pick an unresolved tile, preferring an active path endpoint."""
        must = self.must
        fallback: int | None = None
        for u, blocked in enumerate(self.is_obs):
            if blocked:
                continue
            degree = BIT_COUNT[must[u]]
            if degree == 1:
                return u
            if degree == 0 and fallback is None:
                fallback = u
        return fallback

    def _first_undecided_edge(self, u: int) -> tuple[int, int, int] | None:
        """Return (neighbour, dir_bit, opp_bit) for an undecided edge of u."""
        undecided = ALL_DIRS ^ self.must[u] ^ self.cant[u]
        for step, bit, opp_bit in self._steps:
            if undecided & bit:
                return u + step, bit, opp_bit
        return None

    def solve_single_loop(self) -> Self | None:
        """Complete a single-loop board via constraint propagation and search.

        Returns:
            A solved board where every trace tile has degree 2 in one closed
            loop, or None if no valid completion exists.
        """
        u = self._select_branch_tile()
        if u is None:
            return self

        edge = self._first_undecided_edge(u)
        if edge is None:
            return None
        v, bit, opp_bit = edge

        # Partition the search space on whether this undecided edge is present.
        for require in (True, False):
            branch = self.copy()
            queue: deque[int] = deque()
            ok = (
                branch._require_edge(u, v, bit, opp_bit, queue)
                if require
                else branch._forbid_edge(u, v, bit, opp_bit, queue)
            )
            if ok and branch.propagate(queue):
                solved = branch.solve_single_loop()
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
        ValueError: If the board constraints are inconsistent.
    """
    lines = parse_grid(text)
    if not lines:
        return 0

    board, queue = CircuitBoard.from_lines(lines, enforce_single_loop=False)
    if not board.propagate(queue):
        raise ValueError("Board constraints are inconsistent.")
    return total_print_time(board.must, board.rows, board.cols)


def part_two(text: str) -> int:
    """Compute the print time of the fully repaired single-loop mainboard.

    Args:
        text: Raw puzzle input containing the damaged mainboard grid.

    Returns:
        Total print time in microseconds for the complete single-loop board.

    Raises:
        ValueError: If the board has no valid single-loop solution.
    """
    lines = parse_grid(text)
    if not lines:
        return 0

    board, queue = CircuitBoard.from_lines(lines, enforce_single_loop=True)
    if not board.propagate(queue):
        raise ValueError("No valid single-loop solution exists.")

    solved = board.solve_single_loop()
    if solved is None:
        raise ValueError("No valid single-loop solution exists.")
    return total_print_time(solved.must, solved.rows, solved.cols)


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input.txt")
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
