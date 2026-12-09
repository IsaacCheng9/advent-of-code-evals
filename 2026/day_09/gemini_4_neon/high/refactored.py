"""Solve Advent of Code 2026 Day 9: Peaceful Parlor."""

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

SHAPE_WEIGHT = {
    "|": 2,
    "-": 3,
    "F": 5,
    "7": 7,
    "L": 11,
    "J": 13,
}

# Precomputed lookups indexed by 4-bit direction masks (0..15).
POPCOUNT = tuple(mask.bit_count() for mask in range(16))
MASK_WEIGHT = tuple(
    next(
        (SHAPE_WEIGHT[ch] for ch, m in SHAPE_TO_MASK.items() if m == mask),
        0,
    )
    for mask in range(16)
)

# Undo trail entry tags for in-place backtracking.
_UNDO_FORBID = 0
_UNDO_REQUIRE = 1
_UNDO_MERGE = 2


def _parse_grid(text: str) -> list[str]:
    """Parse non-empty grid rows from raw puzzle text.

    Args:
        text: Raw puzzle input containing the mainboard diagram.

    Returns:
        List of stripped non-empty grid rows.

    Raises:
        ValueError: If rows do not all have the same length.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if lines:
        width = len(lines[0])
        if any(len(line) != width for line in lines):
            raise ValueError("Grid rows must have uniform width.")
    return lines


class _CircuitBoard:
    """Represent a mainboard grid with degree-2 and single-loop constraints.

    The interior (rows x cols) grid is padded with a one-tile border of
    obstructions (stride = cols + 2). Every interior tile has four in-bounds
    neighbours at offsets (-stride, +1, +stride, -1), removing bounds checks
    and coordinate divisions from propagation and search. Obstructions and
    border cells are marked with must[u] == -1 and cant[u] == ALL_DIRS.
    """

    def __init__(self, lines: list[str], *, single_loop: bool) -> None:
        """Initialise board constraints from grid lines.

        Args:
            lines: Non-empty rectangular grid of mainboard tiles.
            single_loop: Whether to track path endpoints and forbid subloops.

        Raises:
            ValueError: If the grid contains invalid characters or conflicting
                pre-filled traces.
        """
        rows = len(lines)
        cols = len(lines[0])
        stride = cols + 2
        size = (rows + 2) * stride

        self.rows = rows
        self.cols = cols
        self.stride = stride
        self.single_loop = single_loop

        directions = (
            (-stride, UP, DOWN),
            (1, RIGHT, LEFT),
            (stride, DOWN, UP),
            (-1, LEFT, RIGHT),
        )
        rem_dirs = tuple(
            tuple(d for d in directions if mask & d[1]) for mask in range(16)
        )
        self._rem_dirs = rem_dirs
        self._delta_to_bits = {
            delta: (bit, opp_bit) for delta, bit, opp_bit in directions
        }

        must = [0] * size
        cant = [0] * size
        self.must = must
        self.cant = cant

        worklist: list[int] = []
        self._init_border(worklist)

        # Parse tiles in one pass, skipping damaged '.' tiles immediately.
        prefilled: list[tuple[int, int]] = []
        non_obs = rows * cols
        parity_balance = non_obs & 1

        for r, row in enumerate(lines):
            row_start = (r + 1) * stride + 1
            for c, ch in enumerate(row):
                if ch == ".":
                    continue
                u = row_start + c
                if ch == "#":
                    non_obs -= 1
                    parity_balance += 1 if (r + c) & 1 else -1
                    must[u] = -1
                    cant[u] = ALL_DIRS
                    for delta, _, opp_bit in directions:
                        v = u + delta
                        if must[v] >= 0:
                            cv = cant[v] | opp_bit
                            cant[v] = cv
                            if POPCOUNT[cv] == 2:
                                worklist.append(v)
                    continue

                mask = SHAPE_TO_MASK.get(ch)
                if mask is None:
                    raise ValueError(f"Unsupported tile character: {ch!r}")
                prefilled.append((u, mask))

        self.non_obs = non_obs
        self.parity_balance = parity_balance
        self.other_end = list(range(size)) if single_loop else []
        self.comp_len = [1] * size if single_loop else []
        self._trail: list[tuple[int, ...]] | None = None

        self._apply_prefilled(prefilled, worklist)
        self._initial_worklist = worklist

    def _init_border(self, worklist: list[int]) -> None:
        """Mark the one-tile sentinel border and constrain perimeter tiles."""
        rows = self.rows
        cols = self.cols
        stride = self.stride
        must = self.must
        cant = self.cant

        bottom_border = (rows + 1) * stride
        must[:stride] = [-1] * stride
        cant[:stride] = [ALL_DIRS] * stride
        must[bottom_border:] = [-1] * stride
        cant[bottom_border:] = [ALL_DIRS] * stride
        for r in range(1, rows + 1):
            left = r * stride
            right = left + cols + 1
            must[left] = -1
            cant[left] = ALL_DIRS
            must[right] = -1
            cant[right] = ALL_DIRS

        top_row = stride + 1
        bot_row = rows * stride + 1
        for c in range(cols):
            cant[top_row + c] |= UP
            cant[bot_row + c] |= DOWN
        for r in range(1, rows + 1):
            left_u = r * stride + 1
            right_u = left_u + cols - 1
            cant[left_u] |= LEFT
            cant[right_u] |= RIGHT
            if POPCOUNT[cant[left_u]] >= 2:
                worklist.append(left_u)
            if right_u != left_u and POPCOUNT[cant[right_u]] >= 2:
                worklist.append(right_u)
        if rows == 1:
            for c in range(1, cols - 1):
                worklist.append(top_row + c)

    def _apply_prefilled(
        self,
        prefilled: list[tuple[int, int]],
        worklist: list[int],
    ) -> None:
        """Apply all pre-filled trace tiles to incident edges."""
        must = self.must
        cant = self.cant
        rem_dirs = self._rem_dirs

        if self.single_loop:
            for u, mask in prefilled:
                for delta, bit, opp_bit in rem_dirs[ALL_DIRS ^ mask]:
                    if not (cant[u] & bit) and not self._forbid_edge(
                        u, u + delta, bit, opp_bit, worklist
                    ):
                        raise ValueError("Conflicting pre-filled traces.")
                for delta, bit, opp_bit in rem_dirs[mask]:
                    if not (must[u] & bit) and not self._require_edge(
                        u, u + delta, bit, opp_bit, worklist
                    ):
                        raise ValueError("Conflicting pre-filled traces.")
            return

        for u, mask in prefilled:
            forbid_mask = ALL_DIRS ^ mask
            if (cant[u] & mask) or (must[u] & forbid_mask):
                raise ValueError("Conflicting pre-filled traces.")
            must[u] = mask
            cant[u] = forbid_mask
            for delta, _, opp_bit in rem_dirs[forbid_mask]:
                v = u + delta
                if must[v] >= 0 and not (cant[v] & opp_bit):
                    cv = cant[v] | opp_bit
                    cant[v] = cv
                    if POPCOUNT[cv] == 2 and (must[v] | cv) != ALL_DIRS:
                        worklist.append(v)
            for delta, _, opp_bit in rem_dirs[mask]:
                v = u + delta
                if must[v] >= 0 and not (must[v] & opp_bit):
                    mv = must[v] | opp_bit
                    must[v] = mv
                    if POPCOUNT[mv] == 2 and (mv | cant[v]) != ALL_DIRS:
                        worklist.append(v)

    def _forbid_edge(
        self,
        u: int,
        v: int,
        bit: int,
        opp_bit: int,
        worklist: list[int],
    ) -> bool:
        """Forbid the edge between adjacent tiles u and v."""
        cant = self.cant
        if cant[u] & bit:
            return True
        must = self.must
        if must[u] & bit or POPCOUNT[cant[u]] >= 2 or POPCOUNT[cant[v]] >= 2:
            return False

        cu = cant[u] | bit
        cv = cant[v] | opp_bit
        cant[u] = cu
        cant[v] = cv
        if self._trail is not None:
            self._trail.append((_UNDO_FORBID, u, v, bit, opp_bit))

        if POPCOUNT[cu] == 2 and (must[u] | cu) != ALL_DIRS:
            worklist.append(u)
        if POPCOUNT[cv] == 2 and (must[v] | cv) != ALL_DIRS:
            worklist.append(v)
        return True

    def _require_edge(
        self,
        u: int,
        v: int,
        bit: int,
        opp_bit: int,
        worklist: list[int],
    ) -> bool:
        """Require the edge between u and v, enforcing single-loop closure."""
        must = self.must
        if must[u] & bit:
            return True
        cant = self.cant
        if cant[u] & bit or POPCOUNT[must[u]] >= 2 or POPCOUNT[must[v]] >= 2:
            return False

        other_end = self.other_end
        comp_len = self.comp_len
        eu = other_end[u]
        ev = other_end[v]
        if eu == v:
            if comp_len[u] != self.non_obs:
                return False
            merged = False
            lu = lv = 0
        else:
            lu = comp_len[u]
            lv = comp_len[v]
            new_len = lu + lv
            other_end[eu] = ev
            other_end[ev] = eu
            comp_len[eu] = new_len
            comp_len[ev] = new_len
            merged = True

        mu = must[u] | bit
        mv = must[v] | opp_bit
        must[u] = mu
        must[v] = mv
        if self._trail is not None:
            if merged:
                self._trail.append((_UNDO_MERGE, u, v, bit, opp_bit, eu, ev, lu, lv))
            else:
                self._trail.append((_UNDO_REQUIRE, u, v, bit, opp_bit))

        if POPCOUNT[mu] == 2 and (mu | cant[u]) != ALL_DIRS:
            worklist.append(u)
        if POPCOUNT[mv] == 2 and (mv | cant[v]) != ALL_DIRS:
            worklist.append(v)

        # Prevent closing a subloop of length 3..non_obs - 1.
        if merged and 2 < lu + lv < self.non_obs:
            diff = ev - eu
            stride = self.stride
            if diff == 1 or diff == -1 or diff == stride or diff == -stride:
                b, ob = self._delta_to_bits[diff]
                if not self._forbid_edge(eu, ev, b, ob, worklist):
                    return False
        return True

    def propagate_local(self) -> None:
        """Deduce traces using only local degree-2 propagation."""
        must = self.must
        cant = self.cant
        rem_dirs = self._rem_dirs
        worklist = self._initial_worklist

        while worklist:
            u = worklist.pop()
            mu = must[u]
            if mu < 0:
                continue
            cu = cant[u]
            rem = ALL_DIRS ^ (mu | cu)
            if not rem:
                continue
            if POPCOUNT[mu] == 2:
                cant[u] = ALL_DIRS ^ mu
                for delta, _, opp_bit in rem_dirs[rem]:
                    v = u + delta
                    cv = cant[v] | opp_bit
                    cant[v] = cv
                    if POPCOUNT[cv] == 2 and (must[v] | cv) != ALL_DIRS:
                        worklist.append(v)
            elif POPCOUNT[cu] == 2:
                must[u] = ALL_DIRS ^ cu
                for delta, _, opp_bit in rem_dirs[rem]:
                    v = u + delta
                    mv = must[v] | opp_bit
                    must[v] = mv
                    if POPCOUNT[mv] == 2 and (mv | cant[v]) != ALL_DIRS:
                        worklist.append(v)

    def propagate_single_loop(
        self,
        worklist: list[int] | None = None,
    ) -> bool:
        """Propagate forced degree-2 and no-subloop edges until fixed point."""
        if worklist is None:
            worklist = self._initial_worklist
        must = self.must
        cant = self.cant
        rem_dirs = self._rem_dirs
        require = self._require_edge
        forbid = self._forbid_edge

        while worklist:
            u = worklist.pop()
            mu = must[u]
            if mu < 0:
                continue
            cu = cant[u]
            if POPCOUNT[mu] > 2 or POPCOUNT[cu] > 2 or (mu & cu):
                return False
            rem = ALL_DIRS ^ (mu | cu)
            if not rem:
                continue
            if POPCOUNT[mu] == 2:
                for delta, bit, opp_bit in rem_dirs[rem]:
                    if not forbid(u, u + delta, bit, opp_bit, worklist):
                        return False
            elif POPCOUNT[cu] == 2:
                for delta, bit, opp_bit in rem_dirs[rem]:
                    if not require(u, u + delta, bit, opp_bit, worklist):
                        return False
        return True

    def _undo(self, checkpoint: int) -> None:
        """Revert mutations recorded on the undo trail after checkpoint."""
        trail = self._trail
        assert trail is not None
        must = self.must
        cant = self.cant
        other_end = self.other_end
        comp_len = self.comp_len
        while len(trail) > checkpoint:
            entry = trail.pop()
            kind = entry[0]
            if kind == _UNDO_FORBID:
                _, u, v, bit, opp_bit = entry
                cant[u] ^= bit
                cant[v] ^= opp_bit
            elif kind == _UNDO_REQUIRE:
                _, u, v, bit, opp_bit = entry
                must[u] ^= bit
                must[v] ^= opp_bit
            else:
                _, u, v, bit, opp_bit, eu, ev, lu, lv = entry
                must[u] ^= bit
                must[v] ^= opp_bit
                other_end[eu] = u
                other_end[ev] = v
                comp_len[eu] = lu
                comp_len[ev] = lv

    def _pick_branch_tile(self) -> int:
        """Select the most constrained unresolved tile, or -1 if solved."""
        must = self.must
        cant = self.cant
        stride = self.stride
        cols = self.cols
        branch_u = -1
        best_rank = -1

        for r in range(self.rows):
            row_start = (r + 1) * stride + 1
            for u in range(row_start, row_start + cols):
                mu = must[u]
                if mu < 0:
                    continue
                decided = mu | cant[u]
                if decided == ALL_DIRS:
                    continue
                rank = POPCOUNT[decided] * 2 + POPCOUNT[mu]
                if rank > best_rank:
                    best_rank = rank
                    branch_u = u
                    if rank == 5:
                        return branch_u
        return branch_u

    def _search(self) -> bool:
        """Search for a complete single-loop assignment via backtracking."""
        branch_u = self._pick_branch_tile()
        if branch_u == -1:
            return True

        trail = self._trail
        assert trail is not None
        rem = ALL_DIRS ^ (self.must[branch_u] | self.cant[branch_u])
        delta, bit, opp_bit = self._rem_dirs[rem][0]
        v = branch_u + delta

        for require_edge in (True, False):
            checkpoint = len(trail)
            worklist: list[int] = []
            ok = (
                self._require_edge(branch_u, v, bit, opp_bit, worklist)
                if require_edge
                else self._forbid_edge(branch_u, v, bit, opp_bit, worklist)
            )
            if ok and self.propagate_single_loop(worklist) and self._search():
                return True
            self._undo(checkpoint)

        return False

    def solve_single_loop(self) -> None:
        """Propagate constraints and complete the board as one closed loop.

        Raises:
            ValueError: If no valid single-loop completion exists.
        """
        if self.non_obs == 0:
            return
        if self.parity_balance != 0:
            raise ValueError("No valid single-loop solution exists.")
        if not self.propagate_single_loop():
            raise ValueError("No valid single-loop solution exists.")
        self._trail = []
        if not self._search():
            raise ValueError("No valid single-loop solution exists.")

    def score(self) -> int:
        """Compute total print time in microseconds for determined traces."""
        must = self.must
        stride = self.stride
        cols = self.cols
        total = 0
        for r in range(self.rows):
            row_start = (r + 1) * stride + 1
            factor = 1 + r
            for u in range(row_start, row_start + cols):
                weight = MASK_WEIGHT[must[u]]
                if weight:
                    total += weight * factor
                factor += 1000
        return total


def part_one(text: str) -> int:
    """Compute the print time of all known and locally deducible traces.

    Args:
        text: Raw puzzle input containing the damaged mainboard grid.

    Returns:
        Total print time in microseconds for all known and deduced traces.
    """
    lines = _parse_grid(text)
    if not lines:
        return 0
    board = _CircuitBoard(lines, single_loop=False)
    board.propagate_local()
    return board.score()


def part_two(text: str) -> int:
    """Compute the print time of the fully repaired single-loop mainboard.

    Args:
        text: Raw puzzle input containing the damaged mainboard grid.

    Returns:
        Total print time in microseconds for the complete single-loop board.
    """
    lines = _parse_grid(text)
    if not lines:
        return 0
    board = _CircuitBoard(lines, single_loop=True)
    board.solve_single_loop()
    return board.score()


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
