"""Solve Advent of Code 2026 Day 9: Peaceful Parlor."""

from dataclasses import dataclass
from pathlib import Path

UP = 1
RIGHT = 2
DOWN = 4
LEFT = 8
ALL_DIRS = UP | RIGHT | DOWN | LEFT

SHAPE_TO_MASK = {
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}

# Precompute 4-bit lookup tables to avoid per-cell bit_count and dict lookups.
POPCOUNT = tuple(mask.bit_count() for mask in range(16))
MASK_WEIGHT = tuple(
    {
        UP | DOWN: 2,
        LEFT | RIGHT: 3,
        DOWN | RIGHT: 5,
        DOWN | LEFT: 7,
        UP | RIGHT: 11,
        UP | LEFT: 13,
    }.get(mask, 0)
    for mask in range(16)
)


def _build_rem_dirs(
    stride: int,
) -> tuple[tuple[tuple[int, int, int], ...], ...]:
    """Build a lookup table mapping each 4-bit mask to its active directions.

    Args:
        stride: Row stride in the padded 1D board representation.

    Returns:
        A 16-entry tuple where index ``mask`` holds ``(offset, bit, opp_bit)``
        tuples for every direction bit set in ``mask``.
    """
    dirs = (
        (-stride, UP, DOWN),
        (1, RIGHT, LEFT),
        (stride, DOWN, UP),
        (-1, LEFT, RIGHT),
    )
    return tuple(tuple(d for d in dirs if mask & d[1]) for mask in range(16))


def _parse_grid(text: str) -> list[str]:
    """Parse non-empty stripped grid lines from raw puzzle input.

    Args:
        text: Raw puzzle input text.

    Returns:
        List of non-empty grid rows.
    """
    return [line.strip() for line in text.splitlines() if line.strip()]


