"""Advent of Code 2026 Day 9: Peaceful Parlor."""

from copy import copy
from pathlib import Path
from typing import Self

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
SHAPES = {
    "#": 0,
    ".": UP | RIGHT | DOWN | LEFT,
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}
PRINT_TIMES = {
    SHAPES["|"]: 2,
    SHAPES["-"]: 3,
    SHAPES["F"]: 5,
    SHAPES["7"]: 7,
    SHAPES["L"]: 11,
    SHAPES["J"]: 13,
}


class Board:
    """Track possible and confirmed connections as direction masks per tile."""

    def __init__(self, text: str, *, single_loop: bool) -> None:
        """Keep only directions allowed by both tiles of each adjacent pair."""
        rows = text.split()
        stride = self.stride = len(rows[0]) + 2
        self.directions = {
            -stride: (UP, DOWN),
            1: (RIGHT, LEFT),
            stride: (DOWN, UP),
            -1: (LEFT, RIGHT),
        }

        # Pad the grid with obstructions so each neighbour is a fixed offset.
        border = "#" * stride
        grid = border + "".join(f"#{row}#" for row in rows) + border
        self.tiles = [i for i, tile in enumerate(grid) if tile != "#"]
        self.possible = [SHAPES[tile] for tile in grid]
        self.connected = [0] * len(grid)
        self.pending: list[int] = []
        for i in self.tiles:
            for offset, (direction, reverse) in self.directions.items():
                if not self.possible[i + offset] & reverse:
                    self.possible[i] &= ~direction
            if self.possible[i].bit_count() <= 2:
                self.pending.append(i)

        # Start with one path per tile. A complete loop has one edge per tile.
        self.other_end = list(range(len(grid))) if single_loop else None
        self.edges_left = len(self.tiles)

    def _exclude(self, a: int, b: int) -> None:
        """Remove a possible edge and recheck both endpoints."""
        forward, reverse = self.directions[b - a]
        self.possible[a] &= ~forward
        self.possible[b] &= ~reverse
        self.pending.extend((a, b))

    def _connect(self, a: int, b: int) -> bool:
        """Confirm an edge and reject any premature loop in part two."""
        if self.connected[b].bit_count() == 2:
            return False
        forward, reverse = self.directions[b - a]
        self.connected[a] |= forward
        self.connected[b] |= reverse
        self.pending.extend((a, b))
        self.edges_left -= 1

        ends = self.other_end
        if ends is None:
            return True
        if ends[a] == b:
            return self.edges_left == 0

        # Only the two outer ends of the joined path can still be extended.
        left, right = ends[a], ends[b]
        ends[left], ends[right] = right, left

        # Forbid closing the path until it spans the whole board.
        if self.edges_left > 1 and right - left in self.directions:
            direction, _ = self.directions[right - left]
            if self.possible[left] & ~self.connected[left] & direction:
                self._exclude(left, right)
        return True

    def _propagate(self) -> bool:
        """Apply the two-connection rule until stable or contradictory."""
        while self.pending:
            i = self.pending.pop()
            possible, connected = self.possible[i], self.connected[i]
            available = possible.bit_count()
            confirmed = connected.bit_count()
            if available < 2 or confirmed > 2:
                return False
            if possible == connected or confirmed < 2 < available:
                continue

            # Take the last available edges or reject the surplus ones.
            undecided = possible ^ connected
            for offset, (direction, _) in self.directions.items():
                if not undecided & direction:
                    continue
                if confirmed == 2:
                    self._exclude(i, i + offset)
                elif not self._connect(i, i + offset):
                    return False
        return True

    def solve(self) -> Self | None:
        """Deduce local shapes and, for part two, finish the circuit.

        Returns:
            The repaired board, or None if the constraints are inconsistent.
        """
        if not self._propagate():
            return None
        if self.other_end is None or not self.edges_left:
            return self

        # Try one undecided edge both ways. Copy mutable state only at a fork.
        a = next(i for i in self.tiles if self.possible[i] != self.connected[i])
        undecided = self.possible[a] ^ self.connected[a]
        offset = next(d for d, (bit, _) in self.directions.items() if bit & undecided)
        b = a + offset
        branch = copy(self)
        branch.possible = self.possible.copy()
        branch.connected = self.connected.copy()
        branch.other_end = self.other_end.copy()
        branch.pending = []
        if branch._connect(a, b):
            solution = branch.solve()
            if solution is not None:
                return solution
        self._exclude(a, b)
        return self.solve()

    def print_time(self) -> int:
        """Sum position-weighted costs, ignoring incomplete traces."""
        total = 0
        for i in self.tiles:
            row, col = divmod(i, self.stride)
            # The padded grid already numbers rows and columns from one.
            factor = row + 1000 * (col - 1)
            total += PRINT_TIMES.get(self.connected[i], 0) * factor
        return total


def part_one(text: str) -> int:
    """Return the print time of all locally deducible traces."""
    board = Board(text, single_loop=False).solve()
    if board is None:
        raise ValueError("Inconsistent traces")
    return board.print_time()


def part_two(text: str) -> int:
    """Return the print time of the single circuit through every trace."""
    board = Board(text, single_loop=True).solve()
    if board is None:
        raise ValueError("The traces cannot form a single loop")
    return board.print_time()


if __name__ == "__main__":
    puzzle_input = Path(__file__).with_name("input.txt").read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
