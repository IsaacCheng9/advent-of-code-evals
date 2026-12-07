"""Advent of Code 2026 Day 6: Obscured Airfield."""

import sys
from collections import defaultdict
from math import isqrt

type Graph = dict[int, list[int]]
type Point = tuple[int, int]

ANCHORS: dict[int, Point] = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
TARGET = 2026


def parse(text: str) -> Graph:
    """Build an undirected adjacency map from the instruction manual.

    Each wire is listed exactly once in the manual, so plain lists hold no
    duplicate neighbours and a node's degree is just its list length.
    """
    adj: Graph = defaultdict(list)
    for line in text.split():
        src, dsts = line.split("-")
        a = int(src)
        for b in map(int, dsts.split(",")):
            adj[a].append(b)
            adj[b].append(a)
    return adj


def distances(adj: Graph, start: int) -> dict[int, int]:
    """Return the shortest-path distance from start to every node."""
    dist = {start: 0}
    frontier = [start]
    step = 0
    while frontier:
        step += 1
        next_frontier = []
        for node in frontier:
            for nbr in adj[node]:
                if nbr not in dist:
                    dist[nbr] = step
                    next_frontier.append(nbr)
        frontier = next_frontier
    return dist


def part_one(text: str) -> int | str:
    """Find the light in the exact middle of the square grid.

    Peel the grid like an onion: the outer ring is every light with fewer
    than four wires, and each inner ring is the unvisited neighbours of the
    ring outside it. In an odd-sized grid the last ring is the single centre.
    """
    adj = parse(text)
    ring = {node for node, nbrs in adj.items() if len(nbrs) < 4}
    seen = set(ring)
    while inner := {nbr for node in ring for nbr in adj[node]} - seen:
        seen |= inner
        ring = inner
    (centre,) = ring
    return centre


def grid_coords(adj: Graph, nodes: list[int]) -> list[Point]:
    """Return integer (x, y) grid coordinates for the given lights.

    Put a corner A (one of the four degree-2 lights) at the origin and an
    adjacent corner B at (side, 0). Grid distance equals Manhattan distance,
    so each light has dist_a = x + y and dist_b = (side - x) + y, which solve
    for x and y directly.
    """
    side = isqrt(len(adj)) - 1
    corners = [node for node, nbrs in adj.items() if len(nbrs) == 2]
    dist_a = distances(adj, corners[0])
    corner_b = next(c for c in corners if dist_a[c] == side)
    dist_b = distances(adj, corner_b)
    return [
        (
            (dist_a[n] - dist_b[n] + side) // 2,
            (dist_a[n] + dist_b[n] - side) // 2,
        )
        for n in nodes
    ]


def cross(u: Point, v: Point) -> int:
    """Return the z-component of the 2D cross product u x v."""
    return u[0] * v[1] - u[1] * v[0]


def part_two(text: str) -> int | str:
    """Find the coordinates of light 2026 after aligning lights 1, 2 and 3.

    Any rotation, reflection, uniform scale and translation is an affine map,
    and three non-collinear anchors pin that map down uniquely, so no
    orientation search is needed. Write the target's grid offset from the
    first anchor as d = a * u + b * v, where u and v are the offsets of the
    other two anchors; Cramer's rule gives a and b, and the same weights on
    the placed offsets U and V give the target's placed position.
    """
    ids = [*ANCHORS, TARGET]
    p0, p1, p2, pt = grid_coords(parse(text), ids)
    q0, q1, q2 = ANCHORS.values()

    def sub(p: Point, q: Point) -> Point:
        return p[0] - q[0], p[1] - q[1]

    u, v, d = sub(p1, p0), sub(p2, p0), sub(pt, p0)
    big_u, big_v = sub(q1, q0), sub(q2, q0)
    det = cross(u, v)
    if det == 0:
        raise ValueError("Anchor lights are collinear")

    # Scale both weights by det to stay in exact integer arithmetic.
    wa, wb = cross(d, v), cross(u, d)
    num_x = wa * big_u[0] + wb * big_v[0]
    num_y = wa * big_u[1] + wb * big_v[1]
    if num_x % det or num_y % det:
        raise ValueError("Target lands on non-integer coordinates")
    return f"{q0[0] + num_x // det},{q0[1] + num_y // det}"


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
