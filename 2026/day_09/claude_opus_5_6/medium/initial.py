"""Solve Advent of Code 2026 Day 9."""

from collections import deque
from pathlib import Path

UP, DOWN, LEFT, RIGHT = 1, 2, 4, 8
# Pair each direction's bit with its offset and the opposite bit.
DIRECTIONS = (
    (UP, -1, 0, DOWN),
    (DOWN, 1, 0, UP),
    (LEFT, 0, -1, RIGHT),
    (RIGHT, 0, 1, LEFT),
)
SHAPES = {
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}
PRINT_TIMES = {
    UP | DOWN: 2,
    LEFT | RIGHT: 3,
    DOWN | RIGHT: 5,
    DOWN | LEFT: 7,
    UP | RIGHT: 11,
    UP | LEFT: 13,
}


def deduce_shapes(grid: list[str]) -> list[list[list[int]]]:
    """Narrow each tile to the shapes consistent with its neighbours.

    Args:
        grid: Rows of the mainboard sketch.

    Returns:
        The remaining candidate connection masks for each tile, where an
        obstruction has the single candidate 0.
    """
    height, width = len(grid), len(grid[0])
    candidates = [
        [
            list(SHAPES.values()) if char == "." else [SHAPES.get(char, 0)]
            for char in row
        ]
        for row in grid
    ]
    queue = deque((r, c) for r in range(height) for c in range(width))
    while queue:
        r, c = queue.popleft()
        options = candidates[r][c]
        if len(options) == 1:
            continue
        for bit, dr, dc, opposite in DIRECTIONS:
            nr, nc = r + dr, c + dc
            inside = 0 <= nr < height and 0 <= nc < width
            neighbour = candidates[nr][nc] if inside else [0]
            # Keep shapes whose use of this edge the neighbour can match.
            edge_states = {bool(mask & opposite) for mask in neighbour}
            options = [m for m in options if bool(m & bit) in edge_states]
        if not options:
            raise ValueError(f"No shape fits row {r}, column {c}")
        if len(options) < len(candidates[r][c]):
            candidates[r][c] = options
            for _, dr, dc, _ in DIRECTIONS:
                if 0 <= r + dr < height and 0 <= c + dc < width:
                    queue.append((r + dr, c + dc))
    return candidates


def part_one(raw_input: str) -> int | str:
    """Return the print time of all known and deducible traces."""
    return sum(
        PRINT_TIMES[options[0]] * (1 + r + 1000 * c)
        for r, row in enumerate(deduce_shapes(raw_input.split()))
        for c, options in enumerate(row)
        if len(options) == 1 and options[0]
    )


