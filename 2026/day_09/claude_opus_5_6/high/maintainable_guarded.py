"""Advent of Code 2026 Day 9: Peaceful Parlor."""

from collections.abc import Iterable
from copy import deepcopy
from pathlib import Path

type Tile = tuple[int, int]
# Two adjacent tiles, and whether a trace connects them.
type Decision = tuple[Tile, Tile, bool]

# Row and column offsets to each neighbouring tile.
UP, DOWN, LEFT, RIGHT = (-1, 0), (1, 0), (0, -1), (0, 1)
SHAPES = {
    "|": frozenset({UP, DOWN}),
    "-": frozenset({LEFT, RIGHT}),
    "F": frozenset({DOWN, RIGHT}),
    "7": frozenset({DOWN, LEFT}),
    "L": frozenset({UP, RIGHT}),
    "J": frozenset({UP, LEFT}),
}
PRINT_TIMES = {
    SHAPES["|"]: 2,
    SHAPES["-"]: 3,
    SHAPES["F"]: 5,
    SHAPES["7"]: 7,
    SHAPES["L"]: 11,
    SHAPES["J"]: 13,
}


class ContradictionError(Exception):
    """Signal that the traces cannot satisfy the rules of the mainboard."""


class Mainboard:
    """Deduce which adjacent tiles connect to each other.

    Every trace connects to exactly two of its neighbours, so deciding one link
    can force others. A link is True if connected, False if not, and None while
    undecided.
    """

    def __init__(self, text: str, *, single_loop: bool) -> None:
        """Build the board and make every deduction that follows from it.

        Args:
            text: Sketch of the damaged mainboard.
            single_loop: Whether all traces must form one closed loop.

        Raises:
            ContradictionError: If the sketch cannot be repaired.
        """
        traces = {
            (r, c): char
            for r, row in enumerate(text.split())
            for c, char in enumerate(row)
            if char != "#"
        }
        self.links: dict[Tile, dict[Tile, bool | None]] = {
            (r, c): {
                (r + dr, c + dc): None
                for dr, dc in (UP, DOWN, LEFT, RIGHT)
                if (r + dr, c + dc) in traces
            }
            for r, c in traces
        }
        self.single_loop = single_loop
        self.connection_count = 0
        # Map each end of a path of connected tiles to its other end. Entries
        # for tiles in the middle of a path are outdated and never read.
        self.other_end = {tile: tile for tile in traces}

        for (r, c), char in traces.items():
            if char == ".":
                # Obstructions and edges alone can force the shape of a tile.
                self.decide(self.forced_decisions((r, c)))
            else:
                self.decide(
                    ((r, c), (nr, nc), (nr - r, nc - c) in SHAPES[char])
                    for nr, nc in self.links[r, c]
                )

    def decide(self, decisions: Iterable[Decision]) -> None:
        """Apply decisions along with everything that they force.

        Raises:
            ContradictionError: If the decisions break a rule. The board is
                then only partially updated and should be discarded.
        """
        pending = list(decisions)
        while pending:
            a, b, connected = pending.pop()
            if self.links[a][b] == connected:
                continue
            if self.links[a][b] is not None:
                raise ContradictionError(f"Conflicting link from {a} to {b}")

            self.links[a][b] = self.links[b][a] = connected
            pending += self.forced_decisions(a)
            pending += self.forced_decisions(b)
            if connected and self.single_loop:
                pending += self.join_paths(a, b)

    def forced_decisions(self, tile: Tile) -> list[Decision]:
        """Find decisions forced by a tile needing exactly two connections."""
        states = list(self.links[tile].values())
        connected = states.count(True)
        available = connected + states.count(None)
        if connected > 2 or available < 2:
            raise ContradictionError(f"No valid shape for tile {tile}")
        if connected < 2 < available:
            return []
        return [
            (tile, neighbour, connected < 2)
            for neighbour, state in self.links[tile].items()
            if state is None
        ]

    def join_paths(self, a: Tile, b: Tile) -> list[Decision]:
        """Join the paths ending at two newly connected tiles.

        Returns:
            A decision to keep the ends of the joined path apart if connecting
            them would close a loop that misses some tiles.

        Raises:
            ContradictionError: If the connection itself closed such a loop.
        """
        start, end = self.other_end[a], self.other_end[b]
        self.connection_count += 1
        # A complete loop has as many connections as tiles.
        missing_count = len(self.links) - self.connection_count
        if start == b:
            if missing_count > 0:
                raise ContradictionError("Closed a loop that misses some tiles")
            return []

        self.other_end[start], self.other_end[end] = end, start
        ends_undecided = self.links[start].get(end, False) is None
        if ends_undecided and missing_count > 1:
            return [(start, end, False)]
        return []

    def print_time(self) -> int:
        """Sum the print times of all traces with a known shape."""
        total = 0
        for (r, c), neighbours in self.links.items():
            shape = frozenset(
                (nr - r, nc - c)
                for (nr, nc), connected in neighbours.items()
                if connected
            )
            # Tiles with fewer than two known connections have no known shape.
            total += PRINT_TIMES.get(shape, 0) * (1 + r + 1000 * c)
        return total


def complete(board: Mainboard) -> Mainboard:
    """Decide all remaining links, guessing where deduction is not enough.

    Raises:
        ContradictionError: If no choice of links satisfies the rules.
    """
    undecided = (
        (tile, neighbour)
        for tile, neighbours in board.links.items()
        for neighbour, state in neighbours.items()
        if state is None
    )
    link = next(undecided, None)
    if link is None:
        return board

    for guess in (True, False):
        attempt = deepcopy(board)
        try:
            attempt.decide([(*link, guess)])
            return complete(attempt)
        except ContradictionError:
            continue
    raise ContradictionError("The traces cannot form a single loop")


def part_one(text: str) -> int:
    """Return the print time after deducing as many traces as possible."""
    return Mainboard(text, single_loop=False).print_time()


def part_two(text: str) -> int:
    """Return the print time of the board repaired into a single loop."""
    return complete(Mainboard(text, single_loop=True)).print_time()


if __name__ == "__main__":
    puzzle_input = Path(__file__).with_name("input.txt").read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
