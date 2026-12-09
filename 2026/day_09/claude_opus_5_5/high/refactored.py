"""Advent of Code 2026 Day 9: Peaceful Parlor."""

import sys
from collections import deque
from pathlib import Path

# Directions are indexed up, right, down, left; the opposite of d is d ^ 2.
SHAPES = {"|": (0, 2), "-": (1, 3), "F": (1, 2), "7": (2, 3), "L": (0, 1), "J": (0, 3)}
COST = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}
NAMES = list(SHAPES)
SHAPE_BIT = {name: 1 << k for k, name in enumerate(NAMES)}
ALL_SHAPES = (1 << len(NAMES)) - 1
# An obstruction's domain: a bit outside every shape, so it never connects.
BLOCKED = 1 << len(NAMES)
# Bitmask of the shapes that connect in each direction.
CONNECTS = [
    sum(SHAPE_BIT[name] for name, dirs in SHAPES.items() if d in dirs) for d in range(4)
]
SHAPE_BY_DIRS = {frozenset(dirs): name for name, dirs in SHAPES.items()}

UNKNOWN, ON, OFF = 0, 1, 2


class Board:
    """Store the grid flattened with a one-tile ring of obstructions.

    The padding removes bounds checks: board edges behave exactly like
    obstructions, and the neighbour of tile i in direction d is
    i + step[d]. Edge 2*i joins tile i to its right neighbour and edge
    2*i+1 joins it to the tile below, so incident[i][d] is the id of the edge
    leaving tile i in direction d.
    """

    def __init__(self, text: str) -> None:
        lines = [line for line in text.splitlines() if line]
        width = max(map(len, lines)) + 2
        border = "#" * width
        rows = [border, *(f"#{line:.<{width - 2}}#" for line in lines), border]
        self.width = width
        self.tiles = "".join(rows)
        self.step = (-width, 1, width, -1)
        self.traces = [i for i, ch in enumerate(self.tiles) if ch != "#"]
        self.incident = {
            i: (2 * (i - width) + 1, 2 * i, 2 * i + 1, 2 * (i - 1)) for i in self.traces
        }

    def print_time(self, index: int, shape: str) -> int:
        """Return the print time of a shape at a padded tile index."""
        r, c = divmod(index, self.width)
        return COST[shape] * (r + 1000 * (c - 1))


def part_one(text: str) -> int:
    """Sum print times of traces fixed by local arc consistency.

    Each tile holds a bitmask of its possible shapes. For every direction, a
    shape survives only if the neighbour can agree on whether the shared side
    connects. Tiles whose domain shrinks re-queue their neighbours until a
    fixed point is reached.
    """
    board = Board(text)
    tiles, step = board.tiles, board.step
    domain = [BLOCKED] * len(tiles)
    for i in board.traces:
        domain[i] = SHAPE_BIT.get(tiles[i], ALL_SHAPES)

    queue = deque(board.traces)
    queued = [ch != "#" for ch in tiles]
    while queue:
        i = queue.popleft()
        queued[i] = False
        keep = domain[i]
        for d in range(4):
            neighbour = domain[i + step[d]]
            back = CONNECTS[d ^ 2]
            # Keep connecting shapes only if the neighbour may connect back,
            # and non-connecting shapes only if it may also not connect.
            if not neighbour & back:
                keep &= ~CONNECTS[d]
            if not neighbour & ~back:
                keep &= CONNECTS[d]
        if keep == domain[i]:
            continue
        domain[i] = keep
        for s in step:
            j = i + s
            if domain[j] != BLOCKED and not queued[j]:
                queued[j] = True
                queue.append(j)

    return sum(
        board.print_time(i, NAMES[domain[i].bit_length() - 1])
        for i in board.traces
        if domain[i].bit_count() == 1
    )


class Contradiction(Exception):
    """Signal that the current partial assignment cannot be completed."""


