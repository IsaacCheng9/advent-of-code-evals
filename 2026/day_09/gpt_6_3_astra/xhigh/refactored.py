"""Solve Advent of Code 2026 Day 9, Peaceful Parlor."""

# Use one bit per side. Allow all four sides until a trace is known.
NORTH, SOUTH, WEST, EAST = 1, 2, 4, 8
OPPOSITE = {NORTH: SOUTH, SOUTH: NORTH, WEST: EAST, EAST: WEST}
DAMAGED = NORTH | SOUTH | WEST | EAST
TRACES = {
    "|": (NORTH | SOUTH, 2),
    "-": (WEST | EAST, 3),
    "F": (SOUTH | EAST, 5),
    "7": (SOUTH | WEST, 7),
    "L": (NORTH | EAST, 11),
    "J": (NORTH | WEST, 13),
}
TILES = {char: sides for char, (sides, _) in TRACES.items()} | {"#": 0, ".": DAMAGED}
PRINT_TIMES = {sides: time for sides, time in TRACES.values()}


def _other_end(board: list[int], pos: int, side: int, offsets: dict[int, int]) -> int:
    """Follow a path of known traces to the next damaged tile."""
    pos += offsets[side]
    while board[pos] != DAMAGED:
        # Remove the incoming side to get the only way out.
        side = board[pos] ^ OPPOSITE[side]
        pos += offsets[side]
    return pos


def _print_time(board: list[int], stride: int) -> int:
    """Sum the print times using coordinates relative to the inner grid."""
    total = 0
    for pos, trace in enumerate(board):
        if trace in PRINT_TIMES:
            row, col = divmod(pos - stride - 1, stride)
            total += PRINT_TIMES[trace] * (1 + row + 1000 * col)
    return total


def _repair(text: str, *, single_loop: bool) -> int:
    """Resolve forced traces, then optionally rule out premature loops."""
    rows = text.splitlines()
    if not rows:
        return 0

    # Treat the edges as obstructions so every tile has four neighbours.
    stride = len(rows[0]) + 2
    border = "#" * stride
    padded = border + "".join(f"#{row}#" for row in rows) + border
    board = [TILES[tile] for tile in padded]
    offsets = {NORTH: -stride, SOUTH: stride, WEST: -1, EAST: 1}
    directions = [(step, side, OPPOSITE[side]) for side, step in offsets.items()]

    def forced_trace(pos: int, check_paths: bool) -> int:
        """Return the only possible trace, or DAMAGED if still ambiguous."""
        required = possible = 0
        for step, side, opposite in directions:
            neighbour = board[pos + step]
            if neighbour & opposite:
                possible |= side
                if neighbour != DAMAGED:
                    required |= side

        if required.bit_count() == 2:
            return required
        if possible.bit_count() == 2:
            return possible

        # With one incoming path and two exits, rule out the exit that
        # would close the path while the other exit is still damaged.
        if check_paths and required and possible.bit_count() == 3:
            end = _other_end(board, pos, required, offsets)
            for step, side, _ in directions:
                if pos + step == end:
                    return possible ^ side
        return DAMAGED

    remaining = [pos for pos, tile in enumerate(board) if tile == DAMAGED]
    check_paths = False
    while remaining:
        pending = remaining.copy()
        while pending:
            pos = pending.pop()
            if board[pos] != DAMAGED:
                continue
            trace = forced_trace(pos, check_paths)
            if trace != DAMAGED:
                board[pos] = trace
                for step in offsets.values():
                    if board[pos + step] == DAMAGED:
                        pending.append(pos + step)

        if not single_loop:
            break
        # Recheck distant endpoints after paths have joined.
        unresolved = [pos for pos in remaining if board[pos] == DAMAGED]
        if check_paths and len(unresolved) == len(remaining):
            raise ValueError("Cannot deduce a single loop")
        remaining = unresolved
        check_paths = True

    return _print_time(board, stride)


def part_one(text: str) -> int:
    """Return the print time for the traces forced by neighbouring tiles."""
    return _repair(text, single_loop=False)


def part_two(text: str) -> int:
    """Return the print time for the complete circuit."""
    return _repair(text, single_loop=True)
