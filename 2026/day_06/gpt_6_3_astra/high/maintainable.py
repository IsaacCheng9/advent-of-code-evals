"""Locate lights in a square grid using shortest wire distances."""

from collections import defaultdict, deque
from collections.abc import Iterable
from pathlib import Path

type Grid = dict[int, set[int]]
type Point = tuple[int, int]

ANCHORS = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
TARGET = 2026


def _parse(text: str) -> Grid:
    """Record each wire in both directions."""
    neighbours = defaultdict(set)
    for line in text.splitlines():
        source, targets = line.split("-")
        light = int(source)
        for other in map(int, targets.split(",")):
            neighbours[light].add(other)
            neighbours[other].add(light)
    return neighbours


def _distances(grid: Grid, sources: Iterable[int]) -> dict[int, int]:
    """Count the fewest wires from each light to its nearest source."""
    distance = dict.fromkeys(sources, 0)
    queue = deque(distance)
    while queue:
        light = queue.popleft()
        for neighbour in grid[light]:
            if neighbour not in distance:
                distance[neighbour] = distance[light] + 1
                queue.append(neighbour)
    return distance


def part_one(text: str) -> int:
    """Return the centre light's ID.

    Args:
        text: Wire connections from the instruction manual.

    Returns:
        The unique light furthest from the boundary.
    """
    grid = _parse(text)
    boundary = [light for light, wires in grid.items() if len(wires) < 4]
    depth = _distances(grid, boundary)
    return max(depth, key=depth.__getitem__)


def _locate(grid: Grid, anchors: dict[int, Point], target: int) -> Point:
    """Recover the target's x and y from its sum and difference.

    Measure from the corner with minimum x and y to get x + y minus a
    constant. Measure from the corner with minimum x and maximum y to get
    x - y minus a different constant. Identify each corner by checking
    that all anchors give the same constant.
    """
    corners = [light for light, wires in grid.items() if len(wires) == 2]
    corner_distances = [_distances(grid, [corner]) for corner in corners]

    def diagonal(anchor_values: dict[int, int]) -> int:
        for distance in corner_distances:
            offsets = {
                value - distance[light] for light, value in anchor_values.items()
            }
            if len(offsets) == 1:
                return distance[target] + offsets.pop()
        raise ValueError("No corner matches the anchor coordinates")

    x_plus_y = diagonal({light: x + y for light, (x, y) in anchors.items()})
    x_minus_y = diagonal({light: x - y for light, (x, y) in anchors.items()})
    return (x_plus_y + x_minus_y) // 2, (x_plus_y - x_minus_y) // 2


def part_two(text: str) -> str:
    """Return the coordinates of light 2026 in the oriented grid.

    Args:
        text: Wire connections from the instruction manual.

    Returns:
        The coordinates formatted as 'x,y'.
    """
    x, y = _locate(_parse(text), ANCHORS, TARGET)
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
