"""Solve Advent of Code 2026 Day 9: Peaceful Parlor."""

from pathlib import Path

NORTH = 1
SOUTH = 2
WEST = 4
EAST = 8
ALL_DIRS = NORTH | SOUTH | WEST | EAST
WALL = 16
WALL_MASK = WALL | ALL_DIRS

# Map a single direction bit (1, 2, 4, or 8) to its opposite direction bit.
OPP_BIT: tuple[int, ...] = (0, SOUTH, NORTH, 0, EAST, 0, 0, 0, WEST)

# Store popcounts for 4-bit masks (0..15) and map wall masks (16..31) to 0 so
# obstructions and border sentinels are skipped uniformly during seeding.
POPCOUNT: tuple[int, ...] = tuple(mask.bit_count() for mask in range(16)) + (0,) * 16

# Precompute the individual direction bits set in each 4-bit mask (0..15).
MASK_BITS: tuple[tuple[int, ...], ...] = tuple(
    tuple(bit for bit in (NORTH, SOUTH, WEST, EAST) if mask & bit) for mask in range(16)
)

# Map each 4-bit connected mask to its base print time in microseconds; masks
# with fewer than two connected directions contribute 0.
MASK_PRINT_TIME: tuple[int, ...] = (
    0,  # 0000: undecided or wall.
    0,  # 0001: N.
    0,  # 0010: S.
    2,  # 0011: | (N | S).
    0,  # 0100: W.
    13,  # 0101: J (N | W).
    7,  # 0110: 7 (S | W).
    0,  # 0111.
    0,  # 1000: E.
    11,  # 1001: L (N | E).
    5,  # 1010: F (S | E).
    0,  # 1011.
    3,  # 1100: - (W | E).
    0,  # 1101.
    0,  # 1110.
    0,  # 1111.
)


