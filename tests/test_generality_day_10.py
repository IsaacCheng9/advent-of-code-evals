"""Unit tests for the Advent of Code 2026 Day 10 generality audit spec."""

from __future__ import annotations

import itertools
import math
import sys
import time
from collections import deque
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
# Add repo root for `uv run pytest` when package=false omits CWD from sys.path.
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.generality.days import day_10, discover_days
from scripts.generality.days.day_10 import (
    build_cases,
    get_spec,
    oracle_part_one,
    oracle_part_two,
)
from scripts.generality.runner import validate_day_spec

_DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _split_regions(text: str) -> list[list[str]]:
    """Split raw puzzle text into rectangular region line lists."""
    blocks: list[list[str]] = []
    cur: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            if cur:
                blocks.append(cur)
                cur = []
        else:
            cur.append(line)
    if cur:
        blocks.append(cur)
    return blocks


def _bfs_dists_from(
    grid: list[str],
    start: tuple[int, int],
) -> dict[tuple[int, int], int]:
    """Compute unweighted shortest-path distances from one tile on a grid."""
    h, w = len(grid), len(grid[0])
    dist = {start: 0}
    queue = deque([start])
    while queue:
        r, c = queue.popleft()
        for dr, dc in _DIRS:
            nr, nc = r + dr, c + dc
            if (
                0 <= nr < h
                and 0 <= nc < w
                and grid[nr][nc] != "#"
                and (nr, nc) not in dist
            ):
                dist[(nr, nc)] = dist[(r, c)] + 1
                queue.append((nr, nc))
    return dist


def _independent_nearest_sum_region(grid: list[str]) -> int:
    """Sum each robot's shortest distance to its nearest shelter."""
    h, w = len(grid), len(grid[0])
    robots = [(r, c) for r in range(h) for c in range(w) if grid[r][c] == "@"]
    shelters = [(r, c) for r in range(h) for c in range(w) if grid[r][c] == "S"]
    total = 0
    for robot in robots:
        dists = _bfs_dists_from(grid, robot)
        total += min(dists[s] for s in shelters if s in dists)
    return total


def _greedy_scan_order_region(grid: list[str]) -> int:
    """Assign each robot in scan order to its nearest unclaimed shelter."""
    h, w = len(grid), len(grid[0])
    robots = [(r, c) for r in range(h) for c in range(w) if grid[r][c] == "@"]
    remaining = {(r, c) for r in range(h) for c in range(w) if grid[r][c] == "S"}
    total = 0
    for robot in robots:
        dists = _bfs_dists_from(grid, robot)
        best = min(
            (s for s in remaining if s in dists),
            key=lambda s: (dists[s], s),
        )
        total += dists[best]
        remaining.remove(best)
    return total


def _min_weight_matching_region(grid: list[str]) -> int:
    """Compute exact minimum-weight robot-to-shelter matching for a region."""
    h, w = len(grid), len(grid[0])
    robots = [(r, c) for r in range(h) for c in range(w) if grid[r][c] == "@"]
    shelters = [(r, c) for r in range(h) for c in range(w) if grid[r][c] == "S"]
    dist_maps = [_bfs_dists_from(grid, r) for r in robots]
    best = 10**9
    for perm in itertools.permutations(shelters, len(robots)):
        if all(perm[i] in dist_maps[i] for i in range(len(robots))):
            cost = sum(dist_maps[i][perm[i]] for i in range(len(robots)))
            best = min(best, cost)
    return best


def _plain_bfs_p1_region(grid: list[str]) -> int:
    """Solve one small Part 1 region via unoptimized joint-state plain BFS."""
    h, w = len(grid), len(grid[0])
    robots = tuple(
        sorted((r, c) for r in range(h) for c in range(w) if grid[r][c] == "@")
    )
    shelters = {(r, c) for r in range(h) for c in range(w) if grid[r][c] == "S"}
    seen = {robots: 0}
    queue = deque([robots])
    while queue:
        state = queue.popleft()
        d = seen[state]
        if all(p in shelters for p in state):
            return d
        occ = set(state)
        for idx, (r, c) in enumerate(state):
            for dr, dc in _DIRS:
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < h
                    and 0 <= nc < w
                    and grid[nr][nc] != "#"
                    and (nr, nc) not in occ
                ):
                    nxt = tuple(sorted(state[:idx] + ((nr, nc),) + state[idx + 1 :]))
                    if nxt not in seen:
                        seen[nxt] = d + 1
                        queue.append(nxt)
    raise AssertionError("No Part 1 path found")


