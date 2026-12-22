"""Solve Advent of Code 2026 Day 9."""

from copy import copy
from pathlib import Path

UP, DOWN, LEFT, RIGHT = 1, 2, 4, 8
ALL = UP | DOWN | LEFT | RIGHT
# Map each tile to the edges it may use.
OPEN_EDGES = {
    "#": 0,
    ".": ALL,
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
    """Deduce which edges between adjacent tiles carry a trace.

    Each tile has a mask of edges known to be used and a mask of edges known
    to be blocked. Every trace uses exactly two edges, so two known edges of
    either kind settle the other two.
    """

    def __init__(self, raw_input: str, *, single_loop: bool) -> None:
        """Parse the sketch and block every edge that its tiles rule out.

        Args:
            raw_input: The sketch of the mainboard.
            single_loop: Whether all traces must form one closed loop.
        """
        rows = raw_input.split()
        # Store the grid as one string, with obstructions after each row and
        # beyond the top and bottom so that neighbours need no bounds checks.
        self.stride = len(rows[0]) + 1
        border = "#" * self.stride
        tiles = f"{border}{'#'.join(rows)}#{border}"
        self.neighbours = (
            (UP, -self.stride, DOWN),
            (DOWN, self.stride, UP),
            (LEFT, -1, RIGHT),
            (RIGHT, 1, LEFT),
        )
        self.traces = [i for i, char in enumerate(tiles) if char != "#"]
        self.used = [0] * len(tiles)
        self.blocked = [ALL] * len(tiles)
        open_edges = [OPEN_EDGES[char] for char in tiles]
        for tile in self.traces:
            # Keep an edge open only if the tiles on both sides allow it.
            shared = 0
            for bit, step, opposite in self.neighbours:
                if open_edges[tile + step] & opposite:
                    shared |= bit
            self.blocked[tile] = ALL ^ (open_edges[tile] & shared)
        self.pending = self.traces.copy()

        self.single_loop = single_loop
        # Map each end of a partial path to its other end.
        self.path_end = list(range(len(tiles)))
        self.unplaced = len(self.traces)  # A full loop has an edge per tile.

    def deduce(self) -> bool:
        """Settle edges until nothing more follows from the known ones.

        Returns:
            Whether the board is free of contradictions.
        """
        while self.pending:
            tile = self.pending.pop()
            used, blocked = self.used[tile], self.blocked[tile]
            unknown = ALL ^ used ^ blocked
            if blocked.bit_count() == 2:
                for bit, step, opposite in self.neighbours:
                    if unknown & bit and not self.connect(tile, bit, step, opposite):
                        return False
            elif used.bit_count() == 2:
                for bit, step, opposite in self.neighbours:
                    if unknown & bit:
                        self.block(tile, bit, step, opposite)
            elif used.bit_count() > 2 or blocked.bit_count() > 2:
                return False
        return True

    def block(self, tile: int, bit: int, step: int, opposite: int) -> None:
        """Mark the edge between a tile and its neighbour as blocked."""
        self.blocked[tile] |= bit
        self.blocked[tile + step] |= opposite
        self.pending += (tile, tile + step)

    def connect(self, tile: int, bit: int, step: int, opposite: int) -> bool:
        """Run a trace between a tile and its neighbour.

        Returns:
            Whether the connection is allowed.
        """
        # Joining paths may have blocked this edge since it was chosen.
        if self.blocked[tile] & bit:
            return False
        neighbour = tile + step
        self.used[tile] |= bit
        self.used[neighbour] |= opposite
        self.pending += (tile, neighbour)
        return not self.single_loop or self.join_paths(tile, neighbour)

    def join_paths(self, first: int, second: int) -> bool:
        """Merge the paths ending at two newly connected tiles.

        Returns:
            Whether the board has no loop that leaves out some traces.
        """
        self.unplaced -= 1
        start, end = self.path_end[first], self.path_end[second]
        if start == second:
            return self.unplaced == 0
        self.path_end[start], self.path_end[end] = end, start
        # Adjacent ends must stay apart unless linking them is the last step.
        if self.unplaced > 1:
            for bit, step, opposite in self.neighbours:
                if start + step == end and not self.used[start] & bit:
                    self.block(start, bit, step, opposite)
        return True

    def solve(self) -> Board | None:
        """Settle every edge, guessing only when deduction runs out.

        Returns:
            The completed board, or None if it cannot be completed.
        """
        if not self.deduce():
            return None
        for tile in self.traces:
            unknown = ALL ^ self.used[tile] ^ self.blocked[tile]
            if unknown:
                break
        else:
            return self
        edge = next(edge for edge in self.neighbours if unknown & edge[0])
        connected = self.fork()
        if connected.connect(tile, *edge) and (solution := connected.solve()):
            return solution
        self.block(tile, *edge)
        return self.solve()

    def fork(self) -> Board:
        """Copy the board so that a guess can be abandoned."""
        board = copy(self)
        board.used = self.used.copy()
        board.blocked = self.blocked.copy()
        board.pending = self.pending.copy()
        board.path_end = self.path_end.copy()
        return board

    def print_time(self) -> int:
        """Sum the print times of all traces whose shape is known."""
        total = 0
        for tile in self.traces:
            if self.used[tile].bit_count() == 2:
                # The border row above the board makes rows count from 1.
                row, column = divmod(tile, self.stride)
                total += PRINT_TIMES[self.used[tile]] * (row + 1000 * column)
        return total


def part_one(raw_input: str) -> int:
    """Return the print time of all known and deducible traces."""
    board = Board(raw_input, single_loop=False)
    if not board.deduce():
        raise ValueError("The sketch contradicts itself")
    return board.print_time()


def part_two(raw_input: str) -> int:
    """Return the print time of the board repaired as a single loop."""
    solution = Board(raw_input, single_loop=True).solve()
    if solution is None:
        raise ValueError("No single loop fits the sketch")
    return solution.print_time()


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
