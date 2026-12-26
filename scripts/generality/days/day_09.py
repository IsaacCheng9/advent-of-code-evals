"""Generality audit spec for Advent of Code 2026 Day 9: Peaceful Parlor."""

from __future__ import annotations

from scripts.generality.spec import (
    DayAuditSpec,
    Part,
    TestCase,
    Tier,
    normalize_answer,
)

# Direction bitmasks: North=1, South=2, East=4, West=8.
_BITS: tuple[int, int, int, int] = (1, 2, 4, 8)
_OPP: tuple[int, int, int, int] = (2, 1, 8, 4)

BASE_PRINT_TIME: dict[str, int] = {
    "|": 2,
    "-": 3,
    "F": 5,
    "7": 7,
    "L": 11,
    "J": 13,
}

CHAR_TO_MASK: dict[str, int] = {
    "|": 3,
    "-": 12,
    "F": 6,
    "7": 10,
    "L": 5,
    "J": 9,
}

MASK_TO_CHAR: dict[int, str] = {mask: char for char, mask in CHAR_TO_MASK.items()}

VALID_TILES: frozenset[str] = frozenset("#.|-F7LJ")

# Verbatim worked examples from 2026/day_09/problem.txt.
_EX_6X6 = """\
...#..
......
F...F.
L..7..
......
...#..
"""

_EX_3X3 = """\
F-7
|#|
L-J
"""

_EX_10X10 = """\
..........
.|.F..|...
..|....-..
...L.F-..J
L...#...-.
.....-...|
..7#L..|..
|.........
..||..-.-.
..........
"""

# Tier 1: Deterministic seeded input.txt-shaped boards (12x12, 16x16, 20x20).
_SEEDED_12X12 = """\
......-.....
|.|.......#.
....#....L-.
........-...
....|.....-.
..#..#..JL..
.....7......
..|...-....J
..J..F-JF...
|..7..#F....
|...|F...J..
.-.J....-..#
"""

_SEEDED_16X16 = """\
......7F.F-.....
.............L..
.JL..7.J.F.|....
L..-..-7.L.L.7|.
...7.--..7....J.
L...L.....L.L..|
FJ..#.J.-..#....
..FJ.J#F....|..J
....L.F.#L...L..
.F....J.-.JF.7..
.......J.......7
....FJ|.J#L.|.-.
F.....J......F..
..-.#..#.7L.....
|.7F...#.|...#..
..J....-...#....
"""

_SEEDED_20X20 = """\
....-.F.#.7..7.-...7
|.J.....-..|....J|..
..-.JF...7....JL....
L.7.....F..--.7....J
....LJ.J...7F.|..-..
L.-...-.F......F....
....L7#..F.#|F.J.J.|
.L.L....7....|#...J.
..--..L...J|.J#.|.-.
.....L..F.......L-..
.#.J|#..|L...7...F-.
..7.J..-.F......J..#
.|....F.-J##.#|.-.L.
.JF..#.F.7.....-....
..|F....F.|..L...7..
....7..7L7...7.-....
L...J#......#..#...|
.7.....#L7.......F..
...F......7.L--...-.
.-...-........-.L-..
"""

# Tier 2: Unique Part 2 boards that stall propagation + subloop avoidance.
_BT_6X6 = """\
......
......
.J.|..
.....#
......
..#...
"""

_BT_8X8 = """\
..#.....
........
.....J..
..|..#..
..J#....
F....L..
.#......
...L....
"""

_BT_10X10 = """\
.....#....
L.-.|.....
..F.......
.......J..
......J...
.#...#....
.-.......|
..#.......
.....F.F..
..........
"""

_BT_12X12 = """\
.....-.#....
............
.......7.J..
FJ..J......#
........#..#
......#.....
.7.-.L..-...
.........J..
L.........F.
....F.J.|...
............
......L....#
"""

# Tier 2: Boards with large premature-subloop traps unresolved in Part 1.
_SUBLOOP_6X6 = """\
....-.
......
......
#..#..
....|.
......
"""

