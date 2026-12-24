"""Solve Advent of Code 2026 Day 9, Peaceful Parlor."""

from collections import deque
from pathlib import Path

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
DAMAGED = -1
TRACES = {
    "|": (UP | DOWN, 2),
    "-": (LEFT | RIGHT, 3),
    "F": (DOWN | RIGHT, 5),
    "7": (DOWN | LEFT, 7),
    "L": (UP | RIGHT, 11),
    "J": (UP | LEFT, 13),
}
MASKS = {tile: mask for tile, (mask, _) in TRACES.items()} | {"#": 0, ".": DAMAGED}
COSTS = {mask: cost for mask, cost in TRACES.values()}


def _repair(board: list[int], stride: int, *, single_loop: bool) -> None:
    """Propagate local deductions before checking for premature loops."""
    steps = (
        (-stride, UP, DOWN),
        (1, RIGHT, LEFT),
        (stride, DOWN, UP),
        (-1, LEFT, RIGHT),
    )
    exits = {direction: (offset, opposite) for offset, direction, opposite in steps}
    directions = {offset: direction for offset, direction, _ in steps}

    def trace_end(i: int, direction: int) -> int:
        """Follow a known path to the damaged tile at its other end."""
        while True:
            offset, incoming = exits[direction]
            i += offset
            if board[i] == DAMAGED:
                return i
            # Remove the incoming connection to find the only exit.
            direction = board[i] ^ incoming

    damaged = [i for i, mask in enumerate(board) if mask == DAMAGED]
    avoid_loops = False
    while damaged:
        pending = deque(damaged)
        while pending:
            i = pending.popleft()
            if board[i] != DAMAGED:
                continue

            required = available = 0
            for offset, direction, opposite in steps:
                neighbour = board[i + offset]
                if neighbour == DAMAGED:
                    available |= direction
                elif neighbour & opposite:
                    required |= direction

            # Use both required connections or the only two possible ones.
            shape = required if required.bit_count() == 2 else required | available
            if avoid_loops and required.bit_count() == 1 and available.bit_count() == 2:
                # Closing the path here would exclude the other candidate.
                end = trace_end(i, required)
                shape &= ~directions.get(end - i, 0)

            if shape.bit_count() == 2:
                board[i] = shape
                for offset, direction, _ in steps:
                    if available & direction:
                        pending.append(i + offset)

        if not single_loop:
            return

        # A distant repair can change the far end of a path.
        remaining = [i for i in damaged if board[i] == DAMAGED]
        if avoid_loops and len(remaining) == len(damaged):
            raise ValueError("Cannot deduce a single loop")
        damaged = remaining
        avoid_loops = True


def _solve(text: str, *, single_loop: bool) -> int:
    """Repair forced traces and sum their position-weighted print times."""
    rows = text.splitlines()
    if not rows:
        return 0

    stride = len(rows[0]) + 2
    # Pad the board with obstructions so every tile has four neighbours.
    board = [0] * stride
    for line in rows:
        board.extend(MASKS[tile] for tile in f"#{line}#")
    board.extend([0] * stride)

    _repair(board, stride, single_loop=single_loop)
    total = 0
    for i, mask in enumerate(board):
        if mask > 0:
            # The padding already makes the row number one-based.
            row, col = divmod(i, stride)
            total += COSTS[mask] * (row + 1000 * (col - 1))
    return total


def part_one(text: str) -> int:
    """Return the print time for known and locally deduced traces."""
    return _solve(text, single_loop=False)


def part_two(text: str) -> int:
    """Return the print time for the complete circuit."""
    return _solve(text, single_loop=True)


if __name__ == "__main__":
    text = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
