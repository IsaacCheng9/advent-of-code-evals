"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

type Point = tuple[int, int]
type Anchor = tuple[int, Point]

PART_TWO_ANCHORS: tuple[Anchor, ...] = (
    (1, (47, 30)),
    (2, (29, 59)),
    (3, (56, 35)),
)
PART_TWO_TARGET = 2026


@dataclass(frozen=True, slots=True)
class GridTransform:
    """Rigid grid isometry combining a dihedral symmetry and translation."""

    swap_axes: bool
    sign_x: int
    sign_y: int
    offset_x: int = 0
    offset_y: int = 0

    def apply(self, point: Point) -> Point:
        """Map a canonical (row, col) position to oriented (x, y).

        Args:
            point: Canonical (row, col) coordinate in the unfolded grid.

        Returns:
            Oriented (x, y) coordinate after rotation/reflection and shift.
        """
        row, col = point
        first, second = (col, row) if self.swap_axes else (row, col)
        return (
            self.sign_x * first + self.offset_x,
            self.sign_y * second + self.offset_y,
        )


def parse_graph(text: str) -> dict[int, set[int]]:
    """Parse undirected wire connections into an adjacency mapping.

    Args:
        text: Puzzle input with lines formatted as 'id-n1,n2,...'.

    Returns:
        Mapping from each light ID to its set of orthogonally adjacent IDs.
    """
    adjacency: dict[int, set[int]] = defaultdict(set)
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        left, right = line.split("-", maxsplit=1)
        node = int(left)
        neighbours = adjacency[node]
        for neighbour_str in right.split(","):
            neighbour = int(neighbour_str)
            neighbours.add(neighbour)
            adjacency[neighbour].add(node)
    return dict(adjacency)


def unfold_grid(adjacency: dict[int, set[int]]) -> list[list[int]]:
    """Unfold an N x N orthogonal wire graph into a 2D list of light IDs.

    Starts at an arbitrary corner (degree 2), traces the top edge to an
    adjacent corner, and builds each subsequent row from the unique unplaced
    neighbour below each light in the row above.

    Args:
        adjacency: Mapping from each light ID to its orthogonal neighbours.

    Returns:
        2D list of light IDs ordered by canonical (row, col) coordinates.

    Raises:
        ValueError: If the graph is empty or does not form a valid square grid.
    """
    if not adjacency:
        raise ValueError("Input graph is empty.")
    if len(adjacency) == 1:
        return [[next(iter(adjacency))]]

    corners = [node for node, nbrs in adjacency.items() if len(nbrs) == 2]
    if len(corners) != 4:
        raise ValueError(f"Expected 4 grid corners, found {len(corners)}.")

    start = min(corners)
    first_step = min(adjacency[start])
    top_row = [start, first_step]
    placed = {start, first_step}

    # For any N x N grid with N >= 3, a non-corner top-edge light has one
    # unplaced interior neighbour (degree 4) and one unplaced top-edge
    # neighbour (degree 2 or 3). For N == 2, first_step already has degree 2.
    while len(adjacency[top_row[-1]]) != 2:
        candidates = [
            node
            for node in adjacency[top_row[-1]]
            if node not in placed and len(adjacency[node]) < 4
        ]
        if len(candidates) != 1:
            raise ValueError(
                f"Expected unique top-edge step from {top_row[-1]}, "
                f"found {candidates!r}."
            )
        next_node = candidates[0]
        top_row.append(next_node)
        placed.add(next_node)

    rows = [top_row]
    while True:
        prev_row = rows[-1]
        # Every light in a completed row has either zero unplaced neighbours
        # (at the bottom edge) or one unplaced neighbour directly below it.
        if not any(node not in placed for node in adjacency[prev_row[0]]):
            break
        next_row: list[int] = []
        for above in prev_row:
            unplaced = [node for node in adjacency[above] if node not in placed]
            if len(unplaced) != 1:
                raise ValueError(
                    f"Expected unique light below {above}, found {unplaced!r}."
                )
            next_row.append(unplaced[0])
        placed.update(next_row)
        rows.append(next_row)

    if len(placed) != len(adjacency):
        raise ValueError(f"Placed {len(placed)} of {len(adjacency)} lights.")
    if len(rows) != len(top_row):
        raise ValueError(f"Expected a square grid, got {len(rows)}x{len(top_row)}.")
    return rows


