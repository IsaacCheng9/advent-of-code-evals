from collections import defaultdict, deque
from collections.abc import Iterable
from pathlib import Path

type Grid = dict[int, list[int]]


def _parse(text: str) -> Grid:
    """Build the undirected grid, counting each wire once."""
    neighbours: Grid = defaultdict(list)
    for line in text.splitlines():
        source, targets = line.split("-")
        light = int(source)
        links = neighbours[light]
        for other in map(int, targets.split(",")):
            # Check at most four neighbours, even for a repeated wire.
            if other not in links:
                links.append(other)
                neighbours[other].append(light)
    return neighbours


def _distances(grid: Grid, starts: Iterable[int]) -> dict[int, int]:
    """Count the fewest wires from any starting light to each light."""
    distance = dict.fromkeys(starts, 0)
    queue = deque(distance)
    while queue:
        light = queue.popleft()
        steps = distance[light] + 1
        for other in grid[light]:
            if other not in distance:
                distance[other] = steps
                queue.append(other)
    return distance


def part_one(text: str) -> int:
    """Find the light furthest from the grid boundary."""
    grid = _parse(text)
    boundary = (light for light, links in grid.items() if len(links) < 4)
    distance = _distances(grid, boundary)
    return max(distance, key=distance.__getitem__)


def _locate(text: str, anchors: dict[int, tuple[int, int]], target: int) -> str:
    """Recover the target's coordinates from two adjacent corners."""
    grid = _parse(text)
    corner, *others = (light for light, links in grid.items() if len(links) == 2)
    first = _distances(grid, [corner])

    # Either adjacent corner is closer than the diagonally opposite corner.
    adjacent = min(others, key=first.__getitem__)
    second = _distances(grid, [adjacent])

    def projection(sign: int) -> int:
        # Distances from adjacent corners measure x + y and x - y, in
        # either order and direction. Match the offset at every anchor.
        for distance in (first, second):
            for direction in (1, -1):
                offsets = {
                    x + sign * y - direction * distance[light]
                    for light, (x, y) in anchors.items()
                }
                if len(offsets) == 1:
                    return direction * distance[target] + offsets.pop()
        raise ValueError("No orientation matches the given coordinates")

    total = projection(1)
    difference = projection(-1)
    return f"{(total + difference) // 2},{(total - difference) // 2}"


def part_two(text: str) -> str:
    """Find the coordinates of light 2026 in the oriented grid."""
    return _locate(text, {1: (47, 30), 2: (29, 59), 3: (56, 35)}, 2026)


if __name__ == "__main__":
    puzzle = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
