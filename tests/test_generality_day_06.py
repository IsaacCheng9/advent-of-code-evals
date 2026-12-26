"""Unit tests for the Advent of Code 2026 Day 6 generality audit spec."""

from __future__ import annotations

import random
import sys
from collections import Counter
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
# Add repo root for `uv run pytest` when package=false omits CWD from sys.path.
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.generality.days import discover_days
from scripts.generality.days.day_06 import (
    ANCHOR_TARGETS,
    DIHEDRAL_TRANSFORMS,
    EXAMPLE_INPUT,
    TARGET_LIGHT_ID,
    build_cases,
    build_part_one_grid,
    build_part_two_grid,
    find_part_two_alignment,
    get_spec,
    oracle_part_one,
    oracle_part_two,
)
from scripts.generality.runner import validate_day_spec


def _parse_and_verify_2d_grid(text: str) -> tuple[dict[int, set[int]], int, int]:
    """Parse wire-manual text and independently verify it is a valid 2D grid.

    Checks single undirected edge emission, no duplicate LHS nodes, exact
    degree distribution for a rectangular HxW lattice, and exact BFS unfolding.

    Args:
        text: Wire-manual puzzle text.

    Returns:
        Tuple of (adjacency_map, height, width).
    """
    adj: dict[int, set[int]] = {}
    lhs_seen: set[int] = set()
    edge_counts: Counter[tuple[int, int]] = Counter()

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        left_str, right_str = line.split("-")
        u = int(left_str)
        assert u not in lhs_seen, f"Duplicate LHS light {u}"
        lhs_seen.add(u)
        for tok in right_str.split(","):
            v = int(tok)
            assert u != v, f"Self-loop on {u}"
            edge = (u, v) if u < v else (v, u)
            edge_counts[edge] += 1
            adj.setdefault(u, set()).add(v)
            adj.setdefault(v, set()).add(u)

    assert adj, "Graph must not be empty"
    assert all(count == 1 for count in edge_counts.values()), (
        "Each undirected edge should be emitted exactly once"
    )

    # Unfold from an arbitrary corner and verify H x W rectangular structure.
    corners = sorted(u for u, nbs in adj.items() if len(nbs) == 2)
    assert len(corners) == 4
    start = corners[0]
    first_nb, _ = sorted(adj[start])

    row0 = [start, first_nb]
    while len(adj[row0[-1]]) != 2:
        prev, curr = row0[-2], row0[-1]
        cands = [w for w in adj[curr] if w != prev and len(adj[w]) <= 3]
        assert len(cands) == 1
        row0.append(cands[0])

    width = len(row0)
    grid = [row0]
    placed = set(row0)
    while True:
        prev_row = grid[-1]
        nxt = [w for w in adj[prev_row[0]] if w not in placed]
        if not nxt:
            break
        assert len(nxt) == 1
        new_row = [nxt[0]]
        placed.add(nxt[0])
        for col in range(1, width):
            common = (adj[prev_row[col]] & adj[new_row[col - 1]]) - placed
            assert len(common) == 1
            node = next(iter(common))
            new_row.append(node)
            placed.add(node)
        grid.append(new_row)

    height = len(grid)
    assert height >= 3 and width >= 3
    assert len(placed) == len(adj) == height * width
    assert len(edge_counts) == 2 * height * width - height - width

    deg_counts = Counter(len(nbs) for nbs in adj.values())
    assert deg_counts == {
        2: 4,
        3: 2 * (height - 2) + 2 * (width - 2),
        4: (height - 2) * (width - 2),
    }
    return adj, height, width


def _unfold_positions(adj: dict[int, set[int]]) -> dict[int, tuple[int, int]]:
    """Unfold an adjacency map using min-corner/min-neighbor convention."""
    corners = sorted(u for u, nbs in adj.items() if len(nbs) == 2)
    start = corners[0]
    first_nb, _ = sorted(adj[start])

    row0 = [start, first_nb]
    while len(adj[row0[-1]]) != 2:
        prev, curr = row0[-2], row0[-1]
        cands = [w for w in adj[curr] if w != prev and len(adj[w]) <= 3]
        row0.append(cands[0])

    grid = [row0]
    placed = set(row0)
    while True:
        prev_row = grid[-1]
        nxt = [w for w in adj[prev_row[0]] if w not in placed]
        if not nxt:
            break
        new_row = [nxt[0]]
        placed.add(nxt[0])
        for col in range(1, len(row0)):
            node = next(iter((adj[prev_row[col]] & adj[new_row[col - 1]]) - placed))
            new_row.append(node)
            placed.add(node)
        grid.append(new_row)

    return {node: (r, c) for r, row in enumerate(grid) for c, node in enumerate(row)}


