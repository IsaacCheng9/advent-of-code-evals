"""Solve Advent of Code 2026 Day 6, Obscured Airfield."""

import sys
from collections import defaultdict, deque

type Grid = dict[str, set[str]]
type Point = tuple[int, int]


def _parse(text: str) -> Grid:
    """Record each wire in both directions, keeping light IDs as labels."""
    grid: Grid = defaultdict(set)
    for line in text.splitlines():
        light, targets = line.split("-")
        neighbours = grid[light]
        for other in targets.split(","):
            neighbours.add(other)
            grid[other].add(light)
    return grid


def _distances(grid: Grid, starts: list[str]) -> dict[str, int]:
    """Count wires to the nearest starting light in breadth-first order."""
    distances = dict.fromkeys(starts, 0)
    queue = deque(starts)
    while queue:
        light = queue.popleft()
        for other in grid[light]:
            if other not in distances:
                distances[other] = distances[light] + 1
                queue.append(other)
    return distances


def part_one(text: str) -> int:
    """Find the unique light furthest from the boundary of the square."""
    grid = _parse(text)
    boundary = [light for light, links in grid.items() if len(links) < 4]
    distances = _distances(grid, boundary)
    return int(max(distances, key=distances.__getitem__))


def _locate(grid: Grid, anchors: dict[str, Point], target: str) -> str:
    """Use two adjacent corners to recover the target's coordinates."""
    corners = [light for light, links in grid.items() if len(links) == 2]
    first = _distances(grid, [corners.pop()])
    adjacent = min(corners, key=first.__getitem__)
    second = _distances(grid, [adjacent])

    def diagonal(sign: int) -> int:
        """Find x + y or x - y by matching the known lights."""
        # Distances from adjacent corners measure different diagonals.
        # Subtract each anchor's distance to cancel the unknown origin,
        # then try both directions until all anchors agree on the target.
        for distances in (first, second):
            for direction in (1, -1):
                values = {
                    x + sign * y + direction * (distances[target] - distances[light])
                    for light, (x, y) in anchors.items()
                }
                if len(values) == 1:
                    return values.pop()
        raise ValueError("Inconsistent anchor coordinates")

    total = diagonal(1)
    difference = diagonal(-1)
    x = (total + difference) // 2
    y = (total - difference) // 2
    return f"{x},{y}"


def part_two(text: str) -> str:
    """Find the coordinates of light 2026 in the oriented grid."""
    anchors = {"1": (47, 30), "2": (29, 59), "3": (56, 35)}
    return _locate(_parse(text), anchors, "2026")


if __name__ == "__main__":
    text = sys.stdin.read()
    print(part_one(text))
    print(part_two(text))
