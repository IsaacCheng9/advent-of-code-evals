from collections import defaultdict, deque
from pathlib import Path

type Graph = dict[int, set[int]]


def _parse(text: str) -> Graph:
    """Build an undirected graph, counting each wire once."""
    neighbours: Graph = defaultdict(set)
    for line in text.splitlines():
        source, targets = line.split("-")
        light = int(source)
        for other in map(int, targets.split(",")):
            neighbours[light].add(other)
            neighbours[other].add(light)
    return neighbours


def _distances(graph: Graph, starts: list[int]) -> dict[int, int]:
    """Count the fewest wires from each light to its nearest start."""
    distance = dict.fromkeys(starts, 0)
    queue = deque(starts)
    while queue:
        light = queue.popleft()
        next_distance = distance[light] + 1
        for other in graph[light]:
            if other not in distance:
                distance[other] = next_distance
                queue.append(other)
    return distance


def part_one(text: str) -> int:
    """Find the light furthest from the boundary of the square grid."""
    graph = _parse(text)
    boundary = [light for light, links in graph.items() if len(links) < 4]
    distance = _distances(graph, boundary)
    return max(distance, key=distance.__getitem__)


def _locate(text: str, anchors: dict[int, tuple[int, int]], target: int) -> str:
    """Recover the target's coordinates from two adjacent corners."""
    graph = _parse(text)
    corners = [light for light, links in graph.items() if len(links) == 2]
    first = _distances(graph, [corners.pop()])
    # The opposite corner is twice as far away as either adjacent corner.
    adjacent = min(corners, key=first.__getitem__)
    second = _distances(graph, [adjacent])

    def projection(sign: int) -> int:
        """Find x + y or x - y for the target using the known coordinates."""
        # Adjacent corners measure different diagonals. Reversing the
        # distance accounts for measuring from the opposite end.
        for distance in (first, second):
            for direction in (1, -1):
                offsets = {
                    x + sign * y - direction * distance[light]
                    for light, (x, y) in anchors.items()
                }
                if len(offsets) == 1:
                    return offsets.pop() + direction * distance[target]
        raise ValueError("No corner matches the given coordinates")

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
