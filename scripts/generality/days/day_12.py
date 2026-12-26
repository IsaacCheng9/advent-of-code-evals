"""Generality audit spec for AoC 2026 Day 12: Unfathomable Workshop."""

from __future__ import annotations

import heapq
import random
import re
from collections import defaultdict, deque
from collections.abc import Sequence
from dataclasses import dataclass

from scripts.generality.spec import (
    DayAuditSpec,
    TestCase,
    Tier,
    normalize_answer,
)

DEFAULT_EXPANSIONS = 8

type Point = tuple[int, int]
type PortEdge = tuple[Point, Point, int]

# Worked example verbatim from 2026/day_12/problem.txt (lines 16-70).
_EX_WORKED = """\
Room "T":

92tt9
2929t
TTt2T
ttt29
99t9t

##.##
##..#
..#..
#...#
##.##

Room "t":

t9tt9
9t2tt
t9t9t
tt22t
9tt29

##.##
##..#
..#..
#..##
##.##

Room "9":

92229
ttt9t
t2ttt
t9t29
9tt9t

##.##
###.#
..#..
#.###
##.##

Room "2":

92299
222t2
222t2
9t222
29229

##.##
#..##
..#..
##..#
##.##
"""

_HEADER_RE = re.compile(r'^Room "(.)":$')
_CARDINAL_DELTAS: tuple[tuple[int, int], ...] = (
    (-1, 0),
    (1, 0),
    (0, -1),
    (0, 1),
)


@dataclass(frozen=True, slots=True)
class RoomSpec:
    """Parsed recursive template and mundane maze for a single room type."""

    name: str
    recursive: tuple[str, ...]
    mundane: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Schematic:
    """Validated schematic with uniform recursive and mundane grid sizes."""

    rooms: dict[str, RoomSpec]
    rec_size: int
    mundane_size: int


def _validate_mundane_grid(name: str, grid: Sequence[str]) -> dict[str, Point]:
    """Validate a square mundane grid per problem.txt and locate its 4 doors.

    Every mundane room is a square grid of '#' and '.' with a single non-corner
    '.' opening on each of its four outer walls.

    Args:
        name: Single-character room name for error messages.
        grid: Sequence of mundane maze rows.

    Returns:
        Mapping from side ('N', 'S', 'W', 'E') to its (row, col) door cell.

    Raises:
        ValueError: If grid is not square, smaller than 3x3, contains invalid
            characters, opens a corner, or does not have exactly one opening
            per outer wall.
    """
    size = len(grid)
    if size < 3:
        raise ValueError(f"Room {name!r} mundane grid must be at least 3x3, got {size}")
    for row in grid:
        if len(row) != size:
            raise ValueError(f"Room {name!r} mundane grid is not square")
        if any(ch not in "#." for ch in row):
            raise ValueError(f"Room {name!r} mundane grid contains invalid characters")

    corners = ((0, 0), (0, size - 1), (size - 1, 0), (size - 1, size - 1))
    for r, c in corners:
        if grid[r][c] != "#":
            raise ValueError(
                f"Room {name!r} mundane grid has an opening at corner {(r, c)}"
            )

    walls: dict[str, list[Point]] = {
        "N": [(0, c) for c in range(size) if grid[0][c] == "."],
        "S": [(size - 1, c) for c in range(size) if grid[size - 1][c] == "."],
        "W": [(r, 0) for r in range(size) if grid[r][0] == "."],
        "E": [(r, size - 1) for r in range(size) if grid[r][size - 1] == "."],
    }
    doors: dict[str, Point] = {}
    for side, cells in walls.items():
        if len(cells) != 1:
            raise ValueError(
                f"Room {name!r} wall {side} must have exactly 1 opening, "
                f"found {len(cells)}"
            )
        doors[side] = cells[0]
    return doors


def parse_schematic(text: str) -> Schematic:
    """Parse and strictly validate a Day 12 workshop schematic.

    Args:
        text: Raw puzzle input text containing room definitions.

    Returns:
        Validated Schematic mapping room names to recursive and mundane grids.

    Raises:
        ValueError: If the schematic is empty, malformed, lacks room 'T', uses
            inconsistent grid dimensions, references undefined rooms, or
            violates the mundane outer-wall doorway rule.
    """
    stripped = text.strip()
    if not stripped:
        raise ValueError("Day 12 schematic must not be empty")

    raw_blocks = [
        [line.strip() for line in chunk.splitlines() if line.strip()]
        for chunk in re.split(r"\n\s*\n", stripped)
        if chunk.strip()
    ]
    if not raw_blocks or len(raw_blocks) % 3 != 0:
        raise ValueError(
            "Day 12 schematic must consist of (header, recursive, mundane) "
            "block triplets"
        )

    rooms: dict[str, RoomSpec] = {}
    rec_size: int | None = None
    mundane_size: int | None = None

    for idx in range(0, len(raw_blocks), 3):
        header_block = raw_blocks[idx]
        rec_block = raw_blocks[idx + 1]
        mundane_block = raw_blocks[idx + 2]

        if len(header_block) != 1:
            raise ValueError(f"Malformed room header block: {header_block!r}")
        match = _HEADER_RE.fullmatch(header_block[0])
        if match is None:
            raise ValueError(f"Malformed room header: {header_block[0]!r}")
        name = match.group(1)
        if name in rooms:
            raise ValueError(f"Duplicate definition for room {name!r}")

        r_size = len(rec_block)
        if r_size == 0 or any(len(row) != r_size for row in rec_block):
            raise ValueError(
                f"Room {name!r} recursive diagram must be a non-empty square"
            )
        if rec_size is None:
            rec_size = r_size
        elif r_size != rec_size:
            raise ValueError(
                f"Room {name!r} recursive size {r_size} differs from {rec_size}"
            )

        _validate_mundane_grid(name, mundane_block)
        m_size = len(mundane_block)
        if mundane_size is None:
            mundane_size = m_size
        elif m_size != mundane_size:
            raise ValueError(
                f"Room {name!r} mundane size {m_size} differs from {mundane_size}"
            )

        rooms[name] = RoomSpec(
            name=name,
            recursive=tuple(rec_block),
            mundane=tuple(mundane_block),
        )

    if "T" not in rooms:
        raise ValueError('Schematic must define starting room "T"')
    for room in rooms.values():
        for row in room.recursive:
            for ch in row:
                if ch not in rooms:
                    raise ValueError(
                        f"Room {room.name!r} references undefined room {ch!r}"
                    )

    assert rec_size is not None and mundane_size is not None
    return Schematic(rooms=rooms, rec_size=rec_size, mundane_size=mundane_size)


