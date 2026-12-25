"""Solve Advent of Code 2026 Day 12: Unfathomable Workshop."""

import math
from collections import deque
from dataclasses import dataclass
from heapq import heappop, heappush
from pathlib import Path

# Pair opposite sides as XOR-1 mates (UP <-> DOWN, LEFT <-> RIGHT).
UP, DOWN, LEFT, RIGHT = 0, 1, 2, 3
SIDE_DELTAS = ((-1, 0), (1, 0), (0, -1), (0, 1))
ROOT_ROOM = "T"
EXPANSIONS = 8

# A door is a side index paired with a canonical offset along that side.
type Door = tuple[int, int]
# Map each connected door to the fewest steps to reach every other door.
type Distances = dict[Door, dict[Door, int]]
# Map each room name to its (recursive template, mundane grid) diagrams.
type RoomDiagrams = dict[str, tuple[list[str], list[str]]]
# Map each room's entry door to (exit_door, weight_index) pairs.
type RoomDoorGraph = dict[str, dict[Door, list[tuple[Door, int]]]]


@dataclass(slots=True)
class TemplateGraph:
    """Pruned directed door-transition graph for one recursive template.

    Nodes are reachable inner-block entry states that can eventually exit the
    template. Edge weights are referenced by index into the current level's
    flat weight table so the topology can be reused across expansion levels.
    """

    node_count: int
    starts: list[tuple[int, Door]]
    internal_edges: list[list[tuple[int, int]]]
    exit_edges: list[list[tuple[Door, int]]]


def parse_rooms(text: str) -> RoomDiagrams:
    """Parse recursive and mundane diagrams for each room in the schematic.

    Args:
        text: Raw puzzle input containing room sections.

    Returns:
        Mapping from room name to its (template, mundane) row lists.
    """
    rooms: RoomDiagrams = {}
    for section in text.replace("\r\n", "\n").split("Room ")[1:]:
        blocks = [
            block.splitlines()
            for block in section.strip().split("\n\n")
            if block.strip()
        ]
        name = blocks[0][0].strip().removeprefix('"').removesuffix('":')
        rooms[name] = (blocks[1], blocks[2])
    return rooms


def _record_symmetric(
    distances: Distances,
    start_door: Door,
    found: dict[Door, int],
    done: set[Door],
) -> None:
    """Record undirected door distances and skip solved two-door pairs."""
    if not found:
        return
    distances.setdefault(start_door, {}).update(found)
    for other, dist in found.items():
        distances.setdefault(other, {})[start_door] = dist
    # Reachability is transitive, so a lone partner has no other doors to find.
    if len(found) == 1:
        done.update(found)


def mundane_distances(grid: list[str]) -> Distances:
    """Measure the fewest steps between connected outer doors of a mundane grid.

    Args:
        grid: Square grid of walls ('#') and open floor ('.').

    Returns:
        Symmetric all-pairs door distance map for connected outer doors.
    """
    size = len(grid)
    doors: list[tuple[Door, int]] = []
    for i in range(size):
        if grid[0][i] == ".":
            doors.append(((UP, i), i))
        if grid[size - 1][i] == ".":
            doors.append(((DOWN, i), (size - 1) * size + i))
        if grid[i][0] == ".":
            doors.append(((LEFT, i), i * size))
        if grid[i][size - 1] == ".":
            doors.append(((RIGHT, i), i * size + size - 1))

    flat = "".join(grid)
    total_cells = size * size
    distances: Distances = {}
    done: set[Door] = set()

    for idx, (start_door, start_cell) in enumerate(doors):
        if start_door in done or idx == len(doors) - 1:
            continue
        steps = [-1] * total_cells
        steps[start_cell] = 0
        queue = deque([start_cell])
        while queue:
            cell = queue.popleft()
            next_steps = steps[cell] + 1
            row, col = divmod(cell, size)
            if row > 0 and flat[cell - size] == "." and steps[cell - size] == -1:
                steps[cell - size] = next_steps
                queue.append(cell - size)
            if row + 1 < size and flat[cell + size] == "." and steps[cell + size] == -1:
                steps[cell + size] = next_steps
                queue.append(cell + size)
            if col > 0 and flat[cell - 1] == "." and steps[cell - 1] == -1:
                steps[cell - 1] = next_steps
                queue.append(cell - 1)
            if col + 1 < size and flat[cell + 1] == "." and steps[cell + 1] == -1:
                steps[cell + 1] = next_steps
                queue.append(cell + 1)

        found = {
            other_door: steps[other_cell]
            for other_door, other_cell in doors
            if other_door != start_door and steps[other_cell] != -1
        }
        _record_symmetric(distances, start_door, found, done)
    return distances


