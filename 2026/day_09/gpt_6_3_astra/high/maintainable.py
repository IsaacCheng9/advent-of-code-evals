"""Solve Advent of Code 2026 Day 9: Peaceful Parlor."""

from pathlib import Path

type Position = tuple[int, int]
type Direction = tuple[int, int]
type Board = dict[Position, str]

UP, DOWN = (-1, 0), (1, 0)
LEFT, RIGHT = (0, -1), (0, 1)
CONNECTIONS = {
    "|": (UP, DOWN),
    "-": (LEFT, RIGHT),
    "F": (DOWN, RIGHT),
    "7": (DOWN, LEFT),
    "L": (UP, RIGHT),
    "J": (UP, LEFT),
}
SHAPES = {frozenset(directions): tile for tile, directions in CONNECTIONS.items()}
PRINT_TIMES = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}


def _trace_end(board: Board, start: Position, direction: Direction) -> Position:
    """Follow a known trace until it reaches a damaged tile."""
    row, col = start
    dr, dc = direction
    while True:
        row += dr
        col += dc
        tile = board[row, col]
        if tile == ".":
            return row, col

        # Exclude the direction back to the previous tile.
        first, second = CONNECTIONS[tile]
        dr, dc = second if first == (-dr, -dc) else first


def _deduce(board: Board, pos: Position, *, single_loop: bool) -> str:
    """Return the forced shape at a damaged tile, or '.' if still ambiguous."""
    row, col = pos
    required = []
    unknown = {}
    for dr, dc in (UP, DOWN, LEFT, RIGHT):
        neighbour = row + dr, col + dc
        tile = board.get(neighbour, "#")
        if tile == ".":
            unknown[neighbour] = (dr, dc)
        elif tile != "#" and (-dr, -dc) in CONNECTIONS[tile]:
            required.append((dr, dc))

    if len(required) == 2:
        return SHAPES[frozenset(required)]

    if single_loop and len(required) == 1 and len(unknown) == 2:
        # Joining the two ends of this path would exclude the other neighbour.
        end = _trace_end(board, pos, required[0])
        unknown.pop(end, None)

    # A shape is forced only if exactly two directions remain possible.
    possible = frozenset(required).union(unknown.values())
    return SHAPES.get(possible, ".")


def _repair(text: str, *, single_loop: bool) -> Board:
    """Revisit unresolved tiles until a full pass makes no more repairs."""
    board = {
        (row, col): tile
        for row, line in enumerate(text.splitlines())
        for col, tile in enumerate(line)
    }
    damaged = [pos for pos, tile in board.items() if tile == "."]
    while damaged:
        unresolved = []
        for pos in damaged:
            tile = _deduce(board, pos, single_loop=single_loop)
            if tile == ".":
                unresolved.append(pos)
            else:
                board[pos] = tile

        if len(unresolved) == len(damaged):
            if single_loop:
                raise ValueError("Cannot deduce a single loop")
            break
        damaged = unresolved
    return board


def _print_time(board: Board) -> int:
    return sum(
        PRINT_TIMES[tile] * (1 + row + 1000 * col)
        for (row, col), tile in board.items()
        if tile in PRINT_TIMES
    )


def part_one(text: str) -> int:
    """Return the print time in microseconds for known and deduced traces."""
    return _print_time(_repair(text, single_loop=False))


def part_two(text: str) -> int:
    """Return the print time in microseconds for the single closed loop.

    Raises:
        ValueError: If the single-loop rule cannot resolve every tile.
    """
    return _print_time(_repair(text, single_loop=True))


if __name__ == "__main__":
    text = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
