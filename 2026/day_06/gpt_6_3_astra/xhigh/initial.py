"""Solve Advent of Code 2026 Day 6, Obscured Airfield."""

import sys
from collections import defaultdict, deque

type Grid = dict[int, set[int]]


def _parse(text: str) -> Grid:
    """Record each wire in both directions."""
    neighbours: Grid = defaultdict(set)
    for line in text.splitlines():
        source, targets = line.split("-")
        light = int(source)
        for other in map(int, targets.split(",")):
            neighbours[light].add(other)
            neighbours[other].add(light)
    return neighbours


def part_one(text: str) -> int | str:
    """Find the light furthest from the boundary of the square grid."""
    neighbours = _parse(text)
    # Start at the boundary and move one ring inwards per step.
    # The innermost ring of an odd square contains only the centre.
    ring = {light for light, links in neighbours.items() if len(links) < 4}
    seen = set()
    while len(ring) > 1:
        seen.update(ring)
        ring = {other for light in ring for other in neighbours[light]} - seen
    return ring.pop()


def _distances(grid: Grid, start: int) -> dict[int, int]:
    """Count the fewest wires from the starting light to each light."""
    distances = {start: 0}
    queue = deque([start])
    while queue:
        light = queue.popleft()
        for other in grid[light]:
            if other not in distances:
                distances[other] = distances[light] + 1
                queue.append(other)
    return distances


def _locate(grid: Grid, anchors: dict[int, tuple[int, int]], target: int) -> str:
    """Find the target coordinates using the lights with known positions."""
    # From the two corners at minimum x, distances equal x + y and x - y
    # up to a constant. Identify each corner by matching all anchor offsets.
    diagonals = {}
    for corner, links in grid.items():
        if len(links) != 2:
            continue
        distances = _distances(grid, corner)
        for sign in (1, -1):
            offsets = {
                x + sign * y - distances[light] for light, (x, y) in anchors.items()
            }
            if len(offsets) == 1:
                diagonals[sign] = distances[target] + offsets.pop()

    total, difference = diagonals[1], diagonals[-1]
    x = (total + difference) // 2
    y = (total - difference) // 2
    return f"{x},{y}"


def part_two(text: str) -> int | str:
    """Find the coordinates of light 2026 in the oriented grid."""
    anchors = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
    return _locate(_parse(text), anchors, 2026)


if __name__ == "__main__":
    text = sys.stdin.read()
    print(part_one(text))
    print(part_two(text))
