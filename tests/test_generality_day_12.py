"""Unit tests for the Advent of Code 2026 Day 12 generality audit spec."""

from __future__ import annotations

import sys
from collections import deque
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
# Add repo root for `uv run pytest` when package=false omits CWD from sys.path.
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.generality.days import discover_days
from scripts.generality.days.day_12 import (
    _compose_block,
    _mundane_port_edges,
    _reachable_rooms,
    build_cases,
    get_spec,
    oracle_part_one,
    oracle_part_two,
    parse_schematic,
    solve_for_expansions,
)
from scripts.generality.runner import validate_day_spec
from scripts.generality.spec import TestCase


@pytest.fixture(scope="module")
def day12_cases() -> list[TestCase]:
    """Return built Day 12 test cases once per module to keep tests fast."""
    return build_cases()


def _expand_to_mundane_grid(text: str, expansions: int) -> list[str]:
    """Explicitly expand room T into a full mundane character grid.

    Args:
        text: Raw Day 12 schematic text.
        expansions: Number of recursive expansions before mundane deployment.

    Returns:
        Full expanded square grid of '#' and '.' strings.
    """
    schematic = parse_schematic(text)
    room_grid = list(schematic.rooms["T"].recursive)
    for _ in range(expansions):
        next_grid: list[str] = []
        for row in room_grid:
            sub_rows = [""] * schematic.rec_size
            for ch in row:
                for i, srow in enumerate(schematic.rooms[ch].recursive):
                    sub_rows[i] += srow
            next_grid.extend(sub_rows)
        room_grid = next_grid

    full_grid: list[str] = []
    for row in room_grid:
        sub_rows = [""] * schematic.mundane_size
        for ch in row:
            for i, srow in enumerate(schematic.rooms[ch].mundane):
                sub_rows[i] += srow
        full_grid.extend(sub_rows)
    return full_grid


def _plain_grid_bfs(grid: list[str]) -> int:
    """Compute exact shortest path from leftmost to rightmost column via BFS.

    Args:
        grid: Square grid of '#' walls and '.' empty spaces.

    Returns:
        Minimum orthogonal steps from any '.' in column 0 to any '.' in the
        rightmost column.

    Raises:
        ValueError: If no path exists from column 0 to column N - 1.
    """
    n = len(grid)
    queue: deque[tuple[int, int]] = deque()
    dist: dict[tuple[int, int], int] = {}
    for r in range(n):
        if grid[r][0] == ".":
            dist[(r, 0)] = 0
            queue.append((r, 0))

    while queue:
        r, c = queue.popleft()
        d = dist[(r, c)]
        if c == n - 1:
            return d
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if (
                0 <= nr < n
                and 0 <= nc < n
                and grid[nr][nc] == "."
                and (nr, nc) not in dist
            ):
                dist[(nr, nc)] = d + 1
                queue.append((nr, nc))
    raise ValueError("No path from leftmost column to rightmost column")


def _mundane_has_cycle(grid: tuple[str, ...]) -> bool:
    """Return True if a mundane room's open-cell graph contains a cycle."""
    n = len(grid)
    visited: set[tuple[int, int]] = set()
    for r in range(n):
        for c in range(n):
            if grid[r][c] != "." or (r, c) in visited:
                continue
            visited.add((r, c))
            stack: list[tuple[tuple[int, int], tuple[int, int] | None]] = [
                ((r, c), None)
            ]
            while stack:
                (cr, cc), parent = stack.pop()
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < n and 0 <= nc < n and grid[nr][nc] == ".":
                        if (nr, nc) == parent:
                            continue
                        if (nr, nc) in visited:
                            return True
                        visited.add((nr, nc))
                        stack.append(((nr, nc), (cr, cc)))
    return False


def _locate_doors(grid: tuple[str, ...]) -> dict[str, tuple[int, int]]:
    """Independently locate the single door cell on each outer wall."""
    m = len(grid)
    walls = {
        "N": [(0, c) for c in range(m) if grid[0][c] == "."],
        "S": [(m - 1, c) for c in range(m) if grid[m - 1][c] == "."],
        "W": [(r, 0) for r in range(m) if grid[r][0] == "."],
        "E": [(r, m - 1) for r in range(m) if grid[r][m - 1] == "."],
    }
    return {side: cells[0] for side, cells in walls.items()}


def test_discover_days_loads_day_12() -> None:
    """discover_days() discovers and loads the Day 12 audit specification."""
    specs = discover_days()
    assert 12 in specs
    spec = specs[12]
    assert spec.day == 12
    assert spec.title == "Unfathomable Workshop"
    assert spec.part_two_is_none is True


