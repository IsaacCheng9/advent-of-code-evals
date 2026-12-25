from collections import defaultdict
from collections.abc import Iterator
from itertools import product
from pathlib import Path

type Graph = dict[int, set[int]]
type Point = tuple[int, int]

ANCHORS: dict[int, Point] = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
TARGET = 2026


def _parse(text: str) -> Graph:
    """Build an undirected graph of the wired lights."""
    graph: Graph = defaultdict(set)
    for line in text.splitlines():
        source, targets = line.split("-")
        light = int(source)
        others = [int(target) for target in targets.split(",")]
        graph[light].update(others)
        for other in others:
            graph[other].add(light)
    return graph


def _layers(graph: Graph, start: set[int]) -> Iterator[set[int]]:
    """Yield the lights at each successive distance from the start set."""
    previous: set[int] = set()
    layer = start
    while layer:
        yield layer
        following: set[int] = set().union(*[graph[light] for light in layer])
        # Wires only join lights in the same layer or in consecutive layers.
        following -= layer
        following -= previous
        previous, layer = layer, following


def _locate(graph: Graph, anchors: dict[int, Point], target: int) -> Point:
    """Recover the target's coordinates from the anchors' coordinates.

    The distance from a corner is x + y or x - y, up to a sign and a constant.
    Diagonally opposite corners measure the same diagonal, so any two adjacent
    corners give both diagonals.
    """
    wanted = {target, *anchors}
    corners = [light for light, links in graph.items() if len(links) == 2]

    diagonals: dict[int, int] = {}
    for corner in corners:
        distance = {
            light: depth
            for depth, layer in enumerate(_layers(graph, {corner}))
            for light in wanted & layer
        }
        # The correct signs give every anchor the same constant offset.
        for sign_x, sign_y in product((1, -1), repeat=2):
            offsets = {
                sign_x * x + sign_y * y - distance[light]
                for light, (x, y) in anchors.items()
            }
            if len(offsets) == 1:
                value = distance[target] + offsets.pop()
                # Normalise to x + y (key 1) or x - y (key -1).
                diagonals[sign_x * sign_y] = sign_x * value
        if len(diagonals) == 2:
            total, difference = diagonals[1], diagonals[-1]
            return (total + difference) // 2, (total - difference) // 2

    raise ValueError("The anchors do not match the grid")


def part_one(text: str) -> int:
    """Find the light in the middle of the square grid."""
    graph = _parse(text)
    boundary = {light for light, links in graph.items() if len(links) < 4}
    # Peel the grid ring by ring until only the middle light remains.
    *_, middle = _layers(graph, boundary)
    return middle.pop()


def part_two(text: str) -> str:
    """Find the coordinates of light 2026 in the oriented grid."""
    x, y = _locate(_parse(text), ANCHORS, TARGET)
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle = Path(__file__).with_name("input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
