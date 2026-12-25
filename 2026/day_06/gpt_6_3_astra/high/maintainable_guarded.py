from collections import defaultdict, deque
from pathlib import Path

type Wiring = dict[str, set[str]]
type Distances = dict[str, int]


def _parse(text: str) -> Wiring:
    """Build undirected links, counting each wire only once."""
    neighbours: Wiring = defaultdict(set)
    for line in text.splitlines():
        light, connections = line.split("-")
        for other in connections.split(","):
            neighbours[light].add(other)
            neighbours[other].add(light)
    return neighbours


def _distances(neighbours: Wiring, starts: list[str]) -> Distances:
    """Count the fewest wires from each light to its nearest starting light."""
    distance = dict.fromkeys(starts, 0)
    queue = deque(starts)
    while queue:
        light = queue.popleft()
        for other in neighbours[light]:
            if other not in distance:
                distance[other] = distance[light] + 1
                queue.append(other)
    return distance


def part_one(text: str) -> int:
    """Find the unique light furthest from the boundary."""
    neighbours = _parse(text)
    boundary = [light for light, links in neighbours.items() if len(links) < 4]
    distance = _distances(neighbours, boundary)
    return int(max(distance, key=distance.__getitem__))


def _diagonal_coordinate(
    corner_distances: tuple[Distances, Distances], known: dict[str, int], target: str
) -> int:
    """Recover the target's x + y or x - y from the anchors' values."""
    # A corner's Manhattan distance is either x + y or x - y, up to
    # sign and translation. All anchors must agree on the translation.
    for distance in corner_distances:
        for sign in (1, -1):
            offsets = {value - sign * distance[light] for light, value in known.items()}
            if len(offsets) == 1:
                return offsets.pop() + sign * distance[target]
    raise ValueError("No corner matches the given coordinates")


def _locate(text: str, anchors: dict[str, tuple[int, int]], target: str) -> str:
    """Orient the grid using the known coordinates and locate the target."""
    neighbours = _parse(text)
    first, *others = [light for light, links in neighbours.items() if len(links) == 2]

    # Adjacent corners measure different diagonals. The opposite corner
    # measures the same diagonal in reverse and is twice as far away.
    from_first = _distances(neighbours, [first])
    adjacent = min(others, key=from_first.__getitem__)
    corner_distances = (from_first, _distances(neighbours, [adjacent]))

    sums = {light: x + y for light, (x, y) in anchors.items()}
    differences = {light: x - y for light, (x, y) in anchors.items()}
    total = _diagonal_coordinate(corner_distances, sums, target)
    difference = _diagonal_coordinate(corner_distances, differences, target)
    x = (total + difference) // 2
    y = (total - difference) // 2
    return f"{x},{y}"


def part_two(text: str) -> str:
    """Find the coordinates of light 2026 in the oriented grid."""
    anchors = {"1": (47, 30), "2": (29, 59), "3": (56, 35)}
    return _locate(text, anchors, "2026")


if __name__ == "__main__":
    puzzle = Path(__file__).with_name("input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
