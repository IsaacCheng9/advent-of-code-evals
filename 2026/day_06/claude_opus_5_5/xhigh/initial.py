"""Advent of Code 2026 Day 6: Obscured Airfield."""

import sys
from collections import defaultdict, deque
from fractions import Fraction


def parse(text: str) -> dict[int, set[int]]:
    """Build an undirected adjacency map from the instruction manual."""
    adj: dict[int, set[int]] = defaultdict(set)
    for line in text.split():
        src, dsts = line.split("-")
        a = int(src)
        for dst in dsts.split(","):
            b = int(dst)
            adj[a].add(b)
            adj[b].add(a)
    return adj


def bfs(adj: dict[int, set[int]], start: int) -> dict[int, int]:
    """Return shortest-path distances from start to every node."""
    dist = {start: 0}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for nxt in adj[node]:
            if nxt not in dist:
                dist[nxt] = dist[node] + 1
                queue.append(nxt)
    return dist


def part_one(text: str) -> int | str:
    """Find the light in the exact middle of the square grid.

    The four corners are the only degree-2 nodes. In an n x n grid, graph
    distance equals Manhattan distance, so the only cell equidistant from all
    four corners is the centre, at distance n - 1 from each.
    """
    adj = parse(text)
    corners = [node for node, nbrs in adj.items() if len(nbrs) == 2]
    dists = [bfs(adj, corner) for corner in corners]
    for node in adj:
        if len({d[node] for d in dists}) == 1:
            return node
    raise ValueError("No centre light found")


def grid_coords(adj: dict[int, set[int]]) -> dict[int, tuple[int, int]]:
    """Assign integer (x, y) grid coordinates to every light.

    Put corner A at the origin and an adjacent corner B (distance n - 1) at
    (n - 1, 0). Graph distance equals Manhattan distance, so for any node
    dA = x + y and dB = (n - 1 - x) + y, which solves for x and y directly.
    """
    corners = [node for node, nbrs in adj.items() if len(nbrs) == 2]
    a = corners[0]
    dist_a = bfs(adj, a)
    side = min(dist_a[c] for c in corners[1:])
    b = next(c for c in corners[1:] if dist_a[c] == side)
    dist_b = bfs(adj, b)
    return {
        node: (
            (dist_a[node] - dist_b[node] + side) // 2,
            (dist_a[node] + dist_b[node] - side) // 2,
        )
        for node in adj
    }


# The eight rotations and reflections of the square, as (x, y) maps.
DIHEDRAL = [
    lambda x, y: (x, y),
    lambda x, y: (-y, x),
    lambda x, y: (-x, -y),
    lambda x, y: (y, -x),
    lambda x, y: (-x, y),
    lambda x, y: (y, x),
    lambda x, y: (x, -y),
    lambda x, y: (-y, -x),
]


def place(
    text: str,
    anchors: dict[int, tuple[int, int]],
    target: int,
) -> tuple[int, int]:
    """Return target's position once the grid is aligned to the anchors.

    Try each of the eight orientations; for each, derive a uniform scale and
    translation from the first two anchors and accept it only if every anchor
    lands exactly where required.
    """
    coords = grid_coords(parse(text))
    ids = list(anchors)
    for transform in DIHEDRAL:
        mapped = {i: transform(*coords[i]) for i in ids}
        (u0, v0), (u1, v1) = mapped[ids[0]], mapped[ids[1]]
        (x0, y0), (x1, y1) = anchors[ids[0]], anchors[ids[1]]
        if u1 != u0:
            scale = Fraction(x1 - x0, u1 - u0)
        elif v1 != v0:
            scale = Fraction(y1 - y0, v1 - v0)
        else:
            continue
        if scale <= 0:
            continue
        off_x, off_y = x0 - scale * u0, y0 - scale * v0
        if all(
            (off_x + scale * u, off_y + scale * v) == anchors[i]
            for i, (u, v) in mapped.items()
        ):
            u, v = transform(*coords[target])
            px, py = off_x + scale * u, off_y + scale * v
            if px.denominator != 1 or py.denominator != 1:
                raise ValueError("Target lands on non-integer coordinates")
            return int(px), int(py)
    raise ValueError("No orientation matches the anchor coordinates")


def part_two(text: str) -> int | str:
    """Find the coordinates of light 2026 after aligning lights 1, 2, 3."""
    anchors = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
    x, y = place(text, anchors, 2026)
    return f"{x},{y}"


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
