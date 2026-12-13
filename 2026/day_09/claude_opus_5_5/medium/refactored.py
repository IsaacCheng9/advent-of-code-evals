"""Advent of Code 2026 Day 9: Peaceful Parlor."""

import sys
from dataclasses import dataclass
from pathlib import Path

# Directions are bit flags so a trace shape is the OR of its two exits.
UP, DOWN, LEFT, RIGHT = 1, 2, 4, 8
DIRECTIONS = ((UP, -1, 0), (DOWN, 1, 0), (LEFT, 0, -1), (RIGHT, 0, 1))
OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}
SHAPE_EXITS = {
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}
EXITS_SHAPE = {exits: shape for shape, exits in SHAPE_EXITS.items()}
PRINT_COST = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}
ALL_SHAPES = frozenset(SHAPE_EXITS.values())

type Cell = tuple[int, int]

UNKNOWN, OFF, ON = -1, 0, 1


class Contradiction(Exception):
    """Signal that a partial assignment cannot be completed."""


def parse(text: str) -> list[str]:
    return text.strip().splitlines()


def board_time(exits: dict[Cell, int]) -> int:
    """Sum print times of every cell whose shape is known."""
    return sum(
        PRINT_COST[EXITS_SHAPE[mask]] * (1 + r + 1000 * c)
        for (r, c), mask in exits.items()
    )


def deduce_forced(grid: list[str]) -> dict[Cell, int]:
    """Deduce damaged traces via arc-consistency propagation.

    Each trace cell has a domain of possible exit masks. A mask survives
    only if, in every direction, the neighbour can agree on whether the
    shared edge exists; obstructions and the board edge never connect.
    Return the exit mask of every cell whose domain shrank to one shape.
    """
    domains: dict[Cell, set[int]] = {}
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == ".":
                domains[r, c] = set(ALL_SHAPES)
            elif ch in SHAPE_EXITS:
                domains[r, c] = {SHAPE_EXITS[ch]}

    def edge_bounds(cell: Cell) -> tuple[int, int]:
        """Return (allowed, required) exit masks implied by neighbours.

        An exit is allowed if some neighbour shape connects back, and
        required if every neighbour shape connects back.
        """
        r, c = cell
        allowed = required = 0
        for d, dr, dc in DIRECTIONS:
            neighbour = domains.get((r + dr, c + dc))
            if neighbour is None:
                continue
            back = OPPOSITE[d]
            if any(m & back for m in neighbour):
                allowed |= d
            if all(m & back for m in neighbour):
                required |= d
        return allowed, required

    queue = list(domains)
    queued = set(queue)
    while queue:
        cell = queue.pop()
        queued.discard(cell)
        allowed, required = edge_bounds(cell)
        kept = {m for m in domains[cell] if not m & ~allowed and not required & ~m}
        if kept == domains[cell]:
            continue
        if not kept:
            raise ValueError(f"Contradiction at {cell}")
        domains[cell] = kept
        r, c = cell
        for _, dr, dc in DIRECTIONS:
            nb = (r + dr, c + dc)
            if nb in domains and nb not in queued:
                queued.add(nb)
                queue.append(nb)

    return {cell: next(iter(dom)) for cell, dom in domains.items() if len(dom) == 1}


@dataclass(slots=True)
class LoopState:
    """Mutable search state for the single-loop solver.

    Attributes:
        edge: ON, OFF, or UNKNOWN for each edge.
        partner: For a path end, the other end of its path (itself when the
            node has no ON edges). Stale for interior nodes.
        size: Node count of the path, valid at path ends.
    """

    edge: list[int]
    partner: list[int]
    size: list[int]

    def copy(self) -> LoopState:
        return LoopState(self.edge[:], self.partner[:], self.size[:])


