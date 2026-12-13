"""Advent of Code 2026 Day 6: Obscured Airfield."""

import sys
from collections import deque
from pathlib import Path

type Point = tuple[int, int]
type Matrix = tuple[Point, Point]

ANCHORS: dict[int, Point] = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
TARGET = 2026

# The eight symmetries of the square as matrices ((a, b), (c, d)).
ORIENTATIONS: list[Matrix] = [
    ((1, 0), (0, 1)),
    ((0, -1), (1, 0)),
    ((-1, 0), (0, -1)),
    ((0, 1), (-1, 0)),
    ((1, 0), (0, -1)),
    ((-1, 0), (0, 1)),
    ((0, 1), (1, 0)),
    ((0, -1), (-1, 0)),
]


def parse(text: str) -> dict[int, list[int]]:
    """Build an undirected adjacency list from the instruction manual."""
    adj: dict[int, list[int]] = {}
    for line in text.split():
        head, _, rest = line.partition("-")
        a = int(head)
        adj.setdefault(a, [])
        for b in map(int, filter(None, rest.split(","))):
            adj[a].append(b)
            adj.setdefault(b, []).append(a)
    return adj


def distances(adj: dict[int, list[int]], start: int) -> dict[int, int]:
    """Return BFS hop counts from start to every reachable light."""
    dist = {start: 0}
    queue = deque([start])
    while queue:
        u = queue.popleft()
        for v in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                queue.append(v)
    return dist


def embed(adj: dict[int, list[int]]) -> tuple[dict[int, Point], int]:
    """Assign grid coordinates to every light.

    Corners are the only lights with two neighbours. Put corner A at (0, 0)
    and an adjacent corner B at (side, 0). Grid distance equals Manhattan
    distance, so d_A = x + y and d_B = side - x + y, which solve uniquely
    for x and y.

    Returns:
        The coordinate map and the side length (number of lights minus one).
    """
    corners = [n for n, nbrs in adj.items() if len(nbrs) == 2]
    dist_a = distances(adj, corners[0])
    side, corner_b = min((dist_a[c], c) for c in corners[1:])
    dist_b = distances(adj, corner_b)
    coords = {
        n: ((da - dist_b[n] + side) // 2, (da + dist_b[n] - side) // 2)
        for n, da in dist_a.items()
    }
    return coords, side


def part_one(text: str) -> int:
    """Return the ID of the light in the middle of the grid."""
    coords, side = embed(parse(text))
    middle = (side // 2, side // 2)
    return next(n for n, p in coords.items() if p == middle)


def transform(point: Point, origin: Point, matrix: Matrix, target: Point) -> Point:
    """Rotate point about origin by matrix, then move origin onto target."""
    (a, b), (c, d) = matrix
    dx, dy = point[0] - origin[0], point[1] - origin[1]
    return target[0] + a * dx + b * dy, target[1] + c * dx + d * dy


def part_two(text: str) -> str:
    """Return the coordinates of light 2026 once correctly oriented."""
    coords, _ = embed(parse(text))
    origin, target = coords[1], ANCHORS[1]
    for matrix in ORIENTATIONS:
        if all(
            transform(coords[n], origin, matrix, target) == p
            for n, p in ANCHORS.items()
        ):
            x, y = transform(coords[TARGET], origin, matrix, target)
            return f"{x},{y}"
    raise ValueError("No orientation matches the anchors.")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parents[2] / "input.txt"
    data = Path(path).read_text()
    print(part_one(data))
    print(part_two(data))
