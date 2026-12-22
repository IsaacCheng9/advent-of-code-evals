"""Solve Advent of Code 2026 Day 9: Peaceful Parlor.

Part one narrows each damaged trace to the shapes its neighbours allow. Part
two treats the board as a graph of adjacent trace tiles and decides which edges
belong to the single closed loop, using constraint propagation, probing, and
backtracking.
"""

from collections import deque
from collections.abc import Iterable
from pathlib import Path

type Position = tuple[int, int]
type Direction = tuple[int, int]
type Assignment = tuple[int, bool]

UP: Direction = (-1, 0)
DOWN: Direction = (1, 0)
LEFT: Direction = (0, -1)
RIGHT: Direction = (0, 1)

OBSTRUCTION = "#"
DAMAGED = "."
CONNECTIONS: dict[str, frozenset[Direction]] = {
    "|": frozenset({UP, DOWN}),
    "-": frozenset({LEFT, RIGHT}),
    "F": frozenset({DOWN, RIGHT}),
    "7": frozenset({DOWN, LEFT}),
    "L": frozenset({UP, RIGHT}),
    "J": frozenset({UP, LEFT}),
    OBSTRUCTION: frozenset(),
}
SHAPES = {connections: tile for tile, connections in CONNECTIONS.items()}
PRINT_TIMES = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}
ALL_TRACES = "".join(PRINT_TIMES)


def parse_board(raw_input: str) -> dict[Position, str]:
    """Map each (row, column) position to its tile."""
    return {
        (row, column): tile
        for row, line in enumerate(raw_input.split())
        for column, tile in enumerate(line)
    }


def step(position: Position, direction: Direction) -> Position:
    """Return the position one tile away in the given direction."""
    return position[0] + direction[0], position[1] + direction[1]


def total_print_time(board: dict[Position, str]) -> int:
    """Sum the print times of all known traces, ignoring other tiles."""
    return sum(
        PRINT_TIMES[tile] * (1 + row + 1000 * column)
        for (row, column), tile in board.items()
        if tile in PRINT_TIMES
    )


def compatible_tiles(tiles: str, direction: Direction, neighbours: str) -> str:
    """Keep the tiles that agree with a neighbour about their shared edge.

    Args:
        tiles: Candidate tiles for a position.
        direction: Direction from that position to the neighbour.
        neighbours: Candidate tiles for the neighbour.

    Returns:
        The candidates that connect to the neighbour only if it can connect
        back, and avoid it only if it can avoid them.
    """
    opposite = (-direction[0], -direction[1])
    edge_states = {opposite in CONNECTIONS[tile] for tile in neighbours}
    return "".join(
        tile for tile in tiles if (direction in CONNECTIONS[tile]) in edge_states
    )


def deduce_traces(board: dict[Position, str]) -> dict[Position, str]:
    """Repair the damaged traces that can only be a single shape.

    Args:
        board: Tiles by position.

    Returns:
        The board with every deducible trace filled in.

    Raises:
        ValueError: If no shape fits a damaged trace.
    """
    candidates = {
        position: ALL_TRACES if tile == DAMAGED else tile
        for position, tile in board.items()
    }
    queue = deque(position for position, tile in board.items() if tile == DAMAGED)
    while queue:
        position = queue.popleft()
        remaining = candidates[position]
        for direction in (UP, DOWN, LEFT, RIGHT):
            # Treat everything beyond the board's edge as an obstruction.
            neighbours = candidates.get(step(position, direction), OBSTRUCTION)
            remaining = compatible_tiles(remaining, direction, neighbours)
        if not remaining:
            raise ValueError(f"No shape fits the trace at {position}")
        if remaining != candidates[position]:
            candidates[position] = remaining
            # Revisit the neighbours that this change could narrow further.
            for direction in (UP, DOWN, LEFT, RIGHT):
                neighbour = step(position, direction)
                if len(candidates.get(neighbour, OBSTRUCTION)) > 1:
                    queue.append(neighbour)
    return {
        position: tiles if len(tiles) == 1 else DAMAGED
        for position, tiles in candidates.items()
    }


