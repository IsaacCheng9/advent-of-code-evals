"""Advent of Code 2026 Day 9: Peaceful Parlor.

The board is a grid of obstructions (`#`), known traces and damaged traces
(`.`). Every trace connects to exactly two orthogonal neighbours.

Part one deduces every damaged trace whose shape is forced by local
constraints alone, using arc consistency over each tile's possible shapes.

Part two finds the shapes that join every trace into one closed loop. It
models each link between adjacent trace tiles as an edge that is on, off or
unknown, propagates degree-two constraints, rejects premature loops, and
backtracks when propagation alone cannot decide.
"""

import sys
from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path

type Cell = tuple[int, int]

OBSTRUCTION = "#"
DAMAGED = "."

# Directions are indices into OFFSETS, ordered clockwise so that the
# opposite of direction d is (d + 2) % 4.
UP, RIGHT, DOWN, LEFT = range(4)
OFFSETS = ((-1, 0), (0, 1), (1, 0), (0, -1))

SHAPE_DIRECTIONS = {
    "|": frozenset({UP, DOWN}),
    "-": frozenset({LEFT, RIGHT}),
    "F": frozenset({RIGHT, DOWN}),
    "7": frozenset({DOWN, LEFT}),
    "L": frozenset({UP, RIGHT}),
    "J": frozenset({UP, LEFT}),
}
SHAPE_BY_DIRECTIONS = {dirs: shape for shape, dirs in SHAPE_DIRECTIONS.items()}
BASE_PRINT_TIME = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}


def opposite(direction: int) -> int:
    """Return the direction pointing the other way."""
    return (direction + 2) % 4


def step(cell: Cell, direction: int) -> Cell:
    """Return the neighbouring cell in the given direction."""
    dr, dc = OFFSETS[direction]
    return cell[0] + dr, cell[1] + dc


def parse_grid(text: str) -> list[str]:
    """Split the input into rows, padding short rows with damaged traces."""
    rows = [line for line in text.strip("\n").splitlines() if line]
    width = max(len(row) for row in rows)
    return [row.ljust(width, DAMAGED) for row in rows]


def print_time(cell: Cell, shape: str) -> int:
    """Return the print time of a trace, scaled by its position factor."""
    row, col = cell
    return BASE_PRINT_TIME[shape] * (1 + row + 1000 * col)


# --- Part one: arc consistency over tile shapes ---------------------------


def deduce_shapes(grid: list[str]) -> dict[Cell, set[str]]:
    """Narrow each trace tile to the shapes consistent with its neighbours.

    Start every damaged tile with all six shapes and every known tile with
    its own shape. A shape survives only if, for each direction, it either
    connects towards a trace tile that has some shape connecting back, or
    does not connect towards a tile that has some shape not connecting back.
    Pointing at an obstruction or the board edge is never allowed. Whenever
    a tile's domain shrinks, recheck its neighbours until nothing changes.

    Args:
        grid: Rectangular board rows.

    Returns:
        The remaining candidate shapes for every non-obstruction tile.
    """
    domains: dict[Cell, set[str]] = {}
    for r, row in enumerate(grid):
        for c, tile in enumerate(row):
            if tile == OBSTRUCTION:
                continue
            known = tile in SHAPE_DIRECTIONS
            domains[(r, c)] = {tile} if known else set(SHAPE_DIRECTIONS)

    def is_supported(cell: Cell, shape: str) -> bool:
        for direction in range(4):
            connects = direction in SHAPE_DIRECTIONS[shape]
            neighbour = step(cell, direction)
            if neighbour not in domains:
                if connects:
                    return False
                continue
            back = opposite(direction)
            if not any(
                (back in SHAPE_DIRECTIONS[other]) == connects
                for other in domains[neighbour]
            ):
                return False
        return True

    pending = deque(domains)
    queued = set(domains)
    while pending:
        cell = pending.popleft()
        queued.discard(cell)
        remaining = {s for s in domains[cell] if is_supported(cell, s)}
        if remaining == domains[cell]:
            continue
        domains[cell] = remaining
        for direction in range(4):
            neighbour = step(cell, direction)
            if neighbour in domains and neighbour not in queued:
                pending.append(neighbour)
                queued.add(neighbour)
    return domains


# --- Part two: single closed loop via edge propagation and search --------


class EdgeState(IntEnum):
    UNKNOWN = 0
    ON = 1
    OFF = 2


