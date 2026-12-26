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
    EdgeFormat,
    build_cases,
    build_part_one_grid,
    build_part_two_grid,
    find_part_two_alignment,
    get_spec,
    oracle_part_one,
    oracle_part_two,
)
from scripts.generality.runner import validate_day_spec


def _parse_and_verify_odd_square_grid(
    text: str,
    *,
    edge_format: EdgeFormat = "single",
) -> tuple[dict[int, set[int]], int]:
    """Parse wire-manual text and verify it encodes an odd square grid.

    Checks wire-manual edge emission according to edge_format, exact degree
    distribution for an odd-by-odd NxN square lattice (N >= 3), and exact
    boundary/interior unfolding.

    Args:
        text: Wire-manual puzzle text.
        edge_format: Expected wire serialization format.

    Returns:
        Tuple of (adjacency_map, side_length).
    """
    adj: dict[int, set[int]] = {}
    lhs_counts: Counter[int] = Counter()
    edge_counts: Counter[tuple[int, int]] = Counter()
    line_count = 0

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        line_count += 1
        left_str, right_str = line.split("-")
        u = int(left_str)
        lhs_counts[u] += 1
        rhs_tokens = right_str.split(",")
        if edge_format == "single_edge_per_line":
            assert len(rhs_tokens) == 1, f"Expected 1 neighbor per line, got {line!r}"
        for tok in rhs_tokens:
            v = int(tok)
            assert u != v, f"Self-loop on {u}"
            edge = (u, v) if u < v else (v, u)
            edge_counts[edge] += 1
            adj.setdefault(u, set()).add(v)
            adj.setdefault(v, set()).add(u)

    assert adj, "Graph must not be empty"
    if edge_format == "single":
        assert all(count == 1 for count in lhs_counts.values()), (
            "Each LHS light ID should appear at most once in 'single' format"
        )
        assert all(count == 1 for count in edge_counts.values()), (
            "Each undirected edge should be emitted once in 'single' format"
        )
    elif edge_format == "bidirectional":
        assert all(count == 1 for count in lhs_counts.values()), (
            "Each LHS light ID should appear once in 'bidirectional' format"
        )
        assert set(lhs_counts) == set(adj), (
            "Every light should appear on LHS in 'bidirectional' format"
        )
        assert all(count == 2 for count in edge_counts.values()), (
            "Each undirected edge should be emitted twice in 'bidirectional' format"
        )
    elif edge_format == "single_edge_per_line":
        assert all(count == 1 for count in edge_counts.values()), (
            "Each undirected edge should be emitted once in single-edge-per-line format"
        )
        assert line_count == len(edge_counts)
        assert any(count > 1 for count in lhs_counts.values()), (
            "Single-edge-per-line format should repeat at least one LHS light ID"
        )

    # Unfold from an arbitrary corner and verify odd-by-odd square structure.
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
    assert height == width, f"Grid must be square, got {height}x{width}"
    assert height >= 3 and height % 2 == 1, f"Expected odd square >= 3, got {height}"
    assert len(placed) == len(adj) == height * width
    assert len(edge_counts) == 2 * height * (height - 1)

    deg_counts = Counter(len(nbs) for nbs in adj.values())
    assert deg_counts == {
        2: 4,
        3: 4 * (height - 2),
        4: (height - 2) * (height - 2),
    }
    return adj, height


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
    """build_cases() is deterministic, strictly odd-square, and thorough."""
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
        "noncontiguous_ids",
        "shuffled_order",
        "larger_square",
        "duplicate_undirected_edges",
        "single_edge_per_line",
        "dihedral_orientations",
        "smaller_square",
        "target_at_center",
        "target_at_corner",
        "negative_coords",
        "shifted_anchors_corner",
        "shifted_anchors_edge",
        "shifted_anchors_interior",
    }
    assert expected_tier2_categories <= tier2_categories

    # Verify every generated graph is strictly an odd-by-odd square grid and
    # check Part 1 / Part 2 invariants.
    orientation_indices: set[int] = set()
    p2_sizes: set[int] = set()
    p2_target_degrees: set[int] = set()

    for case in first:
        edge_format: EdgeFormat = "single"
        if case.category == "duplicate_undirected_edges":
            edge_format = "bidirectional"
        elif case.category == "single_edge_per_line":
            edge_format = "single_edge_per_line"

        adj, size = _parse_and_verify_odd_square_grid(
            case.text, edge_format=edge_format
        )
        assert size >= 3 and size % 2 == 1

        if case.part == 2:
            for anchor_id in ANCHOR_TARGETS:
                assert anchor_id in adj
            assert TARGET_LIGHT_ID in adj
            p2_sizes.add(size)
            p2_target_degrees.add(len(adj[TARGET_LIGHT_ID]))
            if case.category == "dihedral_orientations":
                pos = _unfold_positions(adj)
                idx, _, _ = find_part_two_alignment(pos)
                orientation_indices.add(idx)

    # All 8 D4 symmetries are covered by the Part 2 orientation suite.
    assert orientation_indices == set(range(len(DIHEDRAL_TRANSFORMS)))
    # Odd square sizes strictly smaller and larger than input.txt (41) exist.
    assert {31, 35, 41, 51, 61, 75} <= p2_sizes
    # Corner (deg 2), edge (deg 3), and interior (deg 4) placements of 2026.
    assert p2_target_degrees == {2, 3, 4}

    # Check specific Tier 2 invariants.
    adj_large, _ = _parse_and_verify_odd_square_grid(
        by_id["t2_large_noncontiguous_ids_p1"].text
    )
    assert min(adj_large) >= 1000

    # Anchor 2 lies on the boundary (degree 3) in the tight 31x31 grid.
    adj_tight31, size_tight31 = _parse_and_verify_odd_square_grid(
        by_id["t2_p2_tight_31x31_boundary_anchor"].text
    )
    assert size_tight31 == 31
    assert len(adj_tight31[2]) == 3

    # Light 2026 is the exact grid center in the 35x35 center case.
    center_case = by_id["t2_p2_square_35x35_center"]
    assert oracle_part_one(center_case.text) == TARGET_LIGHT_ID
    assert center_case.expected == "42,44"

    # Negative coordinates are exercised on the shifted 75x75 grid.
    assert by_id["t2_p2_shifted_75x75_neg_corner"].expected == "-10,-10"
    assert by_id["t2_p2_shifted_75x75_max_corner"].expected == "64,64"


