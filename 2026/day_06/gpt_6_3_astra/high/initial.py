from collections import defaultdict, deque
from pathlib import Path


def _parse(text: str) -> dict[int, set[int]]:
    neighbours: dict[int, set[int]] = defaultdict(set)
    for line in text.splitlines():
        source, targets = line.split("-")
        light = int(source)
        for other in map(int, targets.split(",")):
            neighbours[light].add(other)
            neighbours[other].add(light)
    return neighbours


def part_one(text: str) -> int:
    """Find the light furthest from the boundary of the square grid."""
    neighbours = _parse(text)

    # Start at every boundary light and visit one ring at a time.
    ring = {light for light, links in neighbours.items() if len(links) < 4}
    seen = ring.copy()
    while len(ring) > 1:
        ring = {other for light in ring for other in neighbours[light]} - seen
        seen.update(ring)

    return ring.pop()


def _distances(neighbours: dict[int, set[int]], corner: int) -> dict[int, int]:
    """Count the fewest wires from a corner to each light."""
    distance = {corner: 0}
    queue = deque([corner])
    while queue:
        light = queue.popleft()
        for other in neighbours[light]:
            if other not in distance:
                distance[other] = distance[light] + 1
                queue.append(other)
    return distance


def _locate(text: str, anchors: dict[int, tuple[int, int]], target: int) -> str:
    """Recover the target's coordinates from two adjacent corners."""
    neighbours = _parse(text)
    distances = [
        _distances(neighbours, light)
        for light, links in neighbours.items()
        if len(links) == 2
    ]

    def projection(sign: int) -> int:
        # Find the corner whose distance equals x + sign * y plus a constant.
        # Use the known lights to determine that constant and the orientation.
        for distance in distances:
            offsets = {
                x + sign * y - distance[light] for light, (x, y) in anchors.items()
            }
            if len(offsets) == 1:
                return distance[target] + offsets.pop()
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
