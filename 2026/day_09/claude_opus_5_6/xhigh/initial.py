"""Advent of Code 2026 Day 9: Peaceful Parlor."""

from collections import deque
from pathlib import Path

UP, DOWN, LEFT, RIGHT = (-1, 0), (1, 0), (0, -1), (0, 1)
OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}

CONNECTIONS = {
    "|": {UP, DOWN},
    "-": {LEFT, RIGHT},
    "F": {DOWN, RIGHT},
    "7": {DOWN, LEFT},
    "L": {UP, RIGHT},
    "J": {UP, LEFT},
}
SHAPES = {frozenset(directions): shape for shape, directions in CONNECTIONS.items()}
PRINT_TIMES = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}

type Position = tuple[int, int]


def deduce_shapes(grid: list[str]) -> dict[Position, set[str]]:
    """Narrow every trace down to the shapes its neighbours allow.

    Neighbouring tiles must agree on whether the edge they share is connected.
    Whenever all remaining shapes of a tile agree on an edge, drop the shapes
    of the neighbour that disagree, and repeat until nothing changes.

    This is deliberately local: the puzzle's larger example leaves tiles
    unresolved that only reasoning about a whole region could determine.

    Args:
        grid: Rows of the mainboard sketch.

    Returns:
        The remaining candidate shapes for each non-obstruction position.

    Raises:
        ValueError: If some tile has no valid shape.
    """
    candidates = {
        (row, col): set(CONNECTIONS) if tile == "." else {tile}
        for row, line in enumerate(grid)
        for col, tile in enumerate(line)
        if tile != "#"
    }

    queue = deque(candidates)
    queued = set(candidates)
    while queue:
        position = queue.popleft()
        queued.remove(position)
        row, col = position
        shapes = candidates[position]

        allowed = set(shapes)
        for direction, opposite in OPPOSITE.items():
            neighbour = (row + direction[0], col + direction[1])
            # Obstructions and the board's surroundings never connect.
            facing = {
                opposite in CONNECTIONS[shape]
                for shape in candidates.get(neighbour, ())
            } or {False}
            allowed = {
                shape
                for shape in allowed
                if (direction in CONNECTIONS[shape]) in facing
            }

        if not allowed:
            raise ValueError(f"No valid shape for the trace at {position}")
        if allowed == shapes:
            continue

        candidates[position] = allowed
        for d_row, d_col in OPPOSITE:
            neighbour = (row + d_row, col + d_col)
            if neighbour in candidates and neighbour not in queued:
                queue.append(neighbour)
                queued.add(neighbour)

    return candidates


class LoopSolver:
    """Search for a single closed loop that visits every trace.

    The state is whether each pair of neighbouring traces is linked: True,
    False, or None while undecided. Every decision is recorded on a trail so
    that a failed assumption can be rolled back.
    """

    def __init__(self, candidates: dict[Position, set[str]]) -> None:
        """Load the links that the candidate shapes already agree on.

        Args:
            candidates: Remaining shapes per trace, from `deduce_shapes`.

        Raises:
            ValueError: If the known links rule out a single loop.
        """
        self.links: dict[Position, dict[Position, bool | None]] = {
            (row, col): {
                (row + d_row, col + d_col): None
                for d_row, d_col in OPPOSITE
                if (row + d_row, col + d_col) in candidates
            }
            for row, col in candidates
        }
        # Map each end of a linked path to its other end. A lone trace is both
        # ends of its own path. Entries for interior traces are never read.
        self.path_end = {position: position for position in candidates}
        self.linked_count = 0
        # Hold both traces of each decided pair, then the far ends of the
        # paths they were on at the time.
        self.trail: list[tuple[Position, Position, Position, Position]] = []

        for (row, col), shapes in candidates.items():
            for direction in (DOWN, RIGHT):
                neighbour = (row + direction[0], col + direction[1])
                states = {direction in CONNECTIONS[shape] for shape in shapes}
                if neighbour not in candidates or len(states) > 1:
                    continue
                if not self.assign((row, col), neighbour, states.pop()):
                    raise ValueError("The known traces rule out a single loop")

    def assign(self, first: Position, second: Position, linked: bool) -> bool:
        """Decide a link, along with everything that directly follows.

        Args:
            first: One of the two neighbouring traces.
            second: The other trace.
            linked: Whether the traces connect to each other.

        Returns:
            Whether the decision is consistent. After a contradiction, the
            caller must undo the decisions left on the trail.
        """
        pending = [(first, second, linked)]
        while pending:
            first, second, linked = pending.pop()
            current = self.links[first][second]
            if current is not None:
                if current != linked:
                    return False
                continue

            start, end = self.path_end[first], self.path_end[second]
            self.links[first][second] = self.links[second][first] = linked
            self.trail.append((first, second, start, end))
            if linked:
                self.linked_count += 1
                # Only the very last link may join a path to itself.
                if start == second and self.linked_count < len(self.links):
                    return False
                self.path_end[start], self.path_end[end] = end, start
                if (
                    self.linked_count < len(self.links) - 1
                    and self.links[start].get(end, False) is None
                ):
                    pending.append((start, end, False))

            for position in (first, second):
                states = self.links[position]
                degree = sum(state is True for state in states.values())
                undecided = [
                    neighbour for neighbour, state in states.items() if state is None
                ]
                if not degree <= 2 <= degree + len(undecided):
                    return False
                if degree == 2 or degree + len(undecided) == 2:
                    pending.extend(
                        (position, neighbour, degree < 2) for neighbour in undecided
                    )

        return True

    def undo(self, mark: int) -> None:
        """Roll back decisions until the trail is `mark` entries long."""
        while len(self.trail) > mark:
            first, second, start, end = self.trail.pop()
            if self.links[first][second]:
                self.linked_count -= 1
                self.path_end[start], self.path_end[end] = first, second
            self.links[first][second] = self.links[second][first] = None

    def solve(self) -> bool:
        """Decide every remaining link, guessing and backtracking as needed.

        Returns:
            Whether a single loop exists. If so, the links describe it.
        """
        undecided = next(
            (
                (position, neighbour)
                for position, states in self.links.items()
                for neighbour, state in states.items()
                if state is None
            ),
            None,
        )
        if undecided is None:
            return True

        for linked in (True, False):
            mark = len(self.trail)
            if self.assign(*undecided, linked) and self.solve():
                return True
            self.undo(mark)
        return False

    def shapes(self) -> dict[Position, str]:
        """Return the shape of each trace once every link is decided."""
        return {
            (row, col): SHAPES[
                frozenset(
                    (other_row - row, other_col - col)
                    for (other_row, other_col), linked in states.items()
                    if linked
                )
            ]
            for (row, col), states in self.links.items()
        }


def print_time(shapes: dict[Position, str]) -> int:
    """Return the total print time of the given traces."""
    return sum(
        PRINT_TIMES[shape] * (1 + row + 1000 * col)
        for (row, col), shape in shapes.items()
    )


def part_one(text: str) -> int | str:
    """Return the print time of all known and deducible traces."""
    candidates = deduce_shapes(text.split())
    return print_time(
        {
            position: next(iter(shapes))
            for position, shapes in candidates.items()
            if len(shapes) == 1
        }
    )


def part_two(text: str) -> int | str:
    """Return the print time of the board repaired into a single loop."""
    solver = LoopSolver(deduce_shapes(text.split()))
    if not solver.solve():
        raise ValueError("No single loop visits every trace")
    return print_time(solver.shapes())


if __name__ == "__main__":
    puzzle_input = Path(__file__).parents[2] / "input.txt"
    puzzle_text = puzzle_input.read_text()
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