def _reachable_rooms(schematic: Schematic, start: str = "T") -> set[str]:
    """Return all room names transitively referenced from start."""
    seen: set[str] = {start}
    queue: deque[str] = deque([start])
    while queue:
        name = queue.popleft()
        for row in schematic.rooms[name].recursive:
            for ch in row:
                if ch not in seen:
                    seen.add(ch)
                    queue.append(ch)
    return seen


def _mundane_port_edges(room: RoomSpec) -> list[PortEdge]:
    """Compute exact boundary-midpoint shortest paths inside a mundane room.

    Uses doubled coordinates [0, 2*M] x [0, 2*M] so adjacent rooms meet at the
    exact shared edge midpoint if and only if their door offsets match. Each
    returned edge weight equals the number of floor cells traversed (grid BFS
    steps + 1).

    Args:
        room: Validated RoomSpec whose mundane grid is analyzed.

    Returns:
        List of (p1, p2, cell_count) edges between distinct reachable outer
        door midpoints with p1 < p2.
    """
    grid = room.mundane
    size = len(grid)
    doors = _validate_mundane_grid(room.name, grid)
    midpoints: dict[str, Point] = {
        "N": (0, 2 * doors["N"][1] + 1),
        "S": (2 * size, 2 * doors["S"][1] + 1),
        "W": (2 * doors["W"][0] + 1, 0),
        "E": (2 * doors["E"][0] + 1, 2 * size),
    }

    edges: list[PortEdge] = []
    sides = ("N", "S", "W", "E")
    for s_idx, start_side in enumerate(sides):
        start_cell = doors[start_side]
        start_pt = midpoints[start_side]
        dist: dict[Point, int] = {start_cell: 0}
        queue: deque[Point] = deque([start_cell])
        while queue:
            r, c = queue.popleft()
            next_d = dist[(r, c)] + 1
            for dr, dc in _CARDINAL_DELTAS:
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < size
                    and 0 <= nc < size
                    and grid[nr][nc] == "."
                    and (nr, nc) not in dist
                ):
                    dist[(nr, nc)] = next_d
                    queue.append((nr, nc))

        for end_side in sides[s_idx + 1 :]:
            end_cell = doors[end_side]
            if end_cell in dist:
                end_pt = midpoints[end_side]
                a, b = (start_pt, end_pt) if start_pt < end_pt else (end_pt, start_pt)
                edges.append((a, b, dist[end_cell] + 1))
    return edges


def _build_block_graph(
    rec_grid: tuple[str, ...],
    sub_ports: dict[str, list[PortEdge]],
    block_scale: int,
) -> dict[Point, list[tuple[Point, int]]]:
    """Assemble the undirected boundary-port graph for one recursive block.

    Args:
        rec_grid: Square R x R grid of sub-room names.
        sub_ports: Boundary-port edge lists for each sub-room at block_scale.
        block_scale: Doubled side length of each sub-room block.

    Returns:
        Adjacency list mapping doubled-coordinate port points to (neighbor,
        cell_count) pairs.
    """
    graph: dict[Point, list[tuple[Point, int]]] = defaultdict(list)
    for r, row in enumerate(rec_grid):
        y = r * block_scale
        for c, ch in enumerate(row):
            x = c * block_scale
            for (r1, c1), (r2, c2), cost in sub_ports[ch]:
                a = (y + r1, x + c1)
                b = (y + r2, x + c2)
                graph[a].append((b, cost))
                graph[b].append((a, cost))
    return graph


def _compose_block(
    rec_grid: tuple[str, ...],
    sub_ports: dict[str, list[PortEdge]],
    block_scale: int,
) -> list[PortEdge]:
    """Reduce a recursive block to exact shortest paths between outer ports.

    Eliminates all interior port vertices via Dijkstra from each outer boundary
    port. Dead-end boundary ports with no path to any other outer boundary port
    emit no edges and are automatically pruned.

    Args:
        rec_grid: Square R x R grid of sub-room names.
        sub_ports: Boundary-port edge lists for each sub-room at block_scale.
        block_scale: Doubled side length of each sub-room block.

    Returns:
        List of (p1, p2, cell_count) edges between distinct mutually reachable
        outer boundary ports with p1 < p2.
    """
    graph = _build_block_graph(rec_grid, sub_ports, block_scale)
    width = block_scale * len(rec_grid)
    boundary = {pt for pt in graph if pt[0] in (0, width) or pt[1] in (0, width)}

    edges: list[PortEdge] = []
    for start in sorted(boundary):
        dist: dict[Point, int] = {start: 0}
        heap: list[tuple[int, Point]] = [(0, start)]
        while heap:
            cur_d, pt = heapq.heappop(heap)
            if cur_d > dist[pt]:
                continue
            if pt in boundary and start < pt:
                edges.append((start, pt, cur_d))
            for nb, weight in graph[pt]:
                nd = cur_d + weight
                if nb not in dist or nd < dist[nb]:
                    dist[nb] = nd
                    heapq.heappush(heap, (nd, nb))
    return edges


