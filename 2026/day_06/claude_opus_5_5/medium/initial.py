"""Advent of Code 2026 Day 6: Obscured Airfield."""

import sys
from collections import defaultdict, deque
from pathlib import Path


def parse(text: str) -> dict[int, set[int]]:
    """Build an undirected adjacency map from the manual."""
    adj: dict[int, set[int]] = defaultdict(set)
    for line in text.strip().splitlines():
        head, _, rest = line.strip().partition("-")
        a = int(head)
        adj[a]
        for tok in rest.split(","):
            if tok.strip():
                b = int(tok)
                adj[a].add(b)
                adj[b].add(a)
    return adj


def bfs(adj: dict[int, set[int]], start: int) -> dict[int, int]:
    dist = {start: 0}
    queue = deque([start])
    while queue:
        u = queue.popleft()
        for v in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                queue.append(v)
    return dist


def part_one(text: str) -> int | str:
    """Find the light equidistant (N - 1 steps) from all four corners."""
    adj = parse(text)
    corners = [n for n, nbrs in adj.items() if len(nbrs) == 2]
    assert len(corners) == 4, corners
    dists = [bfs(adj, c) for c in corners]
    half = max(dists[0].values()) // 2
    (centre,) = [n for n in adj if all(d[n] == half for d in dists)]
    return centre


def embed(adj: dict[int, set[int]]) -> dict[int, tuple[int, int]]:
    """Assign grid coordinates using distances from two adjacent corners.

    With corner A at (0, 0) and corner B at (n - 1, 0), d_A = x + y and
    d_B = (n - 1 - x) + y, which solve uniquely for x and y.
    """
    corners = [n for n, nbrs in adj.items() if len(nbrs) == 2]
    da = bfs(adj, corners[0])
    side = min(da[c] for c in corners[1:])
    b = next(c for c in corners[1:] if da[c] == side)
    db = bfs(adj, b)
    return {n: ((da[n] - db[n] + side) // 2, (da[n] + db[n] - side) // 2) for n in adj}


# The eight rotation/reflection matrices (a, b, c, d) of the square.
ORIENTATIONS = [
    (1, 0, 0, 1),
    (0, -1, 1, 0),
    (-1, 0, 0, -1),
    (0, 1, -1, 0),
    (1, 0, 0, -1),
    (-1, 0, 0, 1),
    (0, 1, 1, 0),
    (0, -1, -1, 0),
]


def place(
    text: str, anchors: dict[int, tuple[int, int]], target: int
) -> tuple[int, int]:
    """Orient the grid so anchors land on their coordinates; locate target."""
    pos = embed(parse(text))
    keys = [*anchors, target]
    for a, b, c, d in ORIENTATIONS:
        rot = {
            k: (a * pos[k][0] + b * pos[k][1], c * pos[k][0] + d * pos[k][1])
            for k in keys
        }
        k0 = keys[0]
        dx = anchors[k0][0] - rot[k0][0]
        dy = anchors[k0][1] - rot[k0][1]
        if all((rot[k][0] + dx, rot[k][1] + dy) == v for k, v in anchors.items()):
            return (rot[target][0] + dx, rot[target][1] + dy)
    raise ValueError("no orientation matches anchors")


def part_two(text: str) -> int | str:
    """Return the coordinates of light 2026 once correctly oriented."""
    x, y = place(text, {1: (47, 30), 2: (29, 59), 3: (56, 35)}, 2026)
    return f"{x},{y}"


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parents[2] / "input.txt"
    data = Path(path).read_text()
    print(part_one(data))
    print(part_two(data))
