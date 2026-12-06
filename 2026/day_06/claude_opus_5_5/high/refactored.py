"""Advent of Code 2026 Day 6: Obscured Airfield."""

import sys
from collections import defaultdict, deque

type Graph = dict[int, list[int]]
type Point = tuple[int, int]

ANCHORS: dict[int, Point] = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
TARGET = 2026


def parse(text: str) -> Graph:
    """Build an undirected adjacency map from the instruction manual."""
    graph: Graph = defaultdict(list)
    for line in text.split():
        src, _, dsts = line.partition("-")
        a = int(src)
        for b in map(int, dsts.split(",")):
            graph[a].append(b)
            graph[b].append(a)
    return graph


def bfs(graph: Graph, start: int) -> dict[int, int]:
    """Return shortest-path distances from start to every light."""
    dist = {start: 0}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for nxt in graph[node]:
            if nxt not in dist:
                dist[nxt] = dist[node] + 1
                queue.append(nxt)
    return dist


def grid_coordinates(text: str) -> tuple[dict[int, Point], int]:
    """Unfold the wiring into unit grid coordinates.

    The corners are the only lights with two neighbours. Put corner A at
    (0, 0) and an adjacent corner B at (side, 0). In a grid, BFS distance is
    Manhattan distance, so dist_a = x + y and dist_b = (side - x) + y, which
    solve directly for x and y.

    Returns:
        The coordinates of every light and the side length (in edges).
    """
    graph = parse(text)
    a, *others = (node for node, adj in graph.items() if len(adj) == 2)
    dist_a = bfs(graph, a)
    side = min(dist_a[c] for c in others)
    b = next(c for c in others if dist_a[c] == side)
    dist_b = bfs(graph, b)
    coords = {
        node: ((d - dist_b[node] + side) // 2, (d + dist_b[node] - side) // 2)
        for node, d in dist_a.items()
    }
    return coords, side


def part_one(text: str) -> int:
    """Find the light exactly in the middle of the grid."""
    coords, side = grid_coordinates(text)
    centre = (side // 2, side // 2)
    return next(node for node, point in coords.items() if point == centre)


def part_two(text: str) -> str:
    """Find the coordinates of light 2026 once the grid is oriented.

    Any rotation or reflection combined with a uniform scale is a linear map
    M, so the placement is world = W1 + M (p - p1). The two anchor offsets
    from light 1 give M u = U and M v = V, i.e. M = [U V] [u v]^-1, which is
    solved exactly with the integer adjugate.
    """
    coords, _ = grid_coordinates(text)
    (i1, w1), (i2, w2), (i3, w3) = ANCHORS.items()
    p1 = coords[i1]
    ux, uy = coords[i2][0] - p1[0], coords[i2][1] - p1[1]
    vx, vy = coords[i3][0] - p1[0], coords[i3][1] - p1[1]
    big_ux, big_uy = w2[0] - w1[0], w2[1] - w1[1]
    big_vx, big_vy = w3[0] - w1[0], w3[1] - w1[1]

    det = ux * vy - uy * vx
    assert det, "anchor lights are collinear"
    # M = [[a, b], [c, d]] = [U V] adj([u v]) / det.
    a, ra = divmod(big_ux * vy - big_vx * uy, det)
    b, rb = divmod(big_vx * ux - big_ux * vx, det)
    c, rc = divmod(big_uy * vy - big_vy * uy, det)
    d, rd = divmod(big_vy * ux - big_uy * vx, det)
    assert not (ra or rb or rc or rd), "no integer placement fits the anchors"
    # Columns of a scaled rotation/reflection are orthogonal with equal norms.
    assert a * b + c * d == 0 and a * a + c * c == b * b + d * d > 0

    tx, ty = coords[TARGET][0] - p1[0], coords[TARGET][1] - p1[1]
    return f"{w1[0] + a * tx + b * ty},{w1[1] + c * tx + d * ty}"


if __name__ == "__main__":
    with open(sys.argv[1] if len(sys.argv) > 1 else "input.txt") as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