def solve_for_expansions(text: str, expansions: int) -> int:
    """Compute exact fewest steps from leftmost to rightmost column of room T.

    Starts with a recursive deployment of room T, applies ``expansions``
    recursive expansions, and deploys every resulting room in mundane mode.
    Makes no assumptions about room sizes, door centering, or uniform door
    offsets across room types. Runtime depends on the number of connected
    outer boundary ports per level, which can grow as R^k per side for dense
    open templates.

    Args:
        text: Raw Day 12 puzzle schematic text.
        expansions: Non-negative count of recursive expansions before mundane
            deployment (0 gives an R*M x R*M map; 8 is the Part 1 target).

    Returns:
        Exact minimum number of orthogonal steps from any empty space in the
        leftmost column to any empty space in the rightmost column.

    Raises:
        ValueError: If expansions is negative, text is invalid, or no crossing
            from leftmost to rightmost column exists.
    """
    if expansions < 0:
        raise ValueError(f"expansions must be non-negative, got {expansions}")
    schematic = parse_schematic(text)
    active = _reachable_rooms(schematic, "T")

    ports: dict[str, list[PortEdge]] = {
        name: _mundane_port_edges(schematic.rooms[name]) for name in active
    }
    block_scale = 2 * schematic.mundane_size

    for _ in range(expansions):
        ports = {
            name: _compose_block(schematic.rooms[name].recursive, ports, block_scale)
            for name in active
        }
        block_scale *= schematic.rec_size

    # Final level: multi-source Dijkstra from all West boundary ports to any
    # East boundary port of room "T".
    root_graph = _build_block_graph(schematic.rooms["T"].recursive, ports, block_scale)
    final_width = block_scale * schematic.rec_size
    dist: dict[Point, int] = {}
    heap: list[tuple[int, Point]] = []
    for pt in root_graph:
        if pt[1] == 0:
            dist[pt] = 0
            heapq.heappush(heap, (0, pt))

    while heap:
        cur_d, pt = heapq.heappop(heap)
        if cur_d > dist[pt]:
            continue
        if pt[1] == final_width:
            # Subtract 1 to convert visited cell count to step count.
            return cur_d - 1
        for nb, weight in root_graph[pt]:
            nd = cur_d + weight
            if nb not in dist or nd < dist[nb]:
                dist[nb] = nd
                heapq.heappush(heap, (nd, nb))

    raise ValueError("No path exists from leftmost column to rightmost column")


def oracle_part_one(text: str) -> int:
    """Solve Day 12 Part 1: shortest crossing after 8 recursive expansions.

    Args:
        text: Raw Day 12 puzzle schematic text.

    Returns:
        Minimum steps from any leftmost-column empty space to any
        rightmost-column empty space after 8 recursive expansions.

    Raises:
        ValueError: If text is malformed or no valid crossing exists.
    """
    return solve_for_expansions(text, DEFAULT_EXPANSIONS)


def oracle_part_two(text: str) -> None:
    """Day 12 has no Part 2 puzzle; always returns None."""
    del text


# ---------------------------------------------------------------------------
# Deterministic schematic construction helpers for Tier 1 and Tier 2 cases.
# ---------------------------------------------------------------------------

# Acyclic 5x5 tree templates with centered outer ports and non-trivial detours.
# Every '.' cell connects all 4 doors without forming any cycle.
_ACYCLIC_5X5_TREES: tuple[tuple[str, ...], ...] = (
    (
        "##.##",
        "#...#",
        "..#..",
        "#..##",
        "##.##",
    ),
    (
        "##.##",
        "#...#",
        "..#..",
        "##..#",
        "##.##",
    ),
    (
        "##.##",
        "#..##",
        "..#..",
        "#...#",
        "##.##",
    ),
    (
        "##.##",
        "##..#",
        "..#..",
        "#...#",
        "##.##",
    ),
)


def _format_schematic(
    rooms: Sequence[tuple[str, Sequence[str], Sequence[str]]],
) -> str:
    """Serialize room (name, recursive_grid, mundane_grid) tuples to text."""
    blocks: list[str] = []
    for name, rec_grid, mundane_grid in rooms:
        rec_text = "\n".join(rec_grid)
        mundane_text = "\n".join(mundane_grid)
        blocks.append(f'Room "{name}":\n\n{rec_text}\n\n{mundane_text}')
    return "\n\n".join(blocks) + "\n"


def _make_blocker_mundane(
    size: int,
    doors: tuple[int, int, int, int],
) -> tuple[str, ...]:
    """Build an M x M mundane room where all 4 outer doors are dead ends.

    Args:
        size: Side length M >= 3.
        doors: Tuple (c_N, c_S, r_W, r_E) of non-corner opening indices.

    Returns:
        Tuple of M grid rows with all interior cells walled off.
    """
    c_n, c_s, r_w, r_e = doors
    grid = [["#"] * size for _ in range(size)]
    grid[0][c_n] = "."
    grid[size - 1][c_s] = "."
    grid[r_w][0] = "."
    grid[r_e][size - 1] = "."
    return tuple("".join(row) for row in grid)


def _carve_corridor(
    grid: list[list[str]],
    start: Point,
    end: Point,
    *,
    horizontal_first: bool = True,
) -> None:
    """Open an L-shaped Manhattan corridor between two interior cells."""
    r, c = start
    tr, tc = end
    grid[r][c] = "."
    if horizontal_first:
        step_c = 1 if tc >= c else -1
        while c != tc:
            c += step_c
            grid[r][c] = "."
        step_r = 1 if tr >= r else -1
        while r != tr:
            r += step_r
            grid[r][c] = "."
    else:
        step_r = 1 if tr >= r else -1
        while r != tr:
            r += step_r
            grid[r][c] = "."
        step_c = 1 if tc >= c else -1
        while c != tc:
            c += step_c
            grid[r][c] = "."


