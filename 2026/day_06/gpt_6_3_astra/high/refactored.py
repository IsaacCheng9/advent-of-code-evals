from collections import defaultdict, deque
from pathlib import Path

type Grid = dict[str, set[str]]


def _parse(text: str) -> Grid:
    grid: Grid = defaultdict(set)
    for line in text.splitlines():
        light, neighbours = line.split("-")
        for other in neighbours.split(","):
            grid[light].add(other)
            grid[other].add(light)
    return grid


def _distances(grid: Grid, starts: list[str]) -> dict[str, int]:
    """Count wires to the nearest starting light by breadth-first search."""
    distance = dict.fromkeys(starts, 0)
    queue = deque(starts)
    while queue:
        light = queue.popleft()
        for other in grid[light]:
            if other not in distance:
                distance[other] = distance[light] + 1
                queue.append(other)
    return distance


def part_one(text: str) -> int:
    """Find the light furthest from the boundary of the square grid."""
    grid = _parse(text)
    boundary = [light for light, links in grid.items() if len(links) < 4]
    distance = _distances(grid, boundary)
    return int(max(distance, key=distance.__getitem__))


def _locate(text: str, anchors: dict[str, tuple[int, int]], target: str) -> str:
    """Recover the target's coordinates from two adjacent corners."""
    grid = _parse(text)
    corners = [light for light, links in grid.items() if len(links) == 2]
    first = _distances(grid, [corners.pop()])
    # Either nearest corner shares a side with the first.
    adjacent = min(corners, key=first.__getitem__)
    second = _distances(grid, [adjacent])

    def diagonal(sign: int) -> int:
        """Find x + y or x - y at the target."""
        # Each corner measures one diagonal up to a sign and an offset.
        # Adjacent corners measure different diagonals. Use the orientation
        # that gives the same offset at every known light.
        for distance in (first, second):
            for direction in (1, -1):
                offsets = {
                    x + sign * y - direction * distance[light]
                    for light, (x, y) in anchors.items()
                }
                if len(offsets) == 1:
                    return direction * distance[target] + offsets.pop()
        raise ValueError("No orientation matches the given coordinates")

    total = diagonal(1)
    difference = diagonal(-1)
    return f"{(total + difference) // 2},{(total - difference) // 2}"


def part_two(text: str) -> str:
    """Find the coordinates of light 2026 in the oriented grid."""
    return _locate(text, {"1": (47, 30), "2": (29, 59), "3": (56, 35)}, "2026")


if __name__ == "__main__":
    puzzle = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