class LoopState:
    """Track edge assignments for the single-loop search.

    Edges touching an obstruction start OFF. For every tile at the end of an
    ON path segment, partner holds the opposite end of that segment, so
    closing a premature cycle is detectable in O(1).
    """

    __slots__ = ("board", "edge", "goal", "on_count", "partner")

    def __init__(self, board: Board) -> None:
        self.board = board
        self.edge = bytearray([OFF]) * (2 * len(board.tiles))
        for i in board.traces:
            for d in (1, 2):
                if board.tiles[i + board.step[d]] != "#":
                    self.edge[board.incident[i][d]] = UNKNOWN
        self.partner = list(range(len(board.tiles)))
        self.on_count = 0
        self.goal = len(board.traces)

    def copy(self) -> LoopState:
        child = object.__new__(LoopState)
        child.board = self.board
        child.edge = self.edge[:]
        child.partner = self.partner[:]
        child.on_count = self.on_count
        child.goal = self.goal
        return child

    def set_edge(self, e: int, value: int, dirty: list[int]) -> None:
        """Assign an edge, recording both end tiles for propagation.

        Raises:
            Contradiction: If the edge is already fixed to the other value or
                switching it on closes a cycle short of every tile.
        """
        edge = self.edge
        if edge[e] == value:
            return
        if edge[e] != UNKNOWN:
            raise Contradiction
        edge[e] = value
        u = e >> 1
        v = u + (self.board.width if e & 1 else 1)
        dirty += (u, v)
        if value == OFF:
            return
        self.on_count += 1
        partner = self.partner
        if partner[u] == v:
            if self.on_count != self.goal:
                raise Contradiction
            return
        a, b = partner[u], partner[v]
        partner[a], partner[b] = b, a
        # Forbid the edge directly joining the merged segment's ends unless
        # it would be the final edge of the full loop.
        if self.on_count < self.goal - 1:
            lo, hi = sorted((a, b))
            gap = hi - lo
            if gap == 1 or gap == self.board.width:
                closing = 2 * lo + (gap != 1)
                if edge[closing] == UNKNOWN:
                    self.set_edge(closing, OFF, dirty)

    def propagate(self, dirty: list[int]) -> None:
        """Enforce degree two at every touched tile until nothing changes.

        Raises:
            Contradiction: If a tile cannot reach exactly two ON edges.
        """
        edge, incident = self.edge, self.board.incident
        while dirty:
            i = dirty.pop()
            states = [edge[e] for e in incident[i]]
            on = states.count(ON)
            unknown = states.count(UNKNOWN)
            if on > 2 or on + unknown < 2:
                raise Contradiction
            if not unknown:
                continue
            if on == 2:
                fill = OFF
            elif on + unknown == 2:
                fill = ON
            else:
                continue
            for e in incident[i]:
                if edge[e] == UNKNOWN:
                    self.set_edge(e, fill, dirty)

    def choose_edge(self) -> int:
        """Pick an undecided edge at the most constrained tile, or -1."""
        best, best_score = -1, 5
        edge = self.edge
        for edges in self.board.incident.values():
            unknown = [e for e in edges if edge[e] == UNKNOWN]
            if not unknown:
                continue
            score = len(unknown) - sum(edge[e] == ON for e in edges)
            if score < best_score:
                best, best_score = unknown[-1], score
        return best


def search(state: LoopState) -> LoopState | None:
    """Branch on undecided edges depth-first, propagating after each."""
    e = state.choose_edge()
    if e < 0:
        return state if state.on_count == state.goal else None
    for value in (ON, OFF):
        child = state.copy()
        dirty: list[int] = []
        try:
            child.set_edge(e, value, dirty)
            child.propagate(dirty)
        except Contradiction:
            continue
        if (found := search(child)) is not None:
            return found
    return None


def part_two(text: str) -> int:
    """Sum print times once every trace joins a single closed loop.

    Edges between adjacent traces are ON, OFF or UNKNOWN. Fixed traces pin
    their edges, degree-two propagation and premature-cycle pruning deduce
    most of the rest, and a depth-first search settles what remains.

    Raises:
        ValueError: If no single closed loop covers every trace.
    """
    board = Board(text)
    state = LoopState(board)
    dirty = list(board.traces)
    try:
        for i, edges in board.incident.items():
            if (dirs := SHAPES.get(board.tiles[i])) is not None:
                for d, e in enumerate(edges):
                    state.set_edge(e, ON if d in dirs else OFF, dirty)
        state.propagate(dirty)
    except Contradiction:
        raise ValueError("fixed traces are inconsistent") from None

    solved = search(state)
    if solved is None:
        raise ValueError("no closed loop found")
    total = 0
    for i, edges in board.incident.items():
        dirs = frozenset(d for d, e in enumerate(edges) if solved.edge[e] == ON)
        total += board.print_time(i, SHAPE_BY_DIRS[dirs])
    return total


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