def _independent_grid_to_manual(
    coords_to_id: dict[tuple[int, int], int],
    *,
    seed: int,
) -> str:
    """Serialize a coordinate-to-ID map into wire-manual text independently.

    Used as an independent ground-truth generator in tests without calling
    day_06's internal serializer.
    """
    rng = random.Random(seed)
    directed: dict[int, list[int]] = {}
    for (x, y), u in coords_to_id.items():
        for dx, dy in ((1, 0), (0, 1)):
            nb_xy = (x + dx, y + dy)
            if nb_xy in coords_to_id:
                v = coords_to_id[nb_xy]
                if rng.randint(0, 1) == 0:
                    directed.setdefault(u, []).append(v)
                else:
                    directed.setdefault(v, []).append(u)
    lines: list[str] = []
    for u, nbs in directed.items():
        rng.shuffle(nbs)
        lines.append(f"{u}-{','.join(str(v) for v in nbs)}")
    rng.shuffle(lines)
    return "\n".join(lines) + "\n"


def test_discover_days_loads_day_06() -> None:
    """discover_days() discovers and loads the Day 6 audit specification."""
    specs = discover_days()
    assert 6 in specs
    spec = specs[6]
    assert spec.day == 6
    assert spec.title == "Obscured Airfield"
    assert spec.part_two_is_none is False


def test_validate_day_spec_passes() -> None:
    """Verify validate_day_spec() on Day 6 cases and the real puzzle input."""
    spec = get_spec()
    cases = validate_day_spec(spec, REPO_ROOT)
    assert len(cases) > 0
    raw_input = (REPO_ROOT / "2026" / "day_06" / "input.txt").read_text(
        encoding="utf-8"
    )
    assert oracle_part_one(raw_input) == 513
    assert oracle_part_two(raw_input) == "45,36"
    assert oracle_part_one(EXAMPLE_INPUT) == 6


def test_build_cases_deterministic_valid_and_complete() -> None:
    """build_cases() is deterministic, structurally valid, and thorough."""
    first = build_cases()
    second = build_cases()
    assert first == second

    by_id = {case.case_id: case for case in first}
    assert len(by_id) == len(first)

    tier1 = [case for case in first if case.tier == "tier1"]
    tier2 = [case for case in first if case.tier == "tier2"]
    assert {case.part for case in tier1} == {1, 2}
    assert {case.part for case in tier2} == {1, 2}

    tier1_categories = {case.category for case in tier1}
    assert {"worked_example", "random_square", "input_like_square"} <= tier1_categories

    tier2_categories = {case.category for case in tier2}
    expected_tier2_categories = {
        "tiny_grid",
        "rectangular_wide",
        "rectangular_tall",
        "noncontiguous_ids",
        "shuffled_order",
        "larger_square",
        "dihedral_orientations",
        "rectangular_part2",
        "shifted_anchors_corner",
        "shifted_anchors_edge",
        "shifted_anchors_interior",
    }
    assert expected_tier2_categories <= tier2_categories

    # Verify every generated graph is a valid 2D rectangular grid and check
    # Part 1/Part 2 invariants.
    orientation_indices: set[int] = set()
    p2_non_square_sizes: set[tuple[int, int]] = set()
    p2_target_degrees: set[int] = set()

    for case in first:
        adj, height, width = _parse_and_verify_2d_grid(case.text)
        if case.part == 1:
            assert height % 2 == 1 and width % 2 == 1
        else:
            for anchor_id in ANCHOR_TARGETS:
                assert anchor_id in adj
            assert TARGET_LIGHT_ID in adj
            p2_target_degrees.add(len(adj[TARGET_LIGHT_ID]))
            if height != width:
                p2_non_square_sizes.add((min(height, width), max(height, width)))
            if case.category == "dihedral_orientations":
                pos = _unfold_positions(adj)
                idx, _, _ = find_part_two_alignment(pos)
                orientation_indices.add(idx)

    # All 8 D4 symmetries are covered by the Part 2 orientation suite.
    assert orientation_indices == set(range(len(DIHEDRAL_TRANSFORMS)))
    # Non-square Part 2 grids and corner (deg 2), edge (deg 3), interior
    # (deg 4) placements of light 2026 are all exercised.
    assert len(p2_non_square_sizes) >= 2
    assert p2_target_degrees == {2, 3, 4}

    # Check specific Tier 2 Part 1 properties.
    _, h_wide, w_wide = _parse_and_verify_2d_grid(by_id["t2_rect_wide_5x9_p1"].text)
    assert {h_wide, w_wide} == {5, 9}
    _, h_tall, w_tall = _parse_and_verify_2d_grid(by_id["t2_rect_tall_9x5_p1"].text)
    assert {h_tall, w_tall} == {5, 9}
    adj_large, _, _ = _parse_and_verify_2d_grid(
        by_id["t2_large_noncontiguous_ids_p1"].text
    )
    assert min(adj_large) >= 1000