class LoopSolver:
    """Fill every trace so all traces form one closed loop.

    Model each edge between adjacent trace cells as ON, OFF, or UNKNOWN.
    Propagation enforces exactly two ON edges per node and forbids any edge
    that would close a path into a loop before it covers every node. When
    propagation stalls, branch on an unknown edge of the most constrained
    node.
    """

    def __init__(self, grid: list[str]) -> None:
        self.cells = [
            (r, c)
            for r, row in enumerate(grid)
            for c, ch in enumerate(row)
            if ch != "#"
        ]
        index = {cell: i for i, cell in enumerate(self.cells)}
        self.n = len(self.cells)
        self.ends: list[tuple[int, int]] = []
        self.incident: list[list[int]] = [[] for _ in range(self.n)]
        self.edge_between: dict[tuple[int, int], int] = {}
        for i, (r, c) in enumerate(self.cells):
            for nb in ((r, c + 1), (r + 1, c)):
                if (j := index.get(nb)) is not None:
                    e = len(self.ends)
                    self.ends.append((i, j))
                    self.incident[i].append(e)
                    self.incident[j].append(e)
                    self.edge_between[i, j] = self.edge_between[j, i] = e

        # Seed fixed shapes, and nodes whose only two edges must both be ON.
        self.seed: list[tuple[int, int]] = []
        for i, (r, c) in enumerate(self.cells):
            if len(self.incident[i]) < 2:
                raise ValueError(f"Cell {(r, c)} has fewer than two neighbours")
            if len(self.incident[i]) == 2:
                self.seed.extend((e, ON) for e in self.incident[i])
            mask = SHAPE_EXITS.get(grid[r][c])
            if mask is None:
                continue
            for d, dr, dc in DIRECTIONS:
                j = index.get((r + dr, c + dc))
                if j is None:
                    if mask & d:
                        raise ValueError(f"Trace at {(r, c)} exits the board")
                    continue
                self.seed.append((self.edge_between[i, j], ON if mask & d else OFF))

    def propagate(self, st: LoopState, pending: list[tuple[int, int]]) -> None:
        """Apply edge assignments and all their consequences in place.

        Raises:
            Contradiction: If an assignment conflicts with the constraints.
        """
        while pending:
            e, value = pending.pop()
            if st.edge[e] == value:
                continue
            if st.edge[e] != UNKNOWN:
                raise Contradiction
            st.edge[e] = value
            a, b = self.ends[e]

            if value == ON:
                end_a, end_b = st.partner[a], st.partner[b]
                if end_a == b:
                    # The edge closes a path; only legal for the full loop.
                    if st.size[a] != self.n:
                        raise Contradiction
                else:
                    total = st.size[a] + st.size[b]
                    st.partner[end_a], st.partner[end_b] = end_b, end_a
                    st.size[end_a] = st.size[end_b] = total
                    closing = self.edge_between.get((end_a, end_b))
                    if (
                        closing is not None
                        and st.edge[closing] == UNKNOWN
                        and total != self.n
                    ):
                        pending.append((closing, OFF))

            for node in (a, b):
                on = unknown = 0
                for f in self.incident[node]:
                    if st.edge[f] == ON:
                        on += 1
                    elif st.edge[f] == UNKNOWN:
                        unknown += 1
                if on > 2 or on + unknown < 2:
                    raise Contradiction
                if unknown and on == 2:
                    fill = OFF
                elif unknown and on + unknown == 2:
                    fill = ON
                else:
                    continue
                pending.extend(
                    (f, fill) for f in self.incident[node] if st.edge[f] == UNKNOWN
                )

    def search(self, st: LoopState) -> LoopState | None:
        best, best_unknown = -1, 5
        for node, edges in enumerate(self.incident):
            unknown = sum(st.edge[f] == UNKNOWN for f in edges)
            if 0 < unknown < best_unknown:
                best, best_unknown = node, unknown
                if unknown == 1:
                    break
        if best < 0:
            return st
        e = next(f for f in self.incident[best] if st.edge[f] == UNKNOWN)
        for value in (ON, OFF):
            branch = st.copy()
            try:
                self.propagate(branch, [(e, value)])
            except Contradiction:
                continue
            if (result := self.search(branch)) is not None:
                return result
        return None

    def solve(self) -> dict[Cell, int]:
        """Return the exit mask of every trace cell in the completed loop."""
        st = LoopState([UNKNOWN] * len(self.ends), list(range(self.n)), [1] * self.n)
        try:
            self.propagate(st, list(self.seed))
        except Contradiction:
            raise ValueError("Board has no consistent loop") from None
        if (result := self.search(st)) is None:
            raise ValueError("Board has no consistent loop")

        exits: dict[Cell, int] = {}
        for e, (a, b) in enumerate(self.ends):
            if result.edge[e] != ON:
                continue
            (ra, ca), (rb, cb) = self.cells[a], self.cells[b]
            # Edges only run right or down from a to b.
            forward, backward = (RIGHT, LEFT) if ra == rb else (DOWN, UP)
            exits[ra, ca] = exits.get((ra, ca), 0) | forward
            exits[rb, cb] = exits.get((rb, cb), 0) | backward
        return exits


def part_one(text: str) -> int:
    return board_time(deduce_forced(parse(text)))


def part_two(text: str) -> int:
    return board_time(LoopSolver(parse(text)).solve())


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parents[2] / "input.txt"
    data = Path(path).read_text()
    print(part_one(data))
    print(part_two(data))
