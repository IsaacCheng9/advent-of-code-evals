"""Advent of Code 2026 Day 9: Peaceful Parlor."""

from collections import deque
from pathlib import Path

type Tile = tuple[int, int]

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
# Map each direction to its row offset, column offset, and opposite direction.
DIRECTIONS = {
    UP: (-1, 0, DOWN),
    RIGHT: (0, 1, LEFT),
    DOWN: (1, 0, UP),
    LEFT: (0, -1, RIGHT),
}
SHAPES = {
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}
PRINT_TIMES = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}


def deduce_traces(grid: list[str]) -> list[str]:
    """Replace every damaged trace that can only be a single shape.

    Track the candidate shapes of each tile. Whenever all candidates of a tile
    agree on whether it connects in a direction, drop the neighbour's
    candidates that disagree, and repeat until nothing changes.

    Args:
        grid: Rows of the mainboard sketch.

    Returns:
        The rows with all deducible traces filled in.

    Raises:
        ValueError: If a tile has no valid shape.
    """
    candidates = {
        (r, c): set(SHAPES) if tile == "." else {tile}
        for r, row in enumerate(grid)
        for c, tile in enumerate(row)
    }
    queue = deque(candidates)
    # Surround the board with obstructions so that edges need no special case.
    for r in range(-1, len(grid) + 1):
        for c in range(-1, len(grid[0]) + 1):
            if (r, c) not in candidates:
                candidates[r, c] = {"#"}
                queue.append((r, c))

    while queue:
        r, c = queue.popleft()
        masks = [SHAPES.get(shape, 0) for shape in candidates[r, c]]
        for direction, (dr, dc, opposite) in DIRECTIONS.items():
            neighbour = (r + dr, c + dc)
            connections = {bool(mask & direction) for mask in masks}
            if neighbour not in candidates or len(connections) > 1:
                continue
            connected = connections.pop()
            remaining = {
                shape
                for shape in candidates[neighbour]
                if bool(SHAPES.get(shape, 0) & opposite) == connected
            }
            if not remaining:
                raise ValueError(f"No valid shape for tile {neighbour}")
            if remaining != candidates[neighbour]:
                candidates[neighbour] = remaining
                queue.append(neighbour)

    return [
        "".join(
            next(iter(candidates[r, c])) if len(candidates[r, c]) == 1 else "."
            for c in range(len(row))
        )
        for r, row in enumerate(grid)
    ]


