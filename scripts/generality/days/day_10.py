"""Generality audit spec for Advent of Code 2026 Day 10: Icy Expanse."""

from __future__ import annotations

import math
import random
from collections import deque

from scripts.generality.spec import (
    DayAuditSpec,
    Part,
    TestCase,
    Tier,
    normalize_answer,
)

_DIRS: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
_VALID_TILES = frozenset({".", "#", "@", "S"})
_PAIRWISE_STATE_LIMIT = 20_000
_FLAT_PAIR_LIMIT = 2_000_000

# Worked example regions verbatim from 2026/day_10/problem.txt.
_EX_REGION_1 = """\
###################
#@#...#@....#@....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################
"""

_EX_REGION_2 = """\
#########################
#@..#.#@....#@..#.#@....#
#.###.#.#####.#.#.#####.#
#.....#.#...#.#.#.#.#...#
#####.#.#.###.###.#.#.###
#....S#....S#....S#....S#
#########################
"""

_EX_REGION_3 = """\
#########################
#@..#...#@....#.#@......#
#.#.#.#.#.#####.#.#.#####
#.#...#.#.#.....#.#.....#
#.#######.#.###.#.#####.#
#...#...#.#...#.#.#...#.#
#.#.#.###.###.#.#.###.#.#
#.#....S#.....#S#...#..S#
#########################
"""

_EX_FULL = f"{_EX_REGION_1}\n{_EX_REGION_2}\n{_EX_REGION_3}"

# Tier 2: Shared-component Part 1 matching cases (non-colliding).
# Region A: R1 at (1,3), R2 at (3,2), S1 at (3,1), S2 at (1,10).
#   Nearest-shelter sum: 4 + 1 = 5; greedy scan order (R1->S1, R2->S2):
#   4 + 10 = 14; optimal (R1->S2, R2->S1): 7 + 1 = 8.
# Region B: R1 at (1,4), R2 at (3,3), S1 at (3,1), S2 at (1,9).
#   Nearest-shelter sum: 5 + 2 = 7; greedy scan order: 5 + 9 = 14;
#   optimal (R1->S2, R2->S1): 5 + 2 = 7? Let's make R1 closer to S1 than S2:
#   R1 at (1,3) -> S1 at (3,1) is 4, S2 at (1,9) is 6; R2 at (3,2) -> S1 is 1,
#   S2 is 9. Nearest sum = 5, greedy = 13, optimal = 6 + 1 = 7.
_T2_SHARED_MATCHING_2R2S = """\
#############
#..@......S.#
#.#.#######.#
#S@.........#
#############

############
#..@.....S.#
#.#.######.#
#S@........#
############
"""

# 2 robots and 3 shelters (S > R) in one connected component.
# R1 at (1,3): dist to S1(3,1)=4, S2(1,8)=5, S3(3,10)=10.
# R2 at (3,2): dist to S1(3,1)=1, S2(1,8)=8, S3(3,10)=8.
# Nearest-shelter sum: 4 + 1 = 5; greedy scan order (R1->S1, R2->S2/S3):
# 4 + 8 = 12; optimal (R1->S2, R2->S1): 5 + 1 = 6.
_T2_SHARED_MATCHING_2R3S = """\
############
#..@....S..#
#.#.######.#
#S@.......S#
############
"""

# 3 robots and 3 shelters in one shared connected component.
_T2_SHARED_MATCHING_3R3S = """\
###############
#..@.....@..S.#
#.#.#####.#.#.#
#S@.......S...#
###############
"""

# Tier 2: Shared-component Part 1 blocking cases where robots share a narrow
# corridor or T-junction and one robot physically blocks the other's path.
# Region 1: #S.S.@.@..# (R1 at col 5 must pass S2 at col 3 into S1 at col 1
#   before R2 enters S2; joint BFS = 8 > 2 + 4 = 6 independent sum).
# Region 2: Narrow corridor with side alcove; R1 blocks R2's shortest path
#   to left S and both share left S as nearest shelter.
_T2_SHARED_BLOCKING_CORRIDOR = """\
###########
#S.S.@.@..#
###########

#############
#S.@.@.....S#
#####.#######
#############
"""

# T-junction where R1 at (1,4) traps R2 in the stem (2,4); both share S1 at
# (1,1) as nearest shelter (independent sum = 7; joint BFS = 9).
_T2_SHARED_BLOCKING_TJUNCTION = """\
###########
#S..@....S#
####@######
###########
"""

# Tier 2: Extra shelters (S > R).
# Robot 1 has S_near at (1,1) (dist 2 left) and S_far at (1,7) (dist 4 right).
# Robot 2 has S at (3,14) (5 right, 2 down, walled left/right/down).
# Part 1: 2 + 7 = 9 (uses S_near).
# Part 2: RRRRRDD = 7 (uses S_far), vs 13 if restricted to S_near only!
_T2_EXTRA_SHELTERS_TRAP = """\
#################
#S.@...S#@.....##
##############.##
##############S##
#################
"""

# Multi-region extra shelters: 3 shelters in one robot's component and 2 in
# another, with Part 2 strictly beating nearest-shelter-only assignment.
_T2_EXTRA_SHELTERS_MULTI = """\
#################
#S.@...S#@.....##
###S##########.##
##############S##
#################

#################
#S.@..S##@...S###
#####.#.#.###.###
#####S#.#.......#
#########.#.#####
#########S#######
#################
"""

