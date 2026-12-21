"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict, deque
from collections.abc import Iterator
from pathlib import Path

type Graph = dict[int, set[int]]
type Point = tuple[int, int]
type Layout = dict[int, Point]

ANCHORS: Layout = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
TARGET_LIGHT = 2026


def parse_graph(text: str) -> Graph:
    """Build an undirected adjacency map from the instruction manual."""
    graph: Graph = defaultdict(set)
    for line in text.splitlines():
        light, neighbours = line.split("-")
        for neighbour in neighbours.split(","):
            graph[int(light)].add(int(neighbour))
            graph[int(neighbour)].add(int(light))
    return graph


def count_wires_from(graph: Graph, start: int) -> dict[int, int]:
    """Return the fewest wires between the start and every light."""
    wire_counts = {start: 0}
    queue = deque([start])
    while queue:
        light = queue.popleft()
        for neighbour in graph[light]:
            if neighbour not in wire_counts:
                wire_counts[neighbour] = wire_counts[light] + 1
                queue.append(neighbour)
    return wire_counts


def lay_out_grid(graph: Graph) -> Layout:
    """Place every light on a square grid in an arbitrary orientation.

    Put one corner at (0, 0) and an adjacent corner at (side, 0). A light at
    (x, y) is then x + y wires from the first corner and (side - x) + y wires
    from the second, so the two counts determine both coordinates.
    """
    # Only corners have exactly two wires.
    origin, *other_corners = (
        light for light, neighbours in graph.items() if len(neighbours) == 2
    )
    from_origin = count_wires_from(graph, origin)
    # The diagonally opposite corner is twice as far as the adjacent ones.
    adjacent = min(other_corners, key=lambda corner: from_origin[corner])
    from_adjacent = count_wires_from(graph, adjacent)
    side = from_origin[adjacent]

    layout = {}
    for light, wire_count in from_origin.items():
        x = (wire_count - from_adjacent[light] + side) // 2
        layout[light] = (x, wire_count - x)
    return layout


def orientations(layout: Layout) -> Iterator[Layout]:
    """Yield the layout in each of its eight rotations and reflections."""
    for _ in range(4):
        yield layout
        # Mirror the layout in the y-axis.
        yield {light: (-x, y) for light, (x, y) in layout.items()}
        # Rotate the layout by a quarter turn about (0, 0).
        layout = {light: (-y, x) for light, (x, y) in layout.items()}


def align_grid(layout: Layout, anchors: Layout) -> Layout:
    """Flip, rotate, and shift the layout to put each anchor in position.

    Args:
        layout: Position of every light, in any orientation.
        anchors: Required positions of the lights that fix the orientation.

    Returns:
        The position of every light once the grid is aligned.

    Raises:
        ValueError: If no orientation puts every anchor in position.
    """
    pivot, (pivot_x, pivot_y) = next(iter(anchors.items()))
    for oriented in orientations(layout):
        # Shift the pivot into position, then check the other anchors.
        shift_x = pivot_x - oriented[pivot][0]
        shift_y = pivot_y - oriented[pivot][1]
        aligned = {
            light: (x + shift_x, y + shift_y) for light, (x, y) in oriented.items()
        }
        if all(aligned[light] == position for light, position in anchors.items()):
            return aligned
    raise ValueError("No orientation matches the anchor positions")


def part_one(text: str) -> int:
    """Return the ID of the light in the middle of the grid."""
    layout = lay_out_grid(parse_graph(text))
    middle = max(x for x, _ in layout.values()) // 2
    return next(
        light for light, position in layout.items() if position == (middle, middle)
    )


def part_two(text: str) -> str:
    """Return the "x,y" position of light 2026 in the aligned grid."""
    layout = lay_out_grid(parse_graph(text))
    x, y = align_grid(layout, ANCHORS)[TARGET_LIGHT]
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
