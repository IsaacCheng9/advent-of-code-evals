"""Advent of Code 2026 Day 9: Peaceful Parlor."""

import copy
import sys
from pathlib import Path

# A shape is the bitmask of the sides its trace connects to.
UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
SHAPES = {
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}
BASE_PRINT_TIME = {
    UP | DOWN: 2,
    LEFT | RIGHT: 3,
    DOWN | RIGHT: 5,
    DOWN | LEFT: 7,
    UP | RIGHT: 11,
    UP | LEFT: 13,
}
UNKNOWN, ON, OFF = 0, 1, -1


class Board:
    """Track which edges between neighbouring tiles carry a trace.

    The grid is padded with obstructions and flattened, so tile `i` has
    neighbours at fixed offsets. Tile `i` owns edge `2 * i` (to its right)
    and edge `2 * i + 1` (below it), so its four edges also sit at fixed
    offsets from `2 * i`. Edges touching an obstruction start OFF and the
    rest start UNKNOWN until the given traces and deductions settle them.
    `shape[i]` holds the sides of tile `i` whose edges are ON.

    To keep the ON edges a single loop, each path of ON edges stores its
    far end and tile count at both of its endpoints.
    """

    def __init__(self, text: str) -> None:
        rows = text.split()
        width = len(rows[0]) + 2
        border = "#" * width
        grid = border + "".join(f"#{row}#" for row in rows) + border
        self.width = width
        self.open = [i for i, ch in enumerate(grid) if ch != "#"]
        # Side and edge id offset from `2 * i` for each neighbour step.
        self.sides = {
            -width: (UP, 1 - 2 * width),
            1: (RIGHT, 0),
            width: (DOWN, 1),
            -1: (LEFT, -2),
        }
        self.edge_offsets = tuple(offset for _, offset in self.sides.values())
        self.edges = [OFF] * (2 * len(grid))
        for i in self.open:
            if grid[i + 1] != "#":
                self.edges[2 * i] = UNKNOWN
            if grid[i + width] != "#":
                self.edges[2 * i + 1] = UNKNOWN
        self.shape = [0] * len(grid)
        self.end = list(range(len(grid)))
        self.length = [1] * len(grid)
        self.closed = False
        self.queue: list[int] = []
        for i in self.open:
            if trace := SHAPES.get(grid[i]):
                for side, offset in self.sides.values():
                    state = ON if trace & side else OFF
                    if not self.assign(2 * i + offset, state):
                        raise ValueError(f"Inconsistent trace at tile {i}")
        # Check every tile once rather than each tile the traces touched.
        self.queue = self.open.copy()

    def copy(self) -> Board:
        """Return an independent copy for exploring a guess."""
        clone = copy.copy(self)
        clone.edges = self.edges.copy()
        clone.shape = self.shape.copy()
        clone.end = self.end.copy()
        clone.length = self.length.copy()
        clone.queue = self.queue.copy()
        return clone

    def unknown_edges(self, tile: int) -> list[int]:
        """Return the ids of the tile's edges that are still UNKNOWN."""
        base = 2 * tile
        return [base + o for o in self.edge_offsets if not self.edges[base + o]]

    def assign(self, edge: int, state: int) -> bool:
        """Set an edge ON or OFF, returning False on a contradiction.

        Turning an edge ON joins the paths at its two tiles. If those tiles
        are already the two ends of one path, the edge closes a loop, which
        is only allowed once the loop passes through every open tile.
        """
        current = self.edges[edge]
        if current:
            return current == state
        self.edges[edge] = state
        a = edge >> 1
        if edge & 1:
            b, side_a, side_b = a + self.width, DOWN, UP
        else:
            b, side_a, side_b = a + 1, RIGHT, LEFT
        self.queue += (a, b)
        if state == OFF:
            return True
        shape = self.shape
        if shape[a].bit_count() == 2 or shape[b].bit_count() == 2:
            return False
        shape[a] |= side_a
        shape[b] |= side_b
        end_a, end_b = self.end[a], self.end[b]
        if end_a == b:
            self.closed = self.length[a] == len(self.open)
            return self.closed
        self.end[end_a], self.end[end_b] = end_b, end_a
        joined = self.length[a] + self.length[b]
        self.length[end_a] = self.length[end_b] = joined
        self.queue += (end_a, end_b)
        return True

    def propagate(self, *, single_loop: bool) -> bool:
        """Apply forced deductions until none remain.

        Every open tile needs exactly two ON edges: once it has two, its
        other edges are OFF, and once only two can still be ON, both are.
        With `single_loop`, an edge joining a path's two ends is also OFF
        unless that path already covers every open tile.

        Args:
            single_loop: Whether to forbid loops that miss some tiles.

        Returns:
            False if the board turned out to be contradictory.
        """
        edges, shape, queue = self.edges, self.shape, self.queue
        offsets = self.edge_offsets
        while queue:
            tile = queue.pop()
            base = 2 * tile
            # Inline `unknown_edges` since this loop dominates the runtime.
            unknown = [base + o for o in offsets if not edges[base + o]]
            needed = 2 - shape[tile].bit_count()
            if needed > len(unknown):
                return False
            if not unknown:
                continue
            if needed == 0 or needed == len(unknown):
                state = ON if needed else OFF
                for edge in unknown:
                    if not self.assign(edge, state):
                        return False
            elif single_loop and needed == 1:
                if self.length[tile] == len(self.open):
                    continue
                other_end = self.end[tile]
                if step := self.sides.get(other_end - tile):
                    closing = base + step[1]
                    if closing in unknown:
                        self.assign(closing, OFF)
        return True

    def print_time(self) -> int:
        """Sum the print time of every tile whose shape is settled."""
        total = 0
        for tile in self.open:
            if base_time := BASE_PRINT_TIME.get(self.shape[tile]):
                # Padding shifts both coordinates by one, so the factor
                # 1 + row + 1000 * col is row + 1000 * (col - 1) here.
                row, col = divmod(tile, self.width)
                total += base_time * (row + 1000 * (col - 1))
        return total


def complete_loop(board: Board) -> Board | None:
    """Complete the board into one loop through every open tile.

    Propagation alone settles the puzzle inputs. If it ever stalls, guess
    each UNKNOWN edge of the most constrained unfinished tile in turn: the
    tile needs at least one more ON edge, so this search is exhaustive.

    Args:
        board: Board to complete; it may be modified.

    Returns:
        The completed board, or None if no single loop exists.
    """
    if not board.propagate(single_loop=True):
        return None
    if board.closed:
        return board
    tile = min(
        (t for t in board.open if board.shape[t].bit_count() < 2),
        key=lambda t: len(board.unknown_edges(t)),
    )
    for edge in board.unknown_edges(tile):
        guess = board.copy()
        if guess.assign(edge, ON) and (solved := complete_loop(guess)):
            return solved
    return None


def part_one(text: str) -> int:
    """Sum the print times of the given and locally deducible traces."""
    board = Board(text)
    if not board.propagate(single_loop=False):
        raise ValueError("Board is contradictory")
    return board.print_time()


def part_two(text: str) -> int:
    """Sum the print times after repairing the board into one loop."""
    board = complete_loop(Board(text))
    if board is None:
        raise ValueError("No single loop covers the board")
    return board.print_time()


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