def test_oracle_recovers_independent_ground_truth_part_one() -> None:
    """Oracle Part 1 recovers exact planted middle IDs across odd squares."""
    configs = (
        (3, 1, 1, 901),
        (5, 10, 1, 902),
        (9, 100, 3, 903),
        (13, 1000, 11, 904),
        (15, 5000, 5, 905),
    )
    for size, id_start, id_step, seed in configs:
        rng = random.Random(seed)
        ids = [id_start + i * id_step for i in range(size * size)]
        rng.shuffle(ids)
        coords_to_id: dict[tuple[int, int], int] = {}
        idx = 0
        for y in range(size):
            for x in range(size):
                coords_to_id[(x, y)] = ids[idx]
                idx += 1
        planted_middle = coords_to_id[(size // 2, size // 2)]
        manual = _independent_grid_to_manual(coords_to_id, seed=seed + 1000)
        assert oracle_part_one(manual) == planted_middle

        # Cross-check generator helper across all three edge formats.
        for edge_format in ("single", "bidirectional", "single_edge_per_line"):
            helper_text, helper_mid = build_part_one_grid(
                size,
                seed=seed,
                id_start=id_start,
                id_step=id_step,
                edge_format=edge_format,
            )
            assert oracle_part_one(helper_text) == helper_mid


def test_oracle_recovers_independent_ground_truth_part_two() -> None:
    """Oracle Part 2 recovers planted 2026 coords across odd square shifts."""
    configs = (
        # (size, x0, y0, target_xy, seed)
        (31, 27, 29, (40, 48), 950),  # tight odd square with boundary anchor
        (35, 25, 27, (42, 44), 951),  # exact center
        (41, 20, 26, (20, 26), 952),  # corner
        (41, 20, 26, (60, 40), 953),  # edge
        (41, 20, 26, (44, 44), 954),  # interior
        (61, 0, 0, (12, 58), 955),  # shifted origin (0, 0)
        (75, -10, -10, (-10, -10), 956),  # negative coords corner
    )
    for size, x0, y0, target_xy, seed in configs:
        rng = random.Random(seed)
        fixed = dict(ANCHOR_TARGETS)
        fixed[TARGET_LIGHT_ID] = target_xy
        fixed_by_xy = {xy: lid for lid, xy in fixed.items()}

        pool = [i for i in range(4, 4 + size * size + 10) if i != TARGET_LIGHT_ID][
            : size * size - len(fixed_by_xy)
        ]
        rng.shuffle(pool)
        pool_iter = iter(pool)

        coords_to_id: dict[tuple[int, int], int] = {}
        for y in range(y0, y0 + size):
            for x in range(x0, x0 + size):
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
            x0=20,
            y0=26,
            target_xy=(30 + ori_idx, 35 + ori_idx),
            seed=970 + ori_idx,
            orientation_index=ori_idx,
        )
        assert oracle_part_one(text) == mid
        assert oracle_part_two(text) == expected_p2
        adj, _ = _parse_and_verify_odd_square_grid(text)
        t_idx, _, _ = find_part_two_alignment(_unfold_positions(adj))
        seen_transforms.add(t_idx)
    assert seen_transforms == set(range(8))


def test_builders_and_oracles_reject_invalid_inputs() -> None:
    """Verify builders and oracles reject invalid grid sizes and graphs."""
    # Builders reject even or too-small grid sizes.
    for bad_size in (1, 2, 4, 40):
        with pytest.raises(ValueError, match="odd square size"):
            build_part_one_grid(bad_size, seed=1)
        with pytest.raises(ValueError, match="odd square size"):
            build_part_two_grid(bad_size, x0=0, y0=0, target_xy=(0, 0), seed=1)

    # Even 4x4 grid has no single center light.
    coords_4x4 = {(x, y): y * 4 + x + 1 for y in range(4) for x in range(4)}
    even_manual = _independent_grid_to_manual(coords_4x4, seed=123)
    with pytest.raises(ValueError, match="odd square grid"):
        oracle_part_one(even_manual)
    with pytest.raises(ValueError, match="odd square grid"):
        oracle_part_two(even_manual)

    # Non-square 5x7 rectangular grid violates problem.txt's square guarantee.
    coords_5x7 = {(x, y): y * 7 + x + 1 for y in range(5) for x in range(7)}
    rect_manual = _independent_grid_to_manual(coords_5x7, seed=456)
    with pytest.raises(ValueError, match="odd square grid"):
        oracle_part_one(rect_manual)
    with pytest.raises(ValueError, match="odd square grid"):
        oracle_part_two(rect_manual)

    # Example 3x3 grid lacks target 2026 and full Part 2 anchor geometry.
    with pytest.raises(ValueError, match="Missing target light ID 2026"):
        oracle_part_two(EXAMPLE_INPUT)

    # Connected triangle is not a grid.
    with pytest.raises(ValueError, match="Expected exactly 4 degree-2 corners"):
        oracle_part_one("1-2\n2-3\n3-1\n")

    # Disconnected two-component graph (3x3 grid plus isolated 2-node edge).
    with pytest.raises(ValueError, match="does not cover all 11 lights"):
        oracle_part_one(EXAMPLE_INPUT + "10-11\n")

    # Orientation fixture rejects a fixed anchor landing on another corner.
    with pytest.raises(ValueError, match="overriding start corner"):
        build_part_two_grid(
            31,
            x0=29,
            y0=29,
            target_xy=(40, 40),
            seed=1,
            orientation_index=0,
        )


def test_find_part_two_alignment_rejects_invalid_anchors() -> None:
    """Verify find_part_two_alignment rejects missing or impossible anchors."""
    # Missing anchor 1, 2, or 3.
    base_pos = {1: (0, 0), 2: (0, 1), 3: (1, 0)}
    for missing_anchor in (1, 2, 3):
        incomplete = {
            aid: coords for aid, coords in base_pos.items() if aid != missing_anchor
        }
        with pytest.raises(
            ValueError, match=f"Missing anchor light ID {missing_anchor}"
        ):
            find_part_two_alignment(incomplete)

    # All three anchors present but at impossible relative positions.
    with pytest.raises(ValueError, match="Expected unique Part 2 alignment"):
        find_part_two_alignment(base_pos)
