"""Advent of Code 2026 Day 6: Obscured Airfield."""

import sys
from collections import defaultdict, deque


def parse(text: str) -> dict[int, set[int]]:
    """Build an undirected adjacency map from the instruction manual."""
    graph: dict[int, set[int]] = defaultdict(set)
    for line in text.strip().splitlines():
        src, _, dsts = line.strip().partition("-")
        a = int(src)
        graph[a]
        for d in dsts.split(","):
            if d.strip():
                b = int(d)
                graph[a].add(b)
                graph[b].add(a)
    return graph


def bfs(graph: dict[int, set[int]], start: int) -> dict[int, int]:
    """Return shortest-path distances from start to every node."""
    dist = {start: 0}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for nxt in graph[node]:
            if nxt not in dist:
                dist[nxt] = dist[node] + 1
                queue.append(nxt)
    return dist


def part_one(text: str) -> int | str:
    """Find the light in the middle of the grid.

    The four corners are the only degree-2 nodes. In a square grid the
    centre is the unique node equidistant from all four corners.
    """
    graph = parse(text)
    corners = [n for n, adj in graph.items() if len(adj) == 2]
    assert len(corners) == 4, corners
    dists = [bfs(graph, c) for c in corners]
    centre = [n for n in graph if len({d[n] for d in dists}) == 1]
    assert len(centre) == 1, centre
    return centre[0]


def embed(graph: dict[int, set[int]]) -> dict[int, tuple[int, int]]:
    """Assign unit grid coordinates to every light.

    Put corner A at (0, 0) and an adjacent corner B at (n - 1, 0). Then
    dist(A) = x + y and dist(B) = (n - 1 - x) + y, which solve for x, y.
    """
    corners = [n for n, adj in graph.items() if len(adj) == 2]
    a = corners[0]
    dist_a = bfs(graph, a)
    side = min(dist_a[c] for c in corners if c != a)
    b = next(c for c in corners if dist_a[c] == side)
    dist_b = bfs(graph, b)
    return {
        n: (
            (dist_a[n] - dist_b[n] + side) // 2,
            (dist_a[n] + dist_b[n] - side) // 2,
        )
        for n in graph
    }


ORIENTATIONS = [
    lambda x, y: (x, y),
    lambda x, y: (-y, x),
    lambda x, y: (-x, -y),
    lambda x, y: (y, -x),
    lambda x, y: (-x, y),
    lambda x, y: (y, x),
    lambda x, y: (x, -y),
    lambda x, y: (-y, -x),
]


def locate(
    text: str,
    anchors: dict[int, tuple[int, int]],
    target: int,
) -> tuple[int, int]:
    """Place target after fitting orientation, scale and offset to anchors.

    Try each of the 8 rotations/reflections; the scale is fixed by the
    first anchor pair and every anchor must then match exactly.
    """
    pos = embed(parse(text))
    ids = list(anchors)
    o = ids[0]
    ox, oy = pos[o]
    tx, ty = anchors[o]
    found = []
    for f in ORIENTATIONS:
        rel = {i: f(pos[i][0] - ox, pos[i][1] - oy) for i in ids}
        rx, ry = rel[ids[1]]
        wx, wy = anchors[ids[1]][0] - tx, anchors[ids[1]][1] - ty
        num, den = (wx, rx) if rx else (wy, ry)
        if den == 0 or num % den or num // den <= 0:
            continue
        scale = num // den
        if all(
            (tx + scale * rel[i][0], ty + scale * rel[i][1]) == anchors[i] for i in ids
        ):
            gx, gy = f(pos[target][0] - ox, pos[target][1] - oy)
            found.append((tx + scale * gx, ty + scale * gy))
    assert len(found) == 1, found
    return found[0]


def part_two(text: str) -> int | str:
    """Find the coordinates of light 2026 once the grid is oriented."""
    x, y = locate(text, {1: (47, 30), 2: (29, 59), 3: (56, 35)}, 2026)
    return f"{x},{y}"


if __name__ == "__main__":
    with open(sys.argv[1] if len(sys.argv) > 1 else "input.txt") as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
