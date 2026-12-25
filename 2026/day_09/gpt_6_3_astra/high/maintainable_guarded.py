"""Solve Advent of Code 2026 Day 9: Peaceful Parlor."""

from collections import deque
from pathlib import Path

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
# Map each direction to its row step, column step and reverse direction.
STEPS = {
    UP: (-1, 0, DOWN),
    RIGHT: (0, 1, LEFT),
    DOWN: (1, 0, UP),
    LEFT: (0, -1, RIGHT),
}

BLOCKED = 0
DAMAGED = None
CONNECTIONS = {
    "#": BLOCKED,
    ".": DAMAGED,
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}
PRINT_TIMES = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}
TIME_BY_MASK = {CONNECTIONS[tile]: time for tile, time in PRINT_TIMES.items()}

type Board = list[list[int | None]]


def _parse(text: str) -> Board:
    """Surround the board with obstructions to handle edges like other tiles."""
    lines = text.splitlines()
    border = "#" * len(lines[0]) if lines else ""
    return [
        [CONNECTIONS[tile] for tile in f"#{line}#"] for line in [border, *lines, border]
    ]


def _trace_end(board: Board, row: int, col: int, direction: int) -> tuple[int, int]:
    """Follow a known path to the damaged tile at its other end."""
    while True:
        dr, dc, incoming = STEPS[direction]
        row += dr
        col += dc
        tile = board[row][col]
        if tile is DAMAGED:
            return row, col
        # Remove the incoming connection to find the only exit.
        direction = tile ^ incoming


def _propagate(board: Board, *, single_loop: bool) -> int:
    """Repair forced tiles and revisit their damaged neighbours.

    Return the number of tiles still damaged after the queue empties.
    """
    pending = deque(
        (row, col)
        for row, line in enumerate(board)
        for col, tile in enumerate(line)
        if tile is DAMAGED
    )
    remaining = len(pending)
    while pending:
        row, col = pending.popleft()
        if board[row][col] is not DAMAGED:
            continue

        required = optional = 0
        neighbours = {}
        for direction, (dr, dc, opposite) in STEPS.items():
            tile = board[row + dr][col + dc]
            if tile is DAMAGED:
                optional |= direction
                neighbours[row + dr, col + dc] = direction
            elif tile & opposite:
                required |= direction

        possible = required | optional
        if required.bit_count() == 2:
            shape = required
        elif possible.bit_count() == 2:
            shape = possible
        elif single_loop and required.bit_count() == 1 and len(neighbours) == 2:
            # Joining the two ends would leave the other neighbour outside.
            end = _trace_end(board, row, col, required)
            if end not in neighbours:
                continue
            shape = possible & ~neighbours[end]
        else:
            continue

        board[row][col] = shape
        remaining -= 1
        pending.extend(neighbours)
    return remaining


def _print_time(board: Board) -> int:
    """Sum known traces using the one-based coordinates of the padded grid."""
    return sum(
        TIME_BY_MASK[tile] * (row + 1000 * (col - 1))
        for row, line in enumerate(board)
        for col, tile in enumerate(line)
        if tile in TIME_BY_MASK
    )


def part_one(text: str) -> int:
    """Return the print time in microseconds after local deductions."""
    board = _parse(text)
    _propagate(board, single_loop=False)
    return _print_time(board)


def part_two(text: str) -> int:
    """Return the print time in microseconds for the single closed loop."""
    board = _parse(text)
    remaining = _propagate(board, single_loop=False)
    while remaining:
        # A distant repair can extend a path and change its other endpoint.
        previous = remaining
        remaining = _propagate(board, single_loop=True)
        if remaining == previous:
            raise ValueError("Cannot deduce a single loop")
    return _print_time(board)


if __name__ == "__main__":
    text = Path(__file__).with_name("input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
