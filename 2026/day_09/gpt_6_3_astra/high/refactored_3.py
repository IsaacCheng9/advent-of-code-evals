"""Solve Advent of Code 2026 Day 9."""

from collections import deque
from pathlib import Path

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
DAMAGED = -1
# Map each tile to its connections and base print time in microseconds.
TILES = {
    "#": (0, 0),
    ".": (DAMAGED, 0),
    "|": (UP | DOWN, 2),
    "-": (LEFT | RIGHT, 3),
    "F": (DOWN | RIGHT, 5),
    "7": (DOWN | LEFT, 7),
    "L": (UP | RIGHT, 11),
    "J": (UP | LEFT, 13),
}
PRINT_TIMES = {shape: cost for shape, cost in TILES.values()}

type Steps = dict[int, tuple[int, int]]


def _trace_end(board: list[int], steps: Steps, pos: int, direction: int) -> int:
    """Follow a known path to the damaged tile at its far end."""
    while True:
        offset, incoming = steps[direction]
        pos += offset
        if board[pos] == DAMAGED:
            return pos
        # Remove the incoming connection to get the outgoing direction.
        direction = board[pos] ^ incoming


def _propagate(
    board: list[int], steps: Steps, damaged: list[int], *, single_loop: bool
) -> list[int]:
    """Apply forced repairs in place and return the unresolved positions."""
    pending = deque(damaged)
    while pending:
        pos = pending.popleft()
        if board[pos] != DAMAGED:
            continue

        required = optional = 0
        for direction, (offset, opposite) in steps.items():
            neighbour = board[pos + offset]
            if neighbour == DAMAGED:
                optional |= direction
            elif neighbour & opposite:
                required |= direction

        # Use both required connections, or all options if only two remain.
        shape = required if required.bit_count() == 2 else required | optional
        if single_loop and required.bit_count() == 1 and optional.bit_count() == 2:
            # Closing the path here would exclude the other damaged neighbour.
            end = _trace_end(board, steps, pos, required)
            for direction, (offset, _) in steps.items():
                if pos + offset == end:
                    shape &= ~direction
                    break

        if shape.bit_count() != 2:
            continue

        board[pos] = shape
        for offset, _ in steps.values():
            if board[pos + offset] == DAMAGED:
                pending.append(pos + offset)

    return [pos for pos in damaged if board[pos] == DAMAGED]


def _solve(text: str, *, single_loop: bool) -> int:
    """Repair a board and sum the position-weighted costs of known traces."""
    rows = text.splitlines()
    if not rows:
        return 0

    # Pad with obstructions so every tile has four addressable neighbours.
    stride = len(rows[0]) + 2
    board = [0] * stride
    for row in rows:
        board.extend(TILES[tile][0] for tile in f"#{row}#")
    board.extend([0] * stride)
    steps = {
        UP: (-stride, DOWN),
        RIGHT: (1, LEFT),
        DOWN: (stride, UP),
        LEFT: (-1, RIGHT),
    }

    damaged = [pos for pos, tile in enumerate(board) if tile == DAMAGED]
    damaged = _propagate(board, steps, damaged, single_loop=False)
    while single_loop and damaged:
        # A distant repair can change which two ends belong to the same path.
        remaining = _propagate(board, steps, damaged, single_loop=True)
        if len(remaining) == len(damaged):
            raise ValueError("Cannot deduce a single loop")
        damaged = remaining

    total = 0
    for pos, shape in enumerate(board):
        if shape > 0:
            row, col = divmod(pos, stride)
            total += PRINT_TIMES[shape] * (row + 1000 * (col - 1))
    return total


def part_one(text: str) -> int:
    """Return the print time in microseconds after local deductions."""
    return _solve(text, single_loop=False)


def part_two(text: str) -> int:
    """Return the print time in microseconds for the single closed loop."""
    return _solve(text, single_loop=True)


if __name__ == "__main__":
    text = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