class Circuit:
    """Track which neighbouring tiles connect while building a single loop.

    Every tile connects to exactly two neighbours, and a loop may only close
    once it contains every tile. Decisions are recorded so that they can be
    undone when a guess turns out to be wrong.
    """

    def __init__(self, grid: list[str]) -> None:
        """Set up undecided links between all adjacent non-obstructions."""
        tiles = {
            (r, c)
            for r, row in enumerate(grid)
            for c, tile in enumerate(row)
            if tile != "#"
        }
        self.links: dict[Tile, dict[Tile, bool | None]] = {
            (r, c): {
                (r + dr, c + dc): None
                for dr, dc, _ in DIRECTIONS.values()
                if (r + dr, c + dc) in tiles
            }
            for r, c in tiles
        }
        # Map each end of a path to its other end. Entries for tiles in the
        # middle of a path are stale and never read.
        self.other_end = {tile: tile for tile in tiles}
        self.connected_count = 0
        self.history: list[tuple[Tile, Tile, Tile, Tile]] = []

    def decide(self, a: Tile, b: Tile, connected: bool) -> bool:
        """Decide a link and everything that follows from it.

        Args:
            a: First tile of the link.
            b: Second tile of the link.
            connected: Whether the two tiles connect.

        Returns:
            Whether the board is still free of contradictions.
        """
        pending = [(a, b, connected)]
        while pending:
            a, b, connected = pending.pop()
            if self.links[a][b] is not None:
                if self.links[a][b] != connected:
                    return False
                continue

            end_a, end_b = self.other_end[a], self.other_end[b]
            self.links[a][b] = self.links[b][a] = connected
            self.history.append((a, b, end_a, end_b))
            if connected:
                self.connected_count += 1
                if end_a == b:
                    # The loop just closed, so it must contain every tile.
                    if self.connected_count != len(self.links):
                        return False
                else:
                    self.other_end[end_a] = end_b
                    self.other_end[end_b] = end_a
                    # Keep the two ends of the path apart, unless joining them
                    # would complete the circuit.
                    if (
                        self.connected_count < len(self.links) - 1
                        and self.links[end_a].get(end_b, False) is None
                    ):
                        pending.append((end_a, end_b, False))

            for tile in (a, b):
                forced = self.forced_links(tile)
                if forced is None:
                    return False
                pending.extend(forced)
        return True

    def forced_links(self, tile: Tile) -> list[tuple[Tile, Tile, bool]] | None:
        """Find decisions forced by a tile needing exactly two connections.

        Args:
            tile: Tile to check.

        Returns:
            The forced decisions, or None if the tile cannot be satisfied.
        """
        states = list(self.links[tile].values())
        connected, undecided = states.count(True), states.count(None)
        if connected > 2 or connected + undecided < 2:
            return None
        if connected < 2 < connected + undecided:
            return []
        return [
            (tile, neighbour, connected < 2)
            for neighbour, state in self.links[tile].items()
            if state is None
        ]

    def undo(self, size: int) -> None:
        """Revert the latest decisions until only the given number remain."""
        while len(self.history) > size:
            a, b, end_a, end_b = self.history.pop()
            if self.links[a][b]:
                self.connected_count -= 1
                self.other_end[end_a], self.other_end[end_b] = a, b
            self.links[a][b] = self.links[b][a] = None

    def undecided(self) -> list[tuple[Tile, Tile]]:
        """List each undecided link once."""
        return [
            (a, b)
            for a, neighbours in self.links.items()
            for b, state in neighbours.items()
            if state is None and a < b
        ]

    def probe(self) -> bool:
        """Rule out link states that contradict, until none are left.

        Returns:
            Whether the board is still free of contradictions.
        """
        progress = True
        while progress:
            progress = False
            for a, b in self.undecided():
                for guess in (True, False):
                    if self.links[a][b] is not None:
                        break
                    size = len(self.history)
                    valid = self.decide(a, b, guess)
                    self.undo(size)
                    if not valid:
                        if not self.decide(a, b, not guess):
                            return False
                        progress = True
        return True

    def solve(self) -> bool:
        """Decide every link, guessing only when probing gets stuck.

        Returns:
            Whether a single loop through every tile exists.
        """
        if not self.probe():
            return False
        undecided = self.undecided()
        if not undecided:
            return True
        size = len(self.history)
        for guess in (True, False):
            if self.decide(*undecided[0], guess) and self.solve():
                return True
            self.undo(size)
        return False


def repair_circuit(grid: list[str]) -> list[str]:
    """Fill in every damaged trace so that all traces form a single loop.

    Args:
        grid: Rows of the mainboard sketch.

    Returns:
        The fully repaired rows.

    Raises:
        ValueError: If the traces cannot form a single loop.
    """
    circuit = Circuit(grid)
    valid = all(
        circuit.decide((r, c), (r + dr, c + dc), bool(SHAPES[tile] & direction))
        for r, row in enumerate(grid)
        for c, tile in enumerate(row)
        if tile in SHAPES
        for direction, (dr, dc, _) in DIRECTIONS.items()
        if (r + dr, c + dc) in circuit.links[r, c]
    )
    if not valid or not circuit.solve():
        raise ValueError("The traces cannot form a single loop")

    tiles_by_mask = {mask: tile for tile, mask in SHAPES.items()}
    return [
        "".join(
            "#"
            if tile == "#"
            else tiles_by_mask[
                sum(
                    direction
                    for direction, (dr, dc, _) in DIRECTIONS.items()
                    if circuit.links[r, c].get((r + dr, c + dc))
                )
            ]
            for c, tile in enumerate(row)
        )
        for r, row in enumerate(grid)
    ]


def total_print_time(grid: list[str]) -> int:
    """Sum the print times of all known traces."""
    return sum(
        PRINT_TIMES.get(tile, 0) * (1 + r + 1000 * c)
        for r, row in enumerate(grid)
        for c, tile in enumerate(row)
    )


def part_one(text: str) -> int | str:
    """Return the print time after deducing as many traces as possible."""
    return total_print_time(deduce_traces(text.split()))


def part_two(text: str) -> int | str | None:
    """Return the print time of the board repaired into a single loop."""
    return total_print_time(repair_circuit(deduce_traces(text.split())))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
