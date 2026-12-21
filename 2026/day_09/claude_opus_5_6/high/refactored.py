"""Advent of Code 2026 Day 9: Peaceful Parlor."""

from copy import deepcopy
from pathlib import Path

# A tile index, a direction from that tile, and whether the two tiles connect.
type Decision = tuple[int, int, bool]

# Give each direction its own bit so that a set of directions is an int.
UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
OPPOSITES = {UP: DOWN, RIGHT: LEFT, DOWN: UP, LEFT: RIGHT}
SHAPES = {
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


class ContradictionError(ValueError):
    """Signal that the traces cannot satisfy the rules of the board."""


class Mainboard:
    """Deduce which neighbouring tiles connect.

    Every trace connects to exactly two neighbours. Optionally, all traces must
    also form a single loop, so a loop may only close once it is complete.
    """

    def __init__(self, text: str, *, single_loop: bool) -> None:
        """Parse the board and make every deduction that follows from it.

        Args:
            text: Sketch of the mainboard.
            single_loop: Whether all traces must form a single loop.

        Raises:
            ContradictionError: If the sketch breaks the rules.
        """
        rows = text.split()
        # Store the board as a flat string. Obstructions above, below, and at
        # the end of each row mean that edges need no special case.
        self.width = len(rows[0]) + 1
        border = "#" * self.width
        tiles = border + "".join(f"{row}#" for row in rows) + border
        self.offsets = {UP: -self.width, RIGHT: 1, DOWN: self.width, LEFT: -1}
        self.single_loop = single_loop

        traces = [i for i, tile in enumerate(tiles) if tile != "#"]
        self.trace_count = len(traces)
        self.link_count = 0
        # Hold the directions in which each tile connects or still might.
        self.connected = [0] * len(tiles)
        self.undecided = [0] * len(tiles)
        for i in traces:
            self.undecided[i] = sum(
                direction
                for direction, offset in self.offsets.items()
                if tiles[i + offset] != "#"
            )
        # Map each end of a path to its other end. Entries for tiles in the
        # middle of a path are stale and never read.
        self.other_end = list(range(len(tiles)))

        decisions = [
            (i, direction, bool(SHAPES[tiles[i]] & direction))
            for i in traces
            if tiles[i] in SHAPES
            for direction in OPPOSITES
        ]
        for i in traces:
            decisions += self.forced_decisions(i)
        self.decide(decisions)

    def decide(self, decisions: list[Decision]) -> None:
        """Apply decisions along with everything that follows from them.

        Args:
            decisions: Decisions to apply, which this method consumes.

        Raises:
            ContradictionError: If the decisions break the rules.
        """
        while decisions:
            tile, direction, connects = decisions.pop()
            if not self.undecided[tile] & direction:
                if bool(self.connected[tile] & direction) != connects:
                    raise ContradictionError("Conflicting decisions")
                continue

            neighbour = tile + self.offsets[direction]
            opposite = OPPOSITES[direction]
            self.undecided[tile] ^= direction
            self.undecided[neighbour] ^= opposite
            if connects:
                self.connected[tile] |= direction
                self.connected[neighbour] |= opposite
                if self.single_loop:
                    decisions += self.join_paths(tile, neighbour)
            decisions += self.forced_decisions(tile)
            decisions += self.forced_decisions(neighbour)

    def forced_decisions(self, tile: int) -> list[Decision]:
        """Find what follows from a trace having exactly two connections."""
        undecided = self.undecided[tile]
        connected_count = self.connected[tile].bit_count()
        possible_count = connected_count + undecided.bit_count()
        if connected_count > 2 or possible_count < 2:
            raise ContradictionError("Trace without exactly two connections")
        if not undecided or connected_count < 2 < possible_count:
            return []
        # Either both connections are known, which rules out the rest, or
        # every remaining direction is needed.
        connects = connected_count < 2
        return [
            (tile, direction, connects)
            for direction in OPPOSITES
            if undecided & direction
        ]

    def join_paths(self, a: int, b: int) -> list[Decision]:
        """Join the paths ending at two newly connected tiles.

        Args:
            a: End of the first path.
            b: End of the second path, or the other end of the first.

        Returns:
            The decision that keeps the ends of the joined path apart, if they
            are neighbours and connecting them would close the loop too early.

        Raises:
            ContradictionError: If this closes a loop that misses some traces.
        """
        self.link_count += 1
        start, end = self.other_end[a], self.other_end[b]
        if start == b:
            if self.link_count < self.trace_count:
                raise ContradictionError("Loop without every trace")
            return []

        self.other_end[start], self.other_end[end] = end, start
        if self.link_count == self.trace_count - 1:
            return []
        return [
            (start, direction, False)
            for direction, offset in self.offsets.items()
            if start + offset == end and self.undecided[start] & direction
        ]

    def print_time(self) -> int:
        """Sum the print times of all traces with a known shape."""
        total = 0
        for i, shape in enumerate(self.connected):
            if shape in PRINT_TIMES:
                # The top border puts the first row of the board at row 1.
                row, column = divmod(i, self.width)
                total += PRINT_TIMES[shape] * (row + 1000 * column)
        return total


def repair(board: Mainboard) -> Mainboard:
    """Decide every remaining link, guessing where deduction gets stuck.

    Args:
        board: Board to repair, which is left unchanged.

    Returns:
        A board without undecided links.

    Raises:
        ContradictionError: If the board cannot be repaired.
    """
    tile = next((i for i, mask in enumerate(board.undecided) if mask), None)
    if tile is None:
        return board
    direction = next(d for d in OPPOSITES if board.undecided[tile] & d)
    for guess in (True, False):
        attempt = deepcopy(board)
        try:
            attempt.decide([(tile, direction, guess)])
            return repair(attempt)
        except ContradictionError:
            continue
    raise ContradictionError("No way to repair the board")


def part_one(text: str) -> int:
    """Return the print time after deducing as many traces as possible."""
    return Mainboard(text, single_loop=False).print_time()


def part_two(text: str) -> int:
    """Return the print time of the board repaired into a single loop."""
    return repair(Mainboard(text, single_loop=True)).print_time()


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