def test_oracle_recovers_independent_ground_truth_part_one() -> None:
    """Oracle Part 1 recovers exact planted middle IDs across grid shapes."""
    configs = (
        (3, 3, 1, 1, 901),
        (5, 9, 10, 1, 902),
        (9, 5, 100, 3, 903),
        (7, 13, 1000, 11, 904),
        (15, 15, 5000, 5, 905),
    )
    for height, width, id_start, id_step, seed in configs:
        rng = random.Random(seed)
        ids = [id_start + i * id_step for i in range(height * width)]
        rng.shuffle(ids)
        coords_to_id: dict[tuple[int, int], int] = {}
        idx = 0
        for y in range(height):
            for x in range(width):
                coords_to_id[(x, y)] = ids[idx]
                idx += 1
        planted_middle = coords_to_id[(width // 2, height // 2)]
        manual = _independent_grid_to_manual(coords_to_id, seed=seed + 1000)
        assert oracle_part_one(manual) == planted_middle

        # Cross-check generator helper too.
        helper_text, helper_mid = build_part_one_grid(
            height, width, seed=seed, id_start=id_start, id_step=id_step
        )
        assert oracle_part_one(helper_text) == helper_mid


def test_oracle_recovers_independent_ground_truth_part_two() -> None:
    """Oracle Part 2 recovers planted 2026 coords across shapes and shifts."""
    configs = (
        # (width, height, x0, y0, target_xy, seed)
        (41, 41, 20, 26, (20, 26), 951),  # corner
        (41, 41, 20, 26, (60, 40), 952),  # edge
        (41, 41, 20, 26, (44, 44), 953),  # interior
        (35, 45, 25, 20, (59, 64), 954),  # non-square tall, corner
        (50, 34, 10, 28, (10, 40), 955),  # non-square wide, edge
        (60, 60, 0, 0, (12, 58), 956),  # shifted origin (0, 0)
        (55, 50, 20, 15, (70, 20), 957),  # shifted non-square
    )
    for width, height, x0, y0, target_xy, seed in configs:
        rng = random.Random(seed)
        fixed = dict(ANCHOR_TARGETS)
        fixed[TARGET_LIGHT_ID] = target_xy
        fixed_by_xy = {xy: lid for lid, xy in fixed.items()}

        pool = [i for i in range(4, 4 + width * height + 10) if i != TARGET_LIGHT_ID][
            : width * height - len(fixed_by_xy)
        ]
        rng.shuffle(pool)
        pool_iter = iter(pool)

        coords_to_id: dict[tuple[int, int], int] = {}
        for y in range(y0, y0 + height):
            for x in range(x0, x0 + width):
                if (x, y) in fixed_by_xy:
                    coords_to_id[(x, y)] = fixed_by_xy[(x, y)]
                else:
                    coords_to_id[(x, y)] = next(pool_iter)

        manual = _independent_grid_to_manual(coords_to_id, seed=seed + 2000)
        tx, ty = target_xy
        assert oracle_part_two(manual) == f"{tx},{ty}"

    # Verify all 8 explicit orientation frames recover planted ground truth.
    seen_transforms: set[int] = set()
    for ori_idx in range(8):
        text, mid, expected_p2 = build_part_two_grid(
            41,
            41,
            x0=20,
            y0=26,
            target_xy=(30 + ori_idx, 35 + ori_idx),
            seed=970 + ori_idx,
            orientation_index=ori_idx,
        )
        assert mid is not None
        assert oracle_part_one(text) == mid
        assert oracle_part_two(text) == expected_p2
        adj, _, _ = _parse_and_verify_2d_grid(text)
        t_idx, _, _ = find_part_two_alignment(_unfold_positions(adj))
        seen_transforms.add(t_idx)
    assert seen_transforms == set(range(8))


def test_oracles_reject_invalid_inputs() -> None:
    """Oracles raise ValueError on even grids, missing anchors, or bad graphs."""
    # Even 4x4 grid has no single center light.
    coords_4x4 = {(x, y): y * 4 + x + 1 for y in range(4) for x in range(4)}
    even_manual = _independent_grid_to_manual(coords_4x4, seed=123)
    with pytest.raises(ValueError, match="odd grid dimensions"):
        oracle_part_one(even_manual)

    # Example 3x3 grid lacks target 2026 and full Part 2 anchor geometry.
    with pytest.raises(ValueError, match="Missing target light ID 2026"):
        oracle_part_two(EXAMPLE_INPUT)

    # Disconnected non-grid graph.
    with pytest.raises(ValueError, match="Expected exactly 4 degree-2 corners"):
        oracle_part_one("1-2\n2-3\n3-1\n")
