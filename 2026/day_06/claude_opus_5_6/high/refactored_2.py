"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict
from pathlib import Path

type Point = tuple[int, int]

ANCHORS: dict[int, Point] = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
TARGET_LIGHT = 2026


def parse_connections(text: str) -> dict[int, set[int]]:
    """Map each light to the lights it is wired to, in both directions."""
    connections: defaultdict[int, set[int]] = defaultdict(set)
    for line in text.split():
        light, *neighbours = map(int, line.replace("-", ",").split(","))
        connections[light].update(neighbours)
        for neighbour in neighbours:
            connections[neighbour].add(light)
    return dict(connections)


def unfold_grid(connections: dict[int, set[int]]) -> list[list[int]]:
    """Arrange the lights into rows, in an arbitrary orientation.

    Lights have two connections at a corner, three along an edge, and four
    inside the grid. Walk along one edge to get the first row, then repeatedly
    step from each row to the next.
    """
    corner = next(light for light, wired in connections.items() if len(wired) == 2)
    row = [corner, min(connections[corner])]
    while len(connections[row[-1]]) == 3:
        row.append(
            next(
                light
                for light in connections[row[-1]]
                if len(connections[light]) < 4 and light != row[-2]
            )
        )

    grid = [row]
    placed = set(row)
    while len(grid) < len(row):
        # The rest of a light's row and the row before it are already placed,
        # so its only unplaced neighbour is the one in the next row.
        grid.append([(connections[light] - placed).pop() for light in grid[-1]])
        placed.update(grid[-1])
    return grid


def locate_light(
    grid: list[list[int]], anchors: dict[int, Point], target: int
) -> Point:
    """Return the target's coordinates once the grid is moved onto the anchors.

    Flips, rotations, and translations preserve linear combinations of offsets.
    Express the target's offset from the first anchor in terms of the other two
    anchors' offsets, then apply the same combination to the real coordinates.

    Args:
        grid: Rows of light IDs in any orientation.
        anchors: Real coordinates of three lights, not in a straight line.
        target: ID of the light to locate.

    Returns:
        The real (x, y) coordinates of the target light.
    """
    positions = {
        light: (x, y) for y, row in enumerate(grid) for x, light in enumerate(row)
    }
    origin, first, second = anchors

    def offset(points: dict[int, Point], light: int) -> Point:
        """Return a light's offset from the origin anchor."""
        return (
            points[light][0] - points[origin][0],
            points[light][1] - points[origin][1],
        )

    # Solve target = (a * first + b * second) / scale with Cramer's rule.
    first_x, first_y = offset(positions, first)
    second_x, second_y = offset(positions, second)
    target_x, target_y = offset(positions, target)
    scale = first_x * second_y - first_y * second_x
    a = target_x * second_y - target_y * second_x
    b = first_x * target_y - first_y * target_x

    first_x, first_y = offset(anchors, first)
    second_x, second_y = offset(anchors, second)
    origin_x, origin_y = anchors[origin]
    return (
        origin_x + (a * first_x + b * second_x) // scale,
        origin_y + (a * first_y + b * second_y) // scale,
    )


def part_one(text: str) -> int:
    """Return the ID of the light in the middle of the grid."""
    grid = unfold_grid(parse_connections(text))
    middle = len(grid) // 2
    return grid[middle][middle]


def part_two(text: str) -> str:
    """Return the target light's coordinates in the correctly oriented grid."""
    grid = unfold_grid(parse_connections(text))
    x, y = locate_light(grid, ANCHORS, TARGET_LIGHT)
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