def test_validate_day_spec_passes() -> None:
    """validate_day_spec() passes on Day 12 cases and real input.txt."""
    spec = get_spec()
    cases = validate_day_spec(spec, REPO_ROOT)
    assert len(cases) > 0
    raw_input = (REPO_ROOT / "2026" / "day_12" / "input.txt").read_text(
        encoding="utf-8"
    )
    assert oracle_part_one(raw_input) == 835352787954866
    assert oracle_part_two(raw_input) is None


def test_worked_example_exact_depths(day12_cases: list[TestCase]) -> None:
    """Worked example matches problem.txt at 0, 1, and 8 expansions."""
    by_id = {case.case_id: case for case in day12_cases}
    worked = by_id["t1_worked_example"]
    assert worked.expected == "19472200"

    # 0 recursive expansions -> 25x25 map -> 40 steps per problem.txt line 107.
    assert solve_for_expansions(worked.text, 0) == 40
    grid_0 = _expand_to_mundane_grid(worked.text, 0)
    assert len(grid_0) == 25
    assert _plain_grid_bfs(grid_0) == 40

    # 1 recursive expansion -> 125x125 map -> exact match with full-grid BFS.
    grid_1 = _expand_to_mundane_grid(worked.text, 1)
    assert len(grid_1) == 125
    assert solve_for_expansions(worked.text, 1) == _plain_grid_bfs(grid_1)

    # 8 recursive expansions -> 9765625x9765625 map -> 19472200 steps.
    assert solve_for_expansions(worked.text, 8) == 19472200


def test_build_cases_deterministic_and_complete() -> None:
    """build_cases() is deterministic, Part 1 only, and covers all tiers."""
    cases_first = build_cases()
    cases_second = build_cases()
    assert cases_first == cases_second

    by_id = {case.case_id: case for case in cases_first}
    assert len(by_id) == len(cases_first)
    assert all(case.part == 1 for case in cases_first)

    tier1_cases = [case for case in cases_first if case.tier == "tier1"]
    tier2_cases = [case for case in cases_first if case.tier == "tier2"]
    assert len(tier1_cases) >= 4
    assert len(tier2_cases) >= 15

    tier1_categories = {case.category for case in tier1_cases}
    assert {"worked_example", "baseline_input_shape"} <= tier1_categories

    tier2_categories = {case.category for case in tier2_cases}
    expected_tier2 = {
        "off_center_aligned_doors",
        "door_wall_asymmetry",
        "mismatched_door_offsets",
        "varied_room_sizes",
        "mismatched_rec_and_mundane_sizes",
        "unreachable_dead_room_types",
        "case_sensitive_and_symbol_names",
        "detour_via_north_south",
        "cyclic_mazes_and_multiple_routes",
        "non_center_root_crossing",
    }
    assert expected_tier2 <= tier2_categories


def test_every_generated_room_obeys_line_11_rules(
    day12_cases: list[TestCase],
) -> None:
    """Verify every generated room strictly obeys problem.txt wall rules."""
    for case in day12_cases:
        schematic = parse_schematic(case.text)
        assert "T" in schematic.rooms
        assert schematic.rec_size >= 1
        assert schematic.mundane_size >= 3

        for room in schematic.rooms.values():
            assert len(room.recursive) == schematic.rec_size
            for row in room.recursive:
                assert len(row) == schematic.rec_size
                assert all(ch in schematic.rooms for ch in row)

            m = schematic.mundane_size
            assert len(room.mundane) == m
            for row in room.mundane:
                assert len(row) == m
                assert set(row) <= {"#", "."}

            # Corners must always be walls (a corner lies on two outer walls).
            assert room.mundane[0][0] == "#"
            assert room.mundane[0][m - 1] == "#"
            assert room.mundane[m - 1][0] == "#"
            assert room.mundane[m - 1][m - 1] == "#"

            # Exactly one non-corner opening along each of the 4 outer walls.
            assert room.mundane[0].count(".") == 1
            assert room.mundane[m - 1].count(".") == 1
            assert sum(row[0] == "." for row in room.mundane) == 1
            assert sum(row[m - 1] == "." for row in room.mundane) == 1


def test_all_build_cases_match_full_grid_bfs_at_small_depths(
    day12_cases: list[TestCase],
) -> None:
    """Cross-verify oracle against full-grid BFS on every generated case."""
    for case in day12_cases:
        schematic = parse_schematic(case.text)
        for expansions in (0, 1, 2):
            expanded_side = (
                schematic.rec_size ** (expansions + 1)
            ) * schematic.mundane_size
            if expansions == 2 and expanded_side > 300:
                continue
            grid = _expand_to_mundane_grid(case.text, expansions)
            assert len(grid) == expanded_side
            expected_bfs = _plain_grid_bfs(grid)
            actual_oracle = solve_for_expansions(case.text, expansions)
            assert actual_oracle == expected_bfs, (
                f"{case.case_id} at expansions={expansions}: "
                f"oracle={actual_oracle} != bfs={expected_bfs}"
            )