@dataclass(slots=True)
class _BoardSolver:
    """Constraint-propagation and search solver for a mainboard grid.

    Uses a 1D flat grid padded with one sentinel obstruction row on the top and
    bottom and one sentinel column between rows (``stride = cols + 1``). This
    eliminates bounds checks during propagation and lets orthogonal adjacency
    between non-obstruction tiles be checked via a single index difference.
    """

    rows: int
    cols: int
    stride: int
    non_obs: int
    single_loop: bool
    is_obs: bytearray
    must: list[int]
    cant: list[int]
    other_end: list[int]
    comp_len: list[int]
    edges_on: int
    rem_dirs: tuple[tuple[tuple[int, int, int], ...], ...]
    diff_to_bits: dict[int, tuple[int, int]]

    @classmethod
    def from_lines(cls, lines: list[str], *, single_loop: bool) -> _BoardSolver:
        """Construct an initialized solver from grid lines.

        Args:
            lines: Non-empty grid lines representing the mainboard.
            single_loop: Whether to track path endpoints and forbid premature
                subloops.

        Returns:
            An initialized solver with borders, obstructions, and pre-filled
            traces applied.

        Raises:
            ValueError: If pre-filled traces exit the board, hit obstructions,
                conflict with each other, or form a premature subloop.
        """
        rows = len(lines)
        cols = len(lines[0])
        stride = cols + 1
        total = (rows + 2) * stride

        is_obs = bytearray(
            b"\x01" * stride + (b"\x00" * cols + b"\x01") * rows + b"\x01" * stride
        )
        cant = (
            [ALL_DIRS] * stride + ([0] * cols + [ALL_DIRS]) * rows + [ALL_DIRS] * stride
        )
        must = [0] * total

        # Forbid connections across the four outer edges of the board.
        for u in range(stride, stride + cols):
            cant[u] |= UP
        bottom_start = rows * stride
        for u in range(bottom_start, bottom_start + cols):
            cant[u] |= DOWN
        for u in range(stride, bottom_start + 1, stride):
            cant[u] |= LEFT
        for u in range(stride + cols - 1, bottom_start + cols, stride):
            cant[u] |= RIGHT

        obs_count = 0
        prefilled: list[tuple[int, int]] = []
        shape_to_mask = SHAPE_TO_MASK
        for r, row in enumerate(lines):
            base = (r + 1) * stride
            for c, ch in enumerate(row):
                if ch == ".":
                    continue
                u = base + c
                if ch == "#":
                    obs_count += 1
                    is_obs[u] = 1
                    cant[u] = ALL_DIRS
                    cant[u - stride] |= DOWN
                    cant[u + stride] |= UP
                    cant[u - 1] |= RIGHT
                    cant[u + 1] |= LEFT
                else:
                    prefilled.append((u, shape_to_mask[ch]))

        non_obs = rows * cols - obs_count
        other_end = list(range(total)) if single_loop else []
        comp_len = [1] * total if single_loop else []
        rem_dirs = _build_rem_dirs(stride)
        diff_to_bits = {
            -stride: (UP, DOWN),
            1: (RIGHT, LEFT),
            stride: (DOWN, UP),
            -1: (LEFT, RIGHT),
        }

        solver = cls(
            rows=rows,
            cols=cols,
            stride=stride,
            non_obs=non_obs,
            single_loop=single_loop,
            is_obs=is_obs,
            must=must,
            cant=cant,
            other_end=other_end,
            comp_len=comp_len,
            edges_on=0,
            rem_dirs=rem_dirs,
            diff_to_bits=diff_to_bits,
        )

        # Apply pre-filled trace tiles after all obstructions are marked.
        require_edge = solver._require_edge
        forbid_edge = solver._forbid_edge
        for u, mask in prefilled:
            for offset, bit, opp_bit in rem_dirs[mask]:
                if not (must[u] & bit) and not require_edge(
                    u, u + offset, bit, opp_bit, None
                ):
                    raise ValueError("Invalid or conflicting pre-filled trace.")
            for offset, bit, opp_bit in rem_dirs[ALL_DIRS ^ mask]:
                if not (cant[u] & bit) and not forbid_edge(
                    u, u + offset, bit, opp_bit, None
                ):
                    raise ValueError("Invalid or conflicting pre-filled trace.")

        return solver

    def _clone(self) -> _BoardSolver:
        """Return an independent copy of mutable solver state for branching."""
        return _BoardSolver(
            rows=self.rows,
            cols=self.cols,
            stride=self.stride,
            non_obs=self.non_obs,
            single_loop=self.single_loop,
            is_obs=self.is_obs,
            must=self.must.copy(),
            cant=self.cant.copy(),
            other_end=self.other_end.copy(),
            comp_len=self.comp_len.copy(),
            edges_on=self.edges_on,
            rem_dirs=self.rem_dirs,
            diff_to_bits=self.diff_to_bits,
        )

    def _forbid_edge(
        self,
        u: int,
        v: int,
        bit: int,
        opp_bit: int,
        stack: list[int] | None,
    ) -> bool:
        """Forbid the edge between adjacent tiles u and v.

        Returns:
            True if the assignment is consistent, False on contradiction.
        """
        cant = self.cant
        ku = cant[u]
        if ku & bit:
            return True
        must = self.must
        if must[u] & bit:
            return False
        kv = cant[v]
        popcount = POPCOUNT
        if popcount[ku] == 2 or popcount[kv] == 2:
            return False

        ku |= bit
        kv |= opp_bit
        cant[u] = ku
        cant[v] = kv
        if stack is not None:
            if popcount[ku] == 2 and (must[u] | ku) != ALL_DIRS:
                stack.append(u)
            if popcount[kv] == 2 and (must[v] | kv) != ALL_DIRS:
                stack.append(v)
        return True

    def _require_edge(
        self,
        u: int,
        v: int,
        bit: int,
        opp_bit: int,
        stack: list[int] | None,
    ) -> bool:
        """Require the edge between adjacent tiles u and v.

        When ``single_loop`` is enabled, merges path endpoints and forbids
        edges that would close a cycle shorter than ``non_obs``.

        Returns:
            True if the assignment is consistent, False on contradiction.
        """
        must = self.must
        mu = must[u]
        if mu & bit:
            return True
        cant = self.cant
        if cant[u] & bit:
            return False
        mv = must[v]
        popcount = POPCOUNT
        if popcount[mu] == 2 or popcount[mv] == 2:
            return False

        mu |= bit
        mv |= opp_bit
        must[u] = mu
        must[v] = mv
        self.edges_on += 1

        if stack is not None:
            if popcount[mu] == 2 and (mu | cant[u]) != ALL_DIRS:
                stack.append(u)
            if popcount[mv] == 2 and (mv | cant[v]) != ALL_DIRS:
                stack.append(v)

        if self.single_loop:
            other_end = self.other_end
            comp_len = self.comp_len
            eu = other_end[u]
            ev = other_end[v]
            if eu == v:
                return comp_len[u] == self.non_obs
            new_len = comp_len[u] + comp_len[v]
            other_end[eu] = ev
            other_end[ev] = eu
            comp_len[eu] = new_len
            comp_len[ev] = new_len
            # Avoid forbidding the edge just added when new_len == 2, and allow
            # closing the full loop once new_len reaches non_obs.
            if 2 < new_len < self.non_obs:
                bits = self.diff_to_bits.get(ev - eu)
                if bits is not None:
                    return self._forbid_edge(eu, ev, bits[0], bits[1], stack)
        return True

    def propagate(self, seeds: list[int] | None = None) -> bool:
        """Propagate degree-2 and optional no-subloop constraints to fixpoint.

        Args:
            seeds: Initial actionable tile indices, or None to scan all
                non-obstruction tiles for initial seeds and contradictions.

        Returns:
            True if propagation finishes consistently, False on contradiction.
        """
        must = self.must
        cant = self.cant
        popcount = POPCOUNT
        rem_dirs = self.rem_dirs

        if seeds is None:
            stack: list[int] = []
            is_obs = self.is_obs
            stride = self.stride
            cols = self.cols
            for r in range(self.rows):
                start = (r + 1) * stride
                for u in range(start, start + cols):
                    if is_obs[u]:
                        continue
                    m = must[u]
                    k = cant[u]
                    mc = popcount[m]
                    kc = popcount[k]
                    if mc > 2 or kc > 2 or (m & k):
                        return False
                    if (m | k) != ALL_DIRS and (mc == 2 or kc == 2):
                        stack.append(u)
        else:
            stack = seeds

        require_edge = self._require_edge
        forbid_edge = self._forbid_edge
        while stack:
            u = stack.pop()
            m = must[u]
            k = cant[u]
            rem = ALL_DIRS ^ m ^ k
            if not rem:
                continue
            if popcount[m] == 2:
                for offset, bit, opp_bit in rem_dirs[rem]:
                    if not forbid_edge(u, u + offset, bit, opp_bit, stack):
                        return False
            else:
                for offset, bit, opp_bit in rem_dirs[rem]:
                    if not require_edge(u, u + offset, bit, opp_bit, stack):
                        return False
        return True

    def solve(self) -> _BoardSolver | None:
        """Complete the board into a single closed loop via backtracking.

        Returns:
            A solved ``_BoardSolver`` instance, or None if no valid single-loop
            completion exists from the current state.
        """
        # Every non-obstruction tile has degree 2 iff edges_on == non_obs, and
        # premature subloops are rejected when edges are added.
        if self.edges_on == self.non_obs:
            return self

        must = self.must
        cant = self.cant
        is_obs = self.is_obs
        popcount = POPCOUNT
        stride = self.stride
        cols = self.cols

        # Prefer a tile with 1 required and 1 forbidden edge (only 2 choices),
        # then any active path endpoint (mc == 1), then any unresolved tile.
        branch_u = -1
        best_rank = 0
        for r in range(self.rows):
            start = (r + 1) * stride
            for u in range(start, start + cols):
                if is_obs[u]:
                    continue
                mc = popcount[must[u]]
                if mc < 2:
                    rank = 3 if mc == 1 and popcount[cant[u]] == 1 else mc + 1
                    if rank > best_rank:
                        best_rank = rank
                        branch_u = u
                        if rank == 3:
                            break
            if best_rank == 3:
                break

        if branch_u == -1:
            return None

        rem = ALL_DIRS ^ must[branch_u] ^ cant[branch_u]
        offset, bit, opp_bit = self.rem_dirs[rem][0]
        v = branch_u + offset

        for edge_on in (True, False):
            branch = self._clone()
            seeds: list[int] = []
            applied = (
                branch._require_edge(branch_u, v, bit, opp_bit, seeds)
                if edge_on
                else branch._forbid_edge(branch_u, v, bit, opp_bit, seeds)
            )
            if applied and branch.propagate(seeds):
                solved = branch.solve()
                if solved is not None:
                    return solved
        return None

    def score(self) -> int:
        """Compute total print time in microseconds for all determined traces.

        Returns:
            Sum of ``base_weight * (1 + row + 1000 * col)`` over every tile
            with a fully determined trace shape.
        """
        must = self.must
        weights = MASK_WEIGHT
        stride = self.stride
        cols = self.cols
        total = 0
        for r in range(self.rows):
            start = (r + 1) * stride
            factor = r + 1
            for mask in must[start : start + cols]:
                if weight := weights[mask]:
                    total += weight * factor
                factor += 1000
        return total


def part_one(text: str) -> int:
    """Compute the print time of all known and locally deducible traces.

    Args:
        text: Raw puzzle input containing the damaged mainboard grid.

    Returns:
        Total print time in microseconds for all known and deduced traces.

    Raises:
        ValueError: If the board contains conflicting trace constraints.
    """
    lines = _parse_grid(text)
    if not lines:
        return 0

    solver = _BoardSolver.from_lines(lines, single_loop=False)
    if not solver.propagate():
        raise ValueError("Board contains conflicting trace constraints.")
    return solver.score()


def part_two(text: str) -> int:
    """Compute the print time of the fully repaired single-loop mainboard.

    Args:
        text: Raw puzzle input containing the damaged mainboard grid.

    Returns:
        Total print time in microseconds for the complete single-loop board.

    Raises:
        ValueError: If the board has no valid single-loop solution.
    """
    lines = _parse_grid(text)
    if not lines:
        return 0

    solver = _BoardSolver.from_lines(lines, single_loop=True)
    if solver.non_obs % 2 != 0 or not solver.propagate():
        raise ValueError("No valid single-loop solution exists.")

    solved = solver.solve()
    if solved is None:
        raise ValueError("No valid single-loop solution exists.")
    return solved.score()


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
