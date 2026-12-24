"""Solve Advent of Code 2026 Day 9: Peaceful Parlor."""

from pathlib import Path

UP = 1
RIGHT = 2
DOWN = 4
LEFT = 8
ALL_DIRS = UP | RIGHT | DOWN | LEFT

OBSTRUCTION = -1

SHAPE_TO_MASK: dict[str, int] = {
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}

# Popcount lookup table for 4-bit direction masks (0..15).
POPCOUNT: tuple[int, ...] = (0, 1, 1, 2, 1, 2, 2, 3, 1, 2, 2, 3, 2, 3, 3, 4)

# Print time weight lookup table indexed by 4-bit connection mask (0..15).
# Only the six valid degree-2 trace masks have non-zero weights.
MASK_TO_WEIGHT: tuple[int, ...] = (
    0,
    0,
    0,
    11,  # UP | RIGHT ('L')
    0,
    2,  # UP | DOWN ('|')
    5,  # DOWN | RIGHT ('F')
    0,
    0,
    13,  # UP | LEFT ('J')
    3,  # LEFT | RIGHT ('-')
    0,
    7,  # DOWN | LEFT ('7')
    0,
    0,
    0,
)

type DirEntry = tuple[int, int, int]


def _build_mask_dirs(stride: int) -> tuple[tuple[DirEntry, ...], ...]:
    """Precompute (index_offset, dir_bit, opp_bit) tuples for each 4-bit mask.

    Args:
        stride: Row stride of the sentinel-padded 1D grid.

    Returns:
        A 16-element tuple where entry m lists the direction entries whose
        bit is set in m.
    """
    all_entries: tuple[DirEntry, ...] = (
        (-stride, UP, DOWN),
        (1, RIGHT, LEFT),
        (stride, DOWN, UP),
        (-1, LEFT, RIGHT),
    )
    return tuple(
        tuple(entry for entry in all_entries if mask & entry[1]) for mask in range(16)
    )


def _parse_lines(text: str) -> list[str]:
    """Strip whitespace and drop blank lines from raw puzzle input."""
    return [line.strip() for line in text.splitlines() if line.strip()]


