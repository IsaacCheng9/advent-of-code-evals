"""Advent of Code 2026 Day 9: Peaceful Parlor."""

from copy import copy
from pathlib import Path
from typing import Self

# Represent a tile's links to its neighbours as a bitmask of directions.
UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
ANY = UP | RIGHT | DOWN | LEFT
TILE_LINKS = {
    "#": 0,
    ".": ANY,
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


class Mainboard:
    """Deduce which neighbouring tiles link together.

    Store the board as a flat list with a border of obstructions, so that a
    neighbour is a fixed offset away and edges need no special case. Each tile
    has a mask of links that are still possible and a mask of links that are
    confirmed. A trace is known once exactly two links remain possible.
    """

    def __init__(self, text: str, single_loop: bool) -> None:
        """Parse the sketch and rule out links that a neighbour rejects.

        Args:
            text: Sketch of the damaged mainboard.
            single_loop: Whether all traces must form one closed loop.
        """
        rows = text.split()
        self.single_loop = single_loop
        self.width = width = len(rows[0]) + 2
        steps = (
            (UP, -width, DOWN),
            (RIGHT, 1, LEFT),
            (DOWN, width, UP),
            (LEFT, -1, RIGHT),
        )
        # Map each mask to the (direction, offset, opposite) of its links.
        self.steps = [
            [step for step in steps if step[0] & mask]
            for mask in range(ANY + 1)
        ]
        self.direction_by_offset = {offset: d for d, offset, _ in steps}

        border = "#" * width
        sketch = "".join([border, *(f"#{row}#" for row in rows), border])
        links = [TILE_LINKS[tile] for tile in sketch]
        self.tiles = [tile for tile, mask in enumerate(links) if mask]
        self.possible = [0] * len(links)
        for tile in self.tiles:
            for direction, offset, opposite in self.steps[links[tile]]:
                if links[tile + offset] & opposite:
                    self.possible[tile] |= direction
        self.confirmed = [0] * len(links)
        self.confirmed_count = 0
        # Map each end of a path to its other end. Entries for tiles in the
        # middle of a path are stale and never read.
        self.other_end = list(range(len(links)))
        # Queue the tiles whose links need checking.
        self.pending = self.tiles.copy()

    def branch(self) -> Self:
        """Return a copy that can be changed without affecting this board."""
        board = copy(self)
        board.possible = self.possible.copy()
        board.confirmed = self.confirmed.copy()
        board.other_end = self.other_end.copy()
        board.pending = self.pending.copy()
        return board

    def cut(self, tile: int, direction: int) -> None:
        """Rule out the link from a tile in a direction."""
        [(_, offset, opposite)] = self.steps[direction]
        neighbour = tile + offset
        self.possible[tile] &= ~direction
        self.possible[neighbour] &= ~opposite
        self.pending += (tile, neighbour)

    def join(self, tile: int, direction: int) -> None:
        """Confirm the link from a tile in a direction."""
        [(_, offset, opposite)] = self.steps[direction]
        neighbour = tile + offset
        self.confirmed[tile] |= direction
        self.confirmed[neighbour] |= opposite
        self.confirmed_count += 1
        self.pending += (tile, neighbour)
        if self.single_loop:
            self.merge_paths(tile, neighbour)

    def merge_paths(self, tile: int, neighbour: int) -> None:
        """Merge the paths ending at two tiles and stop them closing early."""
        start, end = self.other_end[tile], self.other_end[neighbour]
        self.other_end[start], self.other_end[end] = end, start
        # A loop through every tile has as many links as tiles, so only the
        # final link may join the two ends of a path.
        if self.confirmed_count < len(self.tiles) - 1:
            direction = self.direction_by_offset.get(end - start, 0)
            if direction & self.possible[start] & ~self.confirmed[start]:
                self.cut(start, direction)

    def deduce(self) -> bool:
        """Settle every link forced by tiles needing exactly two links.

        Returns:
            Whether the board is free of contradictions.
        """
        while self.pending:
            tile = self.pending.pop()
            possible, confirmed = self.possible[tile], self.confirmed[tile]
            if possible.bit_count() < 2 or confirmed.bit_count() > 2:
                return False
            if possible == confirmed:
                continue
            if confirmed.bit_count() == 2:
                settle = self.cut
            elif possible.bit_count() == 2:
                settle = self.join
            else:
                continue
            for direction, _, _ in self.steps[possible & ~confirmed]:
                settle(tile, direction)
        return True

    def total_print_time(self) -> int:
        """Sum the print times of all known traces."""
        total = 0
        for tile in self.tiles:
            row, column = divmod(tile, self.width)
            # The border shifts rows and columns by one, which already
            # accounts for the 1 that position factors start from.
            factor = row + 1000 * (column - 1)
            total += PRINT_TIMES.get(self.possible[tile], 0) * factor
        return total


def complete_loop(board: Mainboard) -> Mainboard | None:
    """Settle every link, guessing only when deduction gets stuck.

    Args:
        board: Mainboard whose traces must form a single loop.

    Returns:
        The repaired mainboard, or None if no single loop exists.
    """
    if not board.deduce():
        return None
    for tile in board.tiles:
        undecided = board.possible[tile] & ~board.confirmed[tile]
        if undecided:
            break
    else:
        return board

    direction = board.steps[undecided][0][0]
    for settle in (Mainboard.join, Mainboard.cut):
        guess = board.branch()
        settle(guess, tile, direction)
        if repaired := complete_loop(guess):
            return repaired
    return None


def part_one(text: str) -> int:
    """Return the print time after deducing as many traces as possible."""
    board = Mainboard(text, single_loop=False)
    if not board.deduce():
        raise ValueError("The sketch contradicts itself")
    return board.total_print_time()


def part_two(text: str) -> int:
    """Return the print time of the board repaired into a single loop."""
    board = complete_loop(Mainboard(text, single_loop=True))
    if board is None:
        raise ValueError("The traces cannot form a single loop")
    return board.total_print_time()


if __name__ == "__main__":
    puzzle_input = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = puzzle_input.read_text()
    print(part_one(puzzle_text))
    print(part_two(puzzle_text))