# Tier 2: Leave-and-reenter shelter (Part 2).
# Robot 1 enters S on first R, MUST leave S during R2's LL, then re-enters S
# on final R while R2 is tucked into walled bottom-left S.
# Real = 8; freeze-on-S = 7; forbid-leaving-S = unsolvable.
_T2_LEAVE_REENTER_SINGLE = """\
#########
#@S#@..##
######.##
####...##
####S####
#########
"""

# Multi-step leave and re-enter: R1 enters S after RRR, must retreat 3 steps
# out during R2's LLLL, then walk 3 steps back into S.
# Real = 14; freeze-on-S = 11; forbid-leaving-S = unsolvable.
_T2_LEAVE_REENTER_MULTI = """\
#############
#@..S#@....##
##########.##
######.....##
######S######
#############
"""

# Multi-region leave-and-reenter combining a 2-robot region and a 3-robot
# region where two robots enter and leave S before the third settles.
_T2_LEAVE_REENTER_TWO_REGIONS = f"""\
{_T2_LEAVE_REENTER_SINGLE.strip()}

##############
#@S#@.S#@...##
###########.##
########....##
########S#####
##############
"""

# Tier 2: Cyclic corridors / loops where optimal Part 2 requires stepping
# temporarily away from S around a loop to align with another robot.
# Comp 1 is a 3x3 ring (@=(1,1), S=(1,3), dist=2 via RR).
# Comp 2 is a U-channel (@=(1,5), S=(1,7), only path DDRRUU length 6).
# Going DDRRUU sends R1 away from S on step 1 (dist 2 -> 3) around the loop,
# finishing in 6 steps vs 7 if never moving away from S.
_T2_DETOUR_CYCLIC_RING = """\
#########
#@.S#@#S#
#.#.#.#.#
#...#...#
#########
"""

# 3-robot cyclic region with multiple loops where stepping away from S around
# a cycle beats any monotone-to-S sequence (real=9 vs no-detour=10).
_T2_DETOUR_CYCLIC_MULTI = """\
################
#@..S#@##S#@..S#
#.##.#.##.#.#..#
#.##.#.##.#.##.#
#....#....#....#
################
"""

# Tier 2: Single-robot region and mixed 1-robot / 2-robot multi-region inputs.
_T2_SINGLE_ROBOT_ONLY = """\
#########
#...#..S#
#.#.#.#.#
#.#@..#.#
#.###.#.#
#.......#
#########
"""

_T2_MIXED_SINGLE_AND_PAIR = """\
#######
#S..#.#
###.#.#
#...#.#
#.###.#
#...@.#
#######

#############
#@..#.#..S###
#.#.#.###.###
#...S.#...@.#
#############
"""

# Tier 2: Single-region input (no blank-line separator) with 3 robots.
_T2_SINGLE_REGION_3ROBOTS = """\
###################
#@..#.#@....#@..###
#.#.#.#.#####.#.###
#...#.#.#...#.#...#
###.#.#.#.#.#.###.#
#..S#.#..S#.#....S#
###################
"""

# Tier 2: Many isolated robots (5 and 6 robots) with compact state spaces so
# all valid general solvers finish well under 5 seconds.
_T2_MANY_ROBOTS_5 = """\
###############################
#@..#.#@..#.#..@#.#@....#@..###
#.###.#.#.#.###.#.#.###.#.#.###
#...#.#.#.#.#...#.#.#...#.#...#
###.#.#.#.#.#.###.#.#.###.###.#
#..S#.#..S#.#S..#.#..S#...#..S#
###############################
"""

_T2_MANY_ROBOTS_6 = """\
###############################
#@..##@..##@..##..@##@..##..@##
#.##.##.#.##.##.##.#.##.##.##.#
#..S##..S##..S##..S##..S##..S##
###############################
"""

# Tier 2: Varied aspect ratios and non-horizontal compartment layouts.
# Tall narrow region with 3 robots stacked VERTICALLY (separated by horizontal
# '#' rows rather than vertical '#' columns).
_T2_TALL_NARROW_VERTICAL = """\
#######
#@...##
#.###.#
#...#.#
###.#.#
#S..#.#
#######
#...#@#
#.###.#
#.#...#
#.#.###
#S....#
#######
###S###
#.#.###
#.#...#
#.#.#.#
#...#@#
#######
"""

# Wide shallow region (5 rows x 35 cols) with 3 isolated shallow corridors.
_T2_WIDE_SHALLOW_HORIZONTAL = """\
###################################
#@........##.........@##@........##
#.#######.##.########.##.#######.##
#........S##S.........##........S##
###################################
"""

# Multi-region input with differing dimensions, including a 2x2 grid of
# isolated compartments where @ and S appear in varied corners.
_T2_MIXED_DIMS_AND_2X2 = """\
#########
#@..#..@#
#.###.###
#..S#..S#
#########
###S###S#
###.###.#
#@..#@..#
#########

#######
#@...##
###.#.#
#...#.#
#.###.#
#S....#
#######
###S###
#.#.###
#.#...#
#.#.###
#....@#
#######

#########################
#@........##.........@###
#.#######.##.#########.##
#........S##S..........##
#########################
"""