def _plain_bfs_p2_region(
    grid: list[str],
    *,
    mode: str = "real",
    shelters_override: set[tuple[int, int]] | None = None,
) -> int | None:
    """Solve one small Part 2 region via plain BFS under a specified mode.

    Args:
        grid: Region rows.
        mode: One of 'real', 'freeze' (robots freeze upon entering S),
            'no_leave' (forbids any step moving a robot off S), or
            'no_detour' (forbids any step increasing single-robot distance to
            nearest shelter).
        shelters_override: Optional subset of shelter tiles to treat as valid.

    Returns:
        Minimum broadcast moves, or None if unsolvable under mode.
    """
    h, w = len(grid), len(grid[0])
    robots = tuple((r, c) for r in range(h) for c in range(w) if grid[r][c] == "@")
    shelters = (
        shelters_override
        if shelters_override is not None
        else {(r, c) for r in range(h) for c in range(w) if grid[r][c] == "S"}
    )

    # Precompute single-robot distances from shelters for no_detour mode.
    dist_to_s: dict[tuple[int, int], int] = {}
    if mode == "no_detour":
        dq = deque(shelters)
        for s in shelters:
            dist_to_s[s] = 0
        while dq:
            r, c = dq.popleft()
            for dr, dc in _DIRS:
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < h
                    and 0 <= nc < w
                    and grid[nr][nc] != "#"
                    and (nr, nc) not in dist_to_s
                ):
                    dist_to_s[(nr, nc)] = dist_to_s[(r, c)] + 1
                    dq.append((nr, nc))

    seen = {robots: 0}
    queue = deque([robots])
    while queue:
        state = queue.popleft()
        d = seen[state]
        if all(p in shelters for p in state):
            return d
        for dr, dc in _DIRS:
            nxt: list[tuple[int, int]] = []
            valid = True
            for r, c in state:
                if mode == "freeze" and (r, c) in shelters:
                    np = (r, c)
                else:
                    nr, nc = r + dr, c + dc
                    np = (
                        (nr, nc)
                        if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != "#"
                        else (r, c)
                    )
                if mode == "no_leave" and (r, c) in shelters and np != (r, c):
                    valid = False
                    break
                if mode == "no_detour" and dist_to_s[np] > dist_to_s[(r, c)]:
                    valid = False
                    break
                nxt.append(np)
            if not valid:
                continue
            nxt_t = tuple(nxt)
            if nxt_t not in seen:
                seen[nxt_t] = d + 1
                queue.append(nxt_t)
    return None


def _has_cycle(grid: list[str]) -> bool:
    """Return True if any open connected component contains a cycle."""
    h, w = len(grid), len(grid[0])
    nodes = {(r, c) for r in range(h) for c in range(w) if grid[r][c] != "#"}
    edges = sum(
        1 for r, c in nodes for dr, dc in ((0, 1), (1, 0)) if (r + dr, c + dc) in nodes
    )
    visited: set[tuple[int, int]] = set()
    components = 0
    for node in nodes:
        if node in visited:
            continue
        components += 1
        q = deque([node])
        visited.add(node)
        while q:
            r, c = q.popleft()
            for dr, dc in _DIRS:
                nbr = (r + dr, c + dc)
                if nbr in nodes and nbr not in visited:
                    visited.add(nbr)
                    q.append(nbr)
    return edges > len(nodes) - components


def test_discover_days_loads_day_10() -> None:
    """discover_days() discovers and loads the Day 10 audit specification."""
    specs = discover_days()
    assert 10 in specs
    spec = specs[10]
    assert spec.day == 10
    assert spec.title == "Icy Expanse"
    assert spec.part_two_is_none is False


def test_validate_day_spec_passes() -> None:
    """Verify validate_day_spec() on Day 10 cases and real input.txt."""
    spec = get_spec()
    cases = validate_day_spec(spec, REPO_ROOT)
    assert len(cases) > 0
    raw_input = (REPO_ROOT / "2026" / "day_10" / "input.txt").read_text(
        encoding="utf-8"
    )
    assert oracle_part_one(raw_input) == 32286965760
    assert oracle_part_two(raw_input) == 669222000