def test_tier2_stress_invariants(day12_cases: list[TestCase]) -> None:
    """Explicitly verify every Tier 1 baseline and Tier 2 stress invariant."""
    by_id = {case.case_id: case for case in day12_cases}

    # Tier 1 baselines are acyclic and strictly winding (> side - 1).
    for cid in ("t1_baseline_s1", "t1_baseline_s2", "t1_baseline_s3"):
        sch = parse_schematic(by_id[cid].text)
        for room in sch.rooms.values():
            assert not _mundane_has_cycle(room.mundane)
        min_straight = (sch.rec_size**9) * sch.mundane_size - 1
        assert int(by_id[cid].expected or "0") > min_straight

    # Off-centre aligned doors: opening indices strictly differ from M // 2.
    for cid in (
        "t2_off_center_mundane_only",
        "t2_off_center_aligned_5x5",
        "t2_off_center_aligned_7x7",
    ):
        sch = parse_schematic(by_id[cid].text)
        mid = sch.mundane_size // 2
        for room in sch.rooms.values():
            doors = _locate_doors(room.mundane)
            assert doors["N"][1] != mid
            assert doors["S"][1] != mid
            assert doors["W"][0] != mid
            assert doors["E"][0] != mid

    # Aligned off-centre cases expose only their expected 4 recursive ports.
    for cid, door_idx in (
        ("t2_off_center_aligned_5x5", 1),
        ("t2_off_center_aligned_7x7", 5),
    ):
        sch = parse_schematic(by_id[cid].text)
        scale = 2 * sch.mundane_size
        width = scale * sch.rec_size
        pos = door_idx * scale + 2 * door_idx + 1
        expected_ports = {(0, pos), (width, pos), (pos, 0), (pos, width)}
        base_ports = {
            name: _mundane_port_edges(room) for name, room in sch.rooms.items()
        }
        for name, room in sch.rooms.items():
            composed = _compose_block(room.recursive, base_ports, scale)
            outer_ports = {pt for a, b, _ in composed for pt in (a, b)}
            if base_ports[name]:
                assert outer_ports == expected_ports
            else:
                assert outer_ports == set()

    # Door wall asymmetry: N/S column offset differs from W/E row offset.
    asym_sch = parse_schematic(by_id["t2_door_wall_asymmetry"].text)
    for room in asym_sch.rooms.values():
        doors = _locate_doors(room.mundane)
        assert doors["N"][1] == doors["S"][1]
        assert doors["W"][0] == doors["E"][0]
        assert doors["N"][1] != doors["W"][0]

    # Mismatched door offsets: A and B have different W/E rows and crossing
    # must strictly exceed the illegal straight-across 5**10 - 1 shortcut.
    mis_sch = parse_schematic(by_id["t2_mismatched_door_offsets"].text)
    doors_a = _locate_doors(mis_sch.rooms["A"].mundane)
    doors_b = _locate_doors(mis_sch.rooms["B"].mundane)
    assert doors_a["W"][0] != doors_b["W"][0]
    assert doors_a["E"][0] != doors_b["E"][0]
    assert doors_a["N"][1] == doors_b["N"][1]
    assert int(by_id["t2_mismatched_door_offsets"].expected or "0") > 5**10 - 1

    # Varied sizes: 3x3, even 4x4 (strictly winding), and 7x7.
    sch_3 = parse_schematic(by_id["t2_size_3x3"].text)
    assert sch_3.rec_size == 3 and sch_3.mundane_size == 3
    sch_4 = parse_schematic(by_id["t2_size_4x4_even"].text)
    assert sch_4.rec_size == 4 and sch_4.mundane_size == 4
    assert int(by_id["t2_size_4x4_even"].expected or "0") > 4**10 - 1
    sch_7 = parse_schematic(by_id["t2_size_7x7"].text)
    assert sch_7.rec_size == 7 and sch_7.mundane_size == 7

    # Mismatched recursive vs mundane grid sizes (including degenerate 1x1).
    sch_3_5 = parse_schematic(by_id["t2_rec_3_mundane_5"].text)
    assert sch_3_5.rec_size == 3 and sch_3_5.mundane_size == 5
    sch_5_3 = parse_schematic(by_id["t2_rec_5_mundane_3"].text)
    assert sch_5_3.rec_size == 5 and sch_5_3.mundane_size == 3
    sch_1_5 = parse_schematic(by_id["t2_rec_1_mundane_5"].text)
    assert sch_1_5.rec_size == 1 and sch_1_5.mundane_size == 5
    assert set(sch_1_5.rooms) == {"T"}
    assert by_id["t2_rec_1_mundane_5"].category == "mismatched_rec_and_mundane_sizes"
    assert by_id["t2_rec_1_mundane_5"].expected == "6"

    # Unreachable dead rooms: Z and Q are never referenced from T.
    sch_unreach = parse_schematic(by_id["t2_unreachable_dead_rooms"].text)
    assert {"Z", "Q"} <= set(sch_unreach.rooms)
    for name in ("T", "A", "X"):
        joined = "".join(sch_unreach.rooms[name].recursive)
        assert "Z" not in joined and "Q" not in joined

    # Case-sensitive names: T/t and A/a differ and all rooms are reachable.
    sch_case = parse_schematic(by_id["t2_case_sensitive_names"].text)
    assert {"T", "t", "A", "a", "0", "9"} <= set(sch_case.rooms)
    assert _reachable_rooms(sch_case, "T") == set(sch_case.rooms)
    assert sch_case.rooms["T"].mundane != sch_case.rooms["t"].mundane
    assert sch_case.rooms["A"].mundane != sch_case.rooms["a"].mundane
    assert by_id["t2_case_sensitive_names"].expected == "113211310"

    # Detour via N/S: center blocked, and cheaper vertical branch flips
    # between 0 expansions (North via A wins) and 1+ expansions (South via C).
    detour_text = by_id["t2_detour_north_south"].text
    detour_sch = parse_schematic(detour_text)
    assert detour_sch.rooms["T"].recursive[2][2] == "X"
    # Blocking row 3 ('XCCCX' -> 'XXXXX') isolates the North detour; blocking
    # row 1 ('XAAAX' -> 'XXXXX') isolates the South detour.
    north_only = detour_text.replace("XCCCX", "XXXXX", 1)
    south_only = detour_text.replace("XAAAX", "XXXXX", 1)
    assert solve_for_expansions(north_only, 0) < solve_for_expansions(south_only, 0)
    assert solve_for_expansions(south_only, 1) < solve_for_expansions(north_only, 1)

    # Cyclic mazes: active rooms contain internal cycles unlike input.txt.
    sch_cyc = parse_schematic(by_id["t2_cyclic_mazes"].text)
    assert any(_mundane_has_cycle(r.mundane) for r in sch_cyc.rooms.values())

    # Non-center root crossing: optimal path uses row 1 (off-centre), strictly
    # shorter than the center-row route when row 1 is walled off.
    nc_text = by_id["t2_non_center_root_crossing"].text
    center_only = nc_text.replace("AAAAA", "XXXXX", 1)
    assert oracle_part_one(nc_text) < oracle_part_one(center_only)


