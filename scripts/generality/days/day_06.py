"""Generality audit spec for Advent of Code 2026 Day 6: Obscured Airfield."""

from __future__ import annotations

import random

from scripts.generality.spec import DayAuditSpec, Part, TestCase, Tier, normalize_answer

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
    """Unfold an undirected 2D rectangular grid graph into row-major coords.

    Starts at the minimum-ID degree-2 corner, traces the first boundary edge
    toward its smaller-ID neighbor, and then unfolds each subsequent row via
    unique common unplaced neighbors. Verifies exact edge-for-edge agreement
    between the unfolded lattice and the input adjacency graph.

    Args:
        adj: Undirected adjacency mapping for a rectangular grid (H >= 3,
            W >= 3).

    Returns:
        Tuple of (grid, pos) where grid[row][col] is the light ID and
        pos[light_id] == (row, col).

    Raises:
        ValueError: If the graph does not unfold into a valid rectangular grid.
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
    """Return the light ID strictly in the middle of the unfolded grid.

    Args:
        text: Raw wire-connection instruction manual text.

    Returns:
        Integer ID of the center light in the odd-by-odd rectangular grid.

    Raises:
        ValueError: If the grid dimensions are not both odd or unfolding fails.
    """
    grid, _ = _unfold_grid(_parse_graph(text))
    height = len(grid)
    width = len(grid[0])
    if height % 2 == 0 or width % 2 == 0:
        raise ValueError(f"Part 1 requires odd grid dimensions, got {height}x{width}")
    return grid[height // 2][width // 2]


def oracle_part_two(text: str) -> str:
    """Recover the oriented 'x,y' coordinates of light 2026.

    Unfolds the lattice graph, finds the unique dihedral symmetry and
    translation aligning lights 1, 2, and 3 to problem.txt's anchor coords,
    and transforms light 2026 into that frame.

    Args:
        text: Raw wire-connection instruction manual text.

    Returns:
        String formatted as 'x,y' for light 2026.

    Raises:
        ValueError: If unfolding fails, anchors cannot be uniquely aligned, or
            light 2026 is absent.
    """
    _, pos = _unfold_grid(_parse_graph(text))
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
) -> str:
    """Serialize a 2D light-ID grid into shuffled undirected wire-manual text.

    Each undirected orthogonal edge is emitted exactly once (matching the
    format of both problem.txt's example and input.txt), grouped by left-hand
    light ID with shuffled line order and shuffled neighbor lists.

    Args:
        grid: 2D list grid[row][col] of unique light IDs.
        seed: Deterministic seed for edge orientation and shuffling.
        pin_first_corner: Optional (corner_id, first_nb, second_nb) tuple to
            emit as the very first line in that exact neighbor order.

    Returns:
        Newline-terminated wire-manual text.
    """
    rng = random.Random(seed)
    height = len(grid)
    width = len(grid[0])

    pinned_edges: set[frozenset[int]] = set()
    first_line: str | None = None
    if pin_first_corner is not None:
        c_id, nb1_id, nb2_id = pin_first_corner
        pinned_edges.add(frozenset((c_id, nb1_id)))
        pinned_edges.add(frozenset((c_id, nb2_id)))
        first_line = f"{c_id}-{nb1_id},{nb2_id}"

    grouped: dict[int, list[int]] = {}
    for row_idx in range(height):
        for col_idx in range(width):
            u = grid[row_idx][col_idx]
            if col_idx + 1 < width:
                v = grid[row_idx][col_idx + 1]
                if frozenset((u, v)) not in pinned_edges:
                    if rng.random() < 0.5:
                        grouped.setdefault(u, []).append(v)
                    else:
                        grouped.setdefault(v, []).append(u)
            if row_idx + 1 < height:
                v = grid[row_idx + 1][col_idx]
                if frozenset((u, v)) not in pinned_edges:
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
    height: int,
    width: int,
    *,
    seed: int,
    id_start: int = 1,
    id_step: int = 1,
) -> tuple[str, int]:
    """Build a deterministic odd-by-odd rectangular grid fixture for Part 1.

    Args:
        height: Number of rows (odd, >= 3).
        width: Number of columns (odd, >= 3).
        seed: Deterministic RNG seed.
        id_start: Smallest light ID to allocate.
        id_step: Stride between consecutive allocated light IDs.

    Returns:
        Tuple of (wire_manual_text, expected_middle_light_id).
    """
    if height < 3 or width < 3 or height % 2 == 0 or width % 2 == 0:
        raise ValueError(f"Expected odd dimensions >= 3, got {height}x{width}")
    rng = random.Random(seed)
    total = height * width
    ids = [id_start + i * id_step for i in range(total)]
    rng.shuffle(ids)
    grid = [ids[r * width : (r + 1) * width] for r in range(height)]
    middle_id = grid[height // 2][width // 2]
    text = serialize_grid(grid, seed=seed ^ 0x5A5A5A)
    return text, middle_id


def _orientation_frame(
    orientation_index: int,
    width: int,
    height: int,
) -> tuple[tuple[int, int], tuple[int, int], tuple[int, int], int, int]:
    """Return corner and axis steps for one of the 8 D4 unfolding frames.

    Returns:
        Tuple of (start_uv, col_step_uv, row_step_uv, frame_rows, frame_cols)
        where local (u, v) = (x - x0, y - y0) satisfies
        (u, v) = start_uv + row * row_step_uv + col * col_step_uv.
    """
    frames: tuple[
        tuple[tuple[int, int], tuple[int, int], tuple[int, int], int, int], ...
    ] = (
        # 0: (r, c) -> (r, c)
        ((0, 0), (0, 1), (1, 0), width, height),
        # 1: (r, c) -> (r, -c)
        ((0, height - 1), (0, -1), (1, 0), width, height),
        # 2: (r, c) -> (-r, c)
        ((width - 1, 0), (0, 1), (-1, 0), width, height),
        # 3: (r, c) -> (-r, -c)
        ((width - 1, height - 1), (0, -1), (-1, 0), width, height),
        # 4: (r, c) -> (c, r)
        ((0, 0), (1, 0), (0, 1), height, width),
        # 5: (r, c) -> (c, -r)
        ((0, height - 1), (1, 0), (0, -1), height, width),
        # 6: (r, c) -> (-c, r)
        ((width - 1, 0), (-1, 0), (0, 1), height, width),
        # 7: (r, c) -> (-c, -r)
        ((width - 1, height - 1), (-1, 0), (0, -1), height, width),
    )
    return frames[orientation_index]


def build_part_two_grid(
    width: int,
    height: int,
    *,
    x0: int,
    y0: int,
    target_xy: tuple[int, int],
    seed: int,
    orientation_index: int | None = None,
    non_anchor_start: int = 4,
    non_anchor_step: int = 1,
) -> tuple[str, int | None, str]:
    """Build a valid Part 2 grid with exact anchor geometry and light 2026.

    Places light 1 at (47, 30), light 2 at (29, 59), light 3 at (56, 35), and
    light 2026 at target_xy inside the bounding box
    [x0, x0 + width - 1] x [y0, y0 + height - 1].

    Args:
        width: Number of x coordinates in the grid.
        height: Number of y coordinates in the grid.
        x0: Minimum x coordinate of the grid.
        y0: Minimum y coordinate of the grid.
        target_xy: Planted true (x, y) coordinates for light 2026.
        seed: Deterministic RNG seed.
        orientation_index: Optional index in 0..7 forcing the grid's minimum-ID
            corner, neighbor ordering, interior ID ordering, and first line to
            correspond to DIHEDRAL_TRANSFORMS[orientation_index].
        non_anchor_start: Starting ID for non-anchor lights (must be >= 4).
        non_anchor_step: Positive stride between non-anchor light IDs.

    Returns:
        Tuple of (wire_manual_text, middle_id_or_none, expected_part_two_str).
    """
    if width < 3 or height < 3:
        raise ValueError(f"Expected grid dimensions >= 3, got {width}x{height}")
    if non_anchor_start < 4 or non_anchor_step < 1:
        raise ValueError("non_anchor_start must be >= 4 and step >= 1")

    fixed: dict[tuple[int, int], int] = {}
    for anchor_id, (ax, ay) in ANCHOR_TARGETS.items():
        u, v = ax - x0, ay - y0
        if not (0 <= u < width and 0 <= v < height):
            raise ValueError(
                f"Anchor {anchor_id} at ({ax}, {ay}) outside "
                f"[{x0}, {x0 + width - 1}] x [{y0}, {y0 + height - 1}]"
            )
        fixed[(u, v)] = anchor_id

    tx, ty = target_xy
    tu, tv = tx - x0, ty - y0
    if not (0 <= tu < width and 0 <= tv < height):
        raise ValueError(
            f"Target 2026 at ({tx}, {ty}) outside "
            f"[{x0}, {x0 + width - 1}] x [{y0}, {y0 + height - 1}]"
        )
    if (tu, tv) in fixed:
        raise ValueError(f"Target 2026 at ({tx}, {ty}) collides with an anchor")
    fixed[(tu, tv)] = TARGET_LIGHT_ID

    total_non_fixed = width * height - len(fixed)
    pool: list[int] = []
    candidate = non_anchor_start
    while len(pool) < total_non_fixed:
        if candidate != TARGET_LIGHT_ID:
            pool.append(candidate)
        candidate += non_anchor_step

    grid: list[list[int]] = [[0] * width for _ in range(height)]
    pin_first_corner: tuple[int, int, int] | None = None

    if orientation_index is not None:
        if not (0 <= orientation_index < len(DIHEDRAL_TRANSFORMS)):
            raise ValueError(f"Invalid orientation_index: {orientation_index}")
        start_uv, col_step, row_step, frame_rows, frame_cols = _orientation_frame(
            orientation_index, width, height
        )
        # Assign non-fixed IDs in strict frame row-major order so every
        # deterministic corner-picking or anchor-picking solver visits D4[k].
        pool_iter = iter(pool)
        for r in range(frame_rows):
            for c in range(frame_cols):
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
        pin_first_corner = (grid[sv][su], grid[nb1_v][nb1_u], grid[nb2_v][nb2_u])
    else:
        rng = random.Random(seed)
        rng.shuffle(pool)
        pool_iter = iter(pool)
        for v in range(height):
            for u in range(width):
                if (u, v) in fixed:
                    grid[v][u] = fixed[(u, v)]
                else:
                    grid[v][u] = next(pool_iter)

    middle_id: int | None = None
    if width % 2 == 1 and height % 2 == 1:
        middle_id = grid[height // 2][width // 2]

    text = serialize_grid(
        grid,
        seed=seed ^ 0xA5A5A5,
        pin_first_corner=pin_first_corner,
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

    Part 1 cases use odd-by-odd rectangular grids (square in Tier 1; square,
    non-square, tiny, large/non-contiguous IDs, and shuffled in Tier 2).
    Part 2 cases strictly preserve problem.txt's hardcoded coordinates for
    lights 1, 2, and 3 while varying grid orientation (all 8 D4 symmetries),
    aspect ratio, origin offset, light 2026 placement (corner, edge, interior),
    and non-anchor ID spacing.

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
    sq15_text, sq15_mid = build_part_one_grid(15, 15, seed=20260601)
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
            41,
            x0=x0,
            y0=y0,
            target_xy=target_xy,
            seed=seed,
        )
        assert mid is not None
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
    tiny_text, tiny_mid = build_part_one_grid(3, 3, seed=20260610)
    cases.append(
        _make_case(
            case_id="t2_tiny_3x3_p1",
            tier="tier2",
            category="tiny_grid",
            part=1,
            text=tiny_text,
            expected=tiny_mid,
            description="Minimal odd-by-odd 3x3 grid (part 1)",
        )
    )

    # Tier 2 (Part 1): Odd-by-odd non-square rectangular grids.
    for case_id, category, height, width, seed in (
        ("t2_rect_wide_5x9_p1", "rectangular_wide", 5, 9, 20260611),
        ("t2_rect_tall_9x5_p1", "rectangular_tall", 9, 5, 20260612),
        ("t2_rect_11x17_p1", "rectangular_wide", 11, 17, 20260613),
    ):
        rect_text, rect_mid = build_part_one_grid(height, width, seed=seed)
        cases.append(
            _make_case(
                case_id=case_id,
                tier="tier2",
                category=category,
                part=1,
                text=rect_text,
                expected=rect_mid,
                description=f"Non-square {height}x{width} odd-by-odd grid (part 1)",
            )
        )

    # Tier 2 (Part 1): Large non-contiguous light IDs starting at 1000.
    large_id_text, large_id_mid = build_part_one_grid(
        15, 15, seed=20260614, id_start=1000, id_step=7
    )
    cases.append(
        _make_case(
            case_id="t2_large_noncontiguous_ids_p1",
            tier="tier2",
            category="noncontiguous_ids",
            part=1,
            text=large_id_text,
            expected=large_id_mid,
            description="15x15 grid with non-contiguous light IDs starting at 1000",
        )
    )

    # Tier 2 (Part 1): Shuffled line order and neighbor lists on 21x21 grid.
    shuf_text, shuf_mid = build_part_one_grid(
        21, 21, seed=20260615, id_start=5000, id_step=3
    )
    cases.append(
        _make_case(
            case_id="t2_shuffled_order_21x21_p1",
            tier="tier2",
            category="shuffled_order",
            part=1,
            text=shuf_text,
            expected=shuf_mid,
            description="21x21 grid with shuffled lines, neighbors, and high IDs",
        )
    )

    # Tier 2 (Part 1): Square grid larger than input.txt (51x51).
    sq51_text, sq51_mid = build_part_one_grid(51, 51, seed=20260616)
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
                description=f"Part 2 grid exercising D4 symmetry #{ori_idx}",
            )
        )

    # Tier 2 (Part 2): Non-square rectangular grids with valid anchors.
    rect_65x75_text, _, rect_65x75_ans = build_part_two_grid(
        65,
        75,
        x0=15,
        y0=10,
        target_xy=(40, 50),
        seed=20260630,
    )
    cases.append(
        _make_case(
            case_id="t2_p2_rect_65x75",
            tier="tier2",
            category="rectangular_part2",
            part=2,
            text=rect_65x75_text,
            expected=rect_65x75_ans,
            description="Non-square 65x75 Part 2 grid with interior light 2026",
        )
    )

    rect_70x61_text, _, rect_70x61_ans = build_part_two_grid(
        70,
        61,
        x0=10,
        y0=15,
        target_xy=(10, 45),
        seed=20260631,
    )
    cases.append(
        _make_case(
            case_id="t2_p2_rect_70x61_edge",
            tier="tier2",
            category="rectangular_part2",
            part=2,
            text=rect_70x61_text,
            expected=rect_70x61_ans,
            description="Non-square 70x61 Part 2 grid with edge light 2026",
        )
    )

    # Tier 2 (Part 2): Shifted anchor placements inside larger bounding boxes
    # with light 2026 on corners, edges, and interior.
    shifted_configs: tuple[
        tuple[str, str, int, int, int, int, tuple[int, int], int, str], ...
    ] = (
        (
            "t2_p2_shifted_75x80_min_corner",
            "shifted_anchors_corner",
            75,
            80,
            27,
            0,
            (27, 0),
            20260640,
            "75x80 grid with light 1 at local (20, 30) and 2026 on min corner",
        ),
        (
            "t2_p2_shifted_75x80_max_corner",
            "shifted_anchors_corner",
            75,
            80,
            27,
            0,
            (101, 79),
            20260641,
            "75x80 grid with light 1 at local (20, 30) and 2026 on max corner",
        ),
        (
            "t2_p2_shifted_61x61_corner",
            "shifted_anchors_corner",
            61,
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
        width,
        height,
        x0,
        y0,
        target_xy,
        seed,
        desc,
    ) in shifted_configs:
        s_text, _, s_ans = build_part_two_grid(
            width,
            height,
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
            description="41x41 Part 2 grid with non-anchor IDs starting at 10000",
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
