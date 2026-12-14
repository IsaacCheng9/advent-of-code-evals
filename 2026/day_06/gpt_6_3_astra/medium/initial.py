from collections import defaultdict, deque
from itertools import permutations
from math import isqrt
from pathlib import Path


def _parse(text: str) -> dict[int, set[int]]:
    neighbours = defaultdict(set)
    for line in text.splitlines():
        source, targets = line.split("-")
        light = int(source)
        for other in map(int, targets.split(",")):
            neighbours[light].add(other)
            neighbours[other].add(light)
    return neighbours


def _distances(neighbours: dict[int, set[int]], starts: list[int]) -> dict[int, int]:
    """Find each light's distance to its nearest starting light."""
    queue = deque(starts)
    distances = dict.fromkeys(starts, 0)
    while queue:
        current = queue.popleft()
        for other in neighbours[current]:
            if other not in distances:
                distances[other] = distances[current] + 1
                queue.append(other)
    return distances


def part_one(text: str) -> int | str:
    """Return the ID of the light furthest from the grid boundary."""
    neighbours = _parse(text)

    # Start at every edge and corner to visit concentric rings in order.
    boundary = [light for light, links in neighbours.items() if len(links) < 4]
    distances = _distances(neighbours, boundary)
    return max(distances, key=distances.__getitem__)


def _locate(text: str, anchors: dict[int, tuple[int, int]], target: int) -> str:
    """Try each directed side as the x-axis and translate to match the anchors."""
    neighbours = _parse(text)
    side = isqrt(len(neighbours)) - 1
    corners = [light for light, links in neighbours.items() if len(links) == 2]
    distances = {corner: _distances(neighbours, [corner]) for corner in corners}

    for origin, right in permutations(corners, 2):
        if distances[origin][right] != side:
            continue

        # Solve the two Manhattan distances x + y and side - x + y.
        positions = {}
        for light in (*anchors, target):
            distance = distances[origin][light]
            x = (distance - distances[right][light] + side) // 2
            positions[light] = (x, distance - x)

        offsets = {
            (x - positions[light][0], y - positions[light][1])
            for light, (x, y) in anchors.items()
        }
        if len(offsets) == 1:
            dx, dy = offsets.pop()
            x, y = positions[target]
            return f"{x + dx},{y + dy}"
    raise ValueError("No grid orientation matches the anchors")


def part_two(text: str) -> int | str:
    """Return the coordinates of light 2026 in the oriented grid."""
    return _locate(text, {1: (47, 30), 2: (29, 59), 3: (56, 35)}, 2026)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text()
    print(part_one(text))
    print(part_two(text))
