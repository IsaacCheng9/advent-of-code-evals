"""Solve Advent of Code 2026 Day 9: Peaceful Parlor."""

from copy import copy
from pathlib import Path
from typing import Self

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
ALL_SIDES = UP | RIGHT | DOWN | LEFT

SHAPES = {
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}
PRINT_TIMES = {
    UP | DOWN: 2,
    LEFT | RIGHT: 3,
    DOWN | RIGHT: 5,
    DOWN | LEFT: 7,
    UP | RIGHT: 11,
    UP | LEFT: 13,
}


class Board:
    """Track which sides of each tile must or cannot carry a trace.

    Tiles live in a flat list with a border of obstructions above, below, and
    to the right. The right border of one row doubles as the left border of
    the next, so neighbour lookups on open tiles need no bounds checks.

    Attributes:
        width: Row stride of the flat grid, including the border column.
        directions: (side, opposite side, index offset) for each neighbour.
        linked: Bitmask per tile of sides that must carry a trace.
        blocked: Bitmask per tile of sides that cannot carry a trace.
        single_loop: Whether all traces must form one closed loop.
        other_end: Opposite end of the path, valid only at path endpoints.
        path_count: Number of separate paths, counting lone tiles as paths.
    """

    def __init__(self, text: str, *, single_loop: bool) -> None:
        """Parse the grid and block every side that faces an obstruction."""
        rows = text.split()
        self.width = len(rows[0]) + 1
        border = "#" * self.width
        self.tiles = "".join([border, *(f"{row}#" for row in rows), border])
        self.directions = (
            (UP, DOWN, -self.width),
            (RIGHT, LEFT, 1),
            (DOWN, UP, self.width),
            (LEFT, RIGHT, -1),
        )

        size = len(self.tiles)
        self.linked = [0] * size
        self.blocked = [0] * size
        self.single_loop = single_loop
        self.other_end = list(range(size))
        self.path_count = size - self.tiles.count("#")

        for tile, char in enumerate(self.tiles):
            if char == "#":
                self.blocked[tile] = ALL_SIDES
                for _, opposite, offset in self.directions:
                    if 0 <= tile + offset < size:
                        self.blocked[tile + offset] |= opposite

    def copy(self) -> Self:
        """Return a copy that can be changed independently of this board."""
        clone = copy(self)
        clone.linked = self.linked.copy()
        clone.blocked = self.blocked.copy()
        clone.other_end = self.other_end.copy()
        return clone

    def deduce(self) -> bool:
        """Place the undamaged traces and everything they force.

        Returns:
            False if the board is contradictory, True otherwise.
        """
        pending = [
            (tile, SHAPES[char])
            for tile, char in enumerate(self.tiles)
            if char in SHAPES
        ]
        pending += [
            (tile, ALL_SIDES ^ blocked)
            for tile, blocked in enumerate(self.blocked)
            if blocked.bit_count() == 2
        ]
        return self.place(pending)

    def place(self, pending: list[tuple[int, int]]) -> bool:
        """Place traces, then any further traces that they force.

        A tile's shape is forced once two of its sides are linked or two are
        blocked. Placing a tile only updates neighbours across sides that were
        still unknown, so each pair of neighbours is processed once.

        Args:
            pending: Stack of (tile, shape) placements, consumed in place.

        Returns:
            False if the placements are contradictory, True otherwise.
        """
        linked, blocked = self.linked, self.blocked

        while pending:
            tile, shape = pending.pop()
            if linked[tile] & ~shape or blocked[tile] & shape:
                return False
            unknown = ALL_SIDES ^ linked[tile] ^ blocked[tile]
            if not unknown:
                continue
            linked[tile] = shape
            blocked[tile] = ALL_SIDES ^ shape

            for side, opposite, offset in self.directions:
                if not unknown & side:
                    continue
                neighbour = tile + offset
                if not shape & side:
                    self._block(neighbour, opposite, pending)
                    continue
                linked[neighbour] |= opposite
                if linked[neighbour].bit_count() == 2:
                    pending.append((neighbour, linked[neighbour]))
                if self.single_loop and not self._join(
                    tile, neighbour, pending
                ):
                    return False
        return True

    def _block(
        self, tile: int, side: int, pending: list[tuple[int, int]]
    ) -> None:
        """Block one side of a tile, queueing its shape if now forced."""
        self.blocked[tile] |= side
        if self.blocked[tile].bit_count() == 2:
            pending.append((tile, ALL_SIDES ^ self.blocked[tile]))

    def _join(
        self, tile: int, neighbour: int, pending: list[tuple[int, int]]
    ) -> bool:
        """Merge the paths ending at two newly linked tiles.

        If the merged path's ends are adjacent, block the link between them
        while other paths remain, as it would close a loop too early.

        Returns:
            False if the link itself closes a loop too early, True otherwise.
        """
        start, end = self.other_end[tile], self.other_end[neighbour]
        if start == neighbour:
            return self.path_count == 1

        self.other_end[start], self.other_end[end] = end, start
        self.path_count -= 1
        if self.path_count > 1:
            known = self.linked[start] | self.blocked[start]
            for side, opposite, offset in self.directions:
                if start + offset == end and not known & side:
                    self._block(start, side, pending)
                    self._block(end, opposite, pending)
        return True

    def solve(self) -> Self | None:
        """Search for a complete board, starting from the current deductions.

        Returns:
            The completed board, or None if there is no solution.
        """
        damaged = [
            tile
            for tile, linked in enumerate(self.linked)
            if linked.bit_count() < 2 and self.tiles[tile] != "#"
        ]
        if not damaged:
            return self

        # Branch on a tile with the most known sides to minimise the number of
        # viable shapes.
        tile = max(
            damaged,
            key=lambda i: (self.linked[i] | self.blocked[i]).bit_count(),
        )
        for shape in SHAPES.values():
            # Place the shape even if it clashes, as place() rejects it.
            board = self.copy()
            if board.place([(tile, shape)]) and (solved := board.solve()):
                return solved
        return None

    def print_time(self) -> int:
        """Return the total print time of every trace with a known shape."""
        total = 0
        for tile, shape in enumerate(self.linked):
            if shape in PRINT_TIMES:
                # The top border row makes row numbers start at 1.
                row, col = divmod(tile, self.width)
                total += PRINT_TIMES[shape] * (row + 1000 * col)
        return total


def part_one(text: str) -> int:
    """Return the print time of all traces that can be deduced locally."""
    board = Board(text, single_loop=False)
    board.deduce()
    return board.print_time()


def part_two(text: str) -> int:
    """Return the print time of the board repaired into a single loop.

    Raises:
        ValueError: If the traces cannot form a single closed loop.
    """
    board = Board(text, single_loop=True)
    solved = board.solve() if board.deduce() else None
    if solved is None:
        raise ValueError("No single-loop solution exists.")
    return solved.print_time()


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