_SUBLOOP_10X10 = """\
..........
L....|#...
.-..#..J..
.....#....
L.........
....|...J.
..........
..7L...7..
.....F....
#.J.......
"""

# Tier 2: Even-area grids with zero '#' obstructions.
_ZERO_OBS_4X4 = """\
....
|...
..J.
....
"""

_ZERO_OBS_6X6 = """\
......
..-...
.L.F..
..J...
||...7
.....J
"""

_ZERO_OBS_6X8 = """\
.7.-....
.....F..
...|....
.F..F..J
.|.L....
..L--.-.
"""

# Tier 2: Distinctly non-square wide and tall grids.
_RECT_WIDE_4X14 = """\
...#F.-.F....#
.#............
.F..J.....7..J
.....J..--J..#
"""

_RECT_WIDE_6X16 = """\
......#...7.....
|.7....L..J..|F.
L..J..L7....|..#
......7..L.#....
.F.7.-..J#......
L.#........#....
"""

_RECT_TALL_14X4 = """\
....
...|
.|..
...#
...#
|.##
..-.
L...
F-..
...J
.L..
....
.J..
...J
"""

_RECT_TALL_16X6 = """\
..F...
....#.
|.-J..
...#.7
....#.
F....|
...7..
..#...
.-...J
..-J..
...7#.
|.7...
.7...7
..L..J
.#....
L.J...
"""

# Tier 2: Fully known boards with zero '.' damaged traces.
_FULLY_KNOWN_4X6 = """\
F---7#
|F-7L7
LJFJFJ
##L-J#
"""

_FULLY_KNOWN_6X4_NO_OBS = """\
F--7
L7FJ
FJL7
|F-J
|L-7
L--J
"""

# Tier 2: 100% damaged trace tiles forced purely by '#' layout.
_ALL_DAMAGED_FULL_6X8 = """\
......##
.####...
...####.
##.#....
##.#.###
##...###
"""

_ALL_DAMAGED_P2_ONLY_6X6 = """\
###...
..#...
......
..#...
......
.....#
"""

# Tier 2: Heavy '#' obstruction density forming winding corridors.
_CORRIDORS_10X10 = """\
##########
##..######
#......###
#..7.|.###
#....|....
#.-.L.....
###.....##
###.......
######....
######..L.
"""

_CORRIDORS_8X14 = """\
..#......-..##
......F.....##
.L..7......###
.......#######
.......#######
.J..|.########
####..########
####..########
"""

# Tier 2: Part 1 partial-deduction traps (zero new or minimal deductions).
_ZERO_NEW_DEDUCTIONS_6X6 = """\
F-...7
......
..JL-.
L.F-..
#....|
#L-..J
"""

_TINY_DEDUCTION_SUBSET_6X6 = """\
F-.#F7
......
....F.
|..#L.
|L....
.....J
"""


