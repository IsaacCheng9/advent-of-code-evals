"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

type Adjacency = dict[int, set[int]]
type Point = tuple[int, int]

ORTHOGONAL_STEPS: tuple[Point, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))

PART_TWO_ANCHORS: dict[int, Point] = {
    1: (47, 30),
    2: (29, 59),
    3: (56, 35),
}
PART_TWO_TARGET_LIGHT = 2026


@dataclass(frozen=True, slots=True)
class RigidTransform:
    """Represent a 2D lattice rotation or reflection with translation."""

    xx: int
    xy: int
    yx: int
    yy: int
    offset_x: int = 0
    offset_y: int = 0

    def apply(self, row: int, col: int) -> Point:
        """Map a canonical (row, col) grid coordinate to an oriented (x, y).

        Args:
            row: Canonical grid row index.
            col: Canonical grid column index.

        Returns:
            Transformed (x, y) coordinate pair.
        """
        return (
            self.xx * row + self.xy * col + self.offset_x,
            self.yx * row + self.yy * col + self.offset_y,
        )

    def anchored_at(self, source: Point, target: Point) -> RigidTransform:
        """Return a translated copy that maps source onto target.

        Args:
            source: Canonical (row, col) position of the anchor light.
            target: Desired oriented (x, y) coordinate of the anchor light.

        Returns:
            A RigidTransform with the same orientation and solved translation.
        """
        rotated_x = self.xx * source[0] + self.xy * source[1]
        rotated_y = self.yx * source[0] + self.yy * source[1]
        return RigidTransform(
            xx=self.xx,
            xy=self.xy,
            yx=self.yx,
            yy=self.yy,
            offset_x=target[0] - rotated_x,
            offset_y=target[1] - rotated_y,
        )


# Enumerate the eight symmetries of the square (dihedral group D4).
DIHEDRAL_ORIENTATIONS: tuple[RigidTransform, ...] = (
    # Rotations by 0, 90, 180, and 270 degrees.
    RigidTransform(1, 0, 0, 1),
    RigidTransform(0, -1, 1, 0),
    RigidTransform(-1, 0, 0, -1),
    RigidTransform(0, 1, -1, 0),
    # Reflections across horizontal, vertical, and diagonal axes.
    RigidTransform(1, 0, 0, -1),
    RigidTransform(-1, 0, 0, 1),
    RigidTransform(0, 1, 1, 0),
    RigidTransform(0, -1, -1, 0),
)


def parse_wire_graph(text: str) -> Adjacency:
    """Parse undirected wire connections into an adjacency mapping.

    Args:
        text: Puzzle input with lines formatted as 'id-n1,n2,...'.

    Returns:
        Mapping from each light ID to its set of orthogonally adjacent IDs.

    Raises:
        ValueError: If any non-empty line is missing the '-' separator.
    """
    adjacency: Adjacency = defaultdict(set)
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        left, sep, right = line.partition("-")
        if not sep:
            raise ValueError(f"Line {line_no} is missing '-' separator: {line!r}.")
        node = int(left)
        for neighbor_str in right.split(","):
            neighbor = int(neighbor_str)
            adjacency[node].add(neighbor)
            adjacency[neighbor].add(node)
    return dict(adjacency)


def _take_unique(candidates: set[int], context: str) -> int:
    """Return the sole light ID in candidates or raise a descriptive error.

    Args:
        candidates: Set of candidate light IDs.
        context: Human-readable location description for error messages.

    Returns:
        The unique light ID in candidates.

    Raises:
        ValueError: If candidates does not contain exactly one light ID.
    """
    if len(candidates) != 1:
        raise ValueError(
            f"Expected unique light for {context}, got {sorted(candidates)}."
        )
    return next(iter(candidates))


def _validate_grid_adjacency(
    grid: list[list[int]],
    adjacency: Adjacency,
) -> None:
    """Verify that grid covers every light and matches all wire connections.

    Args:
        grid: Reconstructed 2D grid of light IDs.
        adjacency: Expected undirected adjacency mapping.

    Raises:
        ValueError: If the grid omits lights or disagrees with adjacency.
    """
    height = len(grid)
    width = len(grid[0])
    total_cells = sum(len(row) for row in grid)
    if total_cells != len(adjacency):
        raise ValueError(f"Reconstructed {total_cells} of {len(adjacency)} lights.")

    for row in range(height):
        for col in range(width):
            light_id = grid[row][col]
            expected_neighbors = {
                grid[row + dr][col + dc]
                for dr, dc in ORTHOGONAL_STEPS
                if 0 <= row + dr < height and 0 <= col + dc < width
            }
            if adjacency[light_id] != expected_neighbors:
                raise ValueError(
                    f"Adjacency mismatch at ({row}, {col}) for light {light_id}."
                )


