"""Solve Advent of Code 2026 Day 9: Peaceful Parlor."""

from collections import deque
from enum import IntEnum
from pathlib import Path
from typing import NamedTuple

OBSTRUCTION = "#"
DAMAGED = "."
TRACE_DEGREE = 2
COLUMN_POSITION_WEIGHT = 1000


class Direction(IntEnum):
    """Bitmask flags for cardinal trace connections on the mainboard."""

    NORTH = 1
    SOUTH = 2
    WEST = 4
    EAST = 8


class EdgeState(IntEnum):
    """Decision state of an adjacency edge between two trace tiles."""

    UNKNOWN = 0
    CONNECTED = 1
    BLOCKED = -1


TILE_TO_MASK: dict[str, int] = {
    "|": Direction.NORTH | Direction.SOUTH,
    "-": Direction.WEST | Direction.EAST,
    "F": Direction.SOUTH | Direction.EAST,
    "7": Direction.SOUTH | Direction.WEST,
    "L": Direction.NORTH | Direction.EAST,
    "J": Direction.NORTH | Direction.WEST,
}

MASK_TO_TILE: dict[int, str] = {mask: tile for tile, mask in TILE_TO_MASK.items()}

VALID_TILES: frozenset[str] = frozenset({OBSTRUCTION, DAMAGED, *TILE_TO_MASK})

BASE_PRINT_TIME: dict[str, int] = {
    "|": 2,
    "-": 3,
    "F": 5,
    "7": 7,
    "L": 11,
    "J": 13,
}


class _IncidentEdge(NamedTuple):
    """Directed view of an undirected adjacency edge from one endpoint."""

    edge_id: int
    neighbour: int
    direction: Direction


class _PathMerge(NamedTuple):
    """Undo record for merging two open trace paths during propagation."""

    end_u: int
    prev_other_u: int
    prev_len_u: int
    end_v: int
    prev_other_v: int
    prev_len_v: int


def _parse_grid(text: str) -> list[list[str]]:
    """Parse raw puzzle text into a rectangular 2D tile grid.

    Args:
        text: Raw puzzle input containing traces, obstructions, and damaged
            tiles.

    Returns:
        2D list of tile characters, or an empty list if input is blank.

    Raises:
        ValueError: If rows have inconsistent widths or contain unknown tiles.
    """
    grid = [list(line.strip()) for line in text.splitlines() if line.strip()]
    if not grid:
        return []

    width = len(grid[0])
    for row_idx, row in enumerate(grid):
        if len(row) != width:
            raise ValueError(f"Row {row_idx} has width {len(row)}, expected {width}.")
        for col_idx, tile in enumerate(row):
            if tile not in VALID_TILES:
                raise ValueError(f"Unknown tile {tile!r} at ({row_idx}, {col_idx}).")
    return grid


def _total_print_time(grid: list[list[str]]) -> int:
    """Compute total print time in microseconds across all known traces.

    Args:
        grid: Mainboard grid containing traces, obstructions, and possibly
            undetermined damaged tiles.

    Returns:
        Sum of base print time multiplied by position factor across all known
        trace tiles.
    """
    total = 0
    for row_idx, row in enumerate(grid):
        for col_idx, tile in enumerate(row):
            base = BASE_PRINT_TIME.get(tile)
            if base is not None:
                position_factor = 1 + row_idx + COLUMN_POSITION_WEIGHT * col_idx
                total += base * position_factor
    return total