class LoopSolver:
    """Decide which edges between tiles belong to one closed loop.

    Every trace tile uses exactly two of its four edges. Each partial path
    stores its opposite endpoint at both ends, so an edge that would close a
    loop too early is detected in constant time. A trail of overwritten
    values makes tentative assignments cheap to undo.
    """

    def __init__(self, grid: list[str]) -> None:
        """Index the tiles inside a border of obstructions."""
        self.width = len(grid[0]) + 2
        blank = "#" * self.width
        self.tiles = "".join([blank, *(f"#{row}#" for row in grid), blank])
        self.traces = [i for i, char in enumerate(self.tiles) if char != "#"]
        # Edges 2i and 2i + 1 join tile i to its right and lower neighbours.
        # Edges that touch no trace can never be used.
        self.used: list[bool | None] = [False] * (2 * len(self.tiles))
        for tile in self.traces:
            for edge in self.edges_of(tile):
                self.used[edge] = None
        self.path_end = list(range(len(self.tiles)))
        self.used_count = 0
        self.trail: list[tuple[list, int, object]] = []

    def edges_of(self, tile: int) -> tuple[int, int, int, int]:
        """Return the up, down, left, and right edges of a tile."""
        return (
            2 * (tile - self.width) + 1,
            2 * tile + 1,
            2 * (tile - 1),
            2 * tile,
        )

    def store(self, values: list, index: int, value: object) -> None:
        """Overwrite a value and record the old one on the trail."""
        self.trail.append((values, index, values[index]))
        values[index] = value

    def undo(self, mark: int) -> None:
        """Revert every change made since the trail had the given length."""
        while len(self.trail) > mark:
            values, index, old = self.trail.pop()
            if values is self.used and values[index]:
                self.used_count -= 1
            values[index] = old

    def assign(self, assignments: list[tuple[int, bool]]) -> bool:
        """Apply edge states and everything they directly force.

        Args:
            assignments: Pairs of edge and whether the loop uses it.

        Returns:
            Whether the board is still free of contradictions.
        """
        pending = list(assignments)
        while pending:
            edge, state = pending.pop()
            if self.used[edge] is not None:
                if self.used[edge] != state:
                    return False
                continue
            self.store(self.used, edge, state)
            first = edge // 2
            second = first + (self.width if edge % 2 else 1)
            if state:
                self.used_count += 1
                if not self.join(first, second, pending):
                    return False
            for tile in (first, second):
                if self.tiles[tile] == "#":
                    continue
                edges = self.edges_of(tile)
                states = [self.used[e] for e in edges]
                if states.count(True) > 2 or states.count(False) > 2:
                    return False
                # Two edges in either state force the rest into the other.
                if states.count(state) == 2:
                    pending.extend(
                        (e, not state)
                        for e, known in zip(edges, states)
                        if known is None
                    )
        return True

    def join(self, first: int, second: int, pending: list[tuple[int, bool]]) -> bool:
        """Merge the paths ending at two tiles, rejecting early loops."""
        start, end = self.path_end[first], self.path_end[second]
        if start == second:
            return self.used_count == len(self.traces)
        self.store(self.path_end, start, end)
        self.store(self.path_end, end, start)
        # Forbid linking the new path's ends unless that completes the loop.
        if self.used_count < len(self.traces) - 1:
            low, gap = min(start, end), abs(start - end)
            if gap in (1, self.width):
                closing = 2 * low + (gap == self.width)
                # A path of one edge has that same edge between its ends.
                if self.used[closing] is None:
                    pending.append((closing, False))
        return True

    def probe(self) -> bool:
        """Fix edges by testing both states until nothing more is learnt.

        Returns:
            Whether the board is still free of contradictions.
        """
        progress = True
        while progress:
            progress = False
            for edge, known in enumerate(self.used):
                if known is not None or self.used[edge] is not None:
                    continue
                for state in (True, False):
                    mark = len(self.trail)
                    valid = self.assign([(edge, state)])
                    self.undo(mark)
                    if not valid:
                        if not self.assign([(edge, not state)]):
                            return False
                        progress = True
                        break
        return True

    def search(self) -> bool:
        """Complete the loop, guessing only when probing is not enough."""
        if not self.probe():
            return False
        if None not in self.used:
            return True
        edge = self.used.index(None)
        for state in (True, False):
            mark = len(self.trail)
            if self.assign([(edge, state)]) and self.search():
                return True
            self.undo(mark)
        return False

    def solve(self) -> list[str]:
        """Return the repaired rows of the mainboard."""
        clues = []
        for tile, char in enumerate(self.tiles):
            if char != ".":
                mask = SHAPES.get(char, 0)
                clues.extend(
                    (edge, bool(mask & bit))
                    for edge, bit in zip(self.edges_of(tile), (UP, DOWN, LEFT, RIGHT))
                    if edge >= 0 and self.used[edge] is None
                )
        if not self.assign(clues) or not self.search():
            raise ValueError("No single loop fits the mainboard")
        chars = {mask: char for char, mask in SHAPES.items()}
        repaired = list(self.tiles)
        for tile in self.traces:
            up, down, left, right = (bool(self.used[e]) for e in self.edges_of(tile))
            repaired[tile] = chars[up * UP | down * DOWN | left * LEFT | right * RIGHT]
        return [
            "".join(repaired[i + 1 : i + self.width - 1])
            for i in range(self.width, len(repaired) - self.width, self.width)
        ]


def part_two(raw_input: str) -> int | str | None:
    """Return the print time of the mainboard repaired as a single loop."""
    return sum(
        PRINT_TIMES[SHAPES[char]] * (1 + r + 1000 * c)
        for r, row in enumerate(LoopSolver(raw_input.split()).solve())
        for c, char in enumerate(row)
        if char != "#"
    )


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
