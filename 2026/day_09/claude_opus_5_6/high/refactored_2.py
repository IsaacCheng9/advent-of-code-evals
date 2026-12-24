"""Advent of Code 2026 Day 9: Peaceful Parlor."""

from pathlib import Path

# Represent the directions that a trace connects in as a bitmask.
UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
SHAPES = {
    "|": UP | DOWN,
    "-": LEFT | RIGHT,
    "F": DOWN | RIGHT,
    "7": DOWN | LEFT,
    "L": UP | RIGHT,
    "J": UP | LEFT,
}
PRINT_TIMES = {
    SHAPES["|"]: 2,
    SHAPES["-"]: 3,
    SHAPES["F"]: 5,
    SHAPES["7"]: 7,
    SHAPES["L"]: 11,
    SHAPES["J"]: 13,
}


class Mainboard:
    """Repair damaged traces by deciding which adjacent tiles connect.

    Tiles are indexed row by row in flat lists. Each tile has a bitmask of the
    directions it is known to connect in, and another of those still undecided.
    """

    def __init__(self, text: str) -> None:
        """Parse the sketch and deduce every trace with one possible shape."""
        rows = text.split()
        # End each row with an obstruction and add a row of them at the bottom.
        # Stepping off the top or left edge wraps around onto this border.
        self.stride = len(rows[0]) + 1
        tiles = "#".join(rows) + "#" * (self.stride + 1)
        # List each direction with its index offset and opposite direction.
        self.steps = (
            (UP, -self.stride, DOWN),
            (RIGHT, 1, LEFT),
            (DOWN, self.stride, UP),
            (LEFT, -1, RIGHT),
        )

        self.connected = [SHAPES.get(tile, 0) for tile in tiles]
        self.undecided = [0] * len(tiles)
        damaged = [i for i, tile in enumerate(tiles) if tile == "."]
        for tile in damaged:
            for direction, offset, opposite in self.steps:
                if tiles[tile + offset] == ".":
                    self.undecided[tile] |= direction
                elif self.connected[tile + offset] & opposite:
                    self.connected[tile] |= direction
        self._deduce(damaged)

    def _deduce(self, pending: list[int]) -> list[tuple[int, int]]:
        """Apply the rule that every trace connects in two directions.

        Args:
            pending: Tiles to check, which is consumed as a stack.

        Returns:
            The pairs of tiles that were newly connected.
        """
        connected, undecided = self.connected, self.undecided
        links = []
        while pending:
            tile = pending.pop()
            options = undecided[tile]
            if not options:
                continue
            # Reject the remaining options if the tile has both connections, or
            # accept them all if it needs every one of them.
            accept = connected[tile].bit_count() < 2
            if accept and (connected[tile] | options).bit_count() > 2:
                continue

            undecided[tile] = 0
            if accept:
                connected[tile] |= options
            for direction, offset, opposite in self.steps:
                if options & direction:
                    neighbour = tile + offset
                    undecided[neighbour] ^= opposite
                    if accept:
                        connected[neighbour] |= opposite
                        links.append((tile, neighbour))
                    pending.append(neighbour)
        return links

    def complete_loop(self) -> None:
        """Repair the remaining traces so that they all form a single loop.

        Repeatedly rule out links that would join the two ends of a path, as
        this would close a loop too early. The final link that completes the
        full loop is never ruled out, because its tiles have no other options
        and so `_deduce` has already connected them.

        Raises:
            ValueError: If these deductions leave a trace undecided.
        """
        # Map each end of a path to its other end. Entries for tiles in the
        # middle of a path are stale, but those tiles have no undecided links.
        other_end = list(range(len(self.connected)))
        directions = {offset: direction for direction, offset, _ in self.steps}
        links = [
            (tile, tile + offset)
            for direction, offset in ((RIGHT, 1), (DOWN, self.stride))
            for tile, connections in enumerate(self.connected)
            if connections & direction
        ]
        while links:
            pending = []
            for a, b in links:
                start, end = other_end[a], other_end[b]
                other_end[start], other_end[end] = end, start
                if self.undecided[start] & directions.get(end - start, 0):
                    self.undecided[start] ^= directions[end - start]
                    self.undecided[end] ^= directions[start - end]
                    pending += start, end
            links = self._deduce(pending)

        if any(self.undecided):
            raise ValueError("Could not deduce the shape of every trace")

    def print_time(self) -> int:
        """Sum the print times of all traces with a known shape."""
        total = 0
        for tile, shape in enumerate(self.connected):
            if shape and not self.undecided[tile]:
                row, column = divmod(tile, self.stride)
                total += PRINT_TIMES[shape] * (1 + row + 1000 * column)
        return total


def part_one(text: str) -> int:
    """Return the print time after deducing as many traces as possible."""
    return Mainboard(text).print_time()


def part_two(text: str) -> int:
    """Return the print time of the board repaired into a single loop."""
    board = Mainboard(text)
    board.complete_loop()
    return board.print_time()


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
