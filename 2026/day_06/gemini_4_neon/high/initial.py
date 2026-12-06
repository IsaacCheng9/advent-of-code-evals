"""Solve Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict, deque
from pathlib import Path


def parse_graph(text: str) -> dict[int, set[int]]:
    """Parse undirected wire connections into an adjacency mapping.

    Args:
        text: Puzzle input containing lines formatted as 'id-n1,n2,...'.

    Returns:
        Mapping from each light ID to the set of orthogonally adjacent light
        IDs.
    """
    adjacency: dict[int, set[int]] = defaultdict(set)
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        left, right = line.split("-", maxsplit=1)
        node = int(left)
        for neighbor_str in right.split(","):
            neighbor = int(neighbor_str)
            adjacency[node].add(neighbor)
            adjacency[neighbor].add(node)
    return dict(adjacency)


def part_one(text: str) -> int | str:
    """Find the ID of the light in the exact center of the square grid.

    In an N x N square grid (odd N), the shortest-path distance from any light
    at (r, c) to the boundary (nodes with degree < 4) is
    min(r, c, N - 1 - r, N - 1 - c). Multi-source BFS from the boundary peaks
    uniquely at the center light ((N - 1) // 2, (N - 1) // 2).

    Args:
        text: Puzzle input describing wire connections.

    Returns:
        The ID of the center light.

    Raises:
        ValueError: If the graph is empty or does not have a unique center.
    """
    adjacency = parse_graph(text)
    if not adjacency:
        raise ValueError("Input graph is empty.")

    # Boundary lights have degree 2 (corners) or 3 (edges) in an N x N grid.
    boundary = [node for node, nbrs in adjacency.items() if len(nbrs) < 4]
    distances: dict[int, int] = {node: 0 for node in boundary}
    queue: deque[int] = deque(boundary)

    while queue:
        node = queue.popleft()
        next_dist = distances[node] + 1
        for neighbor in adjacency[node]:
            if neighbor not in distances:
                distances[neighbor] = next_dist
                queue.append(neighbor)

    if len(distances) != len(adjacency):
        raise ValueError("Graph is disconnected or has no boundary nodes.")

    max_dist = max(distances.values())
    centers = [node for node, dist in distances.items() if dist == max_dist]
    if len(centers) != 1:
        raise ValueError(f"Expected a unique center, found {centers!r}.")
    return centers[0]


DIHEDRAL_TRANSFORMS: tuple[tuple[int, int, int, int], ...] = (
    (1, 0, 0, 1),
    (0, -1, 1, 0),
    (-1, 0, 0, -1),
    (0, 1, -1, 0),
    (1, 0, 0, -1),
    (-1, 0, 0, 1),
    (0, 1, 1, 0),
    (0, -1, -1, 0),
)

PART_TWO_ANCHORS: tuple[tuple[int, tuple[int, int]], ...] = (
    (1, (47, 30)),
    (2, (29, 59)),
    (3, (56, 35)),
)
PART_TWO_TARGET = 2026


def embed_grid(adjacency: dict[int, set[int]]) -> dict[int, tuple[int, int]]:
    """Embed a grid graph into canonical integer (row, col) coordinates.

    Picks an arbitrary corner (degree 2) as (0, 0), places its two neighbors at
    (0, 1) and (1, 0), and uniquely determines every remaining light via shared
    neighbors and single unplaced edge neighbors.

    Args:
        adjacency: Mapping from each light ID to its orthogonal neighbors.

    Returns:
        Mapping from each light ID to its (row, col) grid coordinate.

    Raises:
        ValueError: If the adjacency mapping does not form a valid grid.
    """
    if not adjacency:
        raise ValueError("Input graph is empty.")
    if len(adjacency) == 1:
        node = next(iter(adjacency))
        return {node: (0, 0)}

    corners = [node for node, nbrs in adjacency.items() if len(nbrs) == 2]
    if len(corners) != 4:
        raise ValueError(f"Expected 4 grid corners, found {len(corners)}.")

    start = min(corners)
    n1, n2 = sorted(adjacency[start])
    grid: dict[tuple[int, int], int] = {(0, 0): start, (0, 1): n1, (1, 0): n2}
    coords: dict[int, tuple[int, int]] = {
        start: (0, 0),
        n1: (0, 1),
        n2: (1, 0),
    }

    def common_unplaced(a: int, b: int) -> int:
        candidates = (adjacency[a] & adjacency[b]) - coords.keys()
        if len(candidates) != 1:
            raise ValueError(
                f"Expected unique common neighbor for {a} and {b}, got {candidates!r}."
            )
        return next(iter(candidates))

    node_11 = common_unplaced(n1, n2)
    grid[(1, 1)] = node_11
    coords[node_11] = (1, 1)

    # Walk across rows 0 and 1 simultaneously until the top-right corner.
    col = 1
    while True:
        remaining = adjacency[grid[(0, col)]] - coords.keys()
        if not remaining:
            break
        if len(remaining) != 1:
            raise ValueError(
                f"Ambiguous top edge continuation at col {col}: {remaining!r}."
            )
        top_next = next(iter(remaining))
        col += 1
        grid[(0, col)] = top_next
        coords[top_next] = (0, col)

        below_next = common_unplaced(top_next, grid[(1, col - 1)])
        grid[(1, col)] = below_next
        coords[below_next] = (1, col)

    width = col + 1

    # Walk down the remaining rows using the left edge and common neighbors.
    row = 1
    while True:
        remaining = adjacency[grid[(row, 0)]] - coords.keys()
        if not remaining:
            break
        if len(remaining) != 1:
            raise ValueError(
                f"Ambiguous left edge continuation at row {row}: {remaining!r}."
            )
        left_next = next(iter(remaining))
        row += 1
        grid[(row, 0)] = left_next
        coords[left_next] = (row, 0)

        for c in range(1, width):
            cell = common_unplaced(grid[(row - 1, c)], grid[(row, c - 1)])
            grid[(row, c)] = cell
            coords[cell] = (row, c)

    if len(coords) != len(adjacency):
        raise ValueError(f"Embedded {len(coords)} of {len(adjacency)} lights.")

    for (r, c), node in grid.items():
        expected = {
            grid[(r + dr, c + dc)]
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
            if (r + dr, c + dc) in grid
        }
        if adjacency[node] != expected:
            raise ValueError(f"Adjacency mismatch at {(r, c)} for light {node}.")

    return coords


def locate_light(
    text: str,
    anchors: tuple[tuple[int, tuple[int, int]], ...],
    target_id: int,
) -> str:
    """Orient the grid from anchor coordinates and locate a target light.

    Args:
        text: Puzzle input describing wire connections.
        anchors: Sequence of (light_id, (x, y)) pairs fixing grid orientation.
        target_id: Light ID whose oriented coordinates should be returned.

    Returns:
        Oriented coordinates formatted as 'x,y'.

    Raises:
        ValueError: If anchors do not uniquely determine a rigid grid
            isometry or if an ID is missing from the graph.
    """
    adjacency = parse_graph(text)
    coords = embed_grid(adjacency)

    anchor_id_0, (target_x0, target_y0) = anchors[0]
    if anchor_id_0 not in coords:
        raise ValueError(f"Anchor light {anchor_id_0} not found in grid.")
    r0, c0 = coords[anchor_id_0]

    matches: list[tuple[int, int, int, int, int, int]] = []
    for a, b, c, d in DIHEDRAL_TRANSFORMS:
        tx = target_x0 - (a * r0 + b * c0)
        ty = target_y0 - (c * r0 + d * c0)
        if all(
            anchor_id in coords
            and (
                a * coords[anchor_id][0] + b * coords[anchor_id][1] + tx,
                c * coords[anchor_id][0] + d * coords[anchor_id][1] + ty,
            )
            == target_xy
            for anchor_id, target_xy in anchors
        ):
            matches.append((a, b, c, d, tx, ty))

    if len(matches) != 1:
        raise ValueError(
            f"Expected unique orientation matching anchors, found {len(matches)}."
        )

    if target_id not in coords:
        raise ValueError(f"Target light {target_id} not found in grid.")

    a, b, c, d, tx, ty = matches[0]
    tr, tc = coords[target_id]
    x = a * tr + b * tc + tx
    y = c * tr + d * tc + ty
    return f"{x},{y}"


def part_two(text: str) -> str:
    """Find the oriented coordinates of light 2026.

    Args:
        text: Puzzle input describing wire connections.

    Returns:
        The coordinates of light 2026 formatted as 'x,y'.
    """
    return locate_light(text, PART_TWO_ANCHORS, PART_TWO_TARGET)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