def _parse_regions(text: str) -> list[tuple[str, ...]]:
    """Parse blank-line-separated region grids from raw Day 10 puzzle input.

    Args:
        text: Raw puzzle input text containing one or more ASCII map regions.

    Returns:
        List of rectangular region grids, each represented as a tuple of rows.

    Raises:
        ValueError: If no regions exist, a region is non-rectangular, contains
            unknown tile characters, or lacks any robot or shelter.
    """
    regions: list[tuple[str, ...]] = []
    current: list[str] = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            if current:
                regions.append(tuple(current))
                current = []
        else:
            current.append(line)
    if current:
        regions.append(tuple(current))

    if not regions:
        raise ValueError("Day 10 input must contain at least one region")

    for idx, grid in enumerate(regions, start=1):
        width = len(grid[0])
        if width == 0:
            raise ValueError(f"Region {idx} contains an empty row")
        robot_count = 0
        shelter_count = 0
        for row in grid:
            if len(row) != width:
                raise ValueError(f"Region {idx} is not rectangular")
            for ch in row:
                if ch not in _VALID_TILES:
                    raise ValueError(f"Region {idx} contains invalid tile {ch!r}")
                if ch == "@":
                    robot_count += 1
                elif ch == "S":
                    shelter_count += 1
        if robot_count == 0:
            raise ValueError(f"Region {idx} contains no robots")
        if shelter_count < robot_count:
            raise ValueError(
                f"Region {idx} has fewer shelters ({shelter_count}) than "
                f"robots ({robot_count})"
            )

    return regions


def _extract_components(
    grid: tuple[str, ...],
) -> list[tuple[list[tuple[int, int]], dict[tuple[int, int], int]]]:
    """Partition all non-wall tiles in a region into 4-connected components.

    Args:
        grid: Rectangular tuple of grid row strings.

    Returns:
        List of (cells, cell_to_index) pairs for each connected component
        containing at least one non-wall tile.
    """
    height = len(grid)
    width = len(grid[0])
    visited: set[tuple[int, int]] = set()
    components: list[tuple[list[tuple[int, int]], dict[tuple[int, int], int]]] = []

    for r in range(height):
        for c in range(width):
            if grid[r][c] == "#" or (r, c) in visited:
                continue
            cells: list[tuple[int, int]] = [(r, c)]
            cell_to_idx: dict[tuple[int, int], int] = {(r, c): 0}
            visited.add((r, c))
            queue: deque[tuple[int, int]] = deque([(r, c)])
            while queue:
                cr, cc = queue.popleft()
                for dr, dc in _DIRS:
                    nr, nc = cr + dr, cc + dc
                    if (
                        0 <= nr < height
                        and 0 <= nc < width
                        and grid[nr][nc] != "#"
                        and (nr, nc) not in visited
                    ):
                        visited.add((nr, nc))
                        cell_to_idx[(nr, nc)] = len(cells)
                        cells.append((nr, nc))
                        queue.append((nr, nc))
            components.append((cells, cell_to_idx))

    return components


def _solve_part_one_component(
    grid: tuple[str, ...],
    cells: list[tuple[int, int]],
    cell_to_idx: dict[tuple[int, int], int],
) -> int:
    """Compute exact minimum single-robot moves for one connected component.

    For a single robot, runs multi-target BFS to its nearest shelter. For two
    or more robots sharing a connected component, runs exact multi-robot joint
    state-space A* (with admissible consistent heuristic equal to the sum of
    per-robot shortest distances to any shelter), moving one robot at a time
    onto unoccupied adjacent tiles until every robot occupies a distinct
    shelter.

    Args:
        grid: Region grid rows.
        cells: Ordered list of open (row, col) coordinates in this component.
        cell_to_idx: Mapping from coordinate to local index in cells.

    Returns:
        Exact minimum number of single-robot moves to place every robot in
        this component onto a distinct shelter.

    Raises:
        ValueError: If the component has fewer shelters than robots or no
            valid non-colliding sequence exists.
    """
    robots = [u for u, (r, c) in enumerate(cells) if grid[r][c] == "@"]
    if not robots:
        return 0
    shelters = frozenset(u for u, (r, c) in enumerate(cells) if grid[r][c] == "S")
    if len(shelters) < len(robots):
        raise ValueError(
            f"Component has {len(robots)} robots but only {len(shelters)} shelters"
        )

    n = len(cells)
    adj: list[tuple[int, ...]] = []
    for r, c in cells:
        nbrs = [
            cell_to_idx[(r + dr, c + dc)]
            for dr, dc in _DIRS
            if (r + dr, c + dc) in cell_to_idx
        ]
        adj.append(tuple(nbrs))

    # Multi-source BFS from all shelters to compute exact nearest-S distance.
    dist_to_s = [-1] * n
    bfs_q: deque[int] = deque()
    for s in shelters:
        dist_to_s[s] = 0
        bfs_q.append(s)
    while bfs_q:
        u = bfs_q.popleft()
        nd = dist_to_s[u] + 1
        for v in adj[u]:
            if dist_to_s[v] == -1:
                dist_to_s[v] = nd
                bfs_q.append(v)

    if len(robots) == 1:
        ans = dist_to_s[robots[0]]
        if ans < 0:
            raise ValueError("Robot cannot reach any shelter")
        return ans

    # Exact joint state-space A* over sorted tuples of distinct robot cells.
    start = tuple(sorted(robots))
    if all(u in shelters for u in start):
        return 0
    h0 = sum(dist_to_s[u] for u in start)
    best_g: dict[tuple[int, ...], int] = {start: 0}
    buckets: dict[int, list[tuple[int, tuple[int, ...]]]] = {h0: [(0, start)]}
    f_min = h0

    while buckets:
        while f_min not in buckets:
            f_min += 1
        bucket = buckets[f_min]
        g, state = bucket.pop()
        if not bucket:
            del buckets[f_min]
        if g > best_g[state]:
            continue
        if all(u in shelters for u in state):
            return g

        occupied = set(state)
        ng = g + 1
        base_h = f_min - g
        for idx, u in enumerate(state):
            du = dist_to_s[u]
            prefix = state[:idx]
            suffix = state[idx + 1 :]
            for v in adj[u]:
                if v in occupied:
                    continue
                nxt = tuple(sorted(prefix + (v,) + suffix))
                prev = best_g.get(nxt)
                if prev is not None and prev <= ng:
                    continue
                best_g[nxt] = ng
                nf = ng + base_h - du + dist_to_s[v]
                if nf in buckets:
                    buckets[nf].append((ng, nxt))
                else:
                    buckets[nf] = [(ng, nxt)]

    raise ValueError("No valid non-colliding Part 1 solution found")


