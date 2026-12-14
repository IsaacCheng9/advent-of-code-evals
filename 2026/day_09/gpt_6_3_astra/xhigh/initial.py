"""Solve Advent of Code 2026 Day 9, Peaceful Parlor."""

type Position = tuple[int, int]
type Board = dict[Position, str]

PRINT_TIMES = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}

# Group the traces by the sides on which they connect.
NORTH, SOUTH = "|LJ", "|F7"
WEST, EAST = "-7J", "-FL"
NEIGHBOURS = (
    (-1, 0, NORTH, SOUTH),
    (1, 0, SOUTH, NORTH),
    (0, -1, WEST, EAST),
    (0, 1, EAST, WEST),
)


def _other_end(board: Board, previous: Position, current: Position) -> Position:
    """Follow a known trace from one damaged tile to the next."""
    while board[current] != ".":
        row, col = current
        for dr, dc, facing, _ in NEIGHBOURS:
            neighbour = row + dr, col + dc
            if neighbour != previous and board[current] in facing:
                previous, current = current, neighbour
                break
    return current


def _choices(board: Board, pos: Position, single_loop: bool) -> set[str]:
    """Find the shapes compatible with the neighbours and any open path."""
    row, col = pos
    choices = set(PRINT_TIMES)
    start = None
    for dr, dc, facing, opposite in NEIGHBOURS:
        neighbour = row + dr, col + dc
        tile = board.get(neighbour, "#")
        if tile == ".":
            continue
        if tile in opposite:
            choices.intersection_update(facing)
            start = neighbour
        else:
            choices.difference_update(facing)

    # With multiple exits left, joining the other end of this path would
    # close a loop that excludes at least one other damaged tile.
    if single_loop and start is not None and len(choices) > 1:
        end = _other_end(board, pos, start)
        for dr, dc, facing, _ in NEIGHBOURS:
            if (row + dr, col + dc) == end:
                choices.difference_update(facing)
    return choices


def _repair(text: str, *, single_loop: bool = False) -> Board:
    """Resolve forced traces until no further deductions are possible."""
    board = {
        (row, col): tile
        for row, line in enumerate(text.splitlines())
        for col, tile in enumerate(line)
    }
    pending = {pos for pos, tile in board.items() if tile == "."}
    while pending:
        # Revisit distant tiles too, since a repair can extend either end
        # of a path or join two paths together.
        resolved = set()
        for pos in pending:
            choices = _choices(board, pos, single_loop)
            if len(choices) == 1:
                board[pos] = choices.pop()
                resolved.add(pos)
        if not resolved:
            if single_loop:
                raise ValueError("Cannot deduce a single loop")
            break
        pending -= resolved

    return board


def _print_time(board: Board) -> int:
    """Sum the position-weighted print times of known traces."""
    return sum(
        PRINT_TIMES.get(tile, 0) * (1 + row + 1000 * col)
        for (row, col), tile in board.items()
    )


def part_one(text: str) -> int | str:
    """Return the total print time in microseconds for all known traces."""
    return _print_time(_repair(text))


def part_two(text: str) -> int | str:
    """Return the print time in microseconds for the complete circuit."""
    return _print_time(_repair(text, single_loop=True))