def _compress_offsets(
    room_distances: dict[str, Distances],
) -> tuple[dict[str, Distances], int]:
    """Renumber active door offsets to a compact 0..k-1 range.

    Adjacent inner blocks align iff their door offsets match, and the final
    answer only inspects door sides, so any bijection on active offsets is
    exact while allowing template topologies to be compared across levels.

    Args:
        room_distances: Door distances for every room at the current level.

    Returns:
        Tuple of (remapped room distances, number of distinct offsets).
    """
    offsets = sorted({offset for adj in room_distances.values() for _, offset in adj})
    remap = {offset: i for i, offset in enumerate(offsets)}
    compressed = {
        name: {
            (side, remap[offset]): {
                (other_side, remap[other_offset]): cost
                for (other_side, other_offset), cost in exits.items()
            }
            for (side, offset), exits in adj.items()
        }
        for name, adj in room_distances.items()
    }
    return compressed, len(offsets)


def _outer_door(row: int, col: int, side: int, offset: int, offset_count: int) -> Door:
    """Convert a border block's door into an enclosing-block door."""
    position = col if side in (UP, DOWN) else row
    return side, position * offset_count + offset


def build_template_graph(
    template: list[str],
    room_doors: RoomDoorGraph,
    offset_count: int,
) -> TemplateGraph:
    """Build and dead-end-prune the transition graph for a recursive template.

    Performs a forward search from outer entry doors followed by a backward
    pass from states that can exit the block, dropping dead-end subtrees.

    Args:
        template: Square grid of inner room names.
        room_doors: Active door-to-door transitions indexed by weight ID.
        offset_count: Number of distinct door offsets at the inner level.

    Returns:
        Pruned TemplateGraph ready for Dijkstra evaluation with weight tables.
    """
    size = len(template)
    outer_entries: list[tuple[int, int, int, int]] = []
    for i in range(size):
        for row, col, side in (
            (0, i, UP),
            (size - 1, i, DOWN),
            (i, 0, LEFT),
            (i, size - 1, RIGHT),
        ):
            for door_side, offset in room_doors[template[row][col]]:
                if door_side == side:
                    outer_entries.append((row, col, side, offset))

    if len(outer_entries) < 2:
        return TemplateGraph(0, [], [], [])

    state_id = {state: i for i, state in enumerate(outer_entries)}
    states = list(outer_entries)
    fwd_internal: list[list[tuple[int, int]]] = []
    fwd_exit: list[list[tuple[Door, int]]] = []
    reverse_edges: list[list[int]] = [[] for _ in outer_entries]
    exit_nodes: list[int] = []

    idx = 0
    while idx < len(states):
        row, col, side, offset = states[idx]
        internal: list[tuple[int, int]] = []
        exits: list[tuple[Door, int]] = []
        for (exit_side, exit_offset), weight_id in room_doors[template[row][col]][
            side, offset
        ]:
            d_row, d_col = SIDE_DELTAS[exit_side]
            next_row = row + d_row
            next_col = col + d_col
            if not (0 <= next_row < size and 0 <= next_col < size):
                door = _outer_door(row, col, exit_side, exit_offset, offset_count)
                exits.append((door, weight_id))
                continue

            entry = (exit_side ^ 1, exit_offset)
            if entry not in room_doors[template[next_row][next_col]]:
                continue
            next_state = (next_row, next_col, entry[0], entry[1])
            next_id = state_id.get(next_state)
            if next_id is None:
                next_id = len(states)
                state_id[next_state] = next_id
                states.append(next_state)
                reverse_edges.append([])
            internal.append((next_id, weight_id))
            reverse_edges[next_id].append(idx)

        fwd_internal.append(internal)
        fwd_exit.append(exits)
        if exits:
            exit_nodes.append(idx)
        idx += 1

    # Backward search keeps only states that can reach an outer exit door.
    useful = [False] * len(states)
    for node in exit_nodes:
        useful[node] = True
    stack = exit_nodes
    while stack:
        target = stack.pop()
        for source in reverse_edges[target]:
            if not useful[source]:
                useful[source] = True
                stack.append(source)

    remap = [-1] * len(states)
    node_count = 0
    for old_node, keep in enumerate(useful):
        if keep:
            remap[old_node] = node_count
            node_count += 1

    internal_edges: list[list[tuple[int, int]]] = [[] for _ in range(node_count)]
    exit_edges: list[list[tuple[Door, int]]] = [[] for _ in range(node_count)]
    for old_node, new_node in enumerate(remap):
        if new_node != -1:
            internal_edges[new_node] = [
                (remap[target], weight_id)
                for target, weight_id in fwd_internal[old_node]
                if useful[target]
            ]
            exit_edges[new_node] = fwd_exit[old_node]

    starts: list[tuple[int, Door]] = []
    for old_idx, (row, col, side, offset) in enumerate(outer_entries):
        new_node = remap[old_idx]
        if new_node != -1:
            door = _outer_door(row, col, side, offset, offset_count)
            starts.append((new_node, door))

    return TemplateGraph(node_count, starts, internal_edges, exit_edges)


