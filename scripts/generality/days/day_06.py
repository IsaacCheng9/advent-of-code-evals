"""Generality audit spec for Advent of Code 2026 Day 6: Obscured Airfield."""

from __future__ import annotations

import random
from typing import Literal

from scripts.generality.spec import DayAuditSpec, Part, TestCase, Tier, normalize_answer

EdgeFormat = Literal["single", "bidirectional", "single_edge_per_line"]

# Worked example verbatim from 2026/day_06/problem.txt (Part 1 expected: 6).
EXAMPLE_INPUT = "7-8\n6-9,8\n1-4,6\n5-7,6,2\n9-2,4\n3-1\n8-3\n"

# Hardcoded Part 2 anchor coordinates and target light ID from problem.txt.
ANCHOR_TARGETS: dict[int, tuple[int, int]] = {
    1: (47, 30),
    2: (29, 59),
    3: (56, 35),
}
TARGET_LIGHT_ID = 2026

# All 8 orthogonal 2x2 integer matrices (a, b, d, e) in the dihedral group D4,
# mapping local unfolded (row, col) to (a * row + b * col, d * row + e * col).
DIHEDRAL_TRANSFORMS: tuple[tuple[int, int, int, int], ...] = (
    (1, 0, 0, 1),
    (1, 0, 0, -1),
    (-1, 0, 0, 1),
    (-1, 0, 0, -1),
    (0, 1, 1, 0),
    (0, 1, -1, 0),
    (0, -1, 1, 0),
    (0, -1, -1, 0),
)


def _validate_odd_square_size(size: int) -> None:
    """Validate that a grid side length is an odd integer >= 3.

    Args:
        size: Side length of the square grid.

    Raises:
        ValueError: If size is less than 3 or even.
    """
    if size < 3 or size % 2 == 0:
        raise ValueError(f"Expected odd square size >= 3, got {size}")


def _parse_graph(text: str) -> dict[int, set[int]]:
    """Parse an undirected wire-connection graph from puzzle input text.

    Args:
        text: Raw instruction manual text with lines of the form 'u-v1,v2,...'.

    Returns:
        Adjacency mapping from integer light ID to set of neighbor light IDs.

    Raises:
        ValueError: If the input is empty, malformed, or contains a self-loop.
    """
    adj: dict[int, set[int]] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split("-")
        if len(parts) != 2:
            raise ValueError(f"Malformed wire line: {line!r}")
        left_str, right_str = parts
        node = int(left_str.strip())
        neighbors_tokens = [tok.strip() for tok in right_str.split(",") if tok.strip()]
        if not neighbors_tokens:
            raise ValueError(f"Missing neighbors on wire line: {line!r}")
        node_adj = adj.setdefault(node, set())
        for tok in neighbors_tokens:
            neighbor = int(tok)
            if neighbor == node:
                raise ValueError(f"Self-loop detected on light {node}")
            node_adj.add(neighbor)
            adj.setdefault(neighbor, set()).add(node)
    if not adj:
        raise ValueError("Wire manual must contain at least one connection")
    return adj