class _Mainboard:
    """Represent a damaged PCB mainboard and deduce trace orientations.

    Flattens the rows x cols grid into a 1D array padded with a 1-cell border
    of walls (stride = cols + 2), removing bounds checks during propagation.
    Each cell stores two disjoint 4-bit masks: ``conn`` for confirmed trace
    connections and ``blk`` for blocked directions (with bit ``WALL`` set on
    obstructions and border cells).

    When ``single_loop`` is enabled, open paths of connected edges maintain
    their opposite endpoint in ``other_end`` and vertex count in ``path_len``
    so any edge that would close a cycle shorter than ``n_traces`` is blocked
    immediately.
    """

    __slots__ = (
        "blk",
        "blk_trail",
        "cols",
        "conn",
        "conn_trail",
        "delta",
        "diff_to_bit",
        "merge_trail",
        "n_traces",
        "on_edges",
        "other_end",
        "path_len",
        "rows",
        "single_loop",
        "stride",
    )

    def __init__(self, rows: int, cols: int, *, single_loop: bool) -> None:
        self.rows = rows
        self.cols = cols
        self.stride = cols + 2
        size = (rows + 2) * self.stride if rows else 0
        self.conn: list[int] = [0] * size
        self.blk: list[int] = [0] * size
        self.n_traces = 0
        self.single_loop = single_loop
        self.delta: tuple[int, ...] = (
            0,
            -self.stride,
            self.stride,
            0,
            -1,
            0,
            0,
            0,
            1,
        )
        # Map orthogonal index offsets to direction bits (unique when
        # stride >= 3).
        self.diff_to_bit: dict[int, int] = {
            1: EAST,
            -1: WEST,
            self.stride: SOUTH,
            -self.stride: NORTH,
        }
        self.other_end: list[int] = list(range(size)) if single_loop else []
        self.path_len: list[int] = [1] * size if single_loop else []
        self.on_edges = 0
        self.conn_trail: list[tuple[int, int]] = []
        self.blk_trail: list[tuple[int, int]] = []
        self.merge_trail: list[tuple[int, int, int, int, int, int]] = []

    @classmethod
    def parse(cls, text: str, *, single_loop: bool) -> _Mainboard:
        """Parse puzzle text into a padded board with initial blocked edges.

        Obstructions, borders, and the two non-connecting sides of every known
        trace tile are recorded in ``blk``. Known traces therefore start with
        two blocked directions, so seeding automatically forces their two
        connected directions and flags conflicts with walls or other clues.

        Args:
            text: Raw puzzle grid containing traces, obstructions, and damaged
                tiles.
            single_loop: Whether to enforce a single closed loop across all
                trace tiles.

        Returns:
            Initialised ``_Mainboard`` ready for propagation and solving.

        Raises:
            ValueError: If grid rows have uneven lengths or contain an unknown
                tile character.
        """
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if not lines:
            return cls(0, 0, single_loop=single_loop)

        rows = len(lines)
        cols = len(lines[0])
        if any(len(line) != cols for line in lines):
            raise ValueError("Grid rows must have equal length.")

        board = cls(rows, cols, single_loop=single_loop)
        stride = board.stride
        blk = board.blk

        # Fill border sentinel cells and block perimeter edges facing outward.
        blk[:stride] = [WALL_MASK] * stride
        blk[(rows + 1) * stride :] = [WALL_MASK] * stride
        top_row = stride
        bot_row = rows * stride
        for c in range(1, cols + 1):
            blk[top_row + c] |= NORTH
            blk[bot_row + c] |= SOUTH
        for r in range(1, rows + 1):
            row_start = r * stride
            blk[row_start] = WALL_MASK
            blk[row_start + cols + 1] = WALL_MASK
            blk[row_start + 1] |= WEST
            blk[row_start + cols] |= EAST

        # Map each trace clue to (blocked_mask, d1, opp1, d2, opp2) for its
        # two non-connecting sides.
        clue_blocks: dict[str, tuple[int, int, int, int, int]] = {
            "|": (WEST | EAST, -1, EAST, 1, WEST),
            "-": (NORTH | SOUTH, -stride, SOUTH, stride, NORTH),
            "F": (NORTH | WEST, -stride, SOUTH, -1, EAST),
            "7": (NORTH | EAST, -stride, SOUTH, 1, WEST),
            "L": (SOUTH | WEST, stride, NORTH, -1, EAST),
            "J": (SOUTH | EAST, stride, NORTH, 1, WEST),
        }

        n_walls = 0
        for r, line in enumerate(lines, start=1):
            row_start = r * stride + 1
            for idx, ch in enumerate(line, start=row_start):
                if ch == ".":
                    continue
                if ch == "#":
                    blk[idx] = WALL_MASK
                    blk[idx - stride] |= SOUTH
                    blk[idx + stride] |= NORTH
                    blk[idx - 1] |= EAST
                    blk[idx + 1] |= WEST
                    n_walls += 1
                else:
                    entry = clue_blocks.get(ch)
                    if entry is None:
                        raise ValueError(
                            f"Unexpected tile {ch!r} at ({r - 1}, {idx - row_start})."
                        )
                    off, d1, o1, d2, o2 = entry
                    blk[idx] |= off
                    blk[idx + d1] |= o1
                    blk[idx + d2] |= o2

        board.n_traces = rows * cols - n_walls
        return board

    def _seed_forced_cells(self) -> list[int]:
        """Collect all trace cells with two blocked directions onto a stack."""
        popcount = POPCOUNT
        stack: list[int] = []
        for idx, mask in enumerate(self.blk):
            blocked_count = popcount[mask]
            if blocked_count >= 2:
                if blocked_count > 2:
                    raise ValueError("Board contains an over-constrained trace tile.")
                stack.append(idx)
        return stack

    def _block_subtour_edge(
        self,
        eu: int,
        ev: int,
        sub_bit: int,
        stack: list[int],
        *,
        record: bool,
    ) -> bool:
        """Block an unknown edge linking the ends of an incomplete path."""
        if (self.conn[eu] | self.blk[eu]) & sub_bit:
            return True

        self.blk[eu] |= sub_bit
        self.blk[ev] |= OPP_BIT[sub_bit]
        if record:
            self.blk_trail.append((eu, sub_bit))

        # Enqueue either degree-1 endpoint once it reaches two blocked edges.
        for cell in (eu, ev):
            count = POPCOUNT[self.blk[cell]]
            if count > 2:
                return False
            if count == 2:
                stack.append(cell)
        return True

    def _merge_paths(
        self,
        u: int,
        v: int,
        stack: list[int],
        *,
        record: bool,
    ) -> bool:
        """Update open-path endpoints after connecting ``u`` and ``v``.

        Rejects any edge that closes a cycle shorter than ``n_traces`` and
        blocks any direct unknown edge between the merged path's two new ends
        while the path remains shorter than ``n_traces``.

        Args:
            u: First endpoint of the newly connected edge.
            v: Second endpoint of the newly connected edge.
            stack: Propagation worklist for cells forced by subtour blocking.
            record: Whether to record path merges and blocked edges for undo.

        Returns:
            True if the connection stays consistent with a single closed loop,
            False otherwise.
        """
        self.on_edges += 1
        other_end = self.other_end
        path_len = self.path_len
        eu = other_end[u]
        ev = other_end[v]
        if eu == v:
            return path_len[u] == self.n_traces

        new_len = path_len[u] + path_len[v]
        if record:
            self.merge_trail.append(
                (eu, other_end[eu], path_len[eu], ev, other_end[ev], path_len[ev])
            )
        other_end[eu] = ev
        other_end[ev] = eu
        path_len[eu] = new_len
        path_len[ev] = new_len

        if new_len < self.n_traces and (diff := ev - eu) in self.diff_to_bit:
            return self._block_subtour_edge(
                eu,
                ev,
                self.diff_to_bit[diff],
                stack,
                record=record,
            )
        return True

    def _propagate(self, stack: list[int], *, record: bool) -> bool:
        """Propagate degree-2 and optional single-loop constraints.

        Each popped cell has either two blocked edges (forcing remaining
        unknown edges connected) or two connected edges (forcing remaining
        unknown edges blocked).

        Args:
            stack: Worklist of forced cell indices.
            record: Whether to append mutations to undo trails for
                backtracking.

        Returns:
            True if propagation reached a consistent fixed point, False on a
            contradiction or premature subloop.
        """
        conn = self.conn
        blk = self.blk
        delta = self.delta
        opp_bit = OPP_BIT
        popcount = POPCOUNT
        mask_bits = MASK_BITS
        single_loop = self.single_loop
        conn_trail = self.conn_trail
        blk_trail = self.blk_trail
        merge_paths = self._merge_paths

        while stack:
            u = stack.pop()
            rem = ALL_DIRS ^ conn[u] ^ blk[u]
            if not rem:
                continue

            if popcount[blk[u]] == 2:
                track_merge = single_loop
                target, trail = conn, conn_trail
            else:
                track_merge = False
                target, trail = blk, blk_trail

            # Assign every unknown edge in rem; if connecting the first blocks
            # the second via subtour avoidance, blk[u] hits popcount 3 and
            # _merge_paths returns False before the next iteration.
            for bit in mask_bits[rem]:
                v = u + delta[bit]
                target[u] |= bit
                target[v] |= opp_bit[bit]
                if record:
                    trail.append((u, bit))
                if track_merge and not merge_paths(u, v, stack, record=record):
                    return False
                count = popcount[target[v]]
                if count > 2:
                    return False
                if count == 2 and (conn[v] | blk[v]) != ALL_DIRS:
                    stack.append(v)

        return True

    def _branch_edge(
        self,
        u: int,
        bit: int,
        *,
        is_connected: bool,
    ) -> list[int] | None:
        """Apply a single speculative edge decision during backtracking search.

        Args:
            u: Undecided cell index.
            bit: Unknown direction bit to assign on ``u``.
            is_connected: True to force the edge connected, False to block it.

        Returns:
            Seed stack of newly forced cells, or None on an immediate
            contradiction.
        """
        target = self.conn if is_connected else self.blk
        trail = self.conn_trail if is_connected else self.blk_trail
        v = u + self.delta[bit]
        target[u] |= bit
        target[v] |= OPP_BIT[bit]
        trail.append((u, bit))

        stack: list[int] = []
        if is_connected and not self._merge_paths(u, v, stack, record=True):
            return None

        for cell in (u, v):
            count = POPCOUNT[target[cell]]
            if count > 2:
                return None
            if count == 2 and (self.conn[cell] | self.blk[cell]) != ALL_DIRS:
                stack.append(cell)
        return stack

    def _undo(
        self,
        conn_mark: int,
        blk_mark: int,
        merge_mark: int,
        on_edges_mark: int,
    ) -> None:
        """Restore board state to the saved trail marks."""
        other_end = self.other_end
        path_len = self.path_len
        merge_trail = self.merge_trail
        while len(merge_trail) > merge_mark:
            eu, old_eu, old_len_eu, ev, old_ev, old_len_ev = merge_trail.pop()
            other_end[eu] = old_eu
            path_len[eu] = old_len_eu
            other_end[ev] = old_ev
            path_len[ev] = old_len_ev

        conn = self.conn
        blk = self.blk
        delta = self.delta
        opp_bit = OPP_BIT

        conn_trail = self.conn_trail
        while len(conn_trail) > conn_mark:
            u, bit = conn_trail.pop()
            conn[u] ^= bit
            conn[u + delta[bit]] ^= opp_bit[bit]

        blk_trail = self.blk_trail
        while len(blk_trail) > blk_mark:
            u, bit = blk_trail.pop()
            blk[u] ^= bit
            blk[u + delta[bit]] ^= opp_bit[bit]

        self.on_edges = on_edges_mark

    def _search(self, undecided: list[int]) -> bool:
        """Backtrack over undecided edges until a single closed loop forms.

        Selects the most constrained undecided cell, prioritising open path
        endpoints with two remaining choices so both branches propagate
        immediately.

        Args:
            undecided: Flat indices of trace cells left undecided after initial
                propagation.

        Returns:
            True once all trace tiles form a single closed loop, else False.
        """
        if self.on_edges == self.n_traces:
            return True

        conn = self.conn
        blk = self.blk
        popcount = POPCOUNT

        best_u = -1
        best_key = (2, 5)
        for u in undecided:
            rem = ALL_DIRS ^ conn[u] ^ blk[u]
            if rem:
                key = (0 if conn[u] else 1, popcount[rem])
                if key < best_key:
                    best_key = key
                    best_u = u
                    if key == (0, 2):
                        break

        if best_u == -1:
            return True

        rem = ALL_DIRS ^ conn[best_u] ^ blk[best_u]
        branch_bit = MASK_BITS[rem][0]
        for is_connected in (True, False):
            conn_mark = len(self.conn_trail)
            blk_mark = len(self.blk_trail)
            merge_mark = len(self.merge_trail)
            on_edges_mark = self.on_edges
            stack = self._branch_edge(best_u, branch_bit, is_connected=is_connected)
            if (
                stack is not None
                and self._propagate(stack, record=True)
                and self._search(undecided)
            ):
                return True
            self._undo(conn_mark, blk_mark, merge_mark, on_edges_mark)

        return False

    def solve(self) -> None:
        """Deduce traces via propagation and, if required, backtracking search.

        Raises:
            ValueError: If no consistent trace assignment exists.
        """
        if self.n_traces == 0:
            return

        if not self._propagate(self._seed_forced_cells(), record=False):
            raise ValueError("No valid trace configuration exists.")

        # Skip scanning for undecided cells once n_traces edges are placed:
        # a degree-2 graph on n_traces vertices with no subloops is one loop.
        if self.single_loop and self.on_edges < self.n_traces:
            conn = self.conn
            blk = self.blk
            stride = self.stride
            cols = self.cols
            undecided = [
                idx
                for r in range(1, self.rows + 1)
                for idx in range(r * stride + 1, r * stride + 1 + cols)
                if blk[idx] < WALL and (conn[idx] | blk[idx]) != ALL_DIRS
            ]
            if not self._search(undecided):
                raise ValueError("No single closed loop solution exists.")

    def total_print_time(self) -> int:
        """Compute total print time in microseconds across all deduced traces.

        Returns:
            Sum of base print time multiplied by ``(1 + row + 1000 * col)``
            for every known or deduced trace tile.
        """
        conn = self.conn
        stride = self.stride
        cols = self.cols
        print_time = MASK_PRINT_TIME
        total = 0
        for r in range(self.rows):
            row_start = (r + 1) * stride + 1
            factor = 1 + r
            for mask in conn[row_start : row_start + cols]:
                total += print_time[mask] * factor
                factor += 1000
        return total


def part_one(text: str) -> int:
    """Compute the print time of all undamaged and locally deduced traces.

    Args:
        text: Raw puzzle input describing the mainboard grid.

    Returns:
        Total print time in microseconds across all known trace tiles.
    """
    board = _Mainboard.parse(text, single_loop=False)
    board.solve()
    return board.total_print_time()


def part_two(text: str) -> int:
    """Compute the print time of the fully repaired single-loop mainboard.

    Args:
        text: Raw puzzle input describing the mainboard grid.

    Returns:
        Total print time in microseconds across all trace tiles once every
        damaged trace is deduced to form a single closed loop.
    """
    board = _Mainboard.parse(text, single_loop=True)
    board.solve()
    return board.total_print_time()


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