def test_worked_examples() -> None:
    """Verify problem.txt worked example totals and single-region slices."""
    by_id = {case.case_id: case for case in build_cases()}
    expected_examples = {
        "t1_example_full_p1": "48384",
        "t1_example_full_p2": "11424",
        "t1_example_r1_p1": "28",
        "t1_example_r1_p2": "21",
        "t1_example_r2_p1": "36",
        "t1_example_r2_p2": "16",
        "t1_example_r3_p1": "48",
        "t1_example_r3_p2": "34",
    }
    for case_id, expected in expected_examples.items():
        case = by_id[case_id]
        assert case.expected == expected
        oracle = oracle_part_one if case.part == 1 else oracle_part_two
        assert str(oracle(case.text)) == expected


def test_build_cases_deterministic_and_complete() -> None:
    """build_cases() is deterministic and covers all Tier 1 & Tier 2 groups."""
    first = build_cases()
    second = build_cases()
    assert first == second

    by_id = {case.case_id: case for case in first}
    assert len(by_id) == len(first)

    tier1 = [case for case in first if case.tier == "tier1"]
    tier2 = [case for case in first if case.tier == "tier2"]
    assert len(tier1) >= 14
    assert len(tier2) >= 25

    assert {"worked_example", "baseline_input_shape"} <= {
        case.category for case in tier1
    }
    expected_tier2 = {
        "shared_component_matching_p1",
        "shared_component_blocking_p1",
        "extra_shelters",
        "leave_and_reenter_shelter",
        "detour_away_from_shelter",
        "single_robot_region",
        "single_region_input",
        "many_robots_group",
        "varied_aspect_ratios",
    }
    assert expected_tier2 <= {case.category for case in tier2}

    # Shared-component cases must be strictly Part 1 (Part 2 semantics require
    # isolated robot components under problem.txt).
    for case in tier2:
        if case.category in {
            "shared_component_matching_p1",
            "shared_component_blocking_p1",
        }:
            assert case.part == 1


def test_shared_component_invariants() -> None:
    """Verify blocking and matching invariants on shared-component P1 cases."""
    by_id = {case.case_id: case for case in build_cases()}

    # Blocking cases strictly exceed independent nearest-shelter shortest paths
    # and match independent unoptimized joint BFS and min-weight matching.
    for cid in (
        "t2_shared_blocking_corridor_p1",
        "t2_shared_blocking_tjunction_p1",
    ):
        case = by_id[cid]
        regions = _split_regions(case.text)
        bfs_vals: list[int] = []
        for region in regions:
            indep_sum = _independent_nearest_sum_region(region)
            joint_bfs = _plain_bfs_p1_region(region)
            matching = _min_weight_matching_region(region)
            assert joint_bfs == matching
            assert joint_bfs > indep_sum
            bfs_vals.append(joint_bfs)
        assert case.expected == str(math.prod(bfs_vals))

    # Matching cases strictly beat greedy scan-order assignment (for 2r2s and
    # 2r3s) and strictly exceed independent nearest-shelter sums.
    for cid in ("t2_shared_matching_2r2s_p1", "t2_shared_matching_2r3s_p1"):
        case = by_id[cid]
        regions = _split_regions(case.text)
        vals: list[int] = []
        for region in regions:
            indep_sum = _independent_nearest_sum_region(region)
            greedy = _greedy_scan_order_region(region)
            joint_bfs = _plain_bfs_p1_region(region)
            assert indep_sum < joint_bfs < greedy
            vals.append(joint_bfs)
        assert case.expected == str(math.prod(vals))

    # 3-robot shared component matches exact min-weight matching and exceeds
    # independent nearest-shelter sum.
    case_3r = by_id["t2_shared_matching_3r3s_p1"]
    regions_3r = _split_regions(case_3r.text)
    assert len(regions_3r) == 1
    assert _min_weight_matching_region(regions_3r[0]) > (
        _independent_nearest_sum_region(regions_3r[0])
    )
    assert case_3r.expected == str(_min_weight_matching_region(regions_3r[0]))


