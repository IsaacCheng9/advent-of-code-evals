"""Advent of Code 2026 Day 10: Icy Expanse."""

import itertools
import math
import sys
from collections import defaultdict, deque
from dataclasses import dataclass
from operator import itemgetter
from pathlib import Path

WALL = "#"
ROBOT = "@"
SHELTER = "S"
DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))
# Use pairs of robots for pattern databases while each pair's joint table
# stays this small, and single robots otherwise.
PAIR_STATE_LIMIT = 100_000

type State = tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Robot:
    """A robot confined to its own walled-off area.

    Cells are numbered from 0 at the robot's start. ``steps[d][cell]`` is
    the cell reached after an instruction in direction ``d``, which is
    ``cell`` itself when a crystal blocks the way.
    """

    steps: tuple[list[int], ...]
    shelters: list[int]

    @property
    def area(self) -> int:
        """Return the number of cells the robot can reach."""
        return len(self.steps[0])


def parse_robots(block: str) -> list[Robot]:
    """Return the robots of one region with their movement tables.

    Raises:
        ValueError: If two robots share an area, since they could collide.
    """
    tiles = {
        (r, c): tile
        for r, line in enumerate(block.splitlines())
        for c, tile in enumerate(line)
        if tile != WALL
    }
    robots = []
    for start, tile in tiles.items():
        if tile != ROBOT:
            continue
        cells = [start]
        index = {start: 0}
        # Appending while iterating floods the area breadth-first.
        for r, c in cells:
            for dr, dc in DIRECTIONS:
                cell = (r + dr, c + dc)
                if cell in tiles and cell not in index:
                    index[cell] = len(cells)
                    cells.append(cell)
        if any(tiles[cell] == ROBOT for cell in cells[1:]):
            raise ValueError("Robots sharing an area could collide")
        steps = tuple(
            [index.get((r + dr, c + dc), i) for i, (r, c) in enumerate(cells)]
            for dr, dc in DIRECTIONS
        )
        shelters = [i for i, cell in enumerate(cells) if tiles[cell] == SHELTER]
        robots.append(Robot(steps, shelters))
    return robots


def pattern_database(group: tuple[Robot, ...]) -> dict[State, int]:
    """Return exact broadcast distances to safety for a group of robots.

    Run a backward BFS over the group's joint positions, seeded with every
    combination of their shelters. The joint predecessors under one
    direction are every combination of each robot's predecessors under it.
    """
    preimages = []
    for robot in group:
        pre: list[list[list[int]]] = [[[] for _ in step] for step in robot.steps]
        for d, step in enumerate(robot.steps):
            for cell, target in enumerate(step):
                pre[d][target].append(cell)
        preimages.append(pre)
    goals = list(itertools.product(*(robot.shelters for robot in group)))
    dist = dict.fromkeys(goals, 0)
    queue = deque(goals)
    while queue:
        state = queue.popleft()
        steps = dist[state] + 1
        for d in range(len(DIRECTIONS)):
            options = (pre[d][cell] for pre, cell in zip(preimages, state))
            for prev in itertools.product(*options):
                if prev not in dist:
                    dist[prev] = steps
                    queue.append(prev)
    return dist


def solo_steps(robot: Robot) -> int:
    """Return the fewest moves taking one robot to a shelter.

    A lone robot follows every instruction it can, so its broadcast distance
    is its ordinary shortest path.

    Raises:
        ValueError: If the robot's area has no shelter.
    """
    steps = pattern_database((robot,)).get((0,))
    if steps is None:
        raise ValueError("A robot cannot reach any shelter")
    return steps


def broadcast_steps(robots: list[Robot]) -> int:
    """Return the fewest broadcast instructions that shelter every robot.

    Run A* over the joint robot positions. The heuristic is the max, over
    every group of robots of one size, of that group's exact distance from
    its pattern database. One instruction changes each projection by at most
    one, so the max is consistent, and it is zero only at the goal since
    every robot belongs to some group.

    Consistency means f never falls along an edge, so a bucket per f
    replaces a heap. Popping each bucket last-in-first-out favours deeper
    states, which breaks f ties towards the goal.

    Raises:
        ValueError: If the robots can never all be sheltered at once.
    """
    if not robots:
        return 0
    largest = max(robot.area for robot in robots)
    size = 2 if len(robots) > 1 and largest**2 <= PAIR_STATE_LIMIT else 1
    patterns = []
    for group in itertools.combinations(range(len(robots)), size):
        table = pattern_database(tuple(robots[i] for i in group))
        if size == 1:
            # A single-index itemgetter returns a bare cell, not a tuple.
            table = {cells[0]: steps for cells, steps in table.items()}
        patterns.append((itemgetter(*group), table))

    def heuristic(state: State) -> int | None:
        best = 0
        for project, table in patterns:
            steps = table.get(project(state))
            if steps is None:
                return None
            best = max(best, steps)
        return best

    start = (0,) * len(robots)
    h = heuristic(start)
    if h is None:
        raise ValueError("Robots cannot all be sheltered at once")
    moves = [[robot.steps[d] for robot in robots] for d in range(len(DIRECTIONS))]
    best_g = {start: 0}
    buckets: defaultdict[int, list[tuple[int, State]]] = defaultdict(list)
    buckets[h].append((0, start))
    f = h
    while buckets:
        bucket = buckets[f]
        while bucket:
            g, state = bucket.pop()
            if g == f:
                return g
            if best_g[state] < g:
                continue
            for steps in moves:
                nxt = tuple(map(list.__getitem__, steps, state))
                if g + 1 < best_g.get(nxt, sys.maxsize):
                    h = heuristic(nxt)
                    if h is not None:
                        best_g[nxt] = g + 1
                        buckets[g + 1 + h].append((g + 1, nxt))
        del buckets[f]
        f += 1
    raise ValueError("Robots cannot all be sheltered at once")


def part_one(text: str) -> int:
    """Multiply the fewest individual instructions over all regions."""
    return math.prod(
        sum(solo_steps(robot) for robot in parse_robots(block))
        for block in text.strip().split("\n\n")
    )


def part_two(text: str) -> int:
    """Multiply the fewest broadcast instructions over all regions."""
    return math.prod(
        broadcast_steps(parse_robots(block)) for block in text.strip().split("\n\n")
    )


if __name__ == "__main__":
    default = Path(__file__).resolve().parents[2] / "input.txt"
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else default
    data = path.read_text()
    print("Part 1:", part_one(data))
    print("Part 2:", part_two(data))