def _make_connected_mundane(
    size: int,
    doors: tuple[int, int, int, int],
    *,
    hub: Point | None = None,
    sides: str = "NSWE",
    detour_row: int | None = None,
) -> tuple[str, ...]:
    """Build a valid M x M mundane room connecting the chosen outer doors.

    Args:
        size: Side length M >= 3.
        doors: Tuple (c_N, c_S, r_W, r_E) of non-corner opening indices.
        hub: Interior hub cell (1 <= r, c <= M - 2); defaults to (M//2, M//2).
        sides: Subset of 'NSWE' whose doors connect to hub.
        detour_row: Optional interior row used to lengthen horizontal paths.

    Returns:
        Tuple of M mundane grid rows obeying line 11 of problem.txt.
    """
    c_n, c_s, r_w, r_e = doors
    grid = [["#"] * size for _ in range(size)]
    grid[0][c_n] = "."
    grid[size - 1][c_s] = "."
    grid[r_w][0] = "."
    grid[r_e][size - 1] = "."

    inner: dict[str, Point] = {
        "N": (1, c_n),
        "S": (size - 2, c_s),
        "W": (r_w, 1),
        "E": (r_e, size - 2),
    }
    target_hub = (size // 2, size // 2) if hub is None else hub
    if detour_row is not None and "W" in sides and "E" in sides:
        _carve_corridor(grid, inner["W"], (detour_row, 1), horizontal_first=False)
        _carve_corridor(
            grid,
            (detour_row, 1),
            (detour_row, size - 2),
            horizontal_first=True,
        )
        _carve_corridor(
            grid, (detour_row, size - 2), inner["E"], horizontal_first=False
        )
        for side in sides:
            if side not in ("W", "E"):
                _carve_corridor(
                    grid,
                    inner[side],
                    (detour_row, inner[side][1]),
                    horizontal_first=False,
                )
    else:
        for side in sides:
            _carve_corridor(grid, inner[side], target_hub)

    return tuple("".join(row) for row in grid)


def _random_spanning_tree_maze(size: int, rng: random.Random) -> tuple[str, ...]:
    """Generate a centered acyclic odd-lattice maze for size % 4 == 3.

    Mirrors input.txt's maze construction (19x19 = 2*9 + 1, 7x7 = 2*3 + 1):
    carves a random spanning tree on odd-coordinate cells so all 4 centered
    doorways connect via unique acyclic paths, avoiding the trivial straight
    horizontal line across the middle row.

    Args:
        size: Odd grid side length with (size // 2) odd (e.g. 7, 11, 19).
        rng: Deterministic random number generator.

    Returns:
        Tuple of ``size`` maze rows with zero cycles and all 4 centered doors
        connected.
    """
    mid = size // 2
    assert size >= 7 and size % 4 == 3
    grid = [["#"] * size for _ in range(size)]
    grid[0][mid] = "."
    grid[size - 1][mid] = "."
    grid[mid][0] = "."
    grid[mid][size - 1] = "."

    # Randomized DFS spanning tree on odd coordinates (1, 3, ..., size - 2).
    # Forbid opening the center horizontal wall (mid, mid - 1) so the W -> E
    # crossing must detour around the center rather than going straight across.
    nodes = [(r, c) for r in range(1, size, 2) for c in range(1, size, 2)]
    start = rng.choice(nodes)
    visited: set[Point] = {start}
    grid[start[0]][start[1]] = "."
    stack: list[Point] = [start]

    while stack:
        r, c = stack[-1]
        neighbors: list[Point] = []
        for dr, dc in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            nr, nc = r + dr, c + dc
            if (
                1 <= nr < size
                and 1 <= nc < size
                and (nr, nc) not in visited
                and (r + dr // 2, c + dc // 2) != (mid, mid - 1)
            ):
                neighbors.append((nr, nc))
        if not neighbors:
            stack.pop()
            continue
        nr, nc = rng.choice(neighbors)
        visited.add((nr, nc))
        grid[(r + nr) // 2][(c + nc) // 2] = "."
        grid[nr][nc] = "."
        stack.append((nr, nc))

    return tuple("".join(row) for row in grid)


def _fill_tree_template(
    mask: tuple[str, ...],
    active_names: Sequence[str],
    blocker: str,
    rng: random.Random,
) -> tuple[str, ...]:
    """Replace '.' cells in an acyclic tree mask with random active rooms."""
    rows: list[str] = []
    for row in mask:
        chars = [rng.choice(active_names) if ch == "." else blocker for ch in row]
        rows.append("".join(chars))
    return tuple(rows)


def _generate_baseline_schematic(
    seed: int,
    *,
    size: int,
    room_names: str,
) -> str:
    """Generate a deterministic input.txt-shaped centered acyclic schematic.

    Every room is a square ``size x size`` grid (5x5 or 7x7) with centered
    mundane doorways, acyclic (tree) mundane mazes, acyclic sparse recursive
    templates, non-trivial winding detours, and only the 4 center outer ports
    active at every level, mirroring ``2026/day_12/input.txt``.

    Args:
        seed: Seed for random.Random.
        size: Grid size (5 or 7) for both recursive and mundane diagrams.
        room_names: String of distinct room names starting with 'T' and ending
            with the blocker room name.

    Returns:
        Formatted Day 12 schematic text.
    """
    rng = random.Random(seed)
    mid = size // 2
    doors = (mid, mid, mid, mid)
    blocker = room_names[-1]
    active_names = list(room_names[:-1])

    mundanes: dict[str, tuple[str, ...]] = {blocker: _make_blocker_mundane(size, doors)}
    recs: dict[str, tuple[str, ...]] = {
        blocker: tuple(blocker * size for _ in range(size))
    }

    for name in active_names:
        if size == 5:
            mundanes[name] = rng.choice(_ACYCLIC_5X5_TREES)
            rec_mask = rng.choice(_ACYCLIC_5X5_TREES)
        else:
            mundanes[name] = _random_spanning_tree_maze(size, rng)
            rec_mask = _random_spanning_tree_maze(size, rng)
        recs[name] = _fill_tree_template(rec_mask, active_names, blocker, rng)

    ordered = list(room_names)
    rng.shuffle(ordered)
    return _format_schematic([(n, recs[n], mundanes[n]) for n in ordered])


def _case_off_center_mundane_only() -> str:
    """Build a 5x5 schematic with off-centre mundane doors, centered rec."""
    doors = (1, 1, 1, 1)
    m_x = _make_blocker_mundane(5, doors)
    m_a = (
        "#.###",
        "..#..",
        "#.#.#",
        "#...#",
        "#.###",
    )
    m_b = (
        "#.###",
        ".....",
        "#.###",
        "#.###",
        "#.###",
    )
    return _format_schematic(
        [
            (
                "T",
                ("XXAXX", "XABAX", "ABXBA", "XAAXX", "XXAXX"),
                m_a,
            ),
            (
                "A",
                ("XXAXX", "XABAX", "ABXBA", "XXAAX", "XXAXX"),
                m_a,
            ),
            (
                "B",
                ("XXBXX", "XAAXX", "BTTTB", "XXAAX", "XXBXX"),
                m_b,
            ),
            (
                "X",
                ("XXXXX",) * 5,
                m_x,
            ),
        ]
    )


def _case_off_center_aligned_5x5() -> str:
    """Build a 5x5 schematic with index-1 doors in both mundane and rec."""
    doors = (1, 1, 1, 1)
    m_x = _make_blocker_mundane(5, doors)
    m_a = (
        "#.###",
        "..#..",
        "#.#.#",
        "#...#",
        "#.###",
    )
    m_b = (
        "#.###",
        ".....",
        "#.###",
        "#.###",
        "#.###",
    )
    return _format_schematic(
        [
            (
                "T",
                ("XAXXX", "ABXBA", "XAXAX", "XAAAX", "XAXXX"),
                m_a,
            ),
            (
                "A",
                ("XBXXX", "BTTTB", "XBXBX", "XAAAX", "XBXXX"),
                m_a,
            ),
            (
                "B",
                ("XAXXX", "AABAA", "XAXXX", "XAXXX", "XAXXX"),
                m_b,
            ),
            (
                "X",
                ("XXXXX",) * 5,
                m_x,
            ),
        ]
    )


def _case_off_center_aligned_7x7() -> str:
    """Build a 7x7 schematic with index-5 doors in both mundane and rec."""
    doors = (5, 5, 5, 5)
    m_x = _make_blocker_mundane(7, doors)
    m_a = _make_connected_mundane(7, doors, sides="NSWE", detour_row=1)
    m_b = _make_connected_mundane(7, doors, hub=(5, 5), sides="NSWE")
    return _format_schematic(
        [
            (
                "T",
                (
                    "XXXXXAX",
                    "XAAAAAX",
                    "XAXBXAX",
                    "XAXAXAX",
                    "XABABAX",
                    "ABABXBA",
                    "XXXXXAX",
                ),
                m_a,
            ),
            (
                "A",
                (
                    "XXXXXBX",
                    "XBBBBBX",
                    "XBTTTBX",
                    "XBXBXBX",
                    "XBAABAX",
                    "BTTABAB",
                    "XXXXXBX",
                ),
                m_a,
            ),
            (
                "B",
                (
                    "XXXXXAX",
                    "XAAAAAX",
                    "XABABAX",
                    "XAAXAAX",
                    "XABABAX",
                    "AABBBAA",
                    "XXXXXAX",
                ),
                m_b,
            ),
            (
                "X",
                ("XXXXXXX",) * 7,
                m_x,
            ),
        ]
    )


def _case_door_wall_asymmetry() -> str:
    """Build a 5x5 schematic with N/S at col 1 and W/E at row 3."""
    doors = (1, 1, 3, 3)
    m_x = _make_blocker_mundane(5, doors)
    m_a = (
        "#.###",
        "#...#",
        "#.#.#",
        "..#..",
        "#.###",
    )
    m_b = (
        "#.###",
        "#.###",
        "#.###",
        ".....",
        "#.###",
    )
    return _format_schematic(
        [
            (
                "T",
                ("XAXXX", "XABAX", "XAXAX", "ABXBA", "XAXXX"),
                m_a,
            ),
            (
                "A",
                ("XBXXX", "XAAAX", "XBTAX", "BTTTB", "XBXXX"),
                m_a,
            ),
            (
                "B",
                ("XAXXX", "XABXX", "XABAX", "AABAA", "XAXXX"),
                m_b,
            ),
            (
                "X",
                ("XXXXX",) * 5,
                m_x,
            ),
        ]
    )


def _case_mismatched_door_offsets() -> str:
    """Build a 5x5 schematic where A (W/E row 1) and B (W/E row 3) mismatch.

    In room T's middle row 'AABAA', adjacent A and B blocks cannot connect
    horizontally because their E/W doorways sit at different rows. Their N/S
    doorways both sit at col 2, so valid crossings must detour vertically
    through aligned A-A (row 1) or aligned B-B (row 3) corridors.
    """
    m_a = (
        "##.##",
        ".....",
        "##.##",
        "##.##",
        "##.##",
    )
    m_b = (
        "##.##",
        "##.##",
        "##.##",
        ".....",
        "##.##",
    )
    m_t = (
        "##.##",
        "..#..",
        "#.#.#",
        "#...#",
        "##.##",
    )
    m_x = _make_blocker_mundane(5, (2, 2, 1, 1))
    return _format_schematic(
        [
            (
                "T",
                ("XXAXX", "XATAX", "AABAA", "XBBBX", "XXBXX"),
                m_t,
            ),
            (
                "A",
                ("XXAXX", "XAAAX", "AAAAA", "XAAAX", "XXAXX"),
                m_a,
            ),
            (
                "B",
                ("XXBXX", "XBBBX", "BBBBB", "XBBBX", "XXBXX"),
                m_b,
            ),
            (
                "X",
                ("XXXXX",) * 5,
                m_x,
            ),
        ]
    )


def _case_size_3x3() -> str:
    """Build a minimal 3x3 recursive and 3x3 mundane schematic."""
    m_open = ("#.#", "...", "#.#")
    m_block = ("#.#", ".#.", "#.#")
    return _format_schematic(
        [
            ("T", ("XAX", "TTA", "XAX"), m_open),
            ("A", ("XAX", "AAA", "XAX"), m_open),
            ("X", ("XXX", "XXX", "XXX"), m_block),
        ]
    )


def _case_size_4x4_even() -> str:
    """Build an even-sized 4x4 schematic with a forced detour via row 2.

    Every room uses index-1 doors on all four walls. Room L connects only
    N-W-S (East dead) and Room R connects only S-E (North/West dead), so
    T's row 1 ('ALRA') cannot cross horizontally and must detour down through
    row 2 ('XAAX'), giving a non-trivial shortest path strictly exceeding
    4**10 - 1.
    """
    doors = (1, 1, 1, 1)
    m_x = _make_blocker_mundane(4, doors)
    m_a = (
        "#.##",
        "....",
        "#.##",
        "#.##",
    )
    m_l = (
        "#.##",
        "..#.",
        "#.##",
        "#.##",
    )
    m_r = (
        "#.##",
        ".#..",
        "#..#",
        "#.##",
    )
    return _format_schematic(
        [
            ("T", ("XAXX", "ALRA", "XAAX", "XAXX"), m_a),
            ("A", ("XAXX", "ALRA", "XTTX", "XAXX"), m_a),
            ("L", ("XAXX", "AAXX", "XAXX", "XAXX"), m_l),
            ("R", ("XXXX", "XXAA", "XAAX", "XAXX"), m_r),
            ("X", ("XXXX",) * 4, m_x),
        ]
    )


def _case_size_7x7() -> str:
    """Build a 7x7 centered acyclic schematic distinct from 5x5 and 19x19."""
    return _generate_baseline_schematic(20261207, size=7, room_names="Tabc9X")


def _case_rec_3_mundane_5() -> str:
    """Build a schematic with 3x3 recursive templates and 5x5 mundane mazes."""
    m_x = _make_blocker_mundane(5, (2, 2, 2, 2))
    m_t = _ACYCLIC_5X5_TREES[0]
    m_a = _ACYCLIC_5X5_TREES[1]
    m_b = _ACYCLIC_5X5_TREES[2]
    return _format_schematic(
        [
            ("T", ("XAX", "TAT", "XBX"), m_t),
            ("A", ("XBX", "ATA", "XAX"), m_a),
            ("B", ("XAX", "BAB", "XBX"), m_b),
            ("X", ("XXX", "XXX", "XXX"), m_x),
        ]
    )


def _case_rec_5_mundane_3() -> str:
    """Build a schematic with 5x5 recursive templates and 3x3 mundane mazes."""
    m_open = ("#.#", "...", "#.#")
    m_block = ("#.#", ".#.", "#.#")
    return _format_schematic(
        [
            ("T", ("XXAXX", "XATAX", "AAXAA", "XAAXX", "XXAXX"), m_open),
            ("A", ("XXAXX", "XAAAX", "AAXAA", "XXAAX", "XXAXX"), m_open),
            ("X", ("XXXXX",) * 5, m_block),
        ]
    )


def _case_rec_1_mundane_5() -> str:
    """Build a degenerate 1x1 single-room-type rec and 5x5 mundane case."""
    m_t = (
        "##.##",
        "#...#",
        "..#..",
        "###.#",
        "##.##",
    )
    return _format_schematic([("T", ("T",), m_t)])


def _case_unreachable_dead_rooms() -> str:
    """Build a 5x5 schematic with extra unreferenced dead-end room types."""
    m_x = _make_blocker_mundane(5, (2, 2, 2, 2))
    m_t = _ACYCLIC_5X5_TREES[0]
    m_a = _ACYCLIC_5X5_TREES[3]
    m_q = (
        "##.##",
        "##.##",
        ".#.#.",
        "##.##",
        "##.##",
    )
    return _format_schematic(
        [
            ("Z", ("ZZZZZ", "ZQZQZ", "ZZZZZ", "ZQZQZ", "ZZZZZ"), m_x),
            ("T", ("XXAXX", "XATAX", "AAXAA", "XAAXX", "XXAXX"), m_t),
            ("Q", ("ZZQZZ", "ZZQZZ", "ZZQZZ", "ZZQZZ", "ZZQZZ"), m_q),
            ("A", ("XXAXX", "XAAAX", "AAXAA", "XXTAX", "XXAXX"), m_a),
            ("X", ("XXXXX",) * 5, m_x),
        ]
    )


def _case_case_sensitive_names() -> str:
    """Build a 5x5 schematic where case-folding T/t or A/a breaks the map."""
    m_block = _make_blocker_mundane(5, (2, 2, 2, 2))
    m_fast = (
        "##.##",
        "##.##",
        ".....",
        "##.##",
        "##.##",
    )
    m_slow = _ACYCLIC_5X5_TREES[0]
    m_corner = (
        "##.##",
        "##..#",
        "..#..",
        "#..##",
        "##.##",
    )
    return _format_schematic(
        [
            ("T", ("00A00", "0At90", "AAaAA", "0tt00", "00t00"), m_slow),
            ("t", ("00t00", "0tAT0", "ttatt", "00tA0", "00t00"), m_fast),
            ("A", ("00A00", "0AA90", "AAaAA", "0At00", "00A00"), m_slow),
            ("a", ("00000",) * 5, m_block),
            ("9", ("00A00", "0At90", "AAaAA", "0tAA0", "00A00"), m_corner),
            ("0", ("00000",) * 5, m_block),
        ]
    )


def _case_detour_north_south() -> str:
    """Build a 5x5 schematic forcing a vertical detour whose winner flips.

    At 0 expansions, the North detour via A is shorter (A's mundane room is
    4 steps vs C's 6 steps). At 1+ expansions, C's straight cross recursive
    layout beats A's winding recursive layout so the South detour via C wins.
    """
    m_x = _make_blocker_mundane(5, (2, 2, 2, 2))
    m_fast = (
        "##.##",
        "##.##",
        ".....",
        "##.##",
        "##.##",
    )
    m_slow = (
        "##.##",
        "#...#",
        "..#..",
        "#...#",
        "##.##",
    )
    m_long_c = _ACYCLIC_5X5_TREES[0]
    return _format_schematic(
        [
            ("T", ("XXAXX", "XAAAX", "BBXBB", "XCCCX", "XXCXX"), m_slow),
            ("B", ("XXBXX", "XXBXX", "BBBBB", "XXBXX", "XXBXX"), m_fast),
            ("A", ("XXAXX", "XAAAX", "AAXAA", "XAAXX", "XXAXX"), m_fast),
            ("C", ("XXCXX", "XXCXX", "CCCCC", "XXCXX", "XXCXX"), m_long_c),
            ("X", ("XXXXX",) * 5, m_x),
        ]
    )


def _case_cyclic_mazes() -> str:
    """Build a 5x5 centered schematic with cycles in mundane and rec grids.

    Unlike input.txt (whose mundane rooms are all acyclic trees), every active
    room here contains internal loops and competing routes so solvers that
    assume unique-route trees or DFS without cycle handling fail.
    """
    m_x = _make_blocker_mundane(5, (2, 2, 2, 2))
    m_ring = (
        "##.##",
        "#...#",
        "..#..",
        "#...#",
        "##.##",
    )
    m_open = (
        "##.##",
        "#...#",
        ".....",
        "#...#",
        "##.##",
    )
    return _format_schematic(
        [
            ("T", ("XXAXX", "XAAAX", "AAXAA", "XABAX", "XXAXX"), m_ring),
            ("A", ("XXAXX", "XABAX", "ABTBA", "XABAX", "XXAXX"), m_open),
            ("B", ("XXBXX", "XAAAX", "BAXAB", "XAAAX", "XXBXX"), m_ring),
            ("X", ("XXXXX",) * 5, m_x),
        ]
    )


def _case_non_center_root_crossing() -> str:
    """Build a 5x5 centered schematic whose optimal root crossing is off-row.

    Sub-rooms A, B, X never reference T and all preserve the 4-center-port
    invariant at levels 1..8. Root T exposes both a winding center-row path
    through slow B blocks and a strictly shorter row-1 path through fast A
    blocks, testing line 105 ('any empty space in the leftmost column to any
    empty space in the rightmost column').
    """
    m_x = _make_blocker_mundane(5, (2, 2, 2, 2))
    m_fast = (
        "##.##",
        "##.##",
        ".....",
        "##.##",
        "##.##",
    )
    m_slow = _ACYCLIC_5X5_TREES[0]
    return _format_schematic(
        [
            ("T", ("XXXXX", "AAAAA", "BBXBB", "XBBBX", "XXXXX"), m_slow),
            ("A", ("XXAXX", "XXXXX", "AAAAA", "XXXXX", "XXAXX"), m_fast),
            ("B", ("XXBXX", "XBBBX", "BBXBB", "XBBXX", "XXBXX"), m_slow),
            ("X", ("XXXXX",) * 5, m_x),
        ]
    )


def _make_case(
    *,
    case_id: str,
    tier: Tier,
    category: str,
    text: str,
    description: str,
    expected: str | None = None,
) -> TestCase:
    """Build one Part 1 TestCase, deriving expected from oracle if omitted."""
    if expected is None:
        expected = normalize_answer(oracle_part_one(text))
    return TestCase(
        case_id=case_id,
        tier=tier,
        category=category,
        part=1,
        text=text,
        expected=expected,
        description=description,
    )


def build_cases() -> list[TestCase]:
    """Build deterministic Tier 1 and Tier 2 generality test cases for Day 12.

    Day 12 has no Part 2 puzzle, so all cases target Part 1.

    Returns:
        Ordered list of TestCase objects covering the problem.txt worked
        example, seeded input-shaped baselines, and valid-spec stress cases.
    """
    cases: list[TestCase] = [
        # Tier 1: Worked example verbatim from 2026/day_12/problem.txt.
        _make_case(
            case_id="t1_worked_example",
            tier="tier1",
            category="worked_example",
            text=_EX_WORKED,
            description="Worked example from problem.txt (5x5, 4 rooms)",
            expected="19472200",
        ),
        # Tier 1: Seeded input-shaped centered acyclic odd-grid baselines.
        _make_case(
            case_id="t1_baseline_s1",
            tier="tier1",
            category="baseline_input_shape",
            text=_generate_baseline_schematic(20261201, size=5, room_names="TabcdX"),
            description=(
                "Seeded 5x5 centered acyclic schematic (6 rooms, seed 20261201)"
            ),
        ),
        _make_case(
            case_id="t1_baseline_s2",
            tier="tier1",
            category="baseline_input_shape",
            text=_generate_baseline_schematic(20261202, size=5, room_names="TabcdefX"),
            description=(
                "Seeded 5x5 centered acyclic schematic (8 rooms, seed 20261202)"
            ),
        ),
        _make_case(
            case_id="t1_baseline_s3",
            tier="tier1",
            category="baseline_input_shape",
            text=_generate_baseline_schematic(20261203, size=7, room_names="TabcdeX"),
            description=(
                "Seeded 7x7 centered acyclic schematic (7 rooms, seed 20261203)"
            ),
        ),
        # Tier 2: Off-centre aligned doorways (mundane only, 5x5, 7x7).
        _make_case(
            case_id="t2_off_center_mundane_only",
            tier="tier2",
            category="off_center_aligned_doors",
            text=_case_off_center_mundane_only(),
            description=(
                "5x5 schematic with index-1 mundane doors and centered recursive ports"
            ),
        ),
        _make_case(
            case_id="t2_off_center_aligned_5x5",
            tier="tier2",
            category="off_center_aligned_doors",
            text=_case_off_center_aligned_5x5(),
            description=(
                "5x5 schematic with index-1 doors in both mundane and recursive grids"
            ),
        ),
        _make_case(
            case_id="t2_off_center_aligned_7x7",
            tier="tier2",
            category="off_center_aligned_doors",
            text=_case_off_center_aligned_7x7(),
            description=(
                "7x7 schematic with index-5 doors in both mundane and recursive grids"
            ),
        ),
        # Tier 2: Asymmetric door wall offsets (N/S col != W/E row).
        _make_case(
            case_id="t2_door_wall_asymmetry",
            tier="tier2",
            category="door_wall_asymmetry",
            text=_case_door_wall_asymmetry(),
            description="5x5 schematic with N/S at col 1 and W/E at row 3",
        ),
        # Tier 2: Mismatched door offsets across adjacent room types.
        _make_case(
            case_id="t2_mismatched_door_offsets",
            tier="tier2",
            category="mismatched_door_offsets",
            text=_case_mismatched_door_offsets(),
            description=(
                "5x5 schematic where room A (W/E row 1) and room B (W/E row "
                "3) cannot connect horizontally"
            ),
        ),
        # Tier 2: Varied square room sizes (3x3, even 4x4, 7x7).
        _make_case(
            case_id="t2_size_3x3",
            tier="tier2",
            category="varied_room_sizes",
            text=_case_size_3x3(),
            description="Minimal 3x3 recursive and 3x3 mundane schematic",
        ),
        _make_case(
            case_id="t2_size_4x4_even",
            tier="tier2",
            category="varied_room_sizes",
            text=_case_size_4x4_even(),
            description=(
                "Even-sized 4x4 schematic with no center cell and forced detour"
            ),
        ),
        _make_case(
            case_id="t2_size_7x7",
            tier="tier2",
            category="varied_room_sizes",
            text=_case_size_7x7(),
            description=("Centered acyclic 7x7 schematic distinct from 5x5 and 19x19"),
        ),
        # Tier 2: Mismatched recursive vs mundane grid sizes.
        _make_case(
            case_id="t2_rec_3_mundane_5",
            tier="tier2",
            category="mismatched_rec_and_mundane_sizes",
            text=_case_rec_3_mundane_5(),
            description="3x3 recursive templates with 5x5 mundane mazes",
        ),
        _make_case(
            case_id="t2_rec_5_mundane_3",
            tier="tier2",
            category="mismatched_rec_and_mundane_sizes",
            text=_case_rec_5_mundane_3(),
            description="5x5 recursive templates with 3x3 mundane mazes",
        ),
        _make_case(
            case_id="t2_rec_1_mundane_5",
            tier="tier2",
            category="mismatched_rec_and_mundane_sizes",
            text=_case_rec_1_mundane_5(),
            description=(
                "Degenerate 1x1 single-room-type recursive template paired "
                "with a 5x5 mundane maze"
            ),
        ),
        # Tier 2: Extra unreferenced and dead-end room types.
        _make_case(
            case_id="t2_unreachable_dead_rooms",
            tier="tier2",
            category="unreachable_dead_room_types",
            text=_case_unreachable_dead_rooms(),
            description=(
                "Schematic containing unreferenced dead-end and partial-link "
                "room definitions"
            ),
        ),
        # Tier 2: Case-sensitive and digit room names.
        _make_case(
            case_id="t2_case_sensitive_names",
            tier="tier2",
            category="case_sensitive_and_symbol_names",
            text=_case_case_sensitive_names(),
            description=("Case-sensitive room pairs (T/t, A/a) and digits (0, 9)"),
        ),
        # Tier 2: Mandatory vertical detour via North/South.
        _make_case(
            case_id="t2_detour_north_south",
            tier="tier2",
            category="detour_via_north_south",
            text=_case_detour_north_south(),
            description=(
                "Blocked center row forcing vertical detour whose cheaper "
                "branch flips between level 0 and level 1+"
            ),
        ),
        # Tier 2: Cyclic mundane mazes and multi-route recursive templates.
        _make_case(
            case_id="t2_cyclic_mazes",
            tier="tier2",
            category="cyclic_mazes_and_multiple_routes",
            text=_case_cyclic_mazes(),
            description=(
                "5x5 centered schematic with internal loops and competing routes"
            ),
        ),
        # Tier 2: Shorter non-center crossing at root T.
        _make_case(
            case_id="t2_non_center_root_crossing",
            tier="tier2",
            category="non_center_root_crossing",
            text=_case_non_center_root_crossing(),
            description=(
                "Centered sub-rooms with a shorter off-centre West-to-East "
                "crossing in root T"
            ),
        ),
    ]
    return cases


def get_spec() -> DayAuditSpec:
    """Return the DayAuditSpec for Advent of Code 2026 Day 12."""
    return DayAuditSpec(
        day=12,
        title="Unfathomable Workshop",
        oracle_part_one=oracle_part_one,
        oracle_part_two=oracle_part_two,
        build_cases=build_cases,
        part_two_is_none=True,
    )
