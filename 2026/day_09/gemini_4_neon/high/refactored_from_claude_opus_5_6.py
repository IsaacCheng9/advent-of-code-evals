"""Advent of Code 2026 Day 9: Peaceful Parlor."""

from pathlib import Path

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
DIRECTIONS = (UP, RIGHT, DOWN, LEFT)
OPPOSITE = {UP: DOWN, RIGHT: LEFT, DOWN: UP, LEFT: RIGHT}

SHAPES = {
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}
PRINT_TIMES = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}
PRINT_TIME_BY_MASK = {SHAPES[tile]: time for tile, time in PRINT_TIMES.items()}


class Circuit:
    """Solve mainboard trace constraints on a padded flat grid.

    Pad the grid with a one-tile border of obstructions so every interior tile
    has four valid neighbour offsets. Represent each tile's incident edges
    with two 4-bit direction masks: ``_on`` for confirmed connections and
    ``_possible`` for connections not yet ruled out. When ``single_loop`` is
    True, track path endpoints in ``_other_end`` to forbid closing any loop
    smaller than the full set of trace tiles.
    """

    def __init__(self, grid: list[str], *, single_loop: bool = True) -> None:
        """Build the board and propagate all initially forced trace links.

        Args:
            grid: Rows of the mainboard sketch.
            single_loop: Whether all traces must form a single closed loop.

        Raises:
            ValueError: If the grid contains an unknown tile or contradicts
                degree-2 (and, when enabled, single-loop) constraints.
        """
        self.rows = len(grid)
        self.cols = len(grid[0]) if grid else 0
        self._width = self.cols + 2
        self._single_loop = single_loop

        size = (self.rows + 2) * self._width
        self._on = [0] * size
        self._possible = [0] * size
        self._tiles: list[int] = []
        self._other_end = list(range(size)) if single_loop else []
        self._connected_count = 0
        self._history: list[tuple[int, int, int, int]] | None = None

        self._delta = {
            UP: -self._width,
            RIGHT: 1,
            DOWN: self._width,
            LEFT: -1,
        }
        self._dir_by_delta = {
            offset: direction for direction, offset in self._delta.items()
        }

        clues: list[tuple[int, int]] = []
        for r, row in enumerate(grid, start=1):
            row_start = r * self._width + 1
            for c, tile in enumerate(row):
                if tile == "#":
                    continue
                idx = row_start + c
                self._possible[idx] = 15
                self._tiles.append(idx)
                shape = SHAPES.get(tile)
                if shape is not None:
                    clues.append((idx, shape))
                elif tile != ".":
                    raise ValueError(f"Unknown tile: {tile!r}")

        # Mask out directions facing obstructions or the outer border.
        possible = self._possible
        width = self._width
        for idx in self._tiles:
            mask = 0
            if possible[idx - width]:
                mask |= UP
            if possible[idx + 1]:
                mask |= RIGHT
            if possible[idx + width]:
                mask |= DOWN
            if possible[idx - 1]:
                mask |= LEFT
            possible[idx] = mask

        pending: list[tuple[int, int, bool]] = []
        for idx, shape in clues:
            for direction in DIRECTIONS:
                pending.append((idx, direction, bool(shape & direction)))
        for idx in self._tiles:
            poss = possible[idx]
            count = poss.bit_count()
            if count < 2:
                raise ValueError("Board has a tile with fewer than two links")
            if count == 2:
                for direction in DIRECTIONS:
                    if poss & direction:
                        pending.append((idx, direction, True))

        if not self._decide(pending):
            raise ValueError("Board has no valid trace assignment")

    def _decide(self, pending: list[tuple[int, int, bool]]) -> bool:
        """Apply link decisions and propagate all forced consequences.

        Args:
            pending: Stack of (tile_index, direction, connected) decisions.

        Returns:
            Whether the board remains free of contradictions.
        """
        on = self._on
        possible = self._possible
        delta = self._delta
        dir_by_delta = self._dir_by_delta
        other_end = self._other_end
        single_loop = self._single_loop
        tile_count = len(self._tiles)
        history = self._history

        while pending:
            u, direction, connected = pending.pop()
            if connected:
                if on[u] & direction:
                    continue
                if not (possible[u] & direction):
                    return False
                v = u + delta[direction]
                # Reject before mutating so endpoints stay at degree <= 1.
                if on[u].bit_count() == 2 or on[v].bit_count() == 2:
                    return False

                end_u = end_v = 0
                if single_loop:
                    end_u, end_v = other_end[u], other_end[v]
                    if end_u == v and self._connected_count + 1 != tile_count:
                        return False

                on[u] |= direction
                on[v] |= OPPOSITE[direction]
                self._connected_count += 1
                if history is not None:
                    history.append((u, direction, end_u, end_v))

                if single_loop and end_u != v:
                    other_end[end_u] = end_v
                    other_end[end_v] = end_u
                    # Block the closing link between path ends until last step.
                    if self._connected_count < tile_count - 1:
                        adj = dir_by_delta.get(end_v - end_u)
                        if adj and (possible[end_u] & adj) and not (on[end_u] & adj):
                            pending.append((end_u, adj, False))
            else:
                if not (possible[u] & direction):
                    continue
                if on[u] & direction:
                    return False
                v = u + delta[direction]
                possible[u] ^= direction
                possible[v] ^= OPPOSITE[direction]
                if history is not None:
                    history.append((u, direction, 0, 0))

            for node in (u, v):
                on_n = on[node]
                poss_n = possible[node]
                if on_n == poss_n:
                    continue
                poss_count = poss_n.bit_count()
                if poss_count < 2:
                    return False
                if on_n.bit_count() == 2:
                    force = False
                elif poss_count == 2:
                    force = True
                else:
                    continue
                undecided = poss_n ^ on_n
                for d in DIRECTIONS:
                    if undecided & d:
                        pending.append((node, d, force))

        return True

    def _undo(self, checkpoint: int) -> None:
        """Revert recorded decisions back to the given history length."""
        history = self._history
        if history is None:
            return
        on = self._on
        possible = self._possible
        delta = self._delta
        other_end = self._other_end
        single_loop = self._single_loop

        while len(history) > checkpoint:
            u, direction, end_u, end_v = history.pop()
            v = u + delta[direction]
            opp = OPPOSITE[direction]
            if on[u] & direction:
                on[u] ^= direction
                on[v] ^= opp
                self._connected_count -= 1
                if single_loop:
                    other_end[end_u] = u
                    other_end[end_v] = v
            else:
                possible[u] |= direction
                possible[v] |= opp

    def _undecided_links(self) -> list[tuple[int, int]]:
        """Return each undecided link once using RIGHT and DOWN directions."""
        on = self._on
        possible = self._possible
        return [
            (tile, direction)
            for tile in self._tiles
            for direction in (RIGHT, DOWN)
            if (possible[tile] & direction) and not (on[tile] & direction)
        ]

    def _probe(self) -> bool:
        """Eliminate link states that lead to immediate contradictions.

        Returns:
            Whether the board remains free of contradictions.
        """
        history = self._history
        if history is None:
            return True

        while True:
            progress = False
            for tile, direction in self._undecided_links():
                if (self._on[tile] & direction) or not (
                    self._possible[tile] & direction
                ):
                    continue
                for guess in (True, False):
                    checkpoint = len(history)
                    valid = self._decide([(tile, direction, guess)])
                    self._undo(checkpoint)
                    if not valid:
                        if not self._decide([(tile, direction, not guess)]):
                            return False
                        progress = True
                        break
            if not progress:
                return True

    def _search(self) -> bool:
        """Search for a complete circuit using probing and backtracking.

        Returns:
            Whether a valid single loop through every tile was found.
        """
        if not self._probe():
            return False
        undecided = self._undecided_links()
        if not undecided:
            return True

        # Branch on a link from a tile with the fewest undecided edges.
        tile, direction = min(
            undecided,
            key=lambda link: (self._possible[link[0]] ^ self._on[link[0]]).bit_count(),
        )
        assert self._history is not None
        checkpoint = len(self._history)
        for guess in (True, False):
            if self._decide([(tile, direction, guess)]) and self._search():
                return True
            self._undo(checkpoint)
        return False

    def solve(self) -> None:
        """Complete all remaining damaged traces into a single closed loop.

        Raises:
            ValueError: If the traces cannot form a single closed loop.
        """
        if not self._single_loop:
            raise ValueError("solve() requires single_loop=True")
        if self._connected_count == len(self._tiles):
            return
        self._history = []
        if not self._search():
            raise ValueError("The traces cannot form a single loop")

    def total_print_time(self) -> int:
        """Sum the print times of all tiles with uniquely determined shapes."""
        on = self._on
        width = self._width
        total = 0
        for r in range(self.rows):
            row_start = (r + 1) * width + 1
            row_factor = 1 + r
            for c in range(self.cols):
                base_time = PRINT_TIME_BY_MASK.get(on[row_start + c], 0)
                if base_time:
                    total += base_time * (row_factor + 1000 * c)
        return total


def part_one(text: str) -> int:
    """Return the print time after deducing as many traces as possible."""
    return Circuit(text.split(), single_loop=False).total_print_time()


def part_two(text: str) -> int:
    """Return the print time of the board repaired into a single loop."""
    circuit = Circuit(text.split(), single_loop=True)
    circuit.solve()
    return circuit.total_print_time()


if __name__ == "__main__":
    puzzle_input = Path(__file__).resolve().with_name("input.txt").read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
