"""Solve Advent of Code 2026 Day 9."""

from pathlib import Path

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
ANY = UP | RIGHT | DOWN | LEFT
TILE_DIRECTIONS = {
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
    ".": ANY,
    "#": 0,
}
PRINT_TIMES = {
    UP | DOWN: 2,
    LEFT | RIGHT: 3,
    DOWN | RIGHT: 5,
    DOWN | LEFT: 7,
    UP | RIGHT: 11,
    UP | LEFT: 13,
}


def _parse(text: str) -> tuple[list[int], int]:
    """Return a flat board of direction masks and its row stride.

    Obstructions pad the right of each row, one row above the board, and two
    rows below it, so neighbour lookups never need bounds checks.
    """
    lines = text.split()
    stride = len(lines[0]) + 1
    padding = "#" * stride
    tiles = padding + "".join(f"{line}#" for line in lines) + padding * 2
    return [TILE_DIRECTIONS[tile] for tile in tiles], stride


def _repair(possible: list[int], stride: int, *, single_loop: bool = False) -> None:
    """Narrow each tile's possible directions in place as far as can be deduced.

    A tile is settled once two directions remain. Each settled tile confirms
    or rules out the links to its neighbours, which may settle them in turn.

    Args:
        possible: Mask of directions in which each tile may still connect.
        stride: Distance between vertically adjacent tiles.
        single_loop: Whether to also rule out links that would close a loop
            before it includes every trace.
    """
    neighbours = (
        (-stride, UP, DOWN),
        (1, RIGHT, LEFT),
        (stride, DOWN, UP),
        (-1, LEFT, RIGHT),
    )
    link_directions = {offset: (out, back) for offset, out, back in neighbours}
    confirmed = [0] * len(possible)
    # Map each end of a path to its other end; interior entries are stale.
    other_end = list(range(len(possible)))
    # Closing the loop is only valid as the very last link.
    links_before_closing = sum(map(bool, possible)) - 1

    # Skip the final padding row, whose lower neighbours do not exist.
    settled = [tile for tile, mask in enumerate(possible[:-stride]) if mask != ANY]

    def rule_out(tile: int, direction: int) -> None:
        possible[tile] ^= direction
        if possible[tile] in PRINT_TIMES:
            settled.append(tile)

    while settled:
        tile = settled.pop()
        shape = possible[tile]
        for offset, out, back in neighbours:
            neighbour = tile + offset
            if not shape & out:
                if possible[neighbour] & back:
                    rule_out(neighbour, back)
                continue
            if confirmed[tile] & out:
                continue

            confirmed[tile] |= out
            confirmed[neighbour] |= back
            if (
                confirmed[neighbour] in PRINT_TIMES
                and possible[neighbour] != confirmed[neighbour]
            ):
                possible[neighbour] = confirmed[neighbour]
                settled.append(neighbour)

            if single_loop:
                # Join two paths, then keep the new path's ends apart.
                start, end = other_end[tile], other_end[neighbour]
                other_end[start], other_end[end] = end, start
                links_before_closing -= 1
                if links_before_closing > 0 and end - start in link_directions:
                    start_out, end_out = link_directions[end - start]
                    # A settled end may have dropped the link already, and a
                    # single-link path must keep the link it is made of.
                    if (
                        possible[start] & start_out
                        and possible[end] & end_out
                        and not confirmed[start] & start_out
                    ):
                        rule_out(start, start_out)
                        rule_out(end, end_out)


def _print_time(possible: list[int], stride: int) -> int:
    """Sum the print times of all settled traces."""
    # The padding row above the board makes the row index one-based.
    return sum(
        PRINT_TIMES[mask] * (tile // stride + 1000 * (tile % stride))
        for tile, mask in enumerate(possible)
        if mask in PRINT_TIMES
    )


def part_one(text: str) -> int:
    """Return the print time in microseconds for all known and deduced traces."""
    board, stride = _parse(text)
    _repair(board, stride)
    return _print_time(board, stride)


def part_two(text: str) -> int:
    """Return the print time in microseconds for the single closed loop."""
    board, stride = _parse(text)
    _repair(board, stride, single_loop=True)
    if any(mask and mask not in PRINT_TIMES for mask in board):
        raise ValueError("Cannot deduce a single loop")
    return _print_time(board, stride)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text()
    print(part_one(text))
    print(part_two(text))