def find_transform(
    positions: dict[int, Point],
    anchors: Sequence[Anchor],
) -> GridTransform:
    """Find the unique rigid grid transform matching all anchor lights.

    Enumerates all 8 dihedral symmetries (axis swap times x/y sign flips),
    solves the translation from the first anchor, and keeps transforms that
    place every anchor at its target coordinate.

    Args:
        positions: Mapping from light ID to canonical (row, col) coordinates.
        anchors: Non-empty sequence of (light_id, (x, y)) target positions.

    Returns:
        The unique GridTransform aligning canonical coordinates to target ones.

    Raises:
        ValueError: If anchors is empty, an anchor ID is missing, or the
            anchors do not uniquely determine a rigid transform.
    """
    if not anchors:
        raise ValueError("At least one anchor is required.")
    for light_id, _ in anchors:
        if light_id not in positions:
            raise ValueError(f"Anchor light {light_id} not found in grid.")

    ref_id, (ref_x, ref_y) = anchors[0]
    ref_pos = positions[ref_id]

    matches: list[GridTransform] = []
    for swap_axes in (False, True):
        for sign_x in (1, -1):
            for sign_y in (1, -1):
                linear = GridTransform(swap_axes, sign_x, sign_y)
                rx, ry = linear.apply(ref_pos)
                candidate = GridTransform(
                    swap_axes,
                    sign_x,
                    sign_y,
                    ref_x - rx,
                    ref_y - ry,
                )
                if all(
                    candidate.apply(positions[light_id]) == target
                    for light_id, target in anchors
                ):
                    matches.append(candidate)

    if len(matches) != 1:
        raise ValueError(
            f"Expected unique orientation matching anchors, found {len(matches)}."
        )
    return matches[0]


def locate_light(
    text: str,
    anchors: Sequence[Anchor],
    target_id: int,
) -> str:
    """Orient the unfolded grid using anchors and locate a target light.

    Args:
        text: Puzzle input describing wire connections.
        anchors: Sequence of (light_id, (x, y)) pairs fixing grid orientation.
        target_id: Light ID whose oriented coordinates should be returned.

    Returns:
        Oriented coordinates formatted as 'x,y'.

    Raises:
        ValueError: If the grid cannot be oriented uniquely or target_id is
            not present in the grid.
    """
    grid = unfold_grid(parse_graph(text))
    positions = {
        light_id: (row_idx, col_idx)
        for row_idx, row in enumerate(grid)
        for col_idx, light_id in enumerate(row)
    }
    if target_id not in positions:
        raise ValueError(f"Target light {target_id} not found in grid.")

    transform = find_transform(positions, anchors)
    x, y = transform.apply(positions[target_id])
    return f"{x},{y}"


def part_one(text: str) -> int:
    """Return the ID of the light in the exact centre of the square grid.

    Args:
        text: Puzzle input describing wire connections.

    Returns:
        The ID of the centre light.

    Raises:
        ValueError: If the grid does not have an odd side length.
    """
    grid = unfold_grid(parse_graph(text))
    size = len(grid)
    if size % 2 == 0:
        raise ValueError(f"Expected odd grid size for a unique centre, got {size}.")
    mid = size // 2
    return grid[mid][mid]


def part_two(text: str) -> str:
    """Return the oriented coordinates of light 2026.

    Args:
        text: Puzzle input describing wire connections.

    Returns:
        The coordinates of light 2026 formatted as 'x,y'.
    """
    return locate_light(text, PART_TWO_ANCHORS, PART_TWO_TARGET)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parent / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