def eval_template_graph(graph: TemplateGraph, weights: list[int]) -> Distances:
    """Compute shortest outer-door distances for a pruned template graph.

    Args:
        graph: Pruned template transition graph.
        weights: Flat list of inner door-to-door step costs.

    Returns:
        Symmetric all-pairs door distance map for connected outer doors.
    """
    if len(graph.starts) < 2:
        return {}

    node_count = graph.node_count
    internal_edges = graph.internal_edges
    exit_edges = graph.exit_edges
    distances: Distances = {}
    done: set[Door] = set()

    for idx, (start_node, start_door) in enumerate(graph.starts):
        if start_door in done or idx == len(graph.starts) - 1:
            continue
        best: list[int | float] = [math.inf] * node_count
        best[start_node] = 0
        heap: list[tuple[int, int]] = [(0, start_node)]
        found: dict[Door, int] = {}

        while heap:
            steps, node = heappop(heap)
            if steps > best[node]:
                continue
            for exit_door, weight_id in exit_edges[node]:
                total = steps + weights[weight_id]
                prev = found.get(exit_door)
                if prev is None or total < prev:
                    found[exit_door] = total
            for next_node, weight_id in internal_edges[node]:
                total = steps + weights[weight_id] + 1
                if total < best[next_node]:
                    best[next_node] = total
                    heappush(heap, (total, next_node))

        found.pop(start_door, None)
        _record_symmetric(distances, start_door, found, done)
    return distances


def shortest_left_to_right(graph: TemplateGraph, weights: list[int]) -> int:
    """Return the fewest steps from any left outer door to any right door.

    Runs a single multi-source Dijkstra from all left-edge entries and stops as
    soon as no queued state can beat the best right-edge exit found.

    Args:
        graph: Pruned template graph for the top-level room.
        weights: Flat list of inner door-to-door step costs.

    Returns:
        Minimum number of steps across the workshop.

    Raises:
        ValueError: If no path connects the left edge to the right edge.
    """
    best: list[int | float] = [math.inf] * graph.node_count
    heap: list[tuple[int, int]] = []
    for start_node, (side, _) in graph.starts:
        if side == LEFT:
            best[start_node] = 0
            heappush(heap, (0, start_node))

    internal_edges = graph.internal_edges
    exit_edges = graph.exit_edges
    answer: int | None = None
    while heap:
        steps, node = heappop(heap)
        if answer is not None and steps >= answer:
            break
        if steps > best[node]:
            continue
        for (exit_side, _), weight_id in exit_edges[node]:
            if exit_side == RIGHT:
                total = steps + weights[weight_id]
                if answer is None or total < answer:
                    answer = total
        for next_node, weight_id in internal_edges[node]:
            total = steps + weights[weight_id] + 1
            if total < best[next_node] and (answer is None or total < answer):
                best[next_node] = total
                heappush(heap, (total, next_node))

    if answer is None:
        raise ValueError("No path found from left edge to right edge.")
    return answer


def fewest_steps(text: str, expansions: int) -> int:
    """Return the fewest steps across room T after recursive expansions.

    Args:
        text: Raw puzzle schematic.
        expansions: Number of recursive expansions before mundane deployment.

    Returns:
        Minimum steps from any left-column floor cell to any right-column cell.
    """
    rooms = parse_rooms(text)
    room_distances, offset_count = _compress_offsets(
        {name: mundane_distances(mundane) for name, (_, mundane) in rooms.items()}
    )

    prev_pair_keys: list[tuple[str, Door, Door]] | None = None
    graphs: dict[str, TemplateGraph] = {}

    # The starting map is itself one template deep, hence expansions + 1 passes.
    for step in range(expansions + 1):
        pair_keys = [
            (name, in_door, out_door)
            for name in sorted(room_distances)
            for in_door in sorted(room_distances[name])
            for out_door in sorted(room_distances[name][in_door])
        ]
        weights = [
            room_distances[name][in_door][out_door]
            for name, in_door, out_door in pair_keys
        ]

        if pair_keys != prev_pair_keys:
            room_doors: RoomDoorGraph = {name: {} for name in rooms}
            for weight_id, (name, in_door, out_door) in enumerate(pair_keys):
                room_doors[name].setdefault(in_door, []).append((out_door, weight_id))
            targets = (ROOT_ROOM,) if step == expansions else rooms
            graphs = {
                name: build_template_graph(rooms[name][0], room_doors, offset_count)
                for name in targets
            }
            prev_pair_keys = pair_keys

        if step == expansions:
            return shortest_left_to_right(graphs[ROOT_ROOM], weights)

        room_distances, offset_count = _compress_offsets(
            {name: eval_template_graph(graphs[name], weights) for name in rooms}
        )

    raise AssertionError("Unreachable: loop always returns at step == expansions.")


def part_one(text: str) -> int:
    """Return the fewest steps across the workshop after eight expansions."""
    return fewest_steps(text, EXPANSIONS)


def part_two(text: str) -> None:
    """Return None because Day 12 has no second puzzle."""
    return


if __name__ == "__main__":
    puzzle_path = Path(__file__).with_name("input.txt")
    if not puzzle_path.exists():
        puzzle_path = Path(__file__).parents[2] / "input.txt"
    puzzle = puzzle_path.read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
