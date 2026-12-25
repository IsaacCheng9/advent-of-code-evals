"""Solve Advent of Code 2026 Day 9: Peaceful Parlor."""

from copy import copy
from pathlib import Path

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
ALL = UP | RIGHT | DOWN | LEFT

TRACES = {
    "|": (UP | DOWN, 2),
    "-": (LEFT | RIGHT, 3),
    "F": (DOWN | RIGHT, 5),
    "7": (DOWN | LEFT, 7),
    "L": (UP | RIGHT, 11),
    "J": (UP | LEFT, 13),
}
COST = {mask: cost for mask, cost in TRACES.values()}

type Placement = tuple[int, int]


class _Board:
    """Propagate trace shapes on a padded grid.

    Two required directions fix a shape, as do two blocked directions.
    In single-loop mode, ends pairs the endpoints of each open path.
    Treat an isolated trace as a path from itself to itself.
    """

    def __init__(self, rows: list[str], single_loop: bool) -> None:
        # Pad the board so each direction is a constant index offset.
        stride = len(rows[0]) + 2
        border = "#" * stride
        grid = border + "".join(f"#{row}#" for row in rows) + border
        # Store each offset with its direction bit and the reverse bit.
        self.directions = (
            (-stride, UP, DOWN),
            (1, RIGHT, LEFT),
            (stride, DOWN, UP),
            (-1, LEFT, RIGHT),
        )
        self.adjacent = {step: (bit, back) for step, bit, back in self.directions}
        self.required = [0] * len(grid)
        self.blocked = [0] * len(grid)
        self.ends = list(range(len(grid))) if single_loop else []
        # A single circuit has exactly one edge per trace.
        self.edges_left = len(grid) - grid.count("#")
        self.pending: list[Placement] = []
        self.stride = stride

        # Mark blocked directions from the sparse obstructions and border.
        for cell, tile in enumerate(grid):
            if tile == "#":
                for step, _, back in self.directions:
                    neighbour = cell + step
                    if 0 <= neighbour < len(grid):
                        self.blocked[neighbour] |= back
            elif tile != ".":
                self.pending.append((cell, TRACES[tile][0]))

        for cell, blocked in enumerate(self.blocked):
            if blocked.bit_count() >= 2 and grid[cell] != "#":
                self.pending.append((cell, ALL ^ blocked))

    def _join(self, a: int, b: int) -> bool:
        """Join two paths and forbid closing a loop before the final edge."""
        ends = self.ends
        self.edges_left -= 1
        left, right = ends[a], ends[b]
        if left == b:
            return self.edges_left == 0

        # Update only the outer endpoints. Interior tiles need no more edges.
        ends[left], ends[right] = right, left

        # A two-tile path already uses the edge between its endpoints.
        # Longer paths may close only when one edge remains.
        if self.edges_left == 1 or (left == a and right == b):
            return True

        pair = self.adjacent.get(right - left)
        if pair is None:
            return True

        for cell, bit in zip((left, right), pair, strict=True):
            if self.required[cell] & bit:
                return False
            if not self.blocked[cell] & bit:
                self._block(cell, bit)
        return True

    def _block(self, cell: int, bit: int) -> None:
        self.blocked[cell] |= bit
        if self.blocked[cell].bit_count() == 2:
            self.pending.append((cell, ALL ^ self.blocked[cell]))

    def _require(self, cell: int, bit: int) -> None:
        self.required[cell] |= bit
        if self.required[cell].bit_count() == 2:
            self.pending.append((cell, self.required[cell]))

    def _propagate(self) -> bool:
        """Place forced shapes until no more follow or a conflict arises."""
        required, blocked = self.required, self.blocked
        while self.pending:
            cell, shape = self.pending.pop()
            if shape & blocked[cell] or required[cell] & ~shape or shape not in COST:
                return False

            # Send each edge decision once, from the first fixed endpoint.
            decided = required[cell] | blocked[cell]
            if decided == ALL:
                continue
            required[cell] = shape
            blocked[cell] = ALL ^ shape
            for step, bit, back in self.directions:
                if decided & bit:
                    continue
                neighbour = cell + step
                if shape & bit:
                    self._require(neighbour, back)
                    if self.ends and not self._join(cell, neighbour):
                        return False
                else:
                    self._block(neighbour, back)
        return True

    def _search(self) -> int | None:
        """Try extending the first open path, then excluding that edge."""
        # The first unresolved tile has known neighbours above and left.
        # One must connect and one must be blocked, or it would be forced.
        cell = next(i for i, mask in enumerate(self.required) if mask.bit_count() == 1)
        decided = self.required[cell] | self.blocked[cell]
        step, bit, back = next(d for d in self.directions if not decided & d[1])
        neighbour = cell + step

        # Copy only mutable search state. Reuse this board for the other case.
        branch = copy(self)
        branch.required = self.required.copy()
        branch.blocked = self.blocked.copy()
        branch.ends = self.ends.copy()
        branch.pending = []
        branch._require(cell, bit)
        branch._require(neighbour, back)
        if branch._join(cell, neighbour):
            result = branch.solve()
            if result is not None:
                return result

        self._block(cell, bit)
        self._block(neighbour, back)
        return self.solve()

    def solve(self) -> int | None:
        """Return the print time, or None if this branch is impossible."""
        if not self._propagate():
            return None
        if self.ends and self.edges_left:
            return self._search()

        total = 0
        for cell, mask in enumerate(self.required):
            if mask in COST:
                # The padding makes both coordinates one-based.
                row, col = divmod(cell, self.stride)
                total += COST[mask] * (row + 1000 * (col - 1))
        return total


def _solve(text: str, single_loop: bool) -> int:
    rows = text.split()
    if not rows:
        return 0
    result = _Board(rows, single_loop).solve()
    if result is None:
        raise ValueError("No valid repair exists.")
    return result


def part_one(text: str) -> int:
    """Sum the print times of the given and locally forced traces.

    Args:
        text: The damaged mainboard grid.

    Returns:
        The partial print time in microseconds.
    """
    return _solve(text, single_loop=False)


def part_two(text: str) -> int:
    """Repair all traces to form one closed circuit.

    Args:
        text: The damaged mainboard grid.

    Returns:
        The full print time in microseconds.

    Raises:
        ValueError: If no single circuit can cover every trace.
    """
    return _solve(text, single_loop=True)


if __name__ == "__main__":
    puzzle = Path(__file__).with_name("input.txt").read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")