def oracle_part_one(text: str) -> int:
    """Compute the exact Part 1 product across all regions.

    Moves one robot at a time onto adjacent non-crystal unoccupied tiles,
    handling single-robot components, extra shelters (S > R), and
    multi-robot shared components via exact joint state-space search.

    Args:
        text: Raw Day 10 puzzle input text.

    Returns:
        Product of minimum instruction counts across all regions.

    Raises:
        ValueError: If input is malformed or any region is unsolvable.
    """
    regions = _parse_regions(text)
    totals: list[int] = []
    for grid in regions:
        region_moves = 0
        for cells, cell_to_idx in _extract_components(grid):
            region_moves += _solve_part_one_component(grid, cells, cell_to_idx)
        totals.append(region_moves)
    return math.prod(totals)


def _solve_part_two_region(grid: tuple[str, ...]) -> int:
    """Compute exact minimum broadcast instructions for one region.

    Requires every robot in the region to reside in its own isolated connected
    component (so simultaneous robot-robot collision semantics never arise,
    matching problem.txt). Uses exact Dial-bucket A* with admissible consistent
    single-robot and pairwise reverse-BFS heuristics, supporting arbitrary
    cycles and multiple shelters (S >= 1) per robot component.

    Args:
        grid: Rectangular tuple of region grid rows.

    Returns:
        Exact minimum number of broadcast instructions so every robot is
        simultaneously in a shelter.

    Raises:
        ValueError: If two robots share a connected component, any robot
            cannot reach a shelter, or no joint broadcast solution exists.
    """
    components = _extract_components(grid)
    robot_comps: list[
        tuple[list[tuple[int, int]], dict[tuple[int, int], int], int]
    ] = []
    for cells, cell_to_idx in components:
        comp_robots = [u for u, (r, c) in enumerate(cells) if grid[r][c] == "@"]
        if len(comp_robots) > 1:
            raise ValueError(
                "Part 2 requires every robot in a region to occupy an "
                "isolated connected component"
            )
        if len(comp_robots) == 1:
            robot_comps.append((cells, cell_to_idx, comp_robots[0]))

    k = len(robot_comps)
    shelter_sets: list[frozenset[int]] = []
    trans: list[list[list[int]]] = []
    rev: list[list[list[list[int]]]] = []
    start_ids: list[int] = []

    for cells, cell_to_idx, start_u in robot_comps:
        n = len(cells)
        shelters = frozenset(u for u, (r, c) in enumerate(cells) if grid[r][c] == "S")
        if not shelters:
            raise ValueError("Robot component contains no shelter")
        t_i: list[list[int]] = []
        r_i: list[list[list[int]]] = []
        for dr, dc in _DIRS:
            td = [0] * n
            rd: list[list[int]] = [[] for _ in range(n)]
            for u, (r, c) in enumerate(cells):
                v = cell_to_idx.get((r + dr, c + dc), u)
                td[u] = v
                rd[v].append(u)
            t_i.append(td)
            r_i.append(rd)
        shelter_sets.append(shelters)
        trans.append(t_i)
        rev.append(r_i)
        start_ids.append(start_u)

    # Exact single-robot reverse BFS distance from any shelter in component.
    dist1: list[list[int]] = []
    for i in range(k):
        n = len(robot_comps[i][0])
        d = [-1] * n
        q: deque[int] = deque()
        for s in shelter_sets[i]:
            d[s] = 0
            q.append(s)
        while q:
            v = q.popleft()
            dv = d[v] + 1
            for dir_idx in range(4):
                for u in rev[i][dir_idx][v]:
                    if d[u] == -1:
                        d[u] = dv
                        q.append(u)
        if d[start_ids[i]] == -1:
            raise ValueError("Robot cannot reach any shelter")
        dist1.append(d)

    if k == 1:
        return dist1[0][start_ids[0]]

    if k == 2:
        return _astar_two_robots(
            n0=len(robot_comps[0][0]),
            n1=len(robot_comps[1][0]),
            start0=start_ids[0],
            start1=start_ids[1],
            d0=dist1[0],
            d1=dist1[1],
            t0=trans[0],
            t1=trans[1],
            s0=shelter_sets[0],
            s1=shelter_sets[1],
        )

    # Compute exact pairwise reverse-BFS heuristics for small robot pairs.
    pair_dists: list[tuple[int, int, int, list[int]]] = []
    for i in range(k):
        ni = len(robot_comps[i][0])
        for j in range(i + 1, k):
            nj = len(robot_comps[j][0])
            if ni * nj > _PAIRWISE_STATE_LIMIT:
                continue
            d2 = [-1] * (ni * nj)
            pq: deque[tuple[int, int]] = deque()
            for si in shelter_sets[i]:
                base = si * nj
                for sj in shelter_sets[j]:
                    d2[base + sj] = 0
                    pq.append((si, sj))
            ri = rev[i]
            rj = rev[j]
            while pq:
                vi, vj = pq.popleft()
                nd = d2[vi * nj + vj] + 1
                for dir_idx in range(4):
                    for ui in ri[dir_idx][vi]:
                        base = ui * nj
                        for uj in rj[dir_idx][vj]:
                            idx = base + uj
                            if d2[idx] == -1:
                                d2[idx] = nd
                                pq.append((ui, uj))
            pair_dists.append((i, j, nj, d2))

    start = tuple(start_ids)

    def heuristic(state: tuple[int, ...]) -> int:
        hval = 0
        for idx, u in enumerate(state):
            hval = max(hval, dist1[idx][u])
        for i, j, nj, d2 in pair_dists:
            dv = d2[state[i] * nj + state[j]]
            if dv < 0:
                return -1
            hval = max(hval, dv)
        return hval

    h0 = heuristic(start)
    if h0 < 0:
        raise ValueError("No joint Part 2 broadcast solution exists")
    if h0 == 0:
        return 0

    best_g: dict[tuple[int, ...], int] = {start: 0}
    buckets: dict[int, list[tuple[int, tuple[int, ...]]]] = {h0: [(0, start)]}
    f_min = h0

    while buckets:
        while f_min not in buckets:
            f_min += 1
        bucket = buckets[f_min]
        g, state = bucket.pop()
        if not bucket:
            del buckets[f_min]
        if g > best_g[state]:
            continue
        if all(state[i] in shelter_sets[i] for i in range(k)):
            return g
        ng = g + 1
        for dir_idx in range(4):
            nxt = tuple(trans[i][dir_idx][state[i]] for i in range(k))
            if nxt == state:
                continue
            prev = best_g.get(nxt)
            if prev is not None and prev <= ng:
                continue
            nh = heuristic(nxt)
            if nh < 0:
                continue
            best_g[nxt] = ng
            nf = ng + nh
            if nf in buckets:
                buckets[nf].append((ng, nxt))
            else:
                buckets[nf] = [(ng, nxt)]

    raise ValueError("No joint Part 2 broadcast solution exists")


