from collections import defaultdict, deque
from itertools import permutations, product
from pathlib import Path

type Grid = dict[int, set[int]]
type Point = tuple[int, int]


def _parse(text: str) -> Grid:
    grid = defaultdict(set)
    for line in text.splitlines():
        source, targets = line.split("-")
        light = int(source)
        for other in map(int, targets.split(",")):
            grid[light].add(other)
            grid[other].add(light)
    return grid


def _distances(grid: Grid, starts: list[int]) -> dict[int, int]:
    """Find the shortest wire distance to any starting light."""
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
    """Return the ID of the light furthest from the boundary."""
    grid = _parse(text)
    boundary = [light for light, links in grid.items() if len(links) < 4]
    distances = _distances(grid, boundary)
    return max(distances, key=distances.__getitem__)


def _locate(text: str, anchors: dict[int, Point], target: int) -> str:
    """Recover local coordinates and orient the axes to match the anchors."""
    grid = _parse(text)
    origin, *corners = [light for light, links in grid.items() if len(links) == 2]
    left = _distances(grid, [origin])
    # Pick a corner on the same side by excluding the farther diagonal.
    right_corner = min(corners, key=left.__getitem__)
    right = _distances(grid, [right_corner])
    width = left[right_corner]

    # Solve left = x + y and right = width - x + y.
    positions = {}
    for light in (*anchors, target):
        x = (left[light] - right[light] + width) // 2
        positions[light] = (x, left[light] - x)

    # Try all eight symmetries. Every anchor must require the same translation.
    for i, j in permutations((0, 1)):
        for sx, sy in product((1, -1), repeat=2):
            offsets = {
                (x - sx * positions[light][i], y - sy * positions[light][j])
                for light, (x, y) in anchors.items()
            }
            if len(offsets) == 1:
                dx, dy = offsets.pop()
                point = positions[target]
                return f"{dx + sx * point[i]},{dy + sy * point[j]}"
    raise ValueError("No grid orientation matches the anchors")


def part_two(text: str) -> str:
    """Return the coordinates of light 2026 in the oriented grid."""
    return _locate(text, {1: (47, 30), 2: (29, 59), 3: (56, 35)}, 2026)


if __name__ == "__main__":
    text = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
