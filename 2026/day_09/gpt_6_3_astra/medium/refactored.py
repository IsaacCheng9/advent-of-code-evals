import sys

NORTH, SOUTH, WEST, EAST = 1, 2, 4, 8
CONNECTIONS = {
    "#": 0,
    ".": NORTH | SOUTH | WEST | EAST,
    "|": NORTH | SOUTH,
    "-": WEST | EAST,
    "F": SOUTH | EAST,
    "7": SOUTH | WEST,
    "L": NORTH | EAST,
    "J": NORTH | WEST,
}
PRINT_TIMES = {
    CONNECTIONS["|"]: 2,
    CONNECTIONS["-"]: 3,
    CONNECTIONS["F"]: 5,
    CONNECTIONS["7"]: 7,
    CONNECTIONS["L"]: 11,
    CONNECTIONS["J"]: 13,
}


def _print_time(text: str, *, single_loop: bool) -> int:
    """Propagate forced connections and sum the cost of resolved traces."""
    rows = text.splitlines()
    width = len(rows[0]) + 2
    border = "#" * width
    board = border + "".join(f"#{row}#" for row in rows) + border
    directions = (
        (-width, NORTH, SOUTH),
        (width, SOUTH, NORTH),
        (-1, WEST, EAST),
        (1, EAST, WEST),
    )
    by_offset = {step: (outgoing, incoming) for step, outgoing, incoming in directions}
    possible = [CONNECTIONS[tile] for tile in board]
    confirmed = [0] * len(board)
    pending = [i for i, mask in enumerate(possible) if mask]

    # Keep an edge only if both tiles can connect across it.
    for i in pending:
        for step, outgoing, incoming in directions:
            if not possible[i + step] & incoming:
                possible[i] &= ~outgoing

    # Pair the open ends of each path. An isolated tile is its own partner.
    ends = {i: i for i in pending} if single_loop else {}
    while pending:
        i = pending.pop()
        undecided = possible[i] ^ confirmed[i]
        if not undecided:
            continue

        # Take both available edges or reject extras after confirming two.
        take = possible[i].bit_count() == 2
        if not take and confirmed[i].bit_count() != 2:
            continue

        for step, outgoing, incoming in directions:
            if not undecided & outgoing:
                continue
            j = i + step
            pending.append(j)
            if not take:
                possible[i] &= ~outgoing
                possible[j] &= ~incoming
                continue

            confirmed[i] |= outgoing
            confirmed[j] |= incoming
            if not single_loop:
                continue

            # Join the paths at i and j, pairing their two far ends.
            a, b = ends.pop(i), ends.pop(j)
            if a == j:
                if ends:
                    raise ValueError("Circuit closed before visiting every trace")
                continue
            ends[a] = b
            ends[b] = a

            # Forbid a shortcut between adjacent ends until only one path
            # remains. A one-edge path already uses that connection.
            if len(ends) > 2 and (edge := by_offset.get(b - a)):
                forward, reverse = edge
                if possible[a] & forward and not confirmed[a] & forward:
                    possible[a] &= ~forward
                    possible[b] &= ~reverse
                    pending.extend((a, b))

    if ends:
        raise ValueError("Could not deduce a single circuit")
    return sum(
        PRINT_TIMES[mask] * (i // width + 1000 * (i % width - 1))
        for i, mask in enumerate(confirmed)
        if mask in PRINT_TIMES
    )


def part_one(text: str) -> int:
    """Return the print time in microseconds for locally deducible traces."""
    return _print_time(text, single_loop=False)


def part_two(text: str) -> int:
    """Return the print time in microseconds for the complete circuit."""
    return _print_time(text, single_loop=True)


if __name__ == "__main__":
    text = sys.stdin.read()
    print(part_one(text))
    print(part_two(text))