def _astar_two_robots(
    *,
    n0: int,
    n1: int,
    start0: int,
    start1: int,
    d0: list[int],
    d1: list[int],
    t0: list[list[int]],
    t1: list[list[int]],
    s0: frozenset[int],
    s1: frozenset[int],
) -> int:
    """Run integer-packed Dial-bucket A* for a 2-robot broadcast region.

    Uses the exact consistent heuristic max(d0[u0], d1[u1]) and flat-array
    storage when n0 * n1 fits within _FLAT_PAIR_LIMIT.

    Args:
        n0: Number of open cells in robot 0's component.
        n1: Number of open cells in robot 1's component.
        start0: Starting cell index of robot 0.
        start1: Starting cell index of robot 1.
        d0: Single-robot shelter distances for robot 0.
        d1: Single-robot shelter distances for robot 1.
        t0: Direction transition tables for robot 0.
        t1: Direction transition tables for robot 1.
        s0: Shelter cell indices in robot 0's component.
        s1: Shelter cell indices in robot 1's component.

    Returns:
        Minimum broadcast instruction count for both robots to occupy shelters.

    Raises:
        ValueError: If no broadcast sequence places both robots in shelters.
    """
    h0 = max(d0[start0], d1[start1])
    if h0 == 0:
        return 0

    start_key = start0 * n1 + start1
    t00, t01, t02, t03 = t0
    t10, t11, t12, t13 = t1
    use_flat = n0 * n1 <= _FLAT_PAIR_LIMIT
    flat_g: list[int] = [-1] * (n0 * n1) if use_flat else []
    dict_g: dict[int, int] = {}
    if use_flat:
        flat_g[start_key] = 0
    else:
        dict_g[start_key] = 0

    buckets: dict[int, list[int]] = {h0: [start_key]}
    f_min = h0

    while buckets:
        while f_min not in buckets:
            f_min += 1
        bucket = buckets[f_min]
        key = bucket.pop()
        if not bucket:
            del buckets[f_min]
        g = flat_g[key] if use_flat else dict_g[key]
        u0, u1 = divmod(key, n1)
        if g + max(d0[u0], d1[u1]) != f_min:
            continue
        if u0 in s0 and u1 in s1:
            return g
        ng = g + 1
        for nu0, nu1 in (
            (t00[u0], t10[u1]),
            (t01[u0], t11[u1]),
            (t02[u0], t12[u1]),
            (t03[u0], t13[u1]),
        ):
            nkey = nu0 * n1 + nu1
            if nkey == key:
                continue
            if use_flat:
                prev = flat_g[nkey]
                if prev != -1 and prev <= ng:
                    continue
                flat_g[nkey] = ng
            else:
                prev_opt = dict_g.get(nkey)
                if prev_opt is not None and prev_opt <= ng:
                    continue
                dict_g[nkey] = ng
            nf = ng + max(d0[nu0], d1[nu1])
            if nf in buckets:
                buckets[nf].append(nkey)
            else:
                buckets[nf] = [nkey]

    raise ValueError("No joint Part 2 broadcast solution exists")