class _MainboardSolver:
    """Constraint solver for deducing damaged mainboard trace tiles.

    Models non-obstruction tiles as vertices and orthogonal adjacencies between
    them as undirected edges in state UNKNOWN, CONNECTED, or BLOCKED. Every
    trace tile must reach degree 2. For Part 2, the solver also tracks
    open-path endpoints and lengths to forbid closing any cycle shorter than
    the full vertex count, falling back to backtracking search if propagation
    leaves undecided edges.
    """

    def __init__(self, grid: list[list[str]]) -> None:
        self._rows = len(grid)
        self._cols = len(grid[0]) if grid else 0
        self._coords: list[tuple[int, int]] = []
        self._edges: list[tuple[int, int]] = []
        self._adj: list[list[_IncidentEdge]] = []

        self._build_graph(grid)
        self._num_vertices = len(self._coords)

        self._edge_state = [EdgeState.UNKNOWN] * len(self._edges)
        self._connected_count = [0] * self._num_vertices
        self._unknown_count = [len(adj) for adj in self._adj]
        for vertex, count in enumerate(self._unknown_count):
            if count < TRACE_DEGREE:
                pos = self._coords[vertex]
                raise ValueError(
                    f"Trace tile at {pos} has fewer than {TRACE_DEGREE} trace "
                    "neighbours."
                )

        # Maintain opposite endpoints and vertex counts for open paths of
        # CONNECTED edges; interior (degree-2) entries remain intact for undo.
        self._other_endpoint = list(range(self._num_vertices))
        self._path_length = [1] * self._num_vertices
        self._edge_trail: list[int] = []
        self._merge_trail: list[_PathMerge] = []

    @classmethod
    def deduce_local(cls, grid: list[list[str]]) -> list[list[str]]:
        """Deduce all traces forced solely by local degree-2 constraints.

        Args:
            grid: Parsed mainboard grid.

        Returns:
            Grid with all locally deducible damaged traces filled in.

        Raises:
            ValueError: If clues are inconsistent or violate degree-2 bounds.
        """
        solver = cls(grid)
        initial_edges, initial_vertices = solver._initial_constraints(grid)
        if not solver._propagate(
            initial_edges, initial_vertices, forbid_subloops=False
        ):
            raise ValueError("Grid clues are inconsistent.")
        return solver._to_grid()

    @classmethod
    def solve_single_loop(cls, grid: list[list[str]]) -> list[list[str]]:
        """Deduce every damaged trace so all traces form one closed loop.

        Args:
            grid: Parsed mainboard grid.

        Returns:
            Completed grid where all non-obstruction tiles form a single loop.

        Raises:
            ValueError: If no single-loop solution exists for the input grid.
        """
        solver = cls(grid)
        initial_edges, initial_vertices = solver._initial_constraints(grid)
        if (
            not solver._propagate(initial_edges, initial_vertices, forbid_subloops=True)
            or not solver._search()
        ):
            raise ValueError("No single closed loop solution exists.")
        return solver._to_grid()

    def _build_graph(self, grid: list[list[str]]) -> None:
        """Index non-obstruction tiles and connect orthogonal neighbours."""
        vertex_ids = [[-1] * self._cols for _ in range(self._rows)]
        for row in range(self._rows):
            for col in range(self._cols):
                if grid[row][col] != OBSTRUCTION:
                    vertex_ids[row][col] = len(self._coords)
                    self._coords.append((row, col))

        self._adj = [[] for _ in self._coords]
        for u, (row, col) in enumerate(self._coords):
            if row + 1 < self._rows:
                south_v = vertex_ids[row + 1][col]
                if south_v != -1:
                    self._add_edge(u, south_v, Direction.SOUTH, Direction.NORTH)
            if col + 1 < self._cols:
                east_v = vertex_ids[row][col + 1]
                if east_v != -1:
                    self._add_edge(u, east_v, Direction.EAST, Direction.WEST)

    def _add_edge(
        self,
        u: int,
        v: int,
        dir_from_u: Direction,
        dir_from_v: Direction,
    ) -> None:
        edge_id = len(self._edges)
        self._edges.append((u, v))
        self._adj[u].append(_IncidentEdge(edge_id, v, dir_from_u))
        self._adj[v].append(_IncidentEdge(edge_id, u, dir_from_v))

    def _initial_constraints(
        self, grid: list[list[str]]
    ) -> tuple[list[tuple[int, EdgeState]], list[int]]:
        """Derive forced edge states from undamaged clues and corner tiles."""
        initial_edges: list[tuple[int, EdgeState]] = []
        for u, (row, col) in enumerate(self._coords):
            tile = grid[row][col]
            mask = TILE_TO_MASK.get(tile)
            if mask is None:
                continue

            matched = 0
            for incident in self._adj[u]:
                if mask & incident.direction:
                    initial_edges.append((incident.edge_id, EdgeState.CONNECTED))
                    matched += 1
                else:
                    initial_edges.append((incident.edge_id, EdgeState.BLOCKED))
            if matched != TRACE_DEGREE:
                raise ValueError(
                    f"Clue {tile!r} at {(row, col)} connects outside valid trace tiles."
                )

        # Seed vertices with only 2 available neighbours so both edges connect.
        initial_vertices = [
            u for u, count in enumerate(self._unknown_count) if count == TRACE_DEGREE
        ]
        return initial_edges, initial_vertices

    def _propagate(
        self,
        initial_edges: list[tuple[int, EdgeState]],
        initial_vertices: list[int],
        *,
        forbid_subloops: bool,
    ) -> bool:
        """Propagate forced edge assignments to a fixed point.

        Returns False on contradiction; callers must roll back via _undo when
        exploring a backtracking branch.
        """
        edge_queue: deque[tuple[int, EdgeState]] = deque(initial_edges)
        vertex_queue: deque[int] = deque(initial_vertices)

        while edge_queue or vertex_queue:
            while edge_queue:
                edge_id, target = edge_queue.popleft()
                if not self._assign_edge(
                    edge_id,
                    target,
                    edge_queue,
                    vertex_queue,
                    forbid_subloops=forbid_subloops,
                ):
                    return False

            if vertex_queue:
                self._enqueue_forced_edges(vertex_queue.popleft(), edge_queue)

        return True

    def _assign_edge(
        self,
        edge_id: int,
        target: EdgeState,
        edge_queue: deque[tuple[int, EdgeState]],
        vertex_queue: deque[int],
        *,
        forbid_subloops: bool,
    ) -> bool:
        """Apply one forced edge state and enqueue downstream deductions."""
        current = self._edge_state[edge_id]
        if current != EdgeState.UNKNOWN:
            return current == target

        u, v = self._edges[edge_id]
        if target == EdgeState.CONNECTED and (
            self._connected_count[u] == TRACE_DEGREE
            or self._connected_count[v] == TRACE_DEGREE
        ):
            return False

        self._edge_state[edge_id] = target
        self._edge_trail.append(edge_id)
        self._unknown_count[u] -= 1
        self._unknown_count[v] -= 1

        if target == EdgeState.CONNECTED:
            self._connected_count[u] += 1
            self._connected_count[v] += 1
            if forbid_subloops and not self._merge_paths(u, v, edge_queue):
                return False

        for vertex in (u, v):
            connected = self._connected_count[vertex]
            unknown = self._unknown_count[vertex]
            if connected + unknown < TRACE_DEGREE:
                return False
            if unknown > 0 and (
                connected == TRACE_DEGREE or connected + unknown == TRACE_DEGREE
            ):
                vertex_queue.append(vertex)

        return True

    def _merge_paths(
        self,
        u: int,
        v: int,
        edge_queue: deque[tuple[int, EdgeState]],
    ) -> bool:
        """Merge open paths joined by edge (u, v) and block subloop chords."""
        end_u = self._other_endpoint[u]
        end_v = self._other_endpoint[v]
        if end_u == v:
            # Allow closing a loop only when it spans every trace tile.
            return self._path_length[u] == self._num_vertices

        new_length = self._path_length[u] + self._path_length[v]
        self._merge_trail.append(
            _PathMerge(
                end_u=end_u,
                prev_other_u=self._other_endpoint[end_u],
                prev_len_u=self._path_length[end_u],
                end_v=end_v,
                prev_other_v=self._other_endpoint[end_v],
                prev_len_v=self._path_length[end_v],
            )
        )
        self._other_endpoint[end_u] = end_v
        self._other_endpoint[end_v] = end_u
        self._path_length[end_u] = new_length
        self._path_length[end_v] = new_length

        # Forbid an unknown chord linking the ends of an incomplete path;
        # 2-vertex paths already use the sole edge between their endpoints.
        if 2 < new_length < self._num_vertices:
            for incident in self._adj[end_u]:
                if (
                    incident.neighbour == end_v
                    and self._edge_state[incident.edge_id] == EdgeState.UNKNOWN
                ):
                    edge_queue.append((incident.edge_id, EdgeState.BLOCKED))
                    break

        return True

    def _enqueue_forced_edges(
        self,
        vertex: int,
        edge_queue: deque[tuple[int, EdgeState]],
    ) -> None:
        """Enqueue forced states for all unknown edges incident to vertex."""
        unknown = self._unknown_count[vertex]
        if unknown == 0:
            return

        connected = self._connected_count[vertex]
        if connected == TRACE_DEGREE:
            forced = EdgeState.BLOCKED
        elif connected + unknown == TRACE_DEGREE:
            forced = EdgeState.CONNECTED
        else:
            return

        for incident in self._adj[vertex]:
            if self._edge_state[incident.edge_id] == EdgeState.UNKNOWN:
                edge_queue.append((incident.edge_id, forced))

    def _undo(self, edge_mark: int, merge_mark: int) -> None:
        """Roll back path merges and edge assignments to saved trail marks."""
        while len(self._merge_trail) > merge_mark:
            merge = self._merge_trail.pop()
            self._other_endpoint[merge.end_u] = merge.prev_other_u
            self._path_length[merge.end_u] = merge.prev_len_u
            self._other_endpoint[merge.end_v] = merge.prev_other_v
            self._path_length[merge.end_v] = merge.prev_len_v

        while len(self._edge_trail) > edge_mark:
            edge_id = self._edge_trail.pop()
            previous = self._edge_state[edge_id]
            self._edge_state[edge_id] = EdgeState.UNKNOWN
            u, v = self._edges[edge_id]
            self._unknown_count[u] += 1
            self._unknown_count[v] += 1
            if previous == EdgeState.CONNECTED:
                self._connected_count[u] -= 1
                self._connected_count[v] -= 1

    def _select_branch_edge(self) -> int | None:
        """Choose an undecided edge from the most constrained vertex.

        Prioritises open path endpoints (connected count 1) so branching
        extends active paths and triggers subloop pruning early, breaking ties
        by fewest remaining unknown edges.

        Returns:
            Edge ID to branch on, or None if all vertices are fully decided.
        """
        best_vertex: int | None = None
        best_priority: tuple[int, int] | None = None

        for vertex, unknown in enumerate(self._unknown_count):
            if unknown == 0:
                continue
            priority = (
                0 if self._connected_count[vertex] == 1 else 1,
                unknown,
            )
            if best_priority is None or priority < best_priority:
                best_priority = priority
                best_vertex = vertex
                # Stop early on a path endpoint with 2 unknown edges, the
                # tightest possible undecided vertex after propagation.
                if priority == (0, 2):
                    break

        if best_vertex is None:
            return None

        return next(
            incident.edge_id
            for incident in self._adj[best_vertex]
            if self._edge_state[incident.edge_id] == EdgeState.UNKNOWN
        )

    def _search(self) -> bool:
        """Complete the single closed loop via depth-first backtracking."""
        branch_edge = self._select_branch_edge()
        if branch_edge is None:
            return True

        for candidate in (EdgeState.CONNECTED, EdgeState.BLOCKED):
            edge_mark = len(self._edge_trail)
            merge_mark = len(self._merge_trail)
            if (
                self._propagate([(branch_edge, candidate)], [], forbid_subloops=True)
                and self._search()
            ):
                return True
            self._undo(edge_mark, merge_mark)

        return False

    def _to_grid(self) -> list[list[str]]:
        """Reconstruct the mainboard grid from current edge decisions."""
        result = [[OBSTRUCTION] * self._cols for _ in range(self._rows)]
        for vertex, (row, col) in enumerate(self._coords):
            if self._connected_count[vertex] != TRACE_DEGREE:
                result[row][col] = DAMAGED
                continue

            mask = 0
            for incident in self._adj[vertex]:
                if self._edge_state[incident.edge_id] == EdgeState.CONNECTED:
                    mask |= incident.direction
            result[row][col] = MASK_TO_TILE[mask]
        return result


def part_one(text: str) -> int:
    """Compute the print time of all undamaged and locally deduced traces.

    Args:
        text: Raw puzzle input describing the mainboard grid.

    Returns:
        Total print time in microseconds across all known trace tiles.
    """
    deduced = _MainboardSolver.deduce_local(_parse_grid(text))
    return _total_print_time(deduced)


def part_two(text: str) -> int:
    """Compute the print time of the fully repaired single-loop mainboard.

    Args:
        text: Raw puzzle input describing the mainboard grid.

    Returns:
        Total print time in microseconds across all trace tiles once every
        damaged trace is deduced to form a single closed loop.
    """
    solved = _MainboardSolver.solve_single_loop(_parse_grid(text))
    return _total_print_time(solved)


def main() -> None:
    """Run both puzzle parts on the day's input file and print results."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")


if __name__ == "__main__":
    main()