class Mainboard:
    """Constraint-propagation solver for the mainboard trace puzzle.

    Stores the grid in a 1D array padded with a top row, bottom row, and
    trailing column of obstruction sentinels (stride = cols + 1). This layout
    eliminates bounds checks and divmod calls during propagation, and ensures
    two non-obstruction tiles are orthogonally adjacent if and only if their
    index difference is in {-stride, -1, 1, stride}.
    """

    __slots__ = (
        "cant",
        "cols",
        "comp_len",
        "forbid_subloops",
        "mask_dirs",
        "must",
        "non_obs",
        "other_end",
        "rows",
        "stride",
    )

    def __init__(
        self,
        rows: int,
        cols: int,
        stride: int,
        non_obs: int,
        mask_dirs: tuple[tuple[DirEntry, ...], ...],
        must: list[int],
        cant: list[int],
        other_end: list[int],
        comp_len: list[int],
        *,
        forbid_subloops: bool,
    ) -> None:
        """Initialise board metadata and solver state arrays."""
        self.rows = rows
        self.cols = cols
        self.stride = stride
        self.non_obs = non_obs
        self.mask_dirs = mask_dirs
        self.must = must
        self.cant = cant
        self.other_end = other_end
        self.comp_len = comp_len
        self.forbid_subloops = forbid_subloops

    @classmethod
    def from_lines(
        cls,
        lines: list[str],
        *,
        forbid_subloops: bool,
    ) -> Mainboard:
        """Build a board from grid lines and run initial constraint propagation.

        Args:
            lines: Non-empty rectangular grid lines.
            forbid_subloops: When True, prevent closing any loop shorter than
                all non-obstruction tiles.

        Returns:
            A Mainboard propagated to a local fixed point.

        Raises:
            ValueError: If the grid has conflicting or unsolvable constraints.
        """
        rows = len(lines)
        cols = len(lines[0])
        stride = cols + 1
        size = (rows + 2) * stride

        must = [0] * size
        cant = [0] * size

        # Mark sentinel border rows and trailing sentinel column as blocked.
        must[0:stride] = [OBSTRUCTION] * stride
        must[(rows + 1) * stride : size] = [OBSTRUCTION] * stride
        cant[0:stride] = [ALL_DIRS] * stride
        cant[(rows + 1) * stride : size] = [ALL_DIRS] * stride

        border_touched: list[int] = []
        for r in range(rows):
            row_start = (r + 1) * stride
            cant[row_start] |= LEFT
            cant[row_start + cols - 1] |= RIGHT
            must[row_start + cols] = OBSTRUCTION
            cant[row_start + cols] = ALL_DIRS
            border_touched.append(row_start)
            border_touched.append(row_start + cols - 1)

        top_start = stride
        bottom_start = rows * stride
        for c in range(cols):
            cant[top_start + c] |= UP
            cant[bottom_start + c] |= DOWN
            border_touched.append(top_start + c)
            border_touched.append(bottom_start + c)

        obs_cells: list[int] = []
        prefilled: list[tuple[int, int]] = []
        for r, row in enumerate(lines):
            row_start = (r + 1) * stride
            for c, ch in enumerate(row):
                if ch == ".":
                    continue
                u = row_start + c
                if ch == "#":
                    must[u] = OBSTRUCTION
                    cant[u] = ALL_DIRS
                    cant[u - stride] |= DOWN
                    cant[u + stride] |= UP
                    cant[u - 1] |= RIGHT
                    cant[u + 1] |= LEFT
                    obs_cells.append(u)
                else:
                    prefilled.append((u, SHAPE_TO_MASK[ch]))

        non_obs = rows * cols - len(obs_cells)
        if forbid_subloops and non_obs % 2 != 0:
            raise ValueError("Odd number of trace tiles cannot form a loop.")

        # Seed tiles already constrained by borders or adjacent obstructions.
        worklist: list[int] = []
        for u in border_touched:
            if must[u] == OBSTRUCTION:
                continue
            cc = POPCOUNT[cant[u]]
            if cc > 2:
                raise ValueError("Board has an impossible tile constraint.")
            if cc == 2:
                worklist.append(u)

        for obs in obs_cells:
            for nbr in (obs - stride, obs + stride, obs - 1, obs + 1):
                if must[nbr] == OBSTRUCTION:
                    continue
                cc = POPCOUNT[cant[nbr]]
                if cc > 2:
                    raise ValueError("Board has an impossible tile constraint.")
                if cc == 2:
                    worklist.append(nbr)

        other_end = list(range(size)) if forbid_subloops else []
        comp_len = [1] * size if forbid_subloops else []
        mask_dirs = _build_mask_dirs(stride)
        board = cls(
            rows,
            cols,
            stride,
            non_obs,
            mask_dirs,
            must,
            cant,
            other_end,
            comp_len,
            forbid_subloops=forbid_subloops,
        )

        # Fix pre-filled traces by forbidding their two unused directions;
        # propagation then connects their two required edges and merges paths.
        for u, mask in prefilled:
            if mask & cant[u]:
                raise ValueError("Pre-filled trace hits border or obstruction.")
            blocked = (ALL_DIRS ^ mask) & ~cant[u]
            for offset, bit, opp_bit in mask_dirs[blocked]:
                if not board._block(u, u + offset, bit, opp_bit, worklist):
                    raise ValueError("Conflicting pre-filled traces.")

        if not board._propagate(worklist):
            raise ValueError("No valid trace configuration exists.")
        return board

    def _clone(self) -> Mainboard:
        """Create a mutable copy of solver arrays sharing immutable metadata."""
        return Mainboard(
            self.rows,
            self.cols,
            self.stride,
            self.non_obs,
            self.mask_dirs,
            self.must.copy(),
            self.cant.copy(),
            self.other_end.copy(),
            self.comp_len.copy(),
            forbid_subloops=self.forbid_subloops,
        )

    def _block(
        self,
        u: int,
        v: int,
        bit: int,
        opp_bit: int,
        worklist: list[int],
    ) -> bool:
        """Forbid the edge between adjacent non-obstruction tiles u and v.

        Args:
            u: First padded tile index.
            v: Second padded tile index.
            bit: Direction bit from u to v.
            opp_bit: Direction bit from v to u.
            worklist: Stack receiving newly forced tiles for propagation.

        Returns:
            True if consistent, False on contradiction.
        """
        cant = self.cant
        cu = cant[u]
        if cu & bit:
            return True
        must = self.must
        if must[u] & bit:
            return False
        cv = cant[v]
        if POPCOUNT[cu] >= 2 or POPCOUNT[cv] >= 2:
            return False

        cu |= bit
        cv |= opp_bit
        cant[u] = cu
        cant[v] = cv

        if POPCOUNT[cu] == 2 and (must[u] | cu) != ALL_DIRS:
            worklist.append(u)
        if POPCOUNT[cv] == 2 and (must[v] | cv) != ALL_DIRS:
            worklist.append(v)
        return True

    def _connect(
        self,
        u: int,
        v: int,
        bit: int,
        opp_bit: int,
        worklist: list[int],
    ) -> bool:
        """Require the edge between adjacent non-obstruction tiles u and v.

        When forbid_subloops is enabled, maintains path endpoints and forbids
        edges that would prematurely close a loop shorter than all trace tiles.

        Args:
            u: First padded tile index.
            v: Second padded tile index.
            bit: Direction bit from u to v.
            opp_bit: Direction bit from v to u.
            worklist: Stack receiving newly forced tiles for propagation.

        Returns:
            True if consistent, False on contradiction.
        """
        must = self.must
        mu = must[u]
        if mu & bit:
            return True
        cant = self.cant
        if cant[u] & bit:
            return False
        mv = must[v]
        if POPCOUNT[mu] >= 2 or POPCOUNT[mv] >= 2:
            return False

        mu |= bit
        mv |= opp_bit
        must[u] = mu
        must[v] = mv

        if POPCOUNT[mu] == 2 and (mu | cant[u]) != ALL_DIRS:
            worklist.append(u)
        if POPCOUNT[mv] == 2 and (mv | cant[v]) != ALL_DIRS:
            worklist.append(v)

        if not self.forbid_subloops:
            return True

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

        # On a bipartite grid, open path endpoints can be adjacent only when
        # the path contains an even number of tiles (at least 4).
        if 4 <= new_len < self.non_obs and not (new_len & 1):
            diff = ev - eu
            if diff == 1:
                return self._block(eu, ev, RIGHT, LEFT, worklist)
            if diff == -1:
                return self._block(eu, ev, LEFT, RIGHT, worklist)
            if diff == self.stride:
                return self._block(eu, ev, DOWN, UP, worklist)
            if diff == -self.stride:
                return self._block(eu, ev, UP, DOWN, worklist)
        return True

    def _propagate(self, worklist: list[int]) -> bool:
        """Propagate forced degree-2 edges until reaching a fixed point."""
        must = self.must
        cant = self.cant
        mask_dirs = self.mask_dirs

        while worklist:
            u = worklist.pop()
            mu = must[u]
            cu = cant[u]
            rem = ALL_DIRS ^ mu ^ cu
            if not rem:
                continue

            if POPCOUNT[mu] == 2:
                for offset, bit, opp_bit in mask_dirs[rem]:
                    if not self._block(u, u + offset, bit, opp_bit, worklist):
                        return False
            elif POPCOUNT[cu] == 2:
                for offset, bit, opp_bit in mask_dirs[rem]:
                    if not self._connect(u, u + offset, bit, opp_bit, worklist):
                        return False
        return True

    def _pick_branch_tile(self) -> int:
        """Pick an unresolved tile to branch on, preferring tight endpoints.

        Returns:
            Padded index of the chosen tile, or -1 if every trace tile is
            resolved.
        """
        must = self.must
        cant = self.cant
        stride = self.stride
        cols = self.cols
        fallback = -1
        best_endpoint = -1

        for r in range(self.rows):
            row_start = (r + 1) * stride
            for u in range(row_start, row_start + cols):
                mu = must[u]
                if mu == OBSTRUCTION:
                    continue
                mc = POPCOUNT[mu]
                if mc < 2:
                    if mc == 1:
                        # A tile with 1 required and 1 forbidden edge has only
                        # 2 choices, so deciding one edge resolves the tile.
                        if POPCOUNT[cant[u]] == 1:
                            return u
                        if best_endpoint == -1:
                            best_endpoint = u
                    elif fallback == -1:
                        fallback = u

        return best_endpoint if best_endpoint != -1 else fallback

    def _search(self) -> Mainboard | None:
        """Recursively complete a single-loop board via propagation and search."""
        branch_u = self._pick_branch_tile()
        if branch_u == -1:
            return self

        rem = ALL_DIRS ^ self.must[branch_u] ^ self.cant[branch_u]
        offset, bit, opp_bit = self.mask_dirs[rem][0]
        v = branch_u + offset

        for connect_edge in (True, False):
            candidate = self._clone()
            worklist: list[int] = []
            if connect_edge:
                ok = candidate._connect(branch_u, v, bit, opp_bit, worklist)
            else:
                ok = candidate._block(branch_u, v, bit, opp_bit, worklist)
            if ok and candidate._propagate(worklist):
                solved = candidate._search()
                if solved is not None:
                    return solved
        return None

    def solve_single_loop(self) -> Mainboard:
        """Resolve all remaining damaged traces into a single closed loop.

        Returns:
            A fully solved Mainboard whose traces form one closed circuit.

        Raises:
            ValueError: If no valid single-loop completion exists.
        """
        solved = self._search()
        if solved is None:
            raise ValueError("No valid single-loop solution exists.")
        return solved

    def score(self) -> int:
        """Compute total print time in microseconds for all resolved traces.

        Returns:
            Sum of base print time times (1 + row + 1000 * col) over all
            known and deduced trace tiles.
        """
        total = 0
        must = self.must
        stride = self.stride
        cols = self.cols
        for r in range(self.rows):
            base = 1 + r
            row_start = (r + 1) * stride
            for c, mask in enumerate(must[row_start : row_start + cols]):
                if mask > 0 and (weight := MASK_TO_WEIGHT[mask]):
                    total += weight * (base + 1000 * c)
        return total


def part_one(text: str) -> int:
    """Compute the print time of all known and locally deducible traces.

    Args:
        text: Raw puzzle input containing the damaged mainboard grid.

    Returns:
        Total print time in microseconds for all known and deduced traces.
    """
    lines = _parse_lines(text)
    if not lines:
        return 0
    return Mainboard.from_lines(lines, forbid_subloops=False).score()


def part_two(text: str) -> int:
    """Compute the print time of the fully repaired single-loop mainboard.

    Args:
        text: Raw puzzle input containing the damaged mainboard grid.

    Returns:
        Total print time in microseconds for the complete single-loop board.
    """
    lines = _parse_lines(text)
    if not lines:
        return 0
    return Mainboard.from_lines(lines, forbid_subloops=True).solve_single_loop().score()


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