def oracle_part_two(text: str) -> int:
    """Compute the exact Part 2 broadcast-mode product across all regions.

    Args:
        text: Raw Day 10 puzzle input text with isolated robot components.

    Returns:
        Product of minimum broadcast instruction counts across all regions.

    Raises:
        ValueError: If input is malformed, robots share a component, or any
            region is unsolvable.
    """
    regions = _parse_regions(text)
    return math.prod(_solve_part_two_region(grid) for grid in regions)


def _generate_tree_submaze(
    rng: random.Random,
    cell_rows: int,
    cell_cols: int,
) -> list[list[str]]:
    """Generate one bordered spanning-tree sub-maze matching input.txt style.

    Builds a (2*cell_rows - 1) x (2*cell_cols - 1) interior maze with '@' at
    top-left (0, 0) and 'S' at bottom-right (interior_h - 1, interior_w - 1).

    Args:
        rng: Seeded random.Random instance.
        cell_rows: Number of odd-grid maze rooms vertically (>= 2).
        cell_cols: Number of odd-grid maze rooms horizontally (>= 2).

    Returns:
        Interior character grid without the outer '#' border.
    """
    ih = 2 * cell_rows - 1
    iw = 2 * cell_cols - 1
    grid = [["#"] * iw for _ in range(ih)]
    visited = [[False] * cell_cols for _ in range(cell_rows)]
    stack = [(0, 0)]
    visited[0][0] = True
    grid[0][0] = "."

    while stack:
        cr, cc = stack[-1]
        nbrs = [
            (cr + dr, cc + dc)
            for dr, dc in _DIRS
            if 0 <= cr + dr < cell_rows
            and 0 <= cc + dc < cell_cols
            and not visited[cr + dr][cc + dc]
        ]
        if not nbrs:
            stack.pop()
            continue
        nr, nc = rng.choice(nbrs)
        visited[nr][nc] = True
        grid[cr + nr][cc + nc] = "."
        grid[2 * nr][2 * nc] = "."
        stack.append((nr, nc))

    grid[0][0] = "@"
    grid[ih - 1][iw - 1] = "S"
    return grid


def _assemble_horizontal_region(submazes: list[list[list[str]]]) -> str:
    """Place equal-height interior sub-mazes side by side with '#' walls."""
    ih = len(submazes[0])
    total_w = sum(len(m[0]) for m in submazes) + len(submazes) + 1
    border = "#" * total_w
    rows: list[str] = [border]
    for r in range(ih):
        parts = ["#"]
        for maze in submazes:
            parts.append("".join(maze[r]))
            parts.append("#")
        rows.append("".join(parts))
    rows.append(border)
    return "\n".join(rows) + "\n"


def _baseline_input(seed: int) -> str:
    """Generate a deterministic multi-region baseline matching input.txt shape.

    Produces three regions containing 3, 4, and 3 isolated spanning-tree
    sub-mazes placed side by side with '#' borders, '@' on top interior rows,
    and 'S' on bottom interior rows.

    Args:
        seed: Seed for random.Random.

    Returns:
        Blank-line-separated multi-region puzzle input string.
    """
    rng = random.Random(seed)
    specs = (
        (3, 3, 3),  # 3 robots, 5x5 interior each
        (4, 3, 3),  # 4 robots, 5x5 interior each
        (3, 4, 4),  # 3 robots, 7x7 interior each
    )
    regions: list[str] = []
    for count, cell_rows, cell_cols in specs:
        submazes = [
            _generate_tree_submaze(rng, cell_rows, cell_cols) for _ in range(count)
        ]
        regions.append(_assemble_horizontal_region(submazes))
    return "\n".join(regions)


def _make_case(
    *,
    case_id: str,
    tier: Tier,
    category: str,
    part: Part,
    text: str,
    description: str,
    expected: str | None = None,
) -> TestCase:
    """Build one TestCase, deriving expected from the oracle if omitted."""
    if expected is None:
        oracle = oracle_part_one if part == 1 else oracle_part_two
        expected = normalize_answer(oracle(text))
    return TestCase(
        case_id=case_id,
        tier=tier,
        category=category,
        part=part,
        text=text,
        expected=expected,
        description=description,
    )