@pytest.mark.parametrize(
    "bad_input",
    [
        "",
        "   \n\n",
        'Room "T":\n\nT\n',
        'Room "X":\n\nX\n\n#.#\n...\n#.#\n',
        'Room "TT":\n\nT\n\n#.#\n...\n#.#\n',
        'Room "T":\n\nT\n\n#.#\n...\n#.#\n\nRoom "T":\n\nT\n\n#.#\n...\n#.#\n',
        'Room "T":\n\nTT\nT\n\n#.#\n...\n#.#\n',
        'Room "T":\n\nT\n\n..\n..\n',
        'Room "T":\n\nT\n\n..#\n...\n#.#\n',
        'Room "T":\n\nT\n\n###\n...\n#.#\n',
        'Room "T":\n\nT\n\n##.##\n#...#\n.....\n#...#\n#...#\n',
        'Room "T":\n\nT\n\n#.#\n.?.\n#.#\n',
        'Room "T":\n\nA\n\n#.#\n...\n#.#\n',
        ('Room "T":\n\nTT\nTT\n\n#.#\n...\n#.#\n\nRoom "A":\n\nA\n\n#.#\n...\n#.#\n'),
        'Room "T":\n\nT\n\n#.#\n.#.\n#.#\n',
    ],
)
def test_oracle_rejects_malformed_or_unsolvable_inputs(bad_input: str) -> None:
    """oracle_part_one raises ValueError on malformed or unsolvable inputs."""
    with pytest.raises(ValueError):
        oracle_part_one(bad_input)


def test_solve_for_expansions_rejects_negative_expansions(
    day12_cases: list[TestCase],
) -> None:
    """solve_for_expansions raises ValueError when expansions < 0."""
    worked = next(case for case in day12_cases if case.case_id == "t1_worked_example")
    with pytest.raises(ValueError):
        solve_for_expansions(worked.text, -1)
