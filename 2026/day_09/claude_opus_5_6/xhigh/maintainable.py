"""Advent of Code 2026 Day 9: Peaceful Parlor.

Part one narrows each damaged trace using only its immediate neighbours. Part
two starts from those shapes and adds the rule that all traces form one loop.
"""

import copy
from collections.abc import Iterable
from pathlib import Path

type Position = tuple[int, int]
type Direction = tuple[int, int]
# Two neighbouring traces, and whether they connect to each other.
type Decision = tuple[Position, Position, bool]

UP, DOWN, LEFT, RIGHT = (-1, 0), (1, 0), (0, -1), (0, 1)
OPPOSITES = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}

SHAPE_DIRECTIONS = {
    "|": frozenset({UP, DOWN}),
    "-": frozenset({LEFT, RIGHT}),
    "F": frozenset({DOWN, RIGHT}),
    "7": frozenset({DOWN, LEFT}),
    "L": frozenset({UP, RIGHT}),
    "J": frozenset({UP, LEFT}),
}
DIRECTIONS_TO_SHAPE = {
    directions: shape for shape, directions in SHAPE_DIRECTIONS.items()
}
BASE_PRINT_TIMES = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}

OBSTRUCTION = "#"
DAMAGED = "."


class ContradictionError(ValueError):
    """Signal that no repair of the board can satisfy the puzzle's rules."""


def step(position: Position, direction: Direction) -> Position:
    """Return the position one tile away in the given direction."""
    return position[0] + direction[0], position[1] + direction[1]


def neighbours(position: Position) -> list[Position]:
    """Return the four adjacent positions, including any off the board."""
    return [step(position, direction) for direction in OPPOSITES]


def connection_options(shapes: Iterable[str], direction: Direction) -> set[bool]:
    """Return whether the shapes connect in a direction.

    The result holds both True and False when the shapes disagree.
    """
    return {direction in SHAPE_DIRECTIONS[shape] for shape in shapes}


def parse_traces(text: str) -> dict[Position, str]:
    """Return the tile at every position that is not an obstruction."""
    return {
        (row, col): tile
        for row, line in enumerate(text.split())
        for col, tile in enumerate(line)
        if tile != OBSTRUCTION
    }


def deduce_shapes(traces: dict[Position, str]) -> dict[Position, set[str]]:
    """Narrow every trace down to the shapes its neighbours allow.

    Neighbouring traces must agree on whether they connect to each other, so
    drop any shape that no remaining shape of a neighbour agrees with. Each
    change can narrow the surrounding traces, so revisit those until nothing
    changes.

    Args:
        traces: Tile at each position that holds a trace.

    Returns:
        The remaining candidate shapes for each trace.

    Raises:
        ContradictionError: If some trace has no valid shape.
    """
    candidates = {
        position: set(SHAPE_DIRECTIONS) if tile == DAMAGED else {tile}
        for position, tile in traces.items()
    }

    pending = set(candidates)
    while pending:
        position = pending.pop()
        allowed = candidates[position]
        for direction, opposite in OPPOSITES.items():
            neighbour = step(position, direction)
            # Nothing connects to an obstruction or past the board's edge.
            options = (
                connection_options(candidates[neighbour], opposite)
                if neighbour in candidates
                else {False}
            )
            allowed = {
                shape
                for shape in allowed
                if (direction in SHAPE_DIRECTIONS[shape]) in options
            }

        if not allowed:
            raise ContradictionError(f"No valid shape for the trace at {position}")
        if allowed != candidates[position]:
            candidates[position] = allowed
            pending |= candidates.keys() & neighbours(position)

    return candidates