def _both_parts(
    *,
    prefix: str,
    tier: Tier,
    category: str,
    text: str,
    description: str,
    expected_p1: str | None = None,
    expected_p2: str | None = None,
) -> list[TestCase]:
    """Create paired Part 1 and Part 2 TestCase entries for one puzzle map."""
    return [
        _make_case(
            case_id=f"{prefix}_p1",
            tier=tier,
            category=category,
            part=1,
            text=text,
            description=f"{description} (part 1)",
            expected=expected_p1,
        ),
        _make_case(
            case_id=f"{prefix}_p2",
            tier=tier,
            category=category,
            part=2,
            text=text,
            description=f"{description} (part 2)",
            expected=expected_p2,
        ),
    ]


def build_cases() -> list[TestCase]:
    """Build deterministic Tier 1 and Tier 2 generality test cases for Day 10.

    Returns:
        Ordered list of TestCase objects covering the problem.txt worked
        examples, seeded input-shaped baselines, and valid-spec Tier 2 stress
        cases.
    """
    cases: list[TestCase] = []

    # Tier 1: Worked example (full 3-region input + individual region slices).
    cases.extend(
        _both_parts(
            prefix="t1_example_full",
            tier="tier1",
            category="worked_example",
            text=_EX_FULL,
            description="Full 3-region worked example from problem.txt",
            expected_p1="48384",
            expected_p2="11424",
        )
    )
    cases.extend(
        _both_parts(
            prefix="t1_example_r1",
            tier="tier1",
            category="worked_example",
            text=_EX_REGION_1,
            description="Region 1 slice of worked example from problem.txt",
            expected_p1="28",
            expected_p2="21",
        )
    )
    cases.extend(
        _both_parts(
            prefix="t1_example_r2",
            tier="tier1",
            category="worked_example",
            text=_EX_REGION_2,
            description="Region 2 slice of worked example from problem.txt",
            expected_p1="36",
            expected_p2="16",
        )
    )
    cases.extend(
        _both_parts(
            prefix="t1_example_r3",
            tier="tier1",
            category="worked_example",
            text=_EX_REGION_3,
            description="Region 3 slice of worked example from problem.txt",
            expected_p1="48",
            expected_p2="34",
        )
    )

    # Tier 1: Seeded input-shaped multi-region baselines (3-4 robots/region).
    for idx, seed in enumerate((20261001, 20261002, 20261003), start=1):
        cases.extend(
            _both_parts(
                prefix=f"t1_baseline_s{idx}",
                tier="tier1",
                category="baseline_input_shape",
                text=_baseline_input(seed),
                description=f"Seeded input-shaped multi-region map (seed {seed})",
            )
        )

    # Tier 2: Shared-component Part 1 matching (Part 1 only; unambiguous under
    # single-robot moves, tests 1-robot-per-component assumptions and greedy).
    cases.append(
        _make_case(
            case_id="t2_shared_matching_2r2s_p1",
            tier="tier2",
            category="shared_component_matching_p1",
            part=1,
            text=_T2_SHARED_MATCHING_2R2S,
            description=(
                "Two regions with 2 robots and 2 shelters sharing one "
                "connected component, requiring bipartite matching over greedy"
            ),
        )
    )
    cases.append(
        _make_case(
            case_id="t2_shared_matching_2r3s_p1",
            tier="tier2",
            category="shared_component_matching_p1",
            part=1,
            text=_T2_SHARED_MATCHING_2R3S,
            description=(
                "2 robots and 3 shelters (S > R) sharing one connected component"
            ),
        )
    )
    cases.append(
        _make_case(
            case_id="t2_shared_matching_3r3s_p1",
            tier="tier2",
            category="shared_component_matching_p1",
            part=1,
            text=_T2_SHARED_MATCHING_3R3S,
            description=("3 robots and 3 shelters sharing one connected component"),
        )
    )

    # Tier 2: Shared-component Part 1 blocking / corridor ordering (Part 1).
    cases.append(
        _make_case(
            case_id="t2_shared_blocking_corridor_p1",
            tier="tier2",
            category="shared_component_blocking_p1",
            part=1,
            text=_T2_SHARED_BLOCKING_CORRIDOR,
            description=(
                "Narrow corridors where one robot blocks the other's path "
                "and joint BFS strictly exceeds independent shortest-path sum"
            ),
        )
    )
    cases.append(
        _make_case(
            case_id="t2_shared_blocking_tjunction_p1",
            tier="tier2",
            category="shared_component_blocking_p1",
            part=1,
            text=_T2_SHARED_BLOCKING_TJUNCTION,
            description=(
                "T-junction where one robot traps the other in a dead-end "
                "stem and joint BFS strictly exceeds independent sum"
            ),
        )
    )

    # Tier 2: Extra shelters (S > R) with Part 1 trap vs Part 2 faster sync.
    cases.extend(
        _both_parts(
            prefix="t2_extra_shelters_trap",
            tier="tier2",
            category="extra_shelters",
            text=_T2_EXTRA_SHELTERS_TRAP,
            description=(
                "Extra shelter (S > R) where Part 1 uses nearer trap shelter "
                "and Part 2 synchronises faster using the farther shelter"
            ),
        )
    )
    cases.extend(
        _both_parts(
            prefix="t2_extra_shelters_multi",
            tier="tier2",
            category="extra_shelters",
            text=_T2_EXTRA_SHELTERS_MULTI,
            description=(
                "Multi-region input with 2-3 shelters inside single robot "
                "components (S > R)"
            ),
        )
    )

    # Tier 2: Leave-and-reenter shelter in broadcast mode (Part 2).
    cases.append(
        _make_case(
            case_id="t2_leave_reenter_single_p2",
            tier="tier2",
            category="leave_and_reenter_shelter",
            part=2,
            text=_T2_LEAVE_REENTER_SINGLE,
            description=(
                "Robot enters shelter on step 1, must leave during peer "
                "moves, and re-enter at the end"
            ),
        )
    )
    cases.append(
        _make_case(
            case_id="t2_leave_reenter_multi_p2",
            tier="tier2",
            category="leave_and_reenter_shelter",
            part=2,
            text=_T2_LEAVE_REENTER_MULTI,
            description=(
                "Robot enters shelter early, retreats 3 tiles out during "
                "peer moves, then re-enters"
            ),
        )
    )
    cases.append(
        _make_case(
            case_id="t2_leave_reenter_two_regions_p2",
            tier="tier2",
            category="leave_and_reenter_shelter",
            part=2,
            text=_T2_LEAVE_REENTER_TWO_REGIONS,
            description=(
                "Two-region input requiring multiple robots to leave and "
                "re-enter shelters"
            ),
        )
    )

    # Tier 2: Cyclic corridors requiring detour away from shelter (Part 2).
    cases.append(
        _make_case(
            case_id="t2_detour_cyclic_ring_p2",
            tier="tier2",
            category="detour_away_from_shelter",
            part=2,
            text=_T2_DETOUR_CYCLIC_RING,
            description=(
                "Cyclic 3x3 ring where stepping away from S around the loop "
                "synchronises faster than monotone moves"
            ),
        )
    )
    cases.append(
        _make_case(
            case_id="t2_detour_cyclic_multi_p2",
            tier="tier2",
            category="detour_away_from_shelter",
            part=2,
            text=_T2_DETOUR_CYCLIC_MULTI,
            description=(
                "3-robot cyclic region where looping away from S beats "
                "monotone-to-shelter movement"
            ),
        )
    )

    # Tier 2: Single-robot regions and mixed 1-robot / 2-robot inputs.
    cases.extend(
        _both_parts(
            prefix="t2_single_robot_only",
            tier="tier2",
            category="single_robot_region",
            text=_T2_SINGLE_ROBOT_ONLY,
            description="Single region containing only 1 robot",
        )
    )
    cases.extend(
        _both_parts(
            prefix="t2_mixed_single_and_pair",
            tier="tier2",
            category="single_robot_region",
            text=_T2_MIXED_SINGLE_AND_PAIR,
            description="Multi-region input mixing 1-robot and 2-robot regions",
        )
    )

    # Tier 2: Single-region input (no blank-line separator).
    cases.extend(
        _both_parts(
            prefix="t2_single_region_3robots",
            tier="tier2",
            category="single_region_input",
            text=_T2_SINGLE_REGION_3ROBOTS,
            description="Single-region input with 3 isolated robots",
        )
    )

    # Tier 2: Many robots in one group (5 and 6 isolated robots).
    cases.extend(
        _both_parts(
            prefix="t2_many_robots_5",
            tier="tier2",
            category="many_robots_group",
            text=_T2_MANY_ROBOTS_5,
            description="Region with 5 isolated robots in compact sub-mazes",
        )
    )
    cases.extend(
        _both_parts(
            prefix="t2_many_robots_6",
            tier="tier2",
            category="many_robots_group",
            text=_T2_MANY_ROBOTS_6,
            description="Region with 6 isolated robots in compact sub-mazes",
        )
    )

    # Tier 2: Varied aspect ratios and non-horizontal layouts.
    cases.extend(
        _both_parts(
            prefix="t2_tall_narrow_vertical",
            tier="tier2",
            category="varied_aspect_ratios",
            text=_T2_TALL_NARROW_VERTICAL,
            description=(
                "Tall narrow region with 3 robots stacked vertically across "
                "horizontal walls"
            ),
        )
    )
    cases.extend(
        _both_parts(
            prefix="t2_wide_shallow_horizontal",
            tier="tier2",
            category="varied_aspect_ratios",
            text=_T2_WIDE_SHALLOW_HORIZONTAL,
            description="Wide shallow region with 3 isolated corridors",
        )
    )
    cases.extend(
        _both_parts(
            prefix="t2_mixed_dims_and_2x2",
            tier="tier2",
            category="varied_aspect_ratios",
            text=_T2_MIXED_DIMS_AND_2X2,
            description=(
                "Multi-region input with differing dimensions and a 2x2 "
                "grid of isolated compartments"
            ),
        )
    )

    return cases


def get_spec() -> DayAuditSpec:
    """Return the DayAuditSpec for Advent of Code 2026 Day 10."""
    return DayAuditSpec(
        day=10,
        title="Icy Expanse",
        oracle_part_one=oracle_part_one,
        oracle_part_two=oracle_part_two,
        build_cases=build_cases,
    )
