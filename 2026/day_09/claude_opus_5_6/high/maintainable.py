"""Advent of Code 2026 Day 9: Peaceful Parlor."""

from collections import deque
from pathlib import Path
from typing import NamedTuple

type Position = tuple[int, int]
type Direction = tuple[int, int]
type Board = dict[Position, str]
# Two adjacent tiles, and whether they connect.
type LinkState = tuple[Position, Position, bool]

UP: Direction = (-1, 0)
DOWN: Direction = (1, 0)
LEFT: Direction = (0, -1)
RIGHT: Direction = (0, 1)
DIRECTIONS = (UP, DOWN, LEFT, RIGHT)

OBSTRUCTION = "#"
DAMAGED = "."
TRACE_CONNECTIONS = {
    "|": frozenset({UP, DOWN}),
    "-": frozenset({LEFT, RIGHT}),
    "F": frozenset({DOWN, RIGHT}),
    "7": frozenset({DOWN, LEFT}),
    "L": frozenset({UP, RIGHT}),
    "J": frozenset({UP, LEFT}),
}
TILE_CONNECTIONS = {OBSTRUCTION: frozenset[Direction](), **TRACE_CONNECTIONS}
PRINT_TIMES = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}


def parse_board(text: str) -> Board:
    """Map each position on the mainboard to its tile."""
    return {
        (row, column): tile
        for row, line in enumerate(text.split())
        for column, tile in enumerate(line)
    }


def step(position: Position, direction: Direction) -> Position:
    """Return the adjacent position in the given direction."""
    return position[0] + direction[0], position[1] + direction[1]


def opposite(direction: Direction) -> Direction:
    """Return the direction pointing the other way."""
    return -direction[0], -direction[1]


def total_print_time(board: Board) -> int:
    """Sum the print times of all known traces."""
    return sum(
        PRINT_TIMES[tile] * (1 + row + 1000 * column)
        for (row, column), tile in board.items()
        if tile in PRINT_TIMES
    )


def deduce_traces(board: Board) -> Board:
    """Replace every damaged trace that can only be a single shape.

    Track the candidate shapes of each tile, and drop those that no candidate
    of some neighbour agrees with. Recheck the neighbours of every tile that
    loses a candidate until nothing changes.
    """
    candidates = {
        position: set(TRACE_CONNECTIONS) if tile == DAMAGED else {tile}
        for position, tile in board.items()
    }

    def fits_neighbours(position: Position, shape: str) -> bool:
        """Check that every neighbour has a candidate matching the shape."""
        return all(
            any(
                (opposite(direction) in TILE_CONNECTIONS[other])
                == (direction in TILE_CONNECTIONS[shape])
                # Treat everything beyond the edge as an obstruction.
                for other in candidates.get(step(position, direction), {OBSTRUCTION})
            )
            for direction in DIRECTIONS
        )

    queue = deque(position for position, tile in board.items() if tile == DAMAGED)
    while queue:
        position = queue.popleft()
        remaining = {
            shape for shape in candidates[position] if fits_neighbours(position, shape)
        }
        if remaining != candidates[position]:
            candidates[position] = remaining
            neighbours = (step(position, d) for d in DIRECTIONS)
            queue.extend(n for n in neighbours if board.get(n) == DAMAGED)

    return {
        position: next(iter(shapes)) if len(shapes) == 1 else DAMAGED
        for position, shapes in candidates.items()
    }


class ContradictionError(Exception):
    """Signal that the decided links cannot form a single loop."""


class Decision(NamedTuple):
    """Record a decided link and the path ends from just before it."""

    a: Position
    b: Position
    end_a: Position
    end_b: Position