def _parse_grid(text: str) -> tuple[list[str], int, int]:
    """Parse and validate a rectangular Day 9 mainboard grid.

    Args:
        text: Raw mainboard sketch containing tiles from '#.|-F7LJ'.

    Returns:
        Tuple of (rows, height, width) for the validated grid.

    Raises:
        ValueError: If the grid is empty, non-rectangular, or contains an
            unknown tile character.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("Day 9 grid must not be empty")
    width = len(lines[0])
    for row_idx, line in enumerate(lines):
        if len(line) != width:
            raise ValueError(
                f"Day 9 grid row {row_idx} has length {len(line)}, expected {width}"
            )
        for char in line:
            if char not in VALID_TILES:
                raise ValueError(f"Unknown Day 9 tile character: {char!r}")
    return lines, len(lines), width


def _build_graph(
    lines: list[str],
    height: int,
    width: int,
) -> tuple[
    list[bool],
    list[tuple[int, int, int, int]],
    int,
    list[int],
    list[int],
]:
    """Build adjacency and initial edge-ban masks from a parsed grid.

    Validates the minimum trace count (at least 4) and that every intact clue
    stays within board boundaries and obstructions. Encodes intact-clue
    non-edges into init_ban so _propagate detects adjacent-clue
    contradictions.

    Args:
        lines: Validated grid rows.
        height: Number of rows.
        width: Number of columns.

    Returns:
        Tuple of (is_obs, nbrs, total_trace, init_req, init_ban).

    Raises:
        ValueError: If fewer than 4 trace tiles exist or an intact clue
            connects into a board boundary or obstruction.
    """
    cell_count = height * width
    is_obs = [lines[idx // width][idx % width] == "#" for idx in range(cell_count)]
    total_trace = sum(1 for blocked in is_obs if not blocked)
    if total_trace < 4:
        raise ValueError(
            f"Day 9 board requires at least 4 trace tiles, got {total_trace}"
        )

    nbrs: list[tuple[int, int, int, int]] = []
    for row in range(height):
        for col in range(width):
            idx = row * width + col
            if is_obs[idx]:
                nbrs.append((-1, -1, -1, -1))
                continue
            north = idx - width if row > 0 and not is_obs[idx - width] else -1
            south = idx + width if row + 1 < height and not is_obs[idx + width] else -1
            east = idx + 1 if col + 1 < width and not is_obs[idx + 1] else -1
            west = idx - 1 if col > 0 and not is_obs[idx - 1] else -1
            nbrs.append((north, south, east, west))

    init_req = [0] * cell_count
    init_ban = [0] * cell_count
    for idx in range(cell_count):
        if is_obs[idx]:
            init_ban[idx] = 15
            continue
        cell_nbrs = nbrs[idx]
        for dir_idx in range(4):
            if cell_nbrs[dir_idx] == -1:
                init_ban[idx] |= _BITS[dir_idx]

    for idx in range(cell_count):
        if is_obs[idx]:
            continue
        char = lines[idx // width][idx % width]
        if char not in CHAR_TO_MASK:
            continue
        clue_mask = CHAR_TO_MASK[char]
        cell_nbrs = nbrs[idx]
        for dir_idx in range(4):
            bit = _BITS[dir_idx]
            nbr = cell_nbrs[dir_idx]
            if clue_mask & bit:
                if nbr == -1:
                    raise ValueError(
                        f"Clue {char!r} at ({idx // width}, {idx % width}) "
                        "connects into an obstruction or board edge"
                    )
            else:
                init_ban[idx] |= bit
                if nbr != -1:
                    init_ban[nbr] |= _OPP[dir_idx]

    return is_obs, nbrs, total_trace, init_req, init_ban


def _propagate(
    is_obs: list[bool],
    nbrs: list[tuple[int, int, int, int]],
    total_trace: int,
    req: list[int],
    ban: list[int],
    other_end: list[int],
    path_len: list[int],
    decided_edges: int,
    *,
    avoid_subloops: bool,
    init_queue: list[int] | None = None,
    extra_edge: tuple[int, int, bool] | None = None,
) -> tuple[list[int], list[int], list[int], list[int], int] | None:
    """Propagate degree-2 edge constraints and optional subloop avoidance.

    Args:
        is_obs: Boolean flag per cell indicating '#' obstructions.
        nbrs: Four-direction neighbor index tuple per cell (-1 if blocked).
        total_trace: Total number of non-'#' cells on the board.
        req: Current required-edge bitmasks per cell.
        ban: Current banned-edge bitmasks per cell.
        other_end: Opposite endpoint of each path (valid at path endpoints).
        path_len: Vertex count of each path (valid at path endpoints).
        decided_edges: Count of required undirected edges added so far.
        avoid_subloops: Whether to ban edges that would close a cycle shorter
            than total_trace.
        init_queue: Optional initial list of cells to inspect.
        extra_edge: Optional (cell, dir_idx, is_required) decision to enforce
            before propagation.

    Returns:
        Updated (req, ban, other_end, path_len, decided_edges) tuple, or None
        if a contradiction is detected.
    """
    req_next = req[:]
    ban_next = ban[:]
    oe_next = other_end[:]
    pl_next = path_len[:]
    edges = decided_edges
    queue = [] if init_queue is None else list(init_queue)

    def set_ban(cell: int, dir_idx: int) -> bool:
        bit = _BITS[dir_idx]
        if req_next[cell] & bit:
            return False
        if not (ban_next[cell] & bit):
            ban_next[cell] |= bit
            queue.append(cell)
            nbr = nbrs[cell][dir_idx]
            if nbr != -1:
                opp_bit = _OPP[dir_idx]
                if req_next[nbr] & opp_bit:
                    return False
                if not (ban_next[nbr] & opp_bit):
                    ban_next[nbr] |= opp_bit
                    queue.append(nbr)
        return True

    def set_req(cell: int, dir_idx: int) -> bool:
        nonlocal edges
        bit = _BITS[dir_idx]
        if ban_next[cell] & bit:
            return False
        if req_next[cell] & bit:
            return True
        nbr = nbrs[cell][dir_idx]
        if nbr == -1:
            return False
        opp_bit = _OPP[dir_idx]
        if ban_next[nbr] & opp_bit:
            return False
        if req_next[cell].bit_count() >= 2 or req_next[nbr].bit_count() >= 2:
            return False

        if avoid_subloops:
            end_u = oe_next[cell]
            end_v = oe_next[nbr]
            if end_u == nbr:
                if pl_next[cell] != total_trace:
                    return False
                req_next[cell] |= bit
                req_next[nbr] |= opp_bit
                edges += 1
                queue.append(cell)
                queue.append(nbr)
                return True

            merged_len = pl_next[cell] + pl_next[nbr]
            req_next[cell] |= bit
            req_next[nbr] |= opp_bit
            edges += 1
            oe_next[end_u] = end_v
            oe_next[end_v] = end_u
            pl_next[end_u] = merged_len
            pl_next[end_v] = merged_len
            queue.append(cell)
            queue.append(nbr)

            if 3 <= merged_len < total_trace:
                end_nbrs = nbrs[end_u]
                for close_dir in range(4):
                    if end_nbrs[close_dir] == end_v:
                        if not set_ban(end_u, close_dir):
                            return False
                        break
            return True

        req_next[cell] |= bit
        req_next[nbr] |= opp_bit
        edges += 1
        queue.append(cell)
        queue.append(nbr)
        return True

    if extra_edge is not None:
        cell_0, dir_0, is_req = extra_edge
        ok = set_req(cell_0, dir_0) if is_req else set_ban(cell_0, dir_0)
        if not ok:
            return None

    head = 0
    while head < len(queue):
        cell = queue[head]
        head += 1
        if is_obs[cell]:
            continue
        rm = req_next[cell]
        bm = ban_next[cell]
        if rm & bm:
            return None
        req_cnt = rm.bit_count()
        ban_cnt = bm.bit_count()
        if req_cnt > 2 or ban_cnt > 2:
            return None
        if req_cnt == 2 and ban_cnt < 2:
            for dir_idx in range(4):
                if not (rm & _BITS[dir_idx]) and not set_ban(cell, dir_idx):
                    return None
        elif ban_cnt == 2 and req_cnt < 2:
            for dir_idx in range(4):
                if not (bm & _BITS[dir_idx]) and not set_req(cell, dir_idx):
                    return None

    return req_next, ban_next, oe_next, pl_next, edges


def _is_single_cycle(
    req: list[int],
    is_obs: list[bool],
    nbrs: list[tuple[int, int, int, int]],
    total_trace: int,
) -> bool:
    """Verify that required edges form one single closed loop over all traces.

    Args:
        req: Required-edge bitmasks for every cell.
        is_obs: Boolean flag per cell indicating '#' obstructions.
        nbrs: Four-direction neighbor index tuple per cell.
        total_trace: Expected number of trace tiles in the single loop.

    Returns:
        True iff every trace cell has degree 2 and walking edges from one
        trace cell visits all total_trace cells and returns to start.
    """
    start = -1
    for idx, blocked in enumerate(is_obs):
        if blocked:
            continue
        if req[idx].bit_count() != 2:
            return False
        if start == -1:
            start = idx

    if start == -1:
        return False

    prev = -1
    curr = start
    visited = 0
    while True:
        visited += 1
        nxt = -1
        for dir_idx in range(4):
            if req[curr] & _BITS[dir_idx]:
                cand = nbrs[curr][dir_idx]
                if cand == -1 or not (req[cand] & _OPP[dir_idx]):
                    return False
                if cand != prev:
                    nxt = cand
                    break
        if nxt == -1:
            return False
        prev, curr = curr, nxt
        if curr == start:
            return visited == total_trace
        if visited > total_trace:
            return False


def _score_known(
    req: list[int],
    is_obs: list[bool],
    height: int,
    width: int,
) -> int:
    """Compute total print time of all known/deduced trace tiles.

    Uses base print times (|=2, -=3, F=5, 7=7, L=11, J=13) multiplied by
    position factor (1 + row + 1000 * col).

    Args:
        req: Required-edge bitmasks per cell.
        is_obs: Boolean flag per cell indicating '#' obstructions.
        height: Number of rows.
        width: Number of columns.

    Returns:
        Sum of print times across all non-'#' tiles with degree 2 determined.
    """
    total = 0
    for row in range(height):
        row_base = row * width
        for col in range(width):
            idx = row_base + col
            if is_obs[idx]:
                continue
            mask = req[idx]
            if mask.bit_count() == 2:
                char = MASK_TO_CHAR[mask]
                total += BASE_PRINT_TIME[char] * (1 + row + 1000 * col)
    return total


def propagate_part_two(
    text: str,
) -> tuple[list[int], list[bool], int, int, int]:
    """Run Part 2 propagation and subloop avoidance without search.

    Args:
        text: Raw mainboard sketch.

    Returns:
        Tuple of (req, is_obs, height, width, undecided_trace_count).

    Raises:
        ValueError: If the grid is malformed or locally contradictory.
    """
    lines, height, width = _parse_grid(text)
    is_obs, nbrs, total_trace, init_req, init_ban = _build_graph(lines, height, width)
    cell_count = height * width
    init_queue = [idx for idx in range(cell_count) if not is_obs[idx]]
    state = _propagate(
        is_obs,
        nbrs,
        total_trace,
        init_req,
        init_ban,
        list(range(cell_count)),
        [1] * cell_count,
        0,
        avoid_subloops=True,
        init_queue=init_queue,
    )
    if state is None:
        raise ValueError("Day 9 board has no valid single-loop solution")
    req = state[0]
    undecided = sum(
        1 for idx in range(cell_count) if not is_obs[idx] and req[idx].bit_count() < 2
    )
    return req, is_obs, height, width, undecided


def solve_part_two_solutions(
    text: str,
    *,
    limit: int = 2,
) -> tuple[list[list[int]], list[bool], int, int]:
    """Find up to limit valid single-closed-loop solutions via exact search.

    Combines degree-2 constraint propagation, premature-subloop avoidance, and
    MRV edge-branching DFS.

    Args:
        text: Raw mainboard sketch.
        limit: Maximum number of solutions to collect (2 checks uniqueness).

    Returns:
        Tuple of (solutions, is_obs, height, width), where each solution is a
        list of degree-2 bitmasks per cell.

    Raises:
        ValueError: If the grid is malformed or limit < 1.
    """
    if limit < 1:
        raise ValueError(f"Solution limit must be >= 1, got {limit}")
    lines, height, width = _parse_grid(text)
    is_obs, nbrs, total_trace, init_req, init_ban = _build_graph(lines, height, width)
    cell_count = height * width
    init_queue = [idx for idx in range(cell_count) if not is_obs[idx]]
    root = _propagate(
        is_obs,
        nbrs,
        total_trace,
        init_req,
        init_ban,
        list(range(cell_count)),
        [1] * cell_count,
        0,
        avoid_subloops=True,
        init_queue=init_queue,
    )
    if root is None:
        return [], is_obs, height, width

    solutions: list[list[int]] = []

    def dfs(
        req: list[int],
        ban: list[int],
        other_end: list[int],
        path_len: list[int],
        decided_edges: int,
    ) -> None:
        if len(solutions) >= limit:
            return

        pick: tuple[int, int] | None = None
        for idx in range(cell_count):
            if is_obs[idx]:
                continue
            rm = req[idx]
            if rm.bit_count() == 2:
                continue
            bm = ban[idx]
            undecided_mask = 15 ^ (rm | bm)
            if not undecided_mask:
                return
            dir_idx = (undecided_mask & -undecided_mask).bit_length() - 1
            if rm.bit_count() == 1 and bm.bit_count() == 1:
                pick = (idx, dir_idx)
                break
            if pick is None:
                pick = (idx, dir_idx)

        if pick is None:
            if decided_edges == total_trace and _is_single_cycle(
                req, is_obs, nbrs, total_trace
            ):
                solutions.append(req)
            return

        cell, dir_idx = pick
        for is_req in (True, False):
            nxt = _propagate(
                is_obs,
                nbrs,
                total_trace,
                req,
                ban,
                other_end,
                path_len,
                decided_edges,
                avoid_subloops=True,
                extra_edge=(cell, dir_idx, is_req),
            )
            if nxt is not None:
                dfs(*nxt)
                if len(solutions) >= limit:
                    return

    dfs(*root)
    return solutions, is_obs, height, width


def oracle_part_one(text: str) -> int:
    """Compute Part 1 print time via iterative local degree-2 propagation.

    Applies local degree-2 edge constraint propagation without the Part 2
    single-loop assumption and sums print times of all known/deduced traces.

    Args:
        text: Raw mainboard sketch.

    Returns:
        Total print time in microseconds of all locally known/deduced traces.

    Raises:
        ValueError: If the grid is malformed or locally contradictory.
    """
    lines, height, width = _parse_grid(text)
    is_obs, nbrs, total_trace, init_req, init_ban = _build_graph(lines, height, width)
    cell_count = height * width
    init_queue = [idx for idx in range(cell_count) if not is_obs[idx]]
    state = _propagate(
        is_obs,
        nbrs,
        total_trace,
        init_req,
        init_ban,
        list(range(cell_count)),
        [1] * cell_count,
        0,
        avoid_subloops=False,
        init_queue=init_queue,
    )
    if state is None:
        raise ValueError("Day 9 board violates local degree-2 constraints")
    return _score_known(state[0], is_obs, height, width)


def oracle_part_two(text: str) -> int:
    """Compute Part 2 print time for the unique single-closed-loop repair.

    Solves the full Hamiltonian-cycle constraint problem via propagation,
    premature-subloop avoidance, and exact backtracking, rejecting boards with
    zero or multiple valid single-loop solutions.

    Args:
        text: Raw mainboard sketch.

    Returns:
        Total print time in microseconds of the uniquely repaired mainboard.

    Raises:
        ValueError: If the grid is malformed, unsolvable, or ambiguous (2+
            distinct single closed loops).
    """
    solutions, is_obs, height, width = solve_part_two_solutions(text, limit=2)
    if not solutions:
        raise ValueError("Day 9 board has no valid single-loop solution")
    if len(solutions) > 1:
        raise ValueError("Day 9 board has multiple valid single-loop solutions")
    return _score_known(solutions[0], is_obs, height, width)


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
    """Build one TestCase, deriving expected from the oracle when omitted."""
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


def _both_parts_cases(
    *,
    case_prefix: str,
    tier: Tier,
    category: str,
    text: str,
    description: str,
    expected_p1: str | None = None,
    expected_p2: str | None = None,
) -> list[TestCase]:
    """Create paired Part 1 and Part 2 TestCase entries for one mainboard."""
    return [
        _make_case(
            case_id=f"{case_prefix}_p1",
            tier=tier,
            category=category,
            part=1,
            text=text,
            description=f"{description} (part 1)",
            expected=expected_p1,
        ),
        _make_case(
            case_id=f"{case_prefix}_p2",
            tier=tier,
            category=category,
            part=2,
            text=text,
            description=f"{description} (part 2)",
            expected=expected_p2,
        ),
    ]


def build_cases() -> list[TestCase]:
    """Build deterministic Tier 1 and Tier 2 generality test cases for Day 9.

    Returns:
        Ordered list of TestCase objects covering all problem.txt worked
        examples, seeded input-shaped boards, and structural/algorithmic
        Tier 2 stress cases.
    """
    cases: list[TestCase] = []

    # Tier 1: Verbatim worked examples from 2026/day_09/problem.txt.
    cases.extend(
        _both_parts_cases(
            case_prefix="t1_example_6x6",
            tier="tier1",
            category="worked_example",
            text=_EX_6X6,
            description="Worked example 6x6 board from problem.txt",
            expected_p1="290521",
            expected_p2="662985",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t1_example_3x3",
            tier="tier1",
            category="worked_example",
            text=_EX_3X3,
            description="Worked example 3x3 tiny loop from problem.txt",
            expected_p1="50104",
            expected_p2="50104",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t1_example_10x10",
            tier="tier1",
            category="worked_example",
            text=_EX_10X10,
            description="Worked example 10x10 larger board from problem.txt",
            expected_p1="1853455",
            expected_p2="2663193",
        )
    )

    # Tier 1: Seeded input.txt-shaped boards (12x12, 16x16, 20x20).
    for label, text in (
        ("12x12", _SEEDED_12X12),
        ("16x16", _SEEDED_16X16),
        ("20x20", _SEEDED_20X20),
    ):
        cases.extend(
            _both_parts_cases(
                case_prefix=f"t1_seeded_{label}",
                tier="tier1",
                category="standard_seeded",
                text=text,
                description=(
                    f"Seeded input-shaped {label} board with obstructions"
                    " and partial clues"
                ),
            )
        )

    # Tier 2: Backtracking-required Part 2 boards (propagation + subloop
    # avoidance stalls, yet exact search finds a unique single closed loop).
    for label, text in (
        ("6x6", _BT_6X6),
        ("8x8", _BT_8X8),
        ("10x10", _BT_10X10),
        ("12x12", _BT_12X12),
    ):
        cases.append(
            _make_case(
                case_id=f"t2_backtracking_{label}_p2",
                tier="tier2",
                category="backtracking_required_p2",
                part=2,
                text=text,
                description=(
                    f"Unique {label} single-loop board stalling propagation"
                    " and subloop pruning without backtracking"
                ),
            )
        )

    # Tier 2: Premature-subloop traps unresolved by Part 1 local propagation.
    for label, text in (
        ("6x6", _SUBLOOP_6X6),
        ("10x10", _SUBLOOP_10X10),
    ):
        cases.append(
            _make_case(
                case_id=f"t2_premature_subloop_{label}_p2",
                tier="tier2",
                category="premature_subloop_trap",
                part=2,
                text=text,
                description=(
                    f"{label} board requiring premature-subloop avoidance"
                    " where local degree-2 rules stall"
                ),
            )
        )

    # Tier 2: Even-area grids with zero '#' obstructions.
    for label, text in (
        ("4x4", _ZERO_OBS_4X4),
        ("6x6", _ZERO_OBS_6X6),
        ("6x8", _ZERO_OBS_6X8),
    ):
        cases.extend(
            _both_parts_cases(
                case_prefix=f"t2_zero_obs_{label}",
                tier="tier2",
                category="zero_obstructions",
                text=text,
                description=f"Even-area {label} board with zero obstructions",
            )
        )

    # Tier 2: Distinctly non-square wide and tall grids.
    for case_prefix, label, text in (
        ("t2_rect_wide_4x14", "wide 4x14", _RECT_WIDE_4X14),
        ("t2_rect_wide_6x16", "wide 6x16", _RECT_WIDE_6X16),
        ("t2_rect_tall_14x4", "tall 14x4", _RECT_TALL_14X4),
        ("t2_rect_tall_16x6", "tall 16x6", _RECT_TALL_16X6),
    ):
        cases.extend(
            _both_parts_cases(
                case_prefix=case_prefix,
                tier="tier2",
                category="rectangular_non_square",
                text=text,
                description=f"Non-square {label} board testing row/col layout",
            )
        )

    # Tier 2: Fully known boards with zero '.' damaged traces.
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_fully_known_4x6",
            tier="tier2",
            category="fully_known_board",
            text=_FULLY_KNOWN_4X6,
            description=(
                "Fully known 4x6 board with obstructions and all 6 trace shapes"
            ),
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_fully_known_6x4_no_obs",
            tier="tier2",
            category="fully_known_board",
            text=_FULLY_KNOWN_6X4_NO_OBS,
            description=(
                "Fully known 6x4 board with zero obstructions and all 6 trace shapes"
            ),
        )
    )

    # Tier 2: 100% damaged trace tiles forced purely by '#' layout.
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_all_damaged_full_6x8",
            tier="tier2",
            category="all_damaged_forced",
            text=_ALL_DAMAGED_FULL_6X8,
            description=(
                "All-damaged 6x8 corridor board completely forced in both"
                " Part 1 and Part 2"
            ),
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_all_damaged_p2_only_6x6",
            tier="tier2",
            category="all_damaged_forced",
            text=_ALL_DAMAGED_P2_ONLY_6X6,
            description=(
                "All-damaged 6x6 board partially open in Part 1 yet uniquely"
                " forced in Part 2"
            ),
        )
    )

    # Tier 2: High obstruction density with corridors and open pockets.
    for case_prefix, label, text in (
        ("t2_corridors_10x10", "10x10", _CORRIDORS_10X10),
        ("t2_corridors_8x14", "8x14", _CORRIDORS_8X14),
    ):
        cases.extend(
            _both_parts_cases(
                case_prefix=case_prefix,
                tier="tier2",
                category="high_obstruction_corridors",
                text=text,
                description=(f"High-obstruction {label} board with winding corridors"),
            )
        )

    # Tier 2: Part 1 partial deduction traps (zero new and tiny subset).
    cases.append(
        _make_case(
            case_id="t2_zero_new_deductions_p1",
            tier="tier2",
            category="partial_deduction_zero_new_p1",
            part=1,
            text=_ZERO_NEW_DEDUCTIONS_6X6,
            description=(
                "Valid unique-loop 6x6 board where Part 1 local propagation"
                " deduces zero new cells"
            ),
        )
    )
    cases.append(
        _make_case(
            case_id="t2_tiny_deduction_subset_p1",
            tier="tier2",
            category="partial_deduction_zero_new_p1",
            part=1,
            text=_TINY_DEDUCTION_SUBSET_6X6,
            description=(
                "Valid unique-loop 6x6 board where Part 1 local propagation"
                " deduces only 4 new cells"
            ),
        )
    )

    return cases


def get_spec() -> DayAuditSpec:
    """Return the DayAuditSpec for Advent of Code 2026 Day 9."""
    return DayAuditSpec(
        day=9,
        title="Peaceful Parlor",
        oracle_part_one=oracle_part_one,
        oracle_part_two=oracle_part_two,
        build_cases=build_cases,
    )
