"""Advent of Code 2026 Day 6: Obscured Airfield."""

from collections import defaultdict, deque
from math import isqrt
from pathlib import Path


def _parse_graph(text: str) -> dict[int, set[int]]:
    """Parse undirected wire connections into an adjacency map."""
    graph: dict[int, set[int]] = defaultdict(set)
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        left, right = line.split("-")
        u = int(left)
        for token in right.split(","):
            v = int(token)
            graph[u].add(v)
            graph[v].add(u)
    return dict(graph)


def _bfs_distances(graph: dict[int, set[int]], start: int) -> dict[int, int]:
    """Compute shortest-path distances from start to all reachable nodes."""
    distances = {start: 0}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        next_dist = distances[node] + 1
        for neighbour in graph[node]:
            if neighbour not in distances:
                distances[neighbour] = next_dist
                queue.append(neighbour)
    return distances


def part_one(text: str) -> int | str:
    """Return the ID of the light at the exact centre of the square grid."""
    graph = _parse_graph(text)
    if len(graph) == 1:
        return next(iter(graph))

    side = isqrt(len(graph))
    if side * side != len(graph) or side % 2 == 0:
        raise ValueError(f"Expected an odd square grid, got {len(graph)} nodes")

    corners = [node for node, neighbours in graph.items() if len(neighbours) == 2]
    if len(corners) != 4:
        raise ValueError(f"Expected 4 corners, found {len(corners)}")

    target_dist = side - 1
    corner_dists = [_bfs_distances(graph, corner) for corner in corners]
    centres = [
        node
        for node in graph
        if all(dists.get(node) == target_dist for dists in corner_dists)
    ]
    if len(centres) != 1:
        raise ValueError(f"Expected 1 centre node, found {len(centres)}")
    return centres[0]


def _build_grid_coords(graph: dict[int, set[int]]) -> dict[int, tuple[int, int]]:
    """Assign canonical 2D grid coordinates (row, col) to every light."""
    if len(graph) == 1:
        return {next(iter(graph)): (0, 0)}

    side = isqrt(len(graph))
    if side * side != len(graph):
        raise ValueError(f"Expected a square grid, got {len(graph)} nodes")

    corners = [node for node, neighbours in graph.items() if len(neighbours) == 2]
    if len(corners) != 4:
        raise ValueError(f"Expected 4 corners, found {len(corners)}")

    c0 = corners[0]
    d0 = _bfs_distances(graph, c0)
    adj_corners = [corner for corner in corners if d0.get(corner) == side - 1]
    if len(adj_corners) != 2:
        raise ValueError(
            f"Expected 2 corners adjacent to {c0}, found {len(adj_corners)}"
        )

    c1 = adj_corners[0]
    d1 = _bfs_distances(graph, c1)

    coords: dict[int, tuple[int, int]] = {}
    for node in graph:
        sum_d = d0[node] + d1[node] - (side - 1)
        diff_d = d0[node] - d1[node] + (side - 1)
        if sum_d % 2 != 0 or diff_d % 2 != 0:
            raise ValueError(f"Invalid grid distances for node {node}")
        row, col = sum_d // 2, diff_d // 2
        if not (0 <= row < side and 0 <= col < side):
            raise ValueError(f"Coordinates out of bounds for node {node}: {(row, col)}")
        coords[node] = (row, col)

    if len(set(coords.values())) != len(graph):
        raise ValueError("Duplicate grid coordinates assigned")

    for u, neighbours in graph.items():
        r1, c1_coord = coords[u]
        for v in neighbours:
            r2, c2_coord = coords[v]
            if abs(r1 - r2) + abs(c1_coord - c2_coord) != 1:
                raise ValueError(f"Non-adjacent edge between {u} and {v}")

    return coords


def _locate_light(
    text: str,
    anchors: dict[int, tuple[int, int]],
    target_id: int,
) -> str:
    """Orient the grid using anchor coordinates and return target_id's x,y."""
    graph = _parse_graph(text)
    coords = _build_grid_coords(graph)

    transforms = [
        lambda r, c, sr=sr, sc=sc, swap=swap: (
            (sr * c, sc * r) if swap else (sr * r, sc * c)
        )
        for swap in (False, True)
        for sr in (-1, 1)
        for sc in (-1, 1)
    ]

    anchor_items = list(anchors.items())
    first_id, (first_x, first_y) = anchor_items[0]
    first_r, first_c = coords[first_id]

    matches: list[tuple[int, int]] = []
    target_r, target_c = coords[target_id]
    for transform in transforms:
        tr0, tc0 = transform(first_r, first_c)
        tx, ty = first_x - tr0, first_y - tc0
        if all(
            (
                transform(*coords[node_id])[0] + tx,
                transform(*coords[node_id])[1] + ty,
            )
            == expected
            for node_id, expected in anchor_items
        ):
            tr, tc = transform(target_r, target_c)
            matches.append((tr + tx, tc + ty))

    if len(matches) != 1:
        raise ValueError(f"Expected 1 valid orientation, found {len(matches)}")

    x, y = matches[0]
    return f"{x},{y}"


def part_two(text: str) -> int | str:
    """Return the oriented x,y coordinates of light 2026."""
    anchors = {
        1: (47, 30),
        2: (29, 59),
        3: (56, 35),
    }
    return _locate_light(text, anchors=anchors, target_id=2026)


if __name__ == "__main__":
    example = """\
7-8
6-9,8
1-4,6
5-7,6,2
9-2,4
3-1
8-3
"""
    assert part_one(example) == 6, f"Expected 6, got {part_one(example)}"
    example_part_two = _locate_light(
        example,
        anchors={1: (11, 20), 2: (10, 22), 3: (12, 20)},
        target_id=7,
    )
    assert example_part_two == "12,22", f"Expected 12,22, got {example_part_two}"
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print("Part 1:", part_one(puzzle_input))
    print("Part 2:", part_two(puzzle_input))
