"""Solve Advent of Code 2026 Day 9."""

from pathlib import Path

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
DAMAGED = 16

TILE_MASKS = {
    "#": 0,
    ".": DAMAGED,
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}
TILE_TRANSLATION = bytes.maketrans(
    b"#.|-F7LJ",
    bytes(TILE_MASKS[ch] for ch in "#.|-F7LJ"),
)
IS_SHAPE = tuple(mask.bit_count() == 2 for mask in range(16))
PRINT_WEIGHTS = tuple(
    {
        UP | DOWN: 2,
        LEFT | RIGHT: 3,
        DOWN | RIGHT: 5,
        DOWN | LEFT: 7,
        UP | RIGHT: 11,
        UP | LEFT: 13,
    }.get(mask, 0)
    for mask in range(17)
)


class _Mainboard:
    """Represent a padded mainboard grid and propagate trace constraints.

    Tiles are stored in a flat list with a 1-tile obstruction border around all
    four sides so neighbour indexing needs no bounds checks. Each damaged tile
    tracks two 4-bit masks: ``required`` (known neighbours already connecting
    into it) and ``available`` (directions that can still connect into it).
    """

    __slots__ = (
        "available",
        "damaged",
        "grid",
        "height",
        "pending",
        "remaining",
        "required",
        "stride",
        "width",
    )

    def __init__(self, text: str) -> None:
        raw_lines = text.encode("ascii").splitlines()
        height = len(raw_lines)
        width = len(raw_lines[0]) if height else 0
        stride = width + 2
        size = (height + 2) * stride

        grid = [0] * size
        table = TILE_TRANSLATION
        for row, line in enumerate(raw_lines, 1):
            start = row * stride + 1
            grid[start : start + width] = line.translate(table)

        required = [0] * size
        available = [0] * size
        damaged: list[int] = []
        pending: list[int] = []
        is_shape = IS_SHAPE

        for row in range(1, height + 1):
            start = row * stride + 1
            for idx in range(start, start + width):
                if grid[idx] != DAMAGED:
                    continue
                damaged.append(idx)
                up = grid[idx - stride]
                right = grid[idx + 1]
                down = grid[idx + stride]
                left = grid[idx - 1]
                req = (
                    (UP if up & DOWN else 0)
                    | (RIGHT if right & LEFT else 0)
                    | (DOWN if down & UP else 0)
                    | (LEFT if left & RIGHT else 0)
                )
                avail = req | (
                    (UP if up == DAMAGED else 0)
                    | (RIGHT if right == DAMAGED else 0)
                    | (DOWN if down == DAMAGED else 0)
                    | (LEFT if left == DAMAGED else 0)
                )
                required[idx] = req
                available[idx] = avail
                if is_shape[req] or is_shape[avail]:
                    pending.append(idx)

        self.height = height
        self.width = width
        self.stride = stride
        self.grid = grid
        self.required = required
        self.available = available
        self.damaged = damaged
        self.remaining = len(damaged)
        self.pending = pending

    def _propagate(
        self,
        partner: list[int] | None = None,
        candidates: list[tuple[int, int]] | None = None,
    ) -> None:
        """Drain forced deductions until local quiescence.

        When ``partner`` is provided, maintain O(1) endpoint pointers for open
        paths of known tiles and record newly adjacent endpoint pairs in
        ``candidates`` for loop-avoidance checks after quiescence.
        """
        stride = self.stride
        grid = self.grid
        required = self.required
        available = self.available
        pending = self.pending
        is_shape = IS_SHAPE
        offsets = (
            (-stride, UP, DOWN),
            (1, RIGHT, LEFT),
            (stride, DOWN, UP),
            (-1, LEFT, RIGHT),
        )
        adjacent_deltas = (-stride, 1, stride, -1)

        while pending:
            idx = pending.pop()
            if grid[idx] != DAMAGED:
                continue

            req = required[idx]
            avail = available[idx]
            if is_shape[req]:
                shape = req
            elif is_shape[avail]:
                shape = avail
            else:
                continue

            grid[idx] = shape
            self.remaining -= 1

            # Update damaged neighbours and merge endpoints if tracking loops.
            merged_pair: tuple[int, int] | None = None
            for delta, direction, opposite in offsets:
                nb = idx + delta
                if grid[nb] != DAMAGED:
                    continue
                if shape & direction:
                    req_nb = required[nb] | opposite
                    required[nb] = req_nb
                    if partner is not None:
                        end_a = partner[idx]
                        end_b = partner[nb]
                        partner[end_a] = end_b
                        partner[end_b] = end_a
                        merged_pair = None if end_a == nb else (end_a, end_b)
                    if is_shape[req_nb]:
                        pending.append(nb)
                else:
                    avail_nb = available[nb] & ~opposite
                    available[nb] = avail_nb
                    if is_shape[avail_nb]:
                        pending.append(nb)

            if candidates is not None and merged_pair is not None:
                end_a, end_b = merged_pair
                if end_b - end_a in adjacent_deltas:
                    candidates.append(merged_pair)

    def _resolve_single_loop(self) -> None:
        """Resolve remaining traces by forbidding premature closed loops.

        At local quiescence every unresolved tile has at most one required
        connection, so known-pipe chains pair up unresolved endpoints cleanly.
        While more than two damaged tiles remain, an edge directly linking two
        adjacent endpoints of the same open chain would close an isolated loop
        and can be removed permanently from ``available``.
        """
        stride = self.stride
        grid = self.grid
        required = self.required
        available = self.available
        pending = self.pending
        is_shape = IS_SHAPE

        step_by_dir = {
            UP: (-stride, DOWN),
            RIGHT: (1, LEFT),
            DOWN: (stride, UP),
            LEFT: (-1, RIGHT),
        }
        dir_by_delta = {
            -stride: (UP, DOWN),
            1: (RIGHT, LEFT),
            stride: (DOWN, UP),
            -1: (LEFT, RIGHT),
        }

        partner = list(range(len(grid)))
        candidates: list[tuple[int, int]] = []
        unresolved = [idx for idx in self.damaged if grid[idx] == DAMAGED]

        # Trace each open chain once to pair its two damaged endpoints.
        for idx in unresolved:
            if partner[idx] != idx or not required[idx]:
                continue
            direction = required[idx]
            cur = idx
            while True:
                delta, incoming = step_by_dir[direction]
                cur += delta
                tile = grid[cur]
                if tile == DAMAGED:
                    break
                direction = tile ^ incoming
            partner[idx] = cur
            partner[cur] = idx
            if cur - idx in dir_by_delta:
                candidates.append((idx, cur))

        while self.remaining > 2 and candidates:
            batch = candidates
            candidates = []
            for end_a, end_b in batch:
                if (
                    grid[end_a] != DAMAGED
                    or grid[end_b] != DAMAGED
                    or partner[end_a] != end_b
                    or partner[end_b] != end_a
                ):
                    continue
                direction, opposite = dir_by_delta[end_b - end_a]
                if available[end_a] & direction:
                    avail_a = available[end_a] & ~direction
                    avail_b = available[end_b] & ~opposite
                    available[end_a] = avail_a
                    available[end_b] = avail_b
                    if is_shape[avail_a]:
                        pending.append(end_a)
                    if is_shape[avail_b]:
                        pending.append(end_b)
            if not pending:
                break
            self._propagate(partner, candidates)

        if self.remaining:
            raise ValueError("Cannot deduce a single loop")

    def repair(self, *, single_loop: bool = False) -> None:
        """Deduce damaged traces using local and optional single-loop rules.

        Args:
            single_loop: When True, also forbid premature loops until every
                damaged trace is resolved into one closed circuit.

        Raises:
            ValueError: If ``single_loop`` is True and not all damaged traces
                can be deduced.
        """
        self._propagate()
        if single_loop and self.remaining:
            self._resolve_single_loop()

    def print_time(self) -> int:
        """Return total print time in microseconds for all known traces."""
        grid = self.grid
        stride = self.stride
        width = self.width
        weights = PRINT_WEIGHTS
        total = 0
        # Row index is 1-based due to top padding, matching 1 + zero-based row.
        for row in range(1, self.height + 1):
            start = row * stride + 1
            position_factor = row
            for tile in grid[start : start + width]:
                total += weights[tile] * position_factor
                position_factor += 1000
        return total


def part_one(text: str) -> int:
    """Return the print time in microseconds for all known and deduced traces.

    Args:
        text: Puzzle input describing the mainboard grid.

    Returns:
        Total print time in microseconds for undamaged and locally deduced
        traces.
    """
    board = _Mainboard(text)
    board.repair()
    return board.print_time()


def part_two(text: str) -> int:
    """Return the print time in microseconds for the single closed loop.

    Args:
        text: Puzzle input describing the mainboard grid.

    Returns:
        Total print time in microseconds for the fully repaired single-loop
        mainboard.
    """
    board = _Mainboard(text)
    board.repair(single_loop=True)
    return board.print_time()


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input.txt")
    if not input_path.exists():
        input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text()
    print(part_one(text))
    print(part_two(text))
