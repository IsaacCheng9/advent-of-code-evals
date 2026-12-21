"""Advent of Code 2026 Day 9: Peaceful Parlor."""

from copy import copy
from pathlib import Path
from typing import Self

UP, DOWN, LEFT, RIGHT = 1, 2, 4, 8
OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}

# Map each tile to a bitmask of the directions in which it may connect.
CONNECTIONS = {
    "#": 0,
    ".": UP | DOWN | LEFT | RIGHT,
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}
PRINT_TIMES = {
    CONNECTIONS[shape]: time
    for shape, time in {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}.items()
}


def lowest_bit(directions: int) -> int:
    """Pick a single direction out of a non-empty bitmask."""
    return directions & -directions


class Mainboard:
    """The links between neighbouring traces, as far as they are known.

    Each position holds two direction bitmasks: `linked` for its known links
    and `undecided` for those that are still possible. Every trace must end up
    with exactly two links, which is enough to deduce many of them.
    """

    def __init__(self, text: str, *, single_loop: bool) -> None:
        """Find the possible links of an undeduced board.

        Args:
            text: Sketch of the mainboard.
            single_loop: Whether all traces must form one closed loop.
        """
        rows = text.split()
        # Flatten the board, with obstructions padding the right and bottom.
        # Steps off the top or left also land there, as they either reach the
        # end of the previous row or wrap around through a negative index.
        self.stride = len(rows[0]) + 1
        tiles = "#".join(rows) + "#" * (self.stride + 1)
        self.steps = {UP: -self.stride, DOWN: self.stride, LEFT: -1, RIGHT: 1}
        self.directions = {step: direction for direction, step in self.steps.items()}

        self.linked = [0] * len(tiles)
        self.undecided = [
            sum(
                direction
                for direction, step in self.steps.items()
                if CONNECTIONS[tile] & direction
                and CONNECTIONS[tiles[position + step]] & OPPOSITE[direction]
            )
            for position, tile in enumerate(tiles)
        ]
        # Hold the traces whose links have changed since they were last checked.
        self.unchecked = [
            position for position, tile in enumerate(tiles) if tile != "#"
        ]

        self.single_loop = single_loop
        self.missing_links = len(self.unchecked)
        # Map each end of a linked path to its other end. A lone trace is both
        # ends of its own path, and entries inside a path are never read.
        self.path_ends = list(range(len(tiles)))

    def copy(self) -> Self:
        """Return an independent copy to try out a guess on."""
        board = copy(self)
        board.linked = self.linked.copy()
        board.undecided = self.undecided.copy()
        board.unchecked = self.unchecked.copy()
        board.path_ends = self.path_ends.copy()
        return board

    def deduce(self) -> bool:
        """Decide every link that follows from the ones already decided.

        Returns:
            Whether every trace can still have exactly two links.
        """
        while self.unchecked:
            position = self.unchecked.pop()
            undecided = self.undecided[position]
            link_count = self.linked[position].bit_count()
            max_link_count = link_count + undecided.bit_count()
            if not link_count <= 2 <= max_link_count:
                return False
            if undecided and (link_count == 2 or max_link_count == 2):
                # Decide one link at a time, as it may rule out the others.
                self.decide(position, lowest_bit(undecided), link_count < 2)
        return True

    def decide(self, position: int, direction: int, is_linked: bool) -> None:
        """Settle whether a trace connects to its neighbour in a direction."""
        neighbour = position + self.steps[direction]
        self.undecided[position] ^= direction
        self.undecided[neighbour] ^= OPPOSITE[direction]
        self.unchecked += (position, neighbour)
        if is_linked:
            self.linked[position] |= direction
            self.linked[neighbour] |= OPPOSITE[direction]
            if self.single_loop:
                self.join_paths(position, neighbour)

    def join_paths(self, position: int, neighbour: int) -> None:
        """Join the paths of two linked traces, keeping the result open."""
        start, end = self.path_ends[position], self.path_ends[neighbour]
        self.path_ends[start], self.path_ends[end] = end, start
        self.missing_links -= 1

        # Only the very last link may close the loop.
        closing_direction = self.directions.get(end - start, 0)
        if self.missing_links > 1 and self.undecided[start] & closing_direction:
            self.decide(start, closing_direction, is_linked=False)

    def print_time(self) -> int:
        """Return the total print time of all traces with a known shape."""
        total = 0
        for position, links in enumerate(self.linked):
            row, col = divmod(position, self.stride)
            total += PRINT_TIMES.get(links, 0) * (1 + row + 1000 * col)
        return total


def repair(board: Mainboard) -> Mainboard | None:
    """Decide every link of a board, guessing where deduction gets stuck.

    Args:
        board: Board to repair, which is modified in the process.

    Returns:
        The repaired board, or None if there is no way to repair it.
    """
    if not board.deduce():
        return None
    stuck = next((p for p, links in enumerate(board.undecided) if links), None)
    if stuck is None:
        return board

    for is_linked in (True, False):
        attempt = board.copy()
        attempt.decide(stuck, lowest_bit(board.undecided[stuck]), is_linked)
        if repaired := repair(attempt):
            return repaired
    return None


def part_one(text: str) -> int:
    """Return the print time of all known and deducible traces."""
    board = Mainboard(text, single_loop=False)
    if not board.deduce():
        raise ValueError("The known traces contradict each other")
    return board.print_time()


def part_two(text: str) -> int:
    """Return the print time of the board repaired into a single loop."""
    board = repair(Mainboard(text, single_loop=True))
    if board is None:
        raise ValueError("No single loop visits every trace")
    return board.print_time()


if __name__ == "__main__":
    puzzle_input = Path(__file__).parents[2] / "input.txt"
    puzzle_text = puzzle_input.read_text()
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