def test_leave_and_reenter_shelter_invariants() -> None:
    """Verify leave-and-reenter cases fail under freeze-on-S and no-leave."""
    cases = [
        case for case in build_cases() if case.category == "leave_and_reenter_shelter"
    ]
    assert len(cases) >= 2
    for case in cases:
        assert case.part == 2
        real_vals: list[int] = []
        freeze_vals: list[int] = []
        for region in _split_regions(case.text):
            real_ans = _plain_bfs_p2_region(region, mode="real")
            freeze_ans = _plain_bfs_p2_region(region, mode="freeze")
            no_leave_ans = _plain_bfs_p2_region(region, mode="no_leave")
            assert real_ans is not None
            assert freeze_ans is not None
            assert freeze_ans < real_ans
            assert no_leave_ans is None
            real_vals.append(real_ans)
            freeze_vals.append(freeze_ans)
        assert case.expected == str(math.prod(real_vals))
        assert math.prod(freeze_vals) < math.prod(real_vals)


def test_extra_shelters_part_two_uses_non_nearest_shelter() -> None:
    """Verify extra_shelters Part 2 beats nearest-shelter-only assignment."""
    p2_cases = [
        case
        for case in build_cases()
        if case.category == "extra_shelters" and case.part == 2
    ]
    assert len(p2_cases) >= 2
    for case in p2_cases:
        all_shelter_vals: list[int] = []
        nearest_only_vals: list[int] = []
        for region in _split_regions(case.text):
            h, w = len(region), len(region[0])
            robots = [(r, c) for r in range(h) for c in range(w) if region[r][c] == "@"]
            shelters = [
                (r, c) for r in range(h) for c in range(w) if region[r][c] == "S"
            ]
            assert len(shelters) > len(robots)

            nearest_shelters: set[tuple[int, int]] = set()
            for robot in robots:
                dists = _bfs_dists_from(region, robot)
                reachable = [s for s in shelters if s in dists]
                min_d = min(dists[s] for s in reachable)
                nearest_shelters.update(s for s in reachable if dists[s] == min_d)

            opt_all = _plain_bfs_p2_region(region, mode="real")
            opt_nearest = _plain_bfs_p2_region(
                region,
                mode="real",
                shelters_override=nearest_shelters,
            )
            assert opt_all is not None
            assert opt_nearest is not None
            assert opt_all < opt_nearest
            all_shelter_vals.append(opt_all)
            nearest_only_vals.append(opt_nearest)
        assert case.expected == str(math.prod(all_shelter_vals))
        assert math.prod(all_shelter_vals) < math.prod(nearest_only_vals)


def test_detour_away_from_shelter_invariants() -> None:
    """Verify detour_away_from_shelter cases are cyclic and beat no-detour."""
    cases = [
        case for case in build_cases() if case.category == "detour_away_from_shelter"
    ]
    assert len(cases) >= 2
    for case in cases:
        assert case.part == 2
        vals: list[int] = []
        for region in _split_regions(case.text):
            assert _has_cycle(region)
            real_ans = _plain_bfs_p2_region(region, mode="real")
            no_detour_ans = _plain_bfs_p2_region(region, mode="no_detour")
            assert real_ans is not None
            assert no_detour_ans is None or real_ans < no_detour_ans
            vals.append(real_ans)
        assert case.expected == str(math.prod(vals))


def test_structural_borders_and_fast_oracle_evaluation() -> None:
    """Check '#' borders, valid tiles, isolated P2 robots, and speed."""
    t0 = time.perf_counter()
    cases = build_cases()
    for case in cases:
        regions = _split_regions(case.text)
        assert len(regions) >= 1
        for grid in regions:
            h, w = len(grid), len(grid[0])
            assert h >= 3 and w >= 3
            assert all(len(row) == w for row in grid)
            # Outer perimeter must be entirely '#'.
            assert set(grid[0]) == {"#"}
            assert set(grid[-1]) == {"#"}
            for row in grid:
                assert row[0] == "#" and row[-1] == "#"
                assert set(row) <= {".", "#", "@", "S"}

            robots = [(r, c) for r in range(h) for c in range(w) if grid[r][c] == "@"]
            shelters = [(r, c) for r in range(h) for c in range(w) if grid[r][c] == "S"]
            assert len(robots) >= 1
            assert len(shelters) >= len(robots)

            # Verify every robot reaches at least one shelter; for Part 2
            # verify every robot occupies an isolated connected component.
            for idx, r1 in enumerate(robots):
                dists = _bfs_dists_from(grid, r1)
                assert any(s in dists for s in shelters)
                if case.part == 2:
                    for r2 in robots[idx + 1 :]:
                        assert r2 not in dists

        oracle = oracle_part_one if case.part == 1 else oracle_part_two
        assert str(oracle(case.text)) == case.expected

    elapsed = time.perf_counter() - t0
    assert elapsed < 1.5


