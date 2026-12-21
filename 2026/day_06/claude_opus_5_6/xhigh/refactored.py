"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict, deque
from itertools import product
from pathlib import Path

type Wiring = dict[int, set[int]]
# Complex numbers hold x in the real part and y in the imaginary part.
type Positions = dict[int, complex]

ANCHORS: Positions = {1: 47 + 30j, 2: 29 + 59j, 3: 56 + 35j}
TARGET_LIGHT = 2026


def parse_wiring(text: str) -> Wiring:
    """Map every light to the lights it is wired to, in both directions."""
    wiring: Wiring = defaultdict(set)
    for line in text.split():
        light, *neighbours = map(int, line.replace("-", ",").split(","))
        wiring[light].update(neighbours)
        for neighbour in neighbours:
            wiring[neighbour].add(light)
    return wiring


def count_wires_from(wiring: Wiring, start: int) -> dict[int, int]:
    """Return the fewest wires between the start and every light."""
    distances = {start: 0}
    queue = deque([start])
    while queue:
        light = queue.popleft()
        for neighbour in wiring[light]:
            if neighbour not in distances:
                distances[neighbour] = distances[light] + 1
                queue.append(neighbour)
    return distances


def lay_out_grid(wiring: Wiring) -> Positions:
    """Place every light relative to the middle, in an arbitrary orientation.

    Take two corners on the same side, with the first as the origin and the
    second at (width, 0). A light at (x, y) is x + y wires from the first and
    (width - x) + y wires from the second. Solving for x and y, then
    subtracting width / 2 from each, gives its offset from the middle.
    """
    # Corners are the only lights with two wires.
    first, *others = (light for light, wires in wiring.items() if len(wires) == 2)
    from_first = count_wires_from(wiring, first)
    # The opposite corner is twice as far away as the two on a shared side.
    second = min(others, key=from_first.__getitem__)
    from_second = count_wires_from(wiring, second)
    width = from_first[second]

    return {
        light: complex(
            (distance - from_second[light]) // 2,
            (distance + from_second[light]) // 2 - width,
        )
        for light, distance in from_first.items()
    }


def locate_light(layout: Positions, anchors: Positions, target: int) -> complex:
    """Return the target's coordinates once the anchors are in position.

    Each anchor implies where the middle of the grid must be, so the correct
    orientation is the one where all the anchors agree.

    Raises:
        ValueError: If no orientation lines up every anchor.
    """
    for flip, turn in product((False, True), (1, 1j, -1, -1j)):
        # Conjugating flips the y-axis; multiplying by 1j is a quarter turn.
        offsets = {
            light: turn * (layout[light].conjugate() if flip else layout[light])
            for light in (*anchors, target)
        }
        middles = {position - offsets[light] for light, position in anchors.items()}
        if len(middles) == 1:
            return middles.pop() + offsets[target]
    raise ValueError("No orientation lines up every anchor")


def part_one(text: str) -> int:
    """Return the ID of the light in the middle of the grid."""
    layout = lay_out_grid(parse_wiring(text))
    return next(light for light, offset in layout.items() if offset == 0)


def part_two(text: str) -> str:
    """Return the "x,y" coordinates of light 2026 in the oriented grid."""
    layout = lay_out_grid(parse_wiring(text))
    position = locate_light(layout, ANCHORS, TARGET_LIGHT)
    return f"{position.real:.0f},{position.imag:.0f}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