class LoopSolver:
    """Find the single closed loop that passes through every trace.

    An edge joins two adjacent trace tiles, and its state is True if the loop
    uses it, False if not, and None while undecided. Every trace must end up
    with exactly two used edges.

    Used edges form paths. Both ends of a path store each other in
    `path_ends`, so an edge that closes a loop is found in constant time.
    """

    def __init__(self, board: dict[Position, str]) -> None:
        """Build the graph of undecided edges between adjacent traces."""
        self.board = board
        self.edges: list[tuple[Position, Position]] = []
        self.edges_by_trace: dict[Position, dict[Direction, int]] = {
            position: {} for position, tile in board.items() if tile != OBSTRUCTION
        }
        for trace, trace_edges in self.edges_by_trace.items():
            for direction, opposite in ((DOWN, UP), (RIGHT, LEFT)):
                neighbour = step(trace, direction)
                if neighbour in self.edges_by_trace:
                    trace_edges[direction] = len(self.edges)
                    self.edges_by_trace[neighbour][opposite] = len(self.edges)
                    self.edges.append((trace, neighbour))
        self.edge_ids = {frozenset(ends): i for i, ends in enumerate(self.edges)}

        self.states: list[bool | None] = [None] * len(self.edges)
        self.used_count = 0
        # An isolated trace is a path that starts and ends at itself.
        self.path_ends = {trace: trace for trace in self.edges_by_trace}
        # Record decided edges in order so that guesses can be undone.
        self.history: list[tuple[int, dict[Position, Position]]] = []

    def solve(self) -> dict[Position, str]:
        """Return the fully repaired board.

        Raises:
            ValueError: If no single loop fits the board.
        """
        known_edges = [
            (edge, direction in CONNECTIONS[self.board[trace]])
            for trace, trace_edges in self.edges_by_trace.items()
            if self.board[trace] != DAMAGED
            for direction, edge in trace_edges.items()
        ]
        if not self._assign(known_edges) or not self._search():
            raise ValueError("No single loop fits the board")
        return self.board | {
            trace: SHAPES[
                frozenset(d for d, edge in trace_edges.items() if self.states[edge])
            ]
            for trace, trace_edges in self.edges_by_trace.items()
        }

    def _search(self) -> bool:
        """Decide all edges, guessing only when probing is not enough."""
        if not self._probe():
            return False
        if None not in self.states:
            return True
        edge = self.states.index(None)
        for state in (True, False):
            checkpoint = len(self.history)
            if self._assign([(edge, state)]) and self._search():
                return True
            self._undo_to(checkpoint)
        return False

    def _probe(self) -> bool:
        """Rule out edge states that contradict the board until none do.

        Returns:
            Whether every undecided edge still has a possible state.
        """
        progress = True
        while progress:
            progress = False
            for edge in range(len(self.edges)):
                for state in (True, False):
                    if self.states[edge] is None and not self._is_possible(edge, state):
                        if not self._assign([(edge, not state)]):
                            return False
                        progress = True
        return True

    def _is_possible(self, edge: int, state: bool) -> bool:
        """Test an edge state without keeping its consequences."""
        checkpoint = len(self.history)
        possible = self._assign([(edge, state)])
        self._undo_to(checkpoint)
        return possible

    def _assign(self, assignments: Iterable[Assignment]) -> bool:
        """Decide edges along with every other edge they directly force.

        Args:
            assignments: Pairs of an edge and its state.

        Returns:
            Whether the board is free of contradictions. After a
            contradiction, the caller must undo the partial changes.
        """
        pending = list(assignments)
        while pending:
            edge, state = pending.pop()
            if self.states[edge] is not None:
                if self.states[edge] != state:
                    return False
                continue
            if state:
                forced = self._use_edge(edge)
            else:
                self.states[edge] = False
                self.history.append((edge, {}))
                forced = []
            if forced is None:
                return False
            pending.extend(forced)
            for trace in self.edges[edge]:
                forced = self._forced_by_trace(trace)
                if forced is None:
                    return False
                pending.extend(forced)
        return True

    def _use_edge(self, edge: int) -> list[Assignment] | None:
        """Add an edge to the loop, merging the paths that it connects.

        Args:
            edge: Undecided edge to use.

        Returns:
            The assignments this forces, or None if the edge closes a loop
            that misses some traces.
        """
        first, second = self.edges[edge]
        start, end = self.path_ends[first], self.path_ends[second]
        self.states[edge] = True
        self.used_count += 1
        self.history.append((edge, {start: first, end: second}))
        # A loop through every trace has as many edges as there are traces.
        trace_count = len(self.edges_by_trace)
        if start == second:
            return [] if self.used_count == trace_count else None

        self.path_ends[start] = end
        self.path_ends[end] = start
        # Only the final edge may join the two ends of the same path.
        closing_edge = self.edge_ids.get(frozenset((start, end)))
        if (
            closing_edge is not None
            and self.states[closing_edge] is None
            and self.used_count < trace_count - 1
        ):
            return [(closing_edge, False)]
        return []

    def _forced_by_trace(self, trace: Position) -> list[Assignment] | None:
        """Apply the rule that a trace has exactly two used edges.

        Args:
            trace: Position of the trace to check.

        Returns:
            The assignments this forces, or None if the rule is broken.
        """
        trace_edges = self.edges_by_trace[trace].values()
        used = sum(self.states[edge] is True for edge in trace_edges)
        undecided = [edge for edge in trace_edges if self.states[edge] is None]
        if used > 2 or used + len(undecided) < 2:
            return None
        if used == 2:
            return [(edge, False) for edge in undecided]
        if used + len(undecided) == 2:
            return [(edge, True) for edge in undecided]
        return []

    def _undo_to(self, checkpoint: int) -> None:
        """Revert the newest decisions until the history has this length."""
        while len(self.history) > checkpoint:
            edge, previous_path_ends = self.history.pop()
            if self.states[edge]:
                self.used_count -= 1
            self.states[edge] = None
            self.path_ends.update(previous_path_ends)


def part_one(raw_input: str) -> int:
    """Return the print time of all known and deducible traces."""
    return total_print_time(deduce_traces(parse_board(raw_input)))


def part_two(raw_input: str) -> int:
    """Return the print time of the board repaired as a single loop."""
    return total_print_time(LoopSolver(parse_board(raw_input)).solve())


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