class Contradiction(Exception):
    """Signal that a partial edge assignment cannot be completed."""


@dataclass(frozen=True)
class TraceGraph:
    """Adjacency between trace tiles, with cells and edges numbered.

    Attributes:
        cells: Grid position of each trace tile, indexed by cell id.
        cell_edges: For each cell id, the edge id in each direction, or None
            where the neighbour is an obstruction or off the board.
        edge_ends: The two cell ids joined by each edge id.
    """

    cells: list[Cell]
    cell_edges: list[list[int | None]]
    edge_ends: list[tuple[int, int]]

    @classmethod
    def from_grid(cls, grid: list[str]) -> TraceGraph:
        cells = [
            (r, c)
            for r, row in enumerate(grid)
            for c, tile in enumerate(row)
            if tile != OBSTRUCTION
        ]
        cell_id = {cell: i for i, cell in enumerate(cells)}
        cell_edges: list[list[int | None]] = [[None] * 4 for _ in cells]
        edge_ends: list[tuple[int, int]] = []
        for i, cell in enumerate(cells):
            # Only look right and down so each edge is created once.
            for direction in (RIGHT, DOWN):
                j = cell_id.get(step(cell, direction))
                if j is None:
                    continue
                edge = len(edge_ends)
                edge_ends.append((i, j))
                cell_edges[i][direction] = edge
                cell_edges[j][opposite(direction)] = edge
        return cls(cells, cell_edges, edge_ends)

    def edges_of(self, i: int) -> Iterator[int]:
        """Yield the ids of the edges touching cell i."""
        return (e for e in self.cell_edges[i] if e is not None)

    def edge_between(self, a: int, b: int) -> int | None:
        """Return the edge joining cells a and b, if they are adjacent."""
        for edge in self.edges_of(a):
            if b in self.edge_ends[edge]:
                return edge
        return None


@dataclass
class LoopState:
    """A partial assignment of edges, with path-segment bookkeeping.

    ON edges form disjoint paths. For each path endpoint, `partner` holds
    the cell at the other end of its path (an untouched cell is its own
    partner), so joining two paths and detecting a closing edge are both
    `O(1)`. Partner entries for interior path cells are stale and unused.
    """

    graph: TraceGraph
    edges: list[EdgeState]
    partner: list[int]
    on_count: int = 0

    @classmethod
    def empty(cls, graph: TraceGraph) -> LoopState:
        return cls(
            graph,
            edges=[EdgeState.UNKNOWN] * len(graph.edge_ends),
            partner=list(range(len(graph.cells))),
        )

    def copy(self) -> LoopState:
        return LoopState(self.graph, self.edges[:], self.partner[:], self.on_count)

    @property
    def cell_count(self) -> int:
        return len(self.graph.cells)

    def assign(self, edge: int, value: EdgeState) -> None:
        """Set one edge and propagate its consequences.

        Raises:
            Contradiction: If the assignment cannot lead to a valid loop.
        """
        dirty: list[int] = []
        self._set_edge(edge, value, dirty)
        self._propagate(dirty)

    def assign_all(self, assignments: list[tuple[int, EdgeState]]) -> None:
        """Set several edges, then propagate their consequences together."""
        dirty = list(range(self.cell_count))
        for edge, value in assignments:
            self._set_edge(edge, value, dirty)
        self._propagate(dirty)

    def _set_edge(self, edge: int, value: EdgeState, dirty: list[int]) -> None:
        """Set an edge, marking its cells dirty and maintaining paths."""
        current = self.edges[edge]
        if current == value:
            return
        if current != EdgeState.UNKNOWN:
            raise Contradiction
        self.edges[edge] = value
        u, v = self.graph.edge_ends[edge]
        dirty += (u, v)
        if value == EdgeState.OFF:
            return

        self.on_count += 1
        if self.partner[u] == v:
            # u and v already bound one path, so this edge closes a loop,
            # which is only valid once the loop covers every cell.
            if self.on_count != self.cell_count:
                raise Contradiction
            return

        # Merge the two paths: their outer ends now partner each other.
        end_u, end_v = self.partner[u], self.partner[v]
        self.partner[end_u], self.partner[end_v] = end_v, end_u

        # Joining the new outer ends would close a loop too early.
        if self.on_count < self.cell_count - 1:
            closing = self.graph.edge_between(end_u, end_v)
            if closing is not None and self.edges[closing] == EdgeState.UNKNOWN:
                self._set_edge(closing, EdgeState.OFF, dirty)

    def _degree_counts(self, i: int) -> tuple[int, int]:
        """Return how many of cell i's edges are ON and UNKNOWN."""
        on = unknown = 0
        for edge in self.graph.edges_of(i):
            match self.edges[edge]:
                case EdgeState.ON:
                    on += 1
                case EdgeState.UNKNOWN:
                    unknown += 1
        return on, unknown

    def _propagate(self, dirty: list[int]) -> None:
        """Force edges at cells whose degree-two requirement is decided.

        A cell with two ON edges turns its remaining edges OFF, and a cell
        with exactly two ON-or-UNKNOWN edges turns them all ON.
        """
        while dirty:
            i = dirty.pop()
            on, unknown = self._degree_counts(i)
            if on > 2 or on + unknown < 2:
                raise Contradiction
            if unknown == 0:
                continue
            if on == 2:
                forced = EdgeState.OFF
            elif on + unknown == 2:
                forced = EdgeState.ON
            else:
                continue
            for edge in self.graph.edges_of(i):
                if self.edges[edge] == EdgeState.UNKNOWN:
                    self._set_edge(edge, forced, dirty)

    def pick_branch_edge(self) -> int | None:
        """Choose an UNKNOWN edge to branch on, or None if none remain.

        Prefer the cell with the fewest unknown edges relative to its ON
        edges, since its choice is the most constrained.
        """
        best_edge, best_score = None, float("inf")
        for i in range(self.cell_count):
            on, unknown = self._degree_counts(i)
            if unknown and unknown - on < best_score:
                best_score = unknown - on
                best_edge = next(
                    e
                    for e in self.graph.edges_of(i)
                    if self.edges[e] == EdgeState.UNKNOWN
                )
        return best_edge

    def shape_at(self, i: int) -> str:
        """Return the trace shape implied by cell i's ON edges."""
        directions = frozenset(
            d
            for d, edge in enumerate(self.graph.cell_edges[i])
            if edge is not None and self.edges[edge] == EdgeState.ON
        )
        return SHAPE_BY_DIRECTIONS[directions]