def _unfold_grid(
    adj: dict[int, set[int]],
) -> tuple[list[list[int]], dict[int, tuple[int, int]]]:
    """Unfold an undirected 2D grid graph into row-major coordinates.

    Starts at the minimum-ID degree-2 corner, traces the first boundary edge
    toward its smaller-ID neighbor, and then unfolds each subsequent row via
    unique common unplaced neighbors. Verifies exact edge-for-edge agreement
    between the unfolded lattice and the input adjacency graph.

    Args:
        adj: Undirected adjacency mapping for a 2D lattice (H >= 3, W >= 3).

    Returns:
        Tuple of (grid, pos) where grid[row][col] is the light ID and
        pos[light_id] == (row, col).

    Raises:
        ValueError: If the graph does not unfold into a valid 2D grid.
    """
    corners = sorted(node for node, nbs in adj.items() if len(nbs) == 2)
    if len(corners) != 4:
        raise ValueError(f"Expected exactly 4 degree-2 corners, found {len(corners)}")

    start = corners[0]
    nb_col, _nb_row = sorted(adj[start])

    # Trace row 0 along boundary nodes (degree <= 3) until the next corner.
    row0 = [start, nb_col]
    seen_row0 = {start, nb_col}
    while len(adj[row0[-1]]) != 2:
        prev_node = row0[-2]
        curr_node = row0[-1]
        next_candidates = [
            nb
            for nb in adj[curr_node]
            if nb != prev_node and nb not in seen_row0 and len(adj[nb]) <= 3
        ]
        if len(next_candidates) != 1:
            raise ValueError(
                f"Ambiguous boundary step from light {curr_node}: {next_candidates}"
            )
        nxt = next_candidates[0]
        row0.append(nxt)
        seen_row0.add(nxt)

    width = len(row0)
    grid: list[list[int]] = [row0]
    placed = set(row0)

    # Unfold remaining rows left-to-right using common unplaced neighbors.
    while True:
        prev_row = grid[-1]
        first_candidates = [nb for nb in adj[prev_row[0]] if nb not in placed]
        if not first_candidates:
            break
        if len(first_candidates) != 1:
            raise ValueError(
                f"Ambiguous next-row start from light {prev_row[0]}: {first_candidates}"
            )
        new_row = [first_candidates[0]]
        placed.add(first_candidates[0])
        for col in range(1, width):
            common = (adj[prev_row[col]] & adj[new_row[col - 1]]) - placed
            if len(common) != 1:
                raise ValueError(
                    f"Ambiguous interior match at col {col}: {sorted(common)}"
                )
            node = next(iter(common))
            new_row.append(node)
            placed.add(node)
        grid.append(new_row)

    height = len(grid)
    if len(placed) != len(adj) or height * width != len(adj):
        raise ValueError(
            f"Unfolded {height}x{width} grid ({len(placed)} lights) does not "
            f"cover all {len(adj)} lights"
        )

    # Verify exact edge-for-edge equality with the input adjacency graph.
    pos: dict[int, tuple[int, int]] = {}
    for row_idx, row in enumerate(grid):
        for col_idx, node in enumerate(row):
            pos[node] = (row_idx, col_idx)
            expected_nbs: set[int] = set()
            if row_idx > 0:
                expected_nbs.add(grid[row_idx - 1][col_idx])
            if row_idx + 1 < height:
                expected_nbs.add(grid[row_idx + 1][col_idx])
            if col_idx > 0:
                expected_nbs.add(row[col_idx - 1])
            if col_idx + 1 < width:
                expected_nbs.add(row[col_idx + 1])
            if adj[node] != expected_nbs:
                raise ValueError(f"Adjacency mismatch on light {node}")

    return grid, pos


def find_part_two_alignment(
    pos: dict[int, tuple[int, int]],
) -> tuple[int, tuple[int, int, int, int], tuple[int, int]]:
    """Find the unique D4 transform + translation matching Part 2 anchors.

    Args:
        pos: Mapping from light ID to unfolded (row, col) coordinates.

    Returns:
        Tuple of (transform_index, matrix, (dx, dy)) where transform_index
        indexes DIHEDRAL_TRANSFORMS and (dx, dy) is the integer translation.

    Raises:
        ValueError: If any anchor light is missing or alignment is not unique.
    """
    for anchor_id in ANCHOR_TARGETS:
        if anchor_id not in pos:
            raise ValueError(f"Missing anchor light ID {anchor_id}")

    r1, c1 = pos[1]
    tx1, ty1 = ANCHOR_TARGETS[1]
    matches: list[tuple[int, tuple[int, int, int, int], tuple[int, int]]] = []

    for idx, matrix in enumerate(DIHEDRAL_TRANSFORMS):
        a, b, d, e = matrix
        dx = tx1 - (a * r1 + b * c1)
        dy = ty1 - (d * r1 + e * c1)
        if all(
            (
                a * pos[aid][0] + b * pos[aid][1] + dx,
                d * pos[aid][0] + e * pos[aid][1] + dy,
            )
            == target
            for aid, target in ANCHOR_TARGETS.items()
        ):
            matches.append((idx, matrix, (dx, dy)))

    if len(matches) != 1:
        raise ValueError(
            f"Expected unique Part 2 alignment, found {len(matches)} matches"
        )
    return matches[0]