def test_oracles_match_independent_plain_bfs_on_examples_and_tier2() -> None:
    """Cross-verify both oracles against plain BFS on small grids."""
    by_id = {case.case_id: case for case in build_cases()}
    small_p2_ids = (
        "t1_example_r1_p2",
        "t1_example_r2_p2",
        "t1_example_r3_p2",
        "t2_extra_shelters_trap_p2",
        "t2_leave_reenter_single_p2",
        "t2_leave_reenter_multi_p2",
        "t2_detour_cyclic_ring_p2",
        "t2_single_robot_only_p2",
        "t2_mixed_single_and_pair_p2",
        "t2_single_region_3robots_p2",
        "t2_tall_narrow_vertical_p2",
        "t2_wide_shallow_horizontal_p2",
        "t2_mixed_dims_and_2x2_p2",
    )
    for cid in small_p2_ids:
        case = by_id[cid]
        regions = _split_regions(case.text)
        p2_vals = [_plain_bfs_p2_region(r, mode="real") for r in regions]
        assert all(v is not None for v in p2_vals)
        assert oracle_part_two(case.text) == math.prod(
            v for v in p2_vals if v is not None
        )
        p1_vals = [_min_weight_matching_region(r) for r in regions]
        assert oracle_part_one(case.text) == math.prod(p1_vals)


@pytest.mark.parametrize(
    "bad_input",
    [
        "",
        "   \n\n  ",
        "#####\n#@.S#\n####\n",
        "#####\n#@XS#\n#####\n",
        "#####\n#..S#\n#####\n",
        "#####\n#@..#\n#####\n",
        "#####\n#@#S#\n#####\n",
        "######\n#@.@S#\n######\n",
    ],
)
def test_oracles_reject_invalid_inputs(bad_input: str) -> None:
    """Both oracles raise ValueError on malformed or unsolvable maps."""
    with pytest.raises(ValueError):
        oracle_part_one(bad_input)
    with pytest.raises(ValueError):
        oracle_part_two(bad_input)


def test_part_two_rejects_shared_component_robots() -> None:
    """oracle_part_two requires isolated components per problem.txt."""
    shared = "#######\n#S.@.@#\n#.....#\n#S....#\n#######\n"
    assert oracle_part_one(shared) > 0
    with pytest.raises(ValueError, match="isolated"):
        oracle_part_two(shared)


@pytest.mark.parametrize(
    "unsolvable_map",
    [
        # 2-robot opposing 1x2 corridors: L/R always leaves one robot out of S.
        "#######\n#@S#S@#\n#######\n",
        # 3-robot identical 2x2 boxes: every pair shares a shelter coordinate,
        # but the triple intersection of shelter coordinates is empty.
        "###########\n#SS#S.#.S##\n#.@#S@#S@##\n###########\n",
        # 3-robot opposing 1x2 corridors: pairwise heuristic exits early.
        "##########\n#@S#S@#@S#\n##########\n",
    ],
)
def test_part_two_rejects_unsolvable_broadcast_maps(
    unsolvable_map: str,
) -> None:
    """oracle_part_two raises ValueError when no broadcast solution exists."""
    assert oracle_part_one(unsolvable_map) > 0
    with pytest.raises(ValueError, match="No joint Part 2 broadcast solution"):
        oracle_part_two(unsolvable_map)


def test_part_two_fallback_solver_paths(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify dict-backed 2-robot A* and non-pairwise 3-robot A* fallbacks."""
    by_id = {case.case_id: case for case in build_cases()}
    monkeypatch.setattr(day_10, "_FLAT_PAIR_LIMIT", 0)
    monkeypatch.setattr(day_10, "_PAIRWISE_STATE_LIMIT", 0)

    for cid in (
        "t2_extra_shelters_trap_p2",
        "t2_leave_reenter_single_p2",
        "t2_detour_cyclic_ring_p2",
        "t1_example_r1_p2",
        "t2_detour_cyclic_multi_p2",
    ):
        case = by_id[cid]
        assert str(oracle_part_two(case.text)) == case.expected
