import sys
from collections import deque

PRINT_TIMES = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}


def _repair(text: str) -> list[str]:
    """Resolve forced traces and revisit their damaged neighbours."""
    rows = text.splitlines()
    border = "#" * (len(rows[0]) + 2)
    board = [list(border), *[list(f"#{row}#") for row in rows], list(border)]
    directions = (
        (-1, 0, "|F7"),
        (1, 0, "|LJ"),
        (0, -1, "-FL"),
        (0, 1, "-7J"),
    )
    shapes = {
        (0, 1): "|",
        (2, 3): "-",
        (1, 3): "F",
        (1, 2): "7",
        (0, 3): "L",
        (0, 2): "J",
    }
    pending = deque(
        (r, c)
        for r, row in enumerate(board)
        for c, tile in enumerate(row)
        if tile == "."
    )
    while pending:
        r, c = pending.popleft()
        if board[r][c] != ".":
            continue

        required = []
        unknown = []
        for i, (dr, dc, incoming) in enumerate(directions):
            neighbour = board[r + dr][c + dc]
            if neighbour in incoming:
                required.append(i)
            elif neighbour == ".":
                unknown.append(i)

        # Use both incoming traces or all remaining possible connections.
        if len(required) == 2:
            board[r][c] = shapes[tuple(required)]
        elif len(required) + len(unknown) == 2:
            board[r][c] = shapes[tuple(sorted(required + unknown))]
        else:
            continue

        for i in unknown:
            dr, dc, _ = directions[i]
            pending.append((r + dr, c + dc))

    return ["".join(row[1:-1]) for row in board[1:-1]]


def part_one(text: str) -> int:
    """Return the print time in microseconds for all known traces."""
    return sum(
        PRINT_TIMES.get(tile, 0) * (1 + r + 1000 * c)
        for r, row in enumerate(_repair(text))
        for c, tile in enumerate(row)
    )


def part_two(text: str) -> int:
    """Return the print time for a single circuit through every trace."""
    rows = _repair(text)
    # Leave a gap between rows so horizontal steps cannot wrap.
    width = len(rows[0]) + 1
    shapes = {
        "|": (-width, width),
        "-": (-1, 1),
        "F": (1, width),
        "7": (-1, width),
        "L": (-width, 1),
        "J": (-width, -1),
        ".": (-width, width, -1, 1),
    }
    tiles = {
        r * width + c: tile
        for r, row in enumerate(rows)
        for c, tile in enumerate(row)
        if tile != "#"
    }
    choices = {
        i: {
            i + d for d in shapes[tile] if i + d in tiles and -d in shapes[tiles[i + d]]
        }
        for i, tile in tiles.items()
    }
    links = {i: set() for i in tiles}
    # Pair the endpoints of each path. Start with one path per tile.
    ends = {i: i for i in tiles}
    pending = set(tiles)
    while pending:
        i = pending.pop()
        needed = 2 - len(links[i])
        # Reject every remaining edge or take all of them when forced.
        if 0 < needed < len(choices[i]):
            continue
        while choices[i]:
            j = choices[i].pop()
            choices[j].remove(i)
            pending.add(j)
            if not needed:
                continue
            links[i].add(j)
            links[j].add(i)
            a, b = ends.pop(i), ends.pop(j)
            if a == j:
                if ends:
                    raise ValueError("Circuit closed before visiting every trace")
                break
            ends[a] = b
            ends[b] = a
            # Forbid closing the merged path while other paths remain.
            if len(ends) > 2 and b in choices[a]:
                choices[a].remove(b)
                choices[b].remove(a)
                pending.update((a, b))
    if ends:
        raise ValueError("Could not deduce a single circuit")
    times = {frozenset(shapes[t]): cost for t, cost in PRINT_TIMES.items()}
    return sum(
        times[frozenset(j - i for j in neighbours)]
        * (1 + i // width + 1000 * (i % width))
        for i, neighbours in links.items()
    )


if __name__ == "__main__":
    text = sys.stdin.read()
    print(part_one(text))
    print(part_two(text))