def known_trace_assignments(
    grid: list[str], graph: TraceGraph
) -> list[tuple[int, EdgeState]]:
    """Translate each undamaged trace into fixed ON and OFF edges."""
    assignments: list[tuple[int, EdgeState]] = []
    for i, (r, c) in enumerate(graph.cells):
        shape_dirs = SHAPE_DIRECTIONS.get(grid[r][c])
        if shape_dirs is None:
            continue
        for direction, edge in enumerate(graph.cell_edges[i]):
            if direction in shape_dirs:
                if edge is None:
                    raise ValueError(f"Trace at {(r, c)} points off the path")
                assignments.append((edge, EdgeState.ON))
            elif edge is not None:
                assignments.append((edge, EdgeState.OFF))
    return assignments


def solve_loop(grid: list[str]) -> dict[Cell, str]:
    """Find the shape of every trace so all traces form one closed loop.

    Args:
        grid: Rectangular board rows.

    Returns:
        The shape of every non-obstruction tile.

    Raises:
        ValueError: If no single closed loop through every trace exists.
    """
    graph = TraceGraph.from_grid(grid)
    root = LoopState.empty(graph)
    root.assign_all(known_trace_assignments(grid, graph))

    # Depth-first search, trying ON before OFF at each branch.
    stack = [root]
    while stack:
        state = stack.pop()
        edge = state.pick_branch_edge()
        if edge is None:
            if state.on_count == state.cell_count:
                return {cell: state.shape_at(i) for i, cell in enumerate(graph.cells)}
            continue
        for value in (EdgeState.OFF, EdgeState.ON):
            child = state.copy()
            try:
                child.assign(edge, value)
            except Contradiction:
                continue
            stack.append(child)
    raise ValueError("No closed loop covers every trace")


def part_one(text: str) -> int:
    domains = deduce_shapes(parse_grid(text))
    return sum(
        print_time(cell, next(iter(shapes)))
        for cell, shapes in domains.items()
        if len(shapes) == 1
    )


def part_two(text: str) -> int:
    loop = solve_loop(parse_grid(text))
    return sum(print_time(cell, shape) for cell, shape in loop.items())


if __name__ == "__main__":
    default_input = Path(__file__).resolve().parents[2] / "input.txt"
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_input
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