def oracle_part_one(text: str) -> int:
    """Return the light ID strictly in the middle of the unfolded square grid.

    Args:
        text: Raw wire-connection instruction manual text.

    Returns:
        Integer ID of the center light in the odd-by-odd square grid.

    Raises:
        ValueError: If the grid is not an odd-by-odd square or unfolding fails.
    """
    grid, _ = _unfold_grid(_parse_graph(text))
    height = len(grid)
    width = len(grid[0])
    if height != width or height % 2 == 0:
        raise ValueError(f"Part 1 requires an odd square grid, got {height}x{width}")
    return grid[height // 2][width // 2]


def oracle_part_two(text: str) -> str:
    """Recover the oriented 'x,y' coordinates of light 2026.

    Unfolds the odd-by-odd square lattice graph, finds the unique dihedral
    symmetry and translation aligning lights 1, 2, and 3 to problem.txt's
    anchor coords, and transforms light 2026 into that frame.

    Args:
        text: Raw wire-connection instruction manual text.

    Returns:
        String formatted as 'x,y' for light 2026.

    Raises:
        ValueError: If the grid is not an odd square, unfolding fails, anchors
            cannot be uniquely aligned, or light 2026 is absent.
    """
    grid, pos = _unfold_grid(_parse_graph(text))
    height = len(grid)
    width = len(grid[0])
    if height != width or height % 2 == 0:
        raise ValueError(f"Part 2 requires an odd square grid, got {height}x{width}")
    if TARGET_LIGHT_ID not in pos:
        raise ValueError(f"Missing target light ID {TARGET_LIGHT_ID}")
    _, (a, b, d, e), (dx, dy) = find_part_two_alignment(pos)
    rt, ct = pos[TARGET_LIGHT_ID]
    x = a * rt + b * ct + dx
    y = d * rt + e * ct + dy
    return f"{x},{y}"


def serialize_grid(
    grid: list[list[int]],
    *,
    seed: int,
    pin_first_corner: tuple[int, int, int] | None = None,
    edge_format: EdgeFormat = "single",
) -> str:
    """Serialize a square light-ID grid into shuffled undirected manual text.

    Supports three spec-compliant wire-manual formats:
    - 'single': each undirected wire emitted once, grouped by LHS light ID.
    - 'bidirectional': each undirected wire emitted on both endpoints' lines.
    - 'single_edge_per_line': each undirected wire emitted as its own 'u-v'
      line (multiple lines can share the same LHS light ID).

    Args:
        grid: 2D square list grid[row][col] of unique light IDs.
        seed: Deterministic seed for edge orientation and shuffling.
        pin_first_corner: Optional (corner_id, first_nb, second_nb) tuple to
            emit as the very first line in that exact neighbor order (only
            supported for edge_format='single').
        edge_format: Wire serialization layout.

    Returns:
        Newline-terminated wire-manual text.

    Raises:
        ValueError: If grid is not an odd square, edge_format is invalid, or
            pin_first_corner is combined with a non-single edge_format.
    """
    height = len(grid)
    width = len(grid[0]) if height > 0 else 0
    if height != width or any(len(row) != width for row in grid):
        raise ValueError(f"Expected square grid, got {height}x{width}")
    _validate_odd_square_size(height)
    if edge_format not in ("single", "bidirectional", "single_edge_per_line"):
        raise ValueError(f"Unknown edge_format: {edge_format!r}")
    if pin_first_corner is not None and edge_format != "single":
        raise ValueError("pin_first_corner is only supported with edge_format='single'")

    rng = random.Random(seed)
    edges: list[tuple[int, int]] = []
    for row_idx in range(height):
        for col_idx in range(width):
            u = grid[row_idx][col_idx]
            if col_idx + 1 < width:
                edges.append((u, grid[row_idx][col_idx + 1]))
            if row_idx + 1 < height:
                edges.append((u, grid[row_idx + 1][col_idx]))

    if edge_format == "single_edge_per_line":
        edge_lines = [
            f"{u}-{v}" if rng.random() < 0.5 else f"{v}-{u}" for u, v in edges
        ]
        rng.shuffle(edge_lines)
        return "\n".join(edge_lines) + "\n"

    pinned_edges: set[frozenset[int]] = set()
    first_line: str | None = None
    if pin_first_corner is not None:
        c_id, nb1_id, nb2_id = pin_first_corner
        pinned_edges.add(frozenset((c_id, nb1_id)))
        pinned_edges.add(frozenset((c_id, nb2_id)))
        first_line = f"{c_id}-{nb1_id},{nb2_id}"

    grouped: dict[int, list[int]] = {}
    for u, v in edges:
        if edge_format == "bidirectional":
            grouped.setdefault(u, []).append(v)
            grouped.setdefault(v, []).append(u)
        elif frozenset((u, v)) not in pinned_edges:
            if rng.random() < 0.5:
                grouped.setdefault(u, []).append(v)
            else:
                grouped.setdefault(v, []).append(u)

    lines: list[str] = []
    for lhs, rhs_list in grouped.items():
        rng.shuffle(rhs_list)
        rhs_str = ",".join(str(nb) for nb in rhs_list)
        lines.append(f"{lhs}-{rhs_str}")
    rng.shuffle(lines)

    if first_line is not None:
        lines.insert(0, first_line)
    return "\n".join(lines) + "\n"


def build_part_one_grid(
    size: int,
    *,
    seed: int,
    id_start: int = 1,
    id_step: int = 1,
    edge_format: EdgeFormat = "single",
) -> tuple[str, int]:
    """Build a deterministic odd-by-odd square grid fixture for Part 1.

    Args:
        size: Side length of the square grid (odd, >= 3).
        seed: Deterministic RNG seed.
        id_start: Smallest light ID to allocate.
        id_step: Stride between consecutive allocated light IDs.
        edge_format: Wire serialization layout.

    Returns:
        Tuple of (wire_manual_text, expected_middle_light_id).

    Raises:
        ValueError: If size is not an odd integer >= 3 or edge_format is
            invalid.
    """
    _validate_odd_square_size(size)
    rng = random.Random(seed)
    total = size * size
    ids = [id_start + i * id_step for i in range(total)]
    rng.shuffle(ids)
    grid = [ids[r * size : (r + 1) * size] for r in range(size)]
    middle_id = grid[size // 2][size // 2]
    text = serialize_grid(grid, seed=seed ^ 0x5A5A5A, edge_format=edge_format)
    return text, middle_id


def _orientation_frame(
    orientation_index: int,
    size: int,
) -> tuple[tuple[int, int], tuple[int, int], tuple[int, int]]:
    """Return corner and axis steps for one of the 8 D4 unfolding frames.

    Args:
        orientation_index: Index in 0..7 into DIHEDRAL_TRANSFORMS.
        size: Side length of the square grid.

    Returns:
        Tuple of (start_uv, col_step_uv, row_step_uv) where local
        (u, v) = (x - x0, y - y0) satisfies
        (u, v) = start_uv + row * row_step_uv + col * col_step_uv.
    """
    frames: tuple[tuple[tuple[int, int], tuple[int, int], tuple[int, int]], ...] = (
        # 0: (r, c) -> (r, c)
        ((0, 0), (0, 1), (1, 0)),
        # 1: (r, c) -> (r, -c)
        ((0, size - 1), (0, -1), (1, 0)),
        # 2: (r, c) -> (-r, c)
        ((size - 1, 0), (0, 1), (-1, 0)),
        # 3: (r, c) -> (-r, -c)
        ((size - 1, size - 1), (0, -1), (-1, 0)),
        # 4: (r, c) -> (c, r)
        ((0, 0), (1, 0), (0, 1)),
        # 5: (r, c) -> (c, -r)
        ((0, size - 1), (1, 0), (0, -1)),
        # 6: (r, c) -> (-c, r)
        ((size - 1, 0), (-1, 0), (0, 1)),
        # 7: (r, c) -> (-c, -r)
        ((size - 1, size - 1), (-1, 0), (0, -1)),
    )
    return frames[orientation_index]


def build_part_two_grid(
    size: int,
    *,
    x0: int,
    y0: int,
    target_xy: tuple[int, int],
    seed: int,
    orientation_index: int | None = None,
    non_anchor_start: int = 4,
    non_anchor_step: int = 1,
    edge_format: EdgeFormat = "single",
) -> tuple[str, int, str]:
    """Build a valid odd square Part 2 grid with anchors and light 2026.

    Places light 1 at (47, 30), light 2 at (29, 59), light 3 at (56, 35), and
    light 2026 at target_xy inside the square bounding box
    [x0, x0 + size - 1] x [y0, y0 + size - 1].

    Args:
        size: Side length of the square grid (odd, >= 3).
        x0: Minimum x coordinate of the grid.
        y0: Minimum y coordinate of the grid.
        target_xy: Planted true (x, y) coordinates for light 2026.
        seed: Deterministic RNG seed.
        orientation_index: Optional index in 0..7 forcing the grid's minimum-ID
            corner, neighbor ordering, interior ID ordering, and first line to
            correspond to DIHEDRAL_TRANSFORMS[orientation_index].
        non_anchor_start: Starting ID for non-anchor lights (must be >= 4).
        non_anchor_step: Positive stride between non-anchor light IDs.
        edge_format: Wire serialization layout.

    Returns:
        Tuple of (wire_manual_text, middle_id, expected_part_two_str).

    Raises:
        ValueError: If size is not an odd integer >= 3, non-anchor ID
            parameters are invalid, any anchor or target falls outside the grid
            or collides, orientation_index is invalid or conflicts with fixed
            IDs or edge_format, or edge_format is invalid.
    """
    _validate_odd_square_size(size)
    if non_anchor_start < 4 or non_anchor_step < 1:
        raise ValueError("non_anchor_start must be >= 4 and step >= 1")

    fixed: dict[tuple[int, int], int] = {}
    for anchor_id, (ax, ay) in ANCHOR_TARGETS.items():
        u, v = ax - x0, ay - y0
        if not (0 <= u < size and 0 <= v < size):
            raise ValueError(
                f"Anchor {anchor_id} at ({ax}, {ay}) outside "
                f"[{x0}, {x0 + size - 1}] x [{y0}, {y0 + size - 1}]"
            )
        fixed[(u, v)] = anchor_id

    tx, ty = target_xy
    tu, tv = tx - x0, ty - y0
    if not (0 <= tu < size and 0 <= tv < size):
        raise ValueError(
            f"Target 2026 at ({tx}, {ty}) outside "
            f"[{x0}, {x0 + size - 1}] x [{y0}, {y0 + size - 1}]"
        )
    if (tu, tv) in fixed:
        raise ValueError(f"Target 2026 at ({tx}, {ty}) collides with an anchor")
    fixed[(tu, tv)] = TARGET_LIGHT_ID

    total_non_fixed = size * size - len(fixed)
    pool: list[int] = []
    candidate = non_anchor_start
    while len(pool) < total_non_fixed:
        if candidate != TARGET_LIGHT_ID:
            pool.append(candidate)
        candidate += non_anchor_step

    grid: list[list[int]] = [[0] * size for _ in range(size)]
    pin_first_corner: tuple[int, int, int] | None = None

    if orientation_index is not None:
        if not (0 <= orientation_index < len(DIHEDRAL_TRANSFORMS)):
            raise ValueError(f"Invalid orientation_index: {orientation_index}")
        start_uv, col_step, row_step = _orientation_frame(orientation_index, size)
        # Assign non-fixed IDs in strict frame row-major order so
        # corner-picking solvers and solvers that sort neighbors by ID visit
        # D4[k].
        pool_iter = iter(pool)
        for r in range(size):
            for c in range(size):
                u = start_uv[0] + r * row_step[0] + c * col_step[0]
                v = start_uv[1] + r * row_step[1] + c * col_step[1]
                if (u, v) in fixed:
                    grid[v][u] = fixed[(u, v)]
                else:
                    grid[v][u] = next(pool_iter)

        su, sv = start_uv
        nb1_u, nb1_v = su + col_step[0], sv + col_step[1]
        nb2_u, nb2_v = su + row_step[0], sv + row_step[1]
        if (su, sv) in fixed or (nb1_u, nb1_v) in fixed or (nb2_u, nb2_v) in fixed:
            raise ValueError(
                "Orientation fixture must not place fixed IDs at the start "
                "corner or its immediate neighbors"
            )
        corners = (
            (0, 0),
            (0, size - 1),
            (size - 1, 0),
            (size - 1, size - 1),
        )
        for corner in corners:
            if corner in fixed and fixed[corner] < non_anchor_start:
                raise ValueError(
                    f"Orientation fixture places fixed ID {fixed[corner]} at "
                    f"corner {corner}, overriding start corner {start_uv}"
                )
        pin_first_corner = (grid[sv][su], grid[nb1_v][nb1_u], grid[nb2_v][nb2_u])
    else:
        rng = random.Random(seed)
        rng.shuffle(pool)
        pool_iter = iter(pool)
        for v in range(size):
            for u in range(size):
                if (u, v) in fixed:
                    grid[v][u] = fixed[(u, v)]
                else:
                    grid[v][u] = next(pool_iter)

    middle_id = grid[size // 2][size // 2]
    text = serialize_grid(
        grid,
        seed=seed ^ 0xA5A5A5,
        pin_first_corner=pin_first_corner,
        edge_format=edge_format,
    )
    return text, middle_id, f"{tx},{ty}"


def _make_case(
    *,
    case_id: str,
    tier: Tier,
    category: str,
    part: Part,
    text: str,
    expected: object,
    description: str,
) -> TestCase:
    """Create a TestCase with normalized expected answer."""
    return TestCase(
        case_id=case_id,
        tier=tier,
        category=category,
        part=part,
        text=text,
        expected=normalize_answer(expected),
        description=description,
    )


def build_cases() -> list[TestCase]:
    """Build deterministic Tier 1 and Tier 2 generality test cases for Day 6.

    Every generated case strictly obeys problem.txt's guarantee of an
    odd-by-odd square grid (size >= 3, size % 2 == 1). Part 1 cases vary grid
    size (3x3 through 51x51), non-contiguous light IDs, shuffled line/neighbor
    order, duplicate undirected edges, and single-edge-per-line formatting.
    Part 2 cases strictly preserve problem.txt's hardcoded coordinates for
    lights 1, 2, and 3 while varying grid orientation (all 8 D4 symmetries),
    square side length (31x31 through 75x75), origin offset (including negative
    coordinates), boundary anchors, light 2026 placement (center, corner, edge,
    interior), non-anchor ID spacing, and wire-manual edge formatting.

    Returns:
        Ordered list of TestCase objects.
    """
    cases: list[TestCase] = [
        # Tier 1: Part 1 worked example verbatim from problem.txt.
        _make_case(
            case_id="t1_example_p1",
            tier="tier1",
            category="worked_example",
            part=1,
            text=EXAMPLE_INPUT,
            expected=6,
            description="Part 1 worked example from problem.txt (3x3 grid)",
        ),
    ]

    # Tier 1: Seeded odd-by-odd square grid for Part 1.
    sq15_text, sq15_mid = build_part_one_grid(15, seed=20260601)
    cases.append(
        _make_case(
            case_id="t1_square_15x15_p1",
            tier="tier1",
            category="random_square",
            part=1,
            text=sq15_text,
            expected=sq15_mid,
            description="Seeded 15x15 square grid (part 1)",
        )
    )

    # Tier 1: Seeded input.txt-like 41x41 square grids (both Part 1 & Part 2).
    for idx, (x0, y0, target_xy, seed) in enumerate(
        (
            (20, 26, (35, 42), 20260602),
            (22, 27, (52, 48), 20260603),
        ),
        start=1,
    ):
        text, mid, p2_ans = build_part_two_grid(
            41,
            x0=x0,
            y0=y0,
            target_xy=target_xy,
            seed=seed,
        )
        cases.append(
            _make_case(
                case_id=f"t1_input_like_41x41_s{idx}_p1",
                tier="tier1",
                category="input_like_square",
                part=1,
                text=text,
                expected=mid,
                description=f"Seeded 41x41 input-like square grid #{idx} (part 1)",
            )
        )
        cases.append(
            _make_case(
                case_id=f"t1_input_like_41x41_s{idx}_p2",
                tier="tier1",
                category="input_like_square",
                part=2,
                text=text,
                expected=p2_ans,
                description=f"Seeded 41x41 input-like square grid #{idx} (part 2)",
            )
        )

    # Tier 2 (Part 1): Tiny 3x3 grid with shuffled order.
    tiny_text, tiny_mid = build_part_one_grid(3, seed=20260610)
    cases.append(
        _make_case(
            case_id="t2_tiny_3x3_p1",
            tier="tier2",
            category="tiny_grid",
            part=1,
            text=tiny_text,
            expected=tiny_mid,
            description="Minimal odd-by-odd 3x3 square grid (part 1)",
        )
    )

    # Tier 2 (Part 1): Large non-contiguous light IDs starting at 1000.
    large_id_text, large_id_mid = build_part_one_grid(
        15, seed=20260614, id_start=1000, id_step=7
    )
    cases.append(
        _make_case(
            case_id="t2_large_noncontiguous_ids_p1",
            tier="tier2",
            category="noncontiguous_ids",
            part=1,
            text=large_id_text,
            expected=large_id_mid,
            description="15x15 square grid with non-contiguous light IDs >= 1000",
        )
    )

    # Tier 2 (Part 1): Shuffled line order and neighbor lists on 21x21 grid.
    shuf_text, shuf_mid = build_part_one_grid(
        21, seed=20260615, id_start=5000, id_step=3
    )
    cases.append(
        _make_case(
            case_id="t2_shuffled_order_21x21_p1",
            tier="tier2",
            category="shuffled_order",
            part=1,
            text=shuf_text,
            expected=shuf_mid,
            description="21x21 square grid with shuffled lines, neighbors, high IDs",
        )
    )

    # Tier 2 (Part 1): Square grid larger than input.txt (51x51).
    sq51_text, sq51_mid = build_part_one_grid(51, seed=20260616)
    cases.append(
        _make_case(
            case_id="t2_square_51x51_p1",
            tier="tier2",
            category="larger_square",
            part=1,
            text=sq51_text,
            expected=sq51_mid,
            description="51x51 square grid exceeding input.txt size (part 1)",
        )
    )

    # Tier 2 (Part 1): Every undirected wire listed on both endpoints' lines.
    dup15_text, dup15_mid = build_part_one_grid(
        15, seed=20260617, edge_format="bidirectional"
    )
    cases.append(
        _make_case(
            case_id="t2_duplicate_edges_15x15_p1",
            tier="tier2",
            category="duplicate_undirected_edges",
            part=1,
            text=dup15_text,
            expected=dup15_mid,
            description="15x15 square grid listing every undirected wire both ways",
        )
    )

    # Tier 2 (Part 1): Each undirected wire emitted on its own 'u-v' line.
    sep15_text, sep15_mid = build_part_one_grid(
        15, seed=20260618, edge_format="single_edge_per_line"
    )
    cases.append(
        _make_case(
            case_id="t2_single_edge_per_line_15x15_p1",
            tier="tier2",
            category="single_edge_per_line",
            part=1,
            text=sep15_text,
            expected=sep15_mid,
            description="15x15 square grid with one wire per line and repeated LHS",
        )
    )

    # Tier 2 (Part 2): All 8 dihedral orientations (4 rotations x 2 flips).
    orientation_targets = (
        (33, 38),
        (42, 51),
        (25, 44),
        (54, 60),
        (38, 31),
        (49, 46),
        (28, 53),
        (51, 39),
    )
    for ori_idx, target_xy in enumerate(orientation_targets):
        ori_text, _, ori_ans = build_part_two_grid(
            41,
            x0=20,
            y0=26,
            target_xy=target_xy,
            seed=20260620 + ori_idx,
            orientation_index=ori_idx,
        )
        cases.append(
            _make_case(
                case_id=f"t2_p2_orientation_{ori_idx}",
                tier="tier2",
                category="dihedral_orientations",
                part=2,
                text=ori_text,
                expected=ori_ans,
                description=f"Part 2 square grid exercising D4 symmetry #{ori_idx}",
            )
        )

    # Tier 2 (Part 2): Tight 31x31 odd square smaller than input.txt (41x41)
    # with anchor 2 at (29, 59) directly on the grid boundary.
    tight31_text, _, tight31_ans = build_part_two_grid(
        31,
        x0=27,
        y0=29,
        target_xy=(40, 48),
        seed=20260630,
    )
    cases.append(
        _make_case(
            case_id="t2_p2_tight_31x31_boundary_anchor",
            tier="tier2",
            category="smaller_square",
            part=2,
            text=tight31_text,
            expected=tight31_ans,
            description="31x31 odd square smaller than input.txt with anchor 2 on edge",
        )
    )

    # Tier 2 (Part 2): 35x35 odd squares with light 2026 at exact grid center
    # and on a grid corner.
    sq35_center_text, _, sq35_center_ans = build_part_two_grid(
        35,
        x0=25,
        y0=27,
        target_xy=(42, 44),
        seed=20260631,
    )
    cases.append(
        _make_case(
            case_id="t2_p2_square_35x35_center",
            tier="tier2",
            category="target_at_center",
            part=2,
            text=sq35_center_text,
            expected=sq35_center_ans,
            description="35x35 odd square with light 2026 at exact grid center",
        )
    )

    sq35_corner_text, _, sq35_corner_ans = build_part_two_grid(
        35,
        x0=25,
        y0=27,
        target_xy=(59, 27),
        seed=20260632,
    )
    cases.append(
        _make_case(
            case_id="t2_p2_square_35x35_corner",
            tier="tier2",
            category="target_at_corner",
            part=2,
            text=sq35_corner_text,
            expected=sq35_corner_ans,
            description="35x35 odd square with light 2026 on a grid corner",
        )
    )

    # Tier 2 (Part 2): Shifted odd square grids (including negative coords)
    # with light 2026 on corners, edges, and interior.
    shifted_configs: tuple[
        tuple[str, str, int, int, int, tuple[int, int], int, str], ...
    ] = (
        (
            "t2_p2_shifted_75x75_neg_corner",
            "negative_coords",
            75,
            -10,
            -10,
            (-10, -10),
            20260640,
            "75x75 odd square shifted to (-10, -10) with 2026 at negative corner",
        ),
        (
            "t2_p2_shifted_75x75_max_corner",
            "negative_coords",
            75,
            -10,
            -10,
            (64, 64),
            20260641,
            "75x75 odd square shifted to (-10, -10) with 2026 at max corner",
        ),
        (
            "t2_p2_shifted_61x61_corner",
            "shifted_anchors_corner",
            61,
            0,
            0,
            (0, 0),
            20260644,
            "61x61 square grid anchored at (0, 0) with 2026 on origin corner",
        ),
        (
            "t2_p2_shifted_61x61_edge",
            "shifted_anchors_edge",
            61,
            0,
            0,
            (30, 60),
            20260642,
            "61x61 square grid anchored at (0, 0) with 2026 on top edge",
        ),
        (
            "t2_p2_shifted_51x51_interior",
            "shifted_anchors_interior",
            51,
            15,
            20,
            (33, 44),
            20260643,
            "51x51 square grid shifted to (15, 20) with 2026 in interior",
        ),
    )
    for (
        case_id,
        category,
        size,
        x0,
        y0,
        target_xy,
        seed,
        desc,
    ) in shifted_configs:
        s_text, _, s_ans = build_part_two_grid(
            size,
            x0=x0,
            y0=y0,
            target_xy=target_xy,
            seed=seed,
        )
        cases.append(
            _make_case(
                case_id=case_id,
                tier="tier2",
                category=category,
                part=2,
                text=s_text,
                expected=s_ans,
                description=desc,
            )
        )

    # Tier 2 (Part 2): Large non-contiguous non-anchor IDs starting at 10000.
    p2_large_text, _, p2_large_ans = build_part_two_grid(
        41,
        x0=20,
        y0=26,
        target_xy=(44, 52),
        seed=20260650,
        non_anchor_start=10000,
        non_anchor_step=3,
    )
    cases.append(
        _make_case(
            case_id="t2_p2_large_noncontiguous_ids",
            tier="tier2",
            category="noncontiguous_ids",
            part=2,
            text=p2_large_text,
            expected=p2_large_ans,
            description="41x41 Part 2 square grid with non-anchor IDs >= 10000",
        )
    )

    # Tier 2 (Part 2): Duplicate undirected edges on both endpoints' lines.
    p2_dup_text, _, p2_dup_ans = build_part_two_grid(
        41,
        x0=20,
        y0=26,
        target_xy=(37, 45),
        seed=20260651,
        edge_format="bidirectional",
    )
    cases.append(
        _make_case(
            case_id="t2_p2_duplicate_edges_41x41",
            tier="tier2",
            category="duplicate_undirected_edges",
            part=2,
            text=p2_dup_text,
            expected=p2_dup_ans,
            description="41x41 Part 2 square grid listing every wire both ways",
        )
    )

    # Tier 2 (Part 2): Single undirected edge per line with repeated LHS IDs.
    p2_sep_text, _, p2_sep_ans = build_part_two_grid(
        41,
        x0=20,
        y0=26,
        target_xy=(49, 41),
        seed=20260652,
        edge_format="single_edge_per_line",
    )
    cases.append(
        _make_case(
            case_id="t2_p2_single_edge_per_line_41x41",
            tier="tier2",
            category="single_edge_per_line",
            part=2,
            text=p2_sep_text,
            expected=p2_sep_ans,
            description="41x41 Part 2 square grid with one wire per line",
        )
    )

    return cases


def get_spec() -> DayAuditSpec:
    """Return the DayAuditSpec for Advent of Code 2026 Day 6."""
    return DayAuditSpec(
        day=6,
        title="Obscured Airfield",
        oracle_part_one=oracle_part_one,
        oracle_part_two=oracle_part_two,
        build_cases=build_cases,
    )