def reconstruct_grid(adjacency: Adjacency) -> list[list[int]]:
    """Unfold an orthogonal grid graph into a 2D table of light IDs.

    Place an arbitrary degree-2 corner at (0, 0) and its two neighbors at
    (0, 1) and (1, 0). Each subsequent interior cell is uniquely determined as
    the unplaced common neighbor of its north and west neighbors, and each new
    border cell is the sole remaining unplaced neighbor of the preceding edge
    cell. Runs in O(V) time for a V-light grid.

    Args:
        adjacency: Undirected adjacency mapping of light IDs.

    Returns:
        Two-dimensional list indexed as grid[row][col].

    Raises:
        ValueError: If the graph is empty or not a valid rectangular grid.
    """
    if not adjacency:
        raise ValueError("Input graph is empty.")
    if len(adjacency) == 1:
        node = next(iter(adjacency))
        if adjacency[node]:
            raise ValueError(f"Single-light graph has invalid edge on {node}.")
        return [[node]]

    corners = [node for node, nbrs in adjacency.items() if len(nbrs) == 2]
    if len(corners) != 4:
        raise ValueError(f"Expected 4 grid corners, found {len(corners)}.")

    top_left = min(corners)
    right, below = sorted(adjacency[top_left])
    placed = {top_left, right, below}

    row_1_second = _take_unique(
        (adjacency[right] & adjacency[below]) - placed,
        f"cell (1, 1) from {right} and {below}",
    )
    placed.add(row_1_second)

    row_0 = [top_left, right]
    row_1 = [below, row_1_second]

    # Walk the first two rows rightwards together until the top-right corner.
    while unplaced := adjacency[row_0[-1]] - placed:
        top_next = _take_unique(unplaced, f"top edge after {row_0[-1]}")
        placed.add(top_next)
        row_0.append(top_next)

        below_next = _take_unique(
            (adjacency[top_next] & adjacency[row_1[-1]]) - placed,
            f"row 1 below {top_next}",
        )
        placed.add(below_next)
        row_1.append(below_next)

    grid = [row_0, row_1]

    # Extend downwards row by row using the left edge and north/west neighbors.
    while unplaced := adjacency[grid[-1][0]] - placed:
        prev_row = grid[-1]
        left_next = _take_unique(unplaced, f"left edge below {prev_row[0]}")
        placed.add(left_next)
        next_row = [left_next]

        for col in range(1, len(prev_row)):
            cell = _take_unique(
                (adjacency[prev_row[col]] & adjacency[next_row[-1]]) - placed,
                f"cell ({len(grid)}, {col})",
            )
            placed.add(cell)
            next_row.append(cell)

        grid.append(next_row)

    _validate_grid_adjacency(grid, adjacency)
    return grid


def find_orientation(
    positions: Mapping[int, Point],
    anchors: Mapping[int, Point],
) -> RigidTransform:
    """Find the unique rigid grid transform matching all anchor coordinates.

    Args:
        positions: Mapping from light ID to canonical (row, col) coordinate.
        anchors: Mapping from anchor light ID to target (x, y) coordinate.

    Returns:
        The unique RigidTransform aligning every anchor light to its target.

    Raises:
        ValueError: If anchors is empty, references missing lights, or does
            not uniquely determine one of the eight D4 orientations.
    """
    if not anchors:
        raise ValueError("At least one anchor is required to orient the grid.")

    missing = [light_id for light_id in anchors if light_id not in positions]
    if missing:
        raise ValueError(f"Anchor light IDs not found in grid: {missing!r}.")

    first_id, first_target = next(iter(anchors.items()))
    first_source = positions[first_id]

    matches: list[RigidTransform] = []
    for orientation in DIHEDRAL_ORIENTATIONS:
        candidate = orientation.anchored_at(first_source, first_target)
        if all(
            candidate.apply(*positions[light_id]) == target
            for light_id, target in anchors.items()
        ):
            matches.append(candidate)

    if len(matches) != 1:
        raise ValueError(
            f"Expected unique orientation matching anchors, found {len(matches)}."
        )
    return matches[0]


def locate_light(
    text: str,
    anchors: Mapping[int, Point],
    target_id: int,
) -> str:
    """Orient the grid from anchor lights and return a target light's position.

    Args:
        text: Puzzle input describing wire connections.
        anchors: Mapping from anchor light ID to target (x, y) coordinate.
        target_id: Light ID whose oriented coordinates should be returned.

    Returns:
        Oriented coordinates formatted as 'x,y'.

    Raises:
        ValueError: If the grid cannot be oriented or target_id is missing.
    """
    grid = reconstruct_grid(parse_wire_graph(text))
    positions = {
        light_id: (row, col)
        for row, line in enumerate(grid)
        for col, light_id in enumerate(line)
    }
    if target_id not in positions:
        raise ValueError(f"Target light {target_id} not found in grid.")

    transform = find_orientation(positions, anchors)
    x, y = transform.apply(*positions[target_id])
    return f"{x},{y}"


def part_one(text: str) -> int:
    """Find the ID of the light in the exact center of the square grid.

    Args:
        text: Puzzle input describing wire connections.

    Returns:
        The ID of the center light.

    Raises:
        ValueError: If the reconstructed grid is not an odd-sized square.
    """
    grid = reconstruct_grid(parse_wire_graph(text))
    height = len(grid)
    width = len(grid[0])
    if height != width or height % 2 == 0:
        raise ValueError(f"Expected an odd-sized square grid, got {height}x{width}.")
    return grid[height // 2][width // 2]


def part_two(text: str) -> str:
    """Find the oriented coordinates of light 2026.

    Args:
        text: Puzzle input describing wire connections.

    Returns:
        The coordinates of light 2026 formatted as 'x,y'.
    """
    return locate_light(text, PART_TWO_ANCHORS, PART_TWO_TARGET_LIGHT)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
