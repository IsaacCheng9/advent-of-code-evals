"""Solve Advent of Code 2026 Day 9."""

from collections import deque
from pathlib import Path

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
DIRECTIONS = (
    (-1, 0, UP, DOWN),
    (0, 1, RIGHT, LEFT),
    (1, 0, DOWN, UP),
    (0, -1, LEFT, RIGHT),
)
STEPS = {direction: (dr, dc, opposite) for dr, dc, direction, opposite in DIRECTIONS}
SHAPES = {
    UP | DOWN: "|",
    LEFT | RIGHT: "-",
    DOWN | RIGHT: "F",
    DOWN | LEFT: "7",
    UP | RIGHT: "L",
    UP | LEFT: "J",
}
CONNECTIONS = {tile: mask for mask, tile in SHAPES.items()}
PRINT_TIMES = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}
type Board = dict[tuple[int, int], str]


def _trace_end(board: Board, row: int, col: int, direction: int) -> tuple[int, int]:
    """Follow a known path to the damaged tile at its other end."""
    while True:
        dr, dc, incoming = STEPS[direction]
        row += dr
        col += dc
        tile = board[row, col]
        if tile == ".":
            return row, col
        direction = CONNECTIONS[tile] ^ incoming


def _propagate(board: Board, *, single_loop: bool) -> int:
    """Propagate forced connections and return the number of repaired tiles."""
    pending = deque(pos for pos, tile in board.items() if tile == ".")
    repaired = 0
    while pending:
        row, col = pending.popleft()
        if board[row, col] != ".":
            continue

        required = unknown = 0
        neighbours = {}
        for dr, dc, direction, opposite in DIRECTIONS:
            pos = row + dr, col + dc
            tile = board.get(pos, "#")
            if tile == ".":
                unknown |= direction
                neighbours[pos] = direction
            elif CONNECTIONS.get(tile, 0) & opposite:
                required |= direction

        if single_loop and required.bit_count() == 1 and len(neighbours) == 2:
            # Avoid closing a loop that would exclude the other neighbour.
            end = _trace_end(board, row, col, required)
            unknown &= ~neighbours.get(end, 0)

        # Use two required connections or the only two possible ones.
        shape = required if required.bit_count() == 2 else required | unknown
        if shape in SHAPES:
            board[row, col] = SHAPES[shape]
            repaired += 1
            pending.extend(neighbours)
    return repaired


def _repair(text: str, *, single_loop: bool = False) -> Board:
    """Propagate forced connections until no more tiles can be repaired."""
    board = {
        (row, col): tile
        for row, line in enumerate(text.splitlines())
        for col, tile in enumerate(line)
    }
    remaining = text.count(".") - _propagate(board, single_loop=False)
    while single_loop and remaining:
        # Revisit both ends of paths extended by distant repairs.
        repaired = _propagate(board, single_loop=True)
        if not repaired:
            raise ValueError("Cannot deduce a single loop")
        remaining -= repaired
    return board


def _print_time(board: Board) -> int:
    return sum(
        PRINT_TIMES[tile] * (1 + row + 1000 * col)
        for (row, col), tile in board.items()
        if tile in PRINT_TIMES
    )


def part_one(text: str) -> int:
    """Return the print time in microseconds for all known and deduced traces."""
    return _print_time(_repair(text))


def part_two(text: str) -> int:
    """Return the print time in microseconds for the single closed loop."""
    return _print_time(_repair(text, single_loop=True))


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text()
    print(part_one(text))
    print(part_two(text))