class LoopSolver:
    """Connect every trace into a single closed loop.

    Decide, for each pair of neighbouring traces, whether they are linked. Two
    rules turn one decision into others:

    - Every trace has exactly two links.
    - Linked traces form open paths, and a path may only be closed into a loop
      once it contains every trace.

    A solver that raises `ContradictionError` is left partly updated and must
    be discarded.
    """

    def __init__(self, candidates: dict[Position, set[str]]) -> None:
        """Apply every link that the candidate shapes already settle.

        Args:
            candidates: Remaining shapes for each trace.

        Raises:
            ContradictionError: If the settled links rule out a single loop.
        """
        self.linked: dict[Position, set[Position]] = {
            position: set() for position in candidates
        }
        self.undecided = {
            position: candidates.keys() & neighbours(position)
            for position in candidates
        }
        # Map each end of an open path to its other end. A trace without links
        # is a path of its own. Entries for traces inside a path are stale.
        self.other_end = {position: position for position in candidates}
        self.open_paths = len(candidates)

        for position, shapes in candidates.items():
            # The traces above and to the left cover the other two directions.
            for direction in (DOWN, RIGHT):
                neighbour = step(position, direction)
                options = connection_options(shapes, direction)
                if neighbour in candidates and len(options) == 1:
                    self.decide(position, neighbour, options.pop())

    def solve(self) -> dict[Position, str]:
        """Decide every remaining pair, guessing where the rules fall short.

        Returns:
            The shape of each trace in the finished loop.

        Raises:
            ContradictionError: If no single loop visits every trace.
        """
        while pair := self._next_undecided_pair():
            # Guess on a copy so that a wrong guess can simply be discarded.
            # Guesses are rare, which makes copying the whole board affordable.
            guess = copy.deepcopy(self)
            try:
                guess.decide(*pair, True)
                return guess.solve()
            except ContradictionError:
                self.decide(*pair, False)

        return self._shapes()

    def decide(self, first: Position, second: Position, is_linked: bool) -> None:
        """Settle a pair of neighbouring traces and everything that follows.

        Args:
            first: One trace of the pair.
            second: The other trace of the pair.
            is_linked: Whether the two traces connect to each other.

        Raises:
            ContradictionError: If the decision breaks one of the rules.
        """
        pending: list[Decision] = [(first, second, is_linked)]
        while pending:
            first, second, is_linked = pending.pop()
            if second not in self.undecided[first]:
                if (second in self.linked[first]) != is_linked:
                    raise ContradictionError(f"{first} and {second} conflict")
                continue

            self.undecided[first].remove(second)
            self.undecided[second].remove(first)
            if is_linked:
                pending += self._join_paths(first, second)
            pending += self._complete_trace(first)
            pending += self._complete_trace(second)

    def _join_paths(self, first: Position, second: Position) -> list[Decision]:
        """Link two path ends and return the decisions this forces."""
        start, end = self.other_end[first], self.other_end[second]
        if start == second and self.open_paths > 1:
            raise ContradictionError("A loop closed before visiting every trace")

        self.linked[first].add(second)
        self.linked[second].add(first)
        self.other_end[start], self.other_end[end] = end, start
        self.open_paths -= 1

        # Keep the ends of the new path apart while other paths remain.
        if self.open_paths > 1 and end in self.undecided[start]:
            return [(start, end, False)]
        return []

    def _complete_trace(self, position: Position) -> list[Decision]:
        """Return the decisions forced by a trace needing exactly two links."""
        undecided = self.undecided[position]
        missing = 2 - len(self.linked[position])
        if not 0 <= missing <= len(undecided):
            raise ContradictionError(f"{position} cannot have exactly two links")

        if missing == 0:
            return [(position, neighbour, False) for neighbour in undecided]
        if missing == len(undecided):
            return [(position, neighbour, True) for neighbour in undecided]
        return []

    def _next_undecided_pair(self) -> tuple[Position, Position] | None:
        """Return a pair of neighbouring traces that is still undecided."""
        for position, undecided in self.undecided.items():
            for neighbour in undecided:
                return position, neighbour
        return None

    def _shapes(self) -> dict[Position, str]:
        """Return the shape of each trace once every pair is decided."""
        return {
            position: DIRECTIONS_TO_SHAPE[
                frozenset(
                    direction
                    for direction in OPPOSITES
                    if step(position, direction) in linked
                )
            ]
            for position, linked in self.linked.items()
        }


def total_print_time(shapes: dict[Position, str]) -> int:
    """Return the number of microseconds needed to print the given traces."""
    return sum(
        BASE_PRINT_TIMES[shape] * (1 + row + 1000 * col)
        for (row, col), shape in shapes.items()
    )


def part_one(text: str) -> int:
    """Return the print time of all known and deducible traces."""
    candidates = deduce_shapes(parse_traces(text))
    known_shapes = {
        position: next(iter(shapes))
        for position, shapes in candidates.items()
        if len(shapes) == 1
    }
    return total_print_time(known_shapes)


def part_two(text: str) -> int:
    """Return the print time of the board repaired into a single loop."""
    candidates = deduce_shapes(parse_traces(text))
    return total_print_time(LoopSolver(candidates).solve())


if __name__ == "__main__":
    puzzle_input = Path(__file__).parents[2] / "input.txt"
    puzzle_text = puzzle_input.read_text()
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
