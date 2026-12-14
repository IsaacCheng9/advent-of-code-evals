"""Calculate the print time for the Peaceful Parlor mainboard."""

from collections import deque
from pathlib import Path

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
DAMAGED = -1

# Pair each trace's connection mask with its base print time.
TRACES = {
    "|": (UP | DOWN, 2),
    "-": (LEFT | RIGHT, 3),
    "F": (DOWN | RIGHT, 5),
    "7": (DOWN | LEFT, 7),
    "L": (UP | RIGHT, 11),
    "J": (UP | LEFT, 13),
}
CONNECTIONS = {tile: mask for tile, (mask, _) in TRACES.items()}
CONNECTIONS.update({"#": 0, ".": DAMAGED})
PRINT_TIMES = dict(TRACES.values())

type Steps = dict[int, tuple[int, int]]


def _trace_end(board: list[int], steps: Steps, pos: int, direction: int) -> int:
    """Follow a known path to the damaged tile at its far end."""
    while True:
        offset, incoming = steps[direction]
        pos += offset
        if board[pos] == DAMAGED:
            return pos
        # Remove the incoming connection to find the only exit.
        direction = board[pos] ^ incoming


def _propagate(
    board: list[int], steps: Steps, damaged: list[int], *, single_loop: bool
) -> list[int]:
    """Propagate forced connections and return the unresolved positions."""
    pending = deque(damaged)
    while pending:
        pos = pending.popleft()
        if board[pos] != DAMAGED:
            continue

        required = optional = 0
        neighbours = {}
        for direction, (offset, opposite) in steps.items():
            neighbour = board[pos + offset]
            if neighbour == DAMAGED:
                optional |= direction
                neighbours[pos + offset] = direction
            elif neighbour & opposite:
                required |= direction

        if single_loop and required.bit_count() == 1 and len(neighbours) == 2:
            # Avoid closing a loop that excludes the other damaged tile.
            end = _trace_end(board, steps, pos, required)
            optional &= ~neighbours.get(end, 0)

        # Use two required connections, or the only two possible ones.
        shape = required if required.bit_count() == 2 else required | optional
        if shape.bit_count() == 2:
            board[pos] = shape
            pending.extend(neighbours)

    return [pos for pos in damaged if board[pos] == DAMAGED]


def _print_time(text: str, *, single_loop: bool) -> int:
    """Repair the board and sum the position-weighted costs of known traces."""
    rows = text.splitlines()
    if not rows:
        return 0
    stride = len(rows[0]) + 2
    steps = {
        UP: (-stride, DOWN),
        RIGHT: (1, LEFT),
        DOWN: (stride, UP),
        LEFT: (-1, RIGHT),
    }

    # Pad the board with obstructions so each tile has four neighbours.
    board = [0] * stride
    for row in rows:
        board.extend(CONNECTIONS[tile] for tile in f"#{row}#")
    board.extend([0] * stride)

    damaged = [pos for pos, mask in enumerate(board) if mask == DAMAGED]
    damaged = _propagate(board, steps, damaged, single_loop=False)
    while single_loop and damaged:
        # Recheck paths whose far ends may have moved after distant repairs.
        remaining = _propagate(board, steps, damaged, single_loop=True)
        if len(remaining) == len(damaged):
            raise ValueError("Cannot deduce a single loop")
        damaged = remaining

    # Account for the one-based coordinates inside the padding.
    total = 0
    for pos, mask in enumerate(board):
        if mask in PRINT_TIMES:
            row, col = divmod(pos, stride)
            total += PRINT_TIMES[mask] * (row + 1000 * (col - 1))
    return total


def part_one(text: str) -> int:
    """Return the print time in microseconds for all locally deducible traces."""
    return _print_time(text, single_loop=False)


def part_two(text: str) -> int:
    """Return the print time in microseconds for the single closed loop."""
    return _print_time(text, single_loop=True)


if __name__ == "__main__":
    text = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
