"""Advent of Code 2026 Day 10: Icy Expanse.

Every robot sits in its own walled-off area with exactly one shelter (checked
during parsing), so robots never interact. Each robot is modelled as a
deterministic automaton over the cells of its area: ``steps[cell][move]`` is
the cell it reaches after an instruction, staying put when blocked.
"""

import math
import sys
from collections import deque
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

type Cell = tuple[int, int]

MOVES = ((-1, 0), (1, 0), (0, -1), (0, 1))
UNREACHABLE = 1 << 30
# Exact pairwise tables cost O(|A| * |B|) to build. Above this many joint
# cells, the cheaper single-robot bound finishes the search sooner.
PAIR_TABLE_LIMIT = 100_000


@dataclass(frozen=True, slots=True)
class Robot:
    """One robot and the area it can move in.

    Attributes:
        start: Index of the robot's starting cell.
        steps: For each cell, the destination cell under each move.
        sheltered: Whether each cell is a shelter.
        shelter_distance: Fewest instructions from each cell to a shelter.
    """

    start: int
    steps: list[tuple[int, ...]]
    sheltered: list[bool]
    shelter_distance: list[int]


def _parse_region(block: str) -> list[Robot]:
    """Build a robot automaton for every walled area in a region."""
    grid = block.splitlines()
    open_cells = {
        (r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch != "#"
    }
    robots = []
    for start in sorted(cell for cell in open_cells if grid[cell[0]][cell[1]] == "@"):
        area = _flood_fill(start, open_cells)
        kinds = "".join(grid[r][c] for r, c in area)
        if kinds.count("@") != 1 or kinds.count("S") != 1:
            raise ValueError("Expected one robot and one shelter per area.")
        index = {cell: i for i, cell in enumerate(area)}
        steps = [
            tuple(index.get((r + dr, c + dc), i) for dr, dc in MOVES)
            for i, (r, c) in enumerate(area)
        ]
        sheltered = [kind == "S" for kind in kinds]
        robots.append(
            Robot(
                index[start], steps, sheltered, _distance_to_shelter(steps, sheltered)
            )
        )
    return robots


def _flood_fill(start: Cell, open_cells: set[Cell]) -> list[Cell]:
    """Return the open cells connected to ``start`` in BFS order."""
    seen = {start}
    order = [start]
    for r, c in order:
        for dr, dc in MOVES:
            cell = (r + dr, c + dc)
            if cell in open_cells and cell not in seen:
                seen.add(cell)
                order.append(cell)
    return order


def _distance_to_shelter(
    steps: list[tuple[int, ...]], sheltered: list[bool]
) -> list[int]:
    """Return each cell's fewest instructions to a shelter via reverse BFS."""
    predecessors: list[set[int]] = [set() for _ in steps]
    for cell, targets in enumerate(steps):
        for target in targets:
            predecessors[target].add(cell)
    dist = [0 if s else UNREACHABLE for s in sheltered]
    queue = deque(cell for cell, s in enumerate(sheltered) if s)
    while queue:
        cell = queue.popleft()
        for prev in predecessors[cell]:
            if dist[prev] == UNREACHABLE:
                dist[prev] = dist[cell] + 1
                queue.append(prev)
    return dist


def _pair_table(a: Robot, b: Robot) -> list[int]:
    """Return exact joint broadcast distances for two robots.

    Run a reverse BFS over the product automaton from the state where both
    robots are sheltered. Index the result by ``cell_a * len(b.steps) +
    cell_b``.
    """
    width = len(b.steps)
    reverse_a = _reverse_steps(a.steps)
    reverse_b = _reverse_steps(b.steps)
    dist = [UNREACHABLE] * (len(a.steps) * width)
    queue = deque()
    for x, ax in enumerate(a.sheltered):
        for y, by in enumerate(b.sheltered):
            if ax and by:
                dist[x * width + y] = 0
                queue.append((x, y))
    while queue:
        x, y = queue.popleft()
        next_dist = dist[x * width + y] + 1
        for prev_xs, prev_ys in zip(reverse_a[x], reverse_b[y]):
            for px in prev_xs:
                base = px * width
                for py in prev_ys:
                    if dist[base + py] == UNREACHABLE:
                        dist[base + py] = next_dist
                        queue.append((px, py))
    return dist


def _reverse_steps(steps: list[tuple[int, ...]]) -> list[list[list[int]]]:
    """Return, for each cell and move, the cells that land there."""
    reverse = [[[] for _ in MOVES] for _ in steps]
    for cell, targets in enumerate(steps):
        for move, target in enumerate(targets):
            reverse[target][move].append(cell)
    return reverse


def _fewest_broadcasts(robots: list[Robot]) -> int:
    """Return the fewest broadcast instructions to shelter every robot.

    Run A* over the joint state of all robots. The heuristic is the largest
    exact distance of any single robot or (small enough) robot pair. Each
    instruction lowers any such distance by at most one, so the heuristic is
    consistent and ``f = g + h`` never decreases along a path. That allows a
    bucket queue keyed by ``f`` in place of a heap; popping each bucket LIFO
    favours deeper states and reaches the goal sooner.
    """
    singles = [robot.shelter_distance for robot in robots]
    pairs = [
        (i, j, len(robots[j].steps), _pair_table(robots[i], robots[j]))
        for i, j in combinations(range(len(robots)), 2)
        if len(robots[i].steps) * len(robots[j].steps) <= PAIR_TABLE_LIMIT
    ]
    steps = [robot.steps for robot in robots]

    def heuristic(state: tuple[int, ...]) -> int:
        h = max(dist[cell] for dist, cell in zip(singles, state))
        for i, j, width, dist in pairs:
            h = max(h, dist[state[i] * width + state[j]])
        return h

    start = tuple(robot.start for robot in robots)
    f = heuristic(start)
    best = {start: 0}
    buckets = {f: [(0, start)]}
    while buckets:
        bucket = buckets.pop(f, [])
        while bucket:
            g, state = bucket.pop()
            if g > best[state]:
                continue
            if g == f:
                # Only a goal has h == 0, and h == f - g.
                return g
            g += 1
            for move in range(len(MOVES)):
                nxt = tuple(table[cell][move] for table, cell in zip(steps, state))
                if g >= best.get(nxt, UNREACHABLE):
                    continue
                h = heuristic(nxt)
                if h >= UNREACHABLE:
                    continue
                best[nxt] = g
                target = bucket if g + h == f else buckets.setdefault(g + h, [])
                target.append((g, nxt))
        f += 1
    raise ValueError("Robots can never all be sheltered together.")


def _regions(text: str) -> list[list[Robot]]:
    return [_parse_region(block) for block in text.strip().split("\n\n")]


def part_one(text: str) -> int:
    """Return the product over regions of the fewest individual moves.

    Robots are isolated, so each walks its own shortest path to its shelter.
    """
    return math.prod(
        sum(robot.shelter_distance[robot.start] for robot in region)
        for region in _regions(text)
    )


def part_two(text: str) -> int:
    """Return the product over regions of the fewest broadcast instructions."""
    return math.prod(_fewest_broadcasts(region) for region in _regions(text))


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    data = Path(path).read_text()
    print(f"Part 1: {part_one(data)}")
    print(f"Part 2: {part_two(data)}")