class Circuit:
    """Decide which adjacent tiles connect to form a single loop.

    Every tile connects to exactly two neighbours, and a loop may only close
    once it contains every tile. Decisions are recorded so that they can be
    undone when a guess turns out to be wrong.

    Attributes:
        links: Whether each tile connects to each of its neighbours, or None
            while that is undecided. Obstructions are left out.
    """

    def __init__(self, board: Board) -> None:
        """Decide the links of all known traces on the board.

        Raises:
            ContradictionError: If the known traces cannot form a single loop.
        """
        tiles = {position for position, tile in board.items() if tile != OBSTRUCTION}
        self.links: dict[Position, dict[Position, bool | None]] = {
            tile: {
                neighbour: None
                for direction in DIRECTIONS
                if (neighbour := step(tile, direction)) in tiles
            }
            for tile in tiles
        }
        # Map each end of a path to its other end. Entries for tiles in the
        # middle of a path are stale and never read.
        self._other_end = {tile: tile for tile in tiles}
        self._connected_count = 0
        self._history: list[Decision] = []

        for position, tile in board.items():
            if tile not in TRACE_CONNECTIONS:
                continue
            for direction in DIRECTIONS:
                neighbour = step(position, direction)
                if neighbour in tiles:
                    connected = direction in TRACE_CONNECTIONS[tile]
                    self._decide(position, neighbour, connected)

    def solve(self) -> None:
        """Decide every link, guessing only when deduction gets stuck.

        Raises:
            ContradictionError: If no single loop contains every tile.
        """
        self._rule_out_contradictions()
        undecided = self._undecided_links()
        if not undecided:
            return

        a, b = undecided[0]
        checkpoint = len(self._history)
        try:
            self._decide(a, b, True)
            self.solve()
            return
        except ContradictionError:
            self._undo_to(checkpoint)
        self._decide(a, b, False)
        self.solve()

    def _rule_out_contradictions(self) -> None:
        """Decide links whose alternative contradicts, until none are left."""
        progress = True
        while progress:
            progress = False
            for a, b in self._undecided_links():
                for guess in (True, False):
                    # Earlier iterations may have decided this link already.
                    if self.links[a][b] is None and self._contradicts(a, b, guess):
                        self._decide(a, b, not guess)
                        progress = True

    def _undecided_links(self) -> list[tuple[Position, Position]]:
        """List each undecided link once."""
        return [
            (a, b)
            for a, neighbours in self.links.items()
            for b, connected in neighbours.items()
            if connected is None and a < b
        ]

    def _contradicts(self, a: Position, b: Position, connected: bool) -> bool:
        """Test whether a decision fails, without keeping its effects."""
        checkpoint = len(self._history)
        try:
            self._decide(a, b, connected)
        except ContradictionError:
            return True
        finally:
            self._undo_to(checkpoint)
        return False

    def _decide(self, a: Position, b: Position, connected: bool) -> None:
        """Decide a link and everything that follows from it.

        Raises:
            ContradictionError: If the decision breaks a rule. Decisions made
                up to that point are kept, so the caller must undo them.
        """
        pending: list[LinkState] = [(a, b, connected)]
        while pending:
            a, b, connected = pending.pop()
            if self.links[a][b] is None:
                decision = self._record(a, b, connected)
                if connected:
                    pending += self._links_closing_early(decision)
                pending += self._links_forced_by_count(a)
                pending += self._links_forced_by_count(b)
            elif self.links[a][b] != connected:
                raise ContradictionError

    def _record(self, a: Position, b: Position, connected: bool) -> Decision:
        """Store a decision, joining the paths of the tiles if connected.

        Raises:
            ContradictionError: If this closes a loop that misses some tiles.
        """
        end_a, end_b = self._other_end[a], self._other_end[b]
        decision = Decision(a, b, end_a, end_b)
        self._history.append(decision)
        self.links[a][b] = self.links[b][a] = connected
        if connected:
            self._connected_count += 1
            self._other_end[end_a], self._other_end[end_b] = end_b, end_a
            closes_loop = end_a == b
            if closes_loop and self._connected_count != len(self.links):
                raise ContradictionError
        return decision

    def _links_closing_early(self, joined: Decision) -> list[LinkState]:
        """Keep the ends of a newly joined path apart.

        Connecting them would close the loop, which is only allowed when that
        is the very last connection.
        """
        end_a, end_b = joined.end_a, joined.end_b
        neighbours = self.links[end_a]
        is_undecided = end_b in neighbours and neighbours[end_b] is None
        would_close_early = self._connected_count < len(self.links) - 1
        if is_undecided and would_close_early:
            return [(end_a, end_b, False)]
        return []

    def _links_forced_by_count(self, tile: Position) -> list[LinkState]:
        """Find decisions forced by a tile needing exactly two connections.

        Raises:
            ContradictionError: If the tile cannot have two connections.
        """
        states = list(self.links[tile].values())
        connected, undecided = states.count(True), states.count(None)
        if connected > 2 or connected + undecided < 2:
            raise ContradictionError

        needs_all_undecided = connected + undecided == 2
        if connected < 2 and not needs_all_undecided:
            return []
        return [
            (tile, neighbour, needs_all_undecided)
            for neighbour, state in self.links[tile].items()
            if state is None
        ]

    def _undo_to(self, checkpoint: int) -> None:
        """Revert the latest decisions until the given number remain."""
        while len(self._history) > checkpoint:
            a, b, end_a, end_b = self._history.pop()
            if self.links[a][b]:
                self._connected_count -= 1
                self._other_end[end_a], self._other_end[end_b] = a, b
            self.links[a][b] = self.links[b][a] = None


def repair_circuit(board: Board) -> Board:
    """Fill in every damaged trace so that all traces form a single loop.

    Raises:
        ContradictionError: If the traces cannot form a single loop.
    """
    circuit = Circuit(board)
    circuit.solve()

    shapes = {directions: shape for shape, directions in TRACE_CONNECTIONS.items()}
    repaired = dict(board)
    for position, neighbours in circuit.links.items():
        connections = frozenset(
            direction
            for direction in DIRECTIONS
            if neighbours.get(step(position, direction))
        )
        repaired[position] = shapes[connections]
    return repaired


def part_one(text: str) -> int:
    """Return the print time after deducing as many traces as possible."""
    return total_print_time(deduce_traces(parse_board(text)))


def part_two(text: str) -> int:
    """Return the print time of the board repaired into a single loop."""
    return total_print_time(repair_circuit(parse_board(text)))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
