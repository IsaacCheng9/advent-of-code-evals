"""Advent of Code 2026 Day 12: Unfathomable Workshop."""

import heapq
from collections import deque
from pathlib import Path

SIDES = ("U", "D", "L", "R")


def _parse_rooms(text: str) -> dict[str, tuple[list[str], list[str]]]:
    """Parse room schematics into recursive and mundane square grids."""
    rooms: dict[str, tuple[list[str], list[str]]] = {}
    for block in text.strip().split('Room "')[1:]:
        name = block[0]
        sections = [
            section.strip().splitlines()
            for section in block.split("\n\n")[1:]
            if section.strip()
        ]
        rooms[name] = (sections[0], sections[1])
    return rooms


def _mundane_port_distances(grid: list[str]) -> dict[tuple[str, str], int]:
    """Compute shortest-path distances between the four outer doorways."""
    size = len(grid)
    u_col = next(c for c in range(size) if grid[0][c] == ".")
    d_col = next(c for c in range(size) if grid[size - 1][c] == ".")
    l_row = next(r for r in range(size) if grid[r][0] == ".")
    r_row = next(r for r in range(size) if grid[r][size - 1] == ".")
    ports = {
        "U": (0, u_col),
        "D": (size - 1, d_col),
        "L": (l_row, 0),
        "R": (r_row, size - 1),
    }

    dists: dict[tuple[str, str], int] = {}
    for src_side, start in ports.items():
        seen = {start: 0}
        queue = deque([start])
        while queue:
            r, c = queue.popleft()
            d = seen[(r, c)]
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < size
                    and 0 <= nc < size
                    and grid[nr][nc] == "."
                    and (nr, nc) not in seen
                ):
                    seen[(nr, nc)] = d + 1
                    queue.append((nr, nc))
        for dst_side, end in ports.items():
            if src_side != dst_side and end in seen:
                dists[(src_side, dst_side)] = seen[end]
    return dists


def _expand_port_distances(
    rec_grid: list[str],
    sub_dists: dict[str, dict[tuple[str, str], int]],
) -> dict[tuple[str, str], int]:
    """Compute middle-port distances for one recursive expansion level.

    Each sub-room connects outer ports only through its four center doorways
    (non-center outer ports are dead ends), so Dijkstra over the N x N grid of
    sub-room center ports yields exact shortest paths for the next level.
    """
    n = len(rec_grid)
    mid = n // 2
    outer_ports = {
        "U": (0, mid, "U"),
        "D": (n - 1, mid, "D"),
        "L": (mid, 0, "L"),
        "R": (mid, n - 1, "R"),
    }
    outer_lookup = {node: side for side, node in outer_ports.items()}

    result: dict[tuple[str, str], int] = {}
    for src_side, start in outer_ports.items():
        dist: dict[tuple[int, int, str], int] = {start: 0}
        heap: list[tuple[int, int, int, str]] = [(0, start[0], start[1], start[2])]
        while heap:
            d, r, c, side = heapq.heappop(heap)
            node = (r, c, side)
            if d > dist[node]:
                continue
            if node != start and node in outer_lookup:
                result[(src_side, outer_lookup[node])] = d

            room_dists = sub_dists[rec_grid[r][c]]
            for next_side in SIDES:
                step = room_dists.get((side, next_side))
                if step is not None:
                    nd = d + step
                    nxt = (r, c, next_side)
                    if nxt not in dist or nd < dist[nxt]:
                        dist[nxt] = nd
                        heapq.heappush(heap, (nd, r, c, next_side))

            if side == "U" and r > 0:
                adj = (r - 1, c, "D")
            elif side == "D" and r < n - 1:
                adj = (r + 1, c, "U")
            elif side == "L" and c > 0:
                adj = (r, c - 1, "R")
            elif side == "R" and c < n - 1:
                adj = (r, c + 1, "L")
            else:
                adj = None
            if adj is not None and (adj not in dist or d + 1 < dist[adj]):
                dist[adj] = d + 1
                heapq.heappush(heap, (d + 1, adj[0], adj[1], adj[2]))

    return result


def _shortest_crossing(text: str, expansions: int) -> int:
    """Return fewest steps across room T after the given recursive expansions."""
    rooms = _parse_rooms(text)
    cur_dists = {
        name: _mundane_port_distances(mundane) for name, (_, mundane) in rooms.items()
    }
    for _ in range(expansions + 1):
        cur_dists = {
            name: _expand_port_distances(rec, cur_dists)
            for name, (rec, _) in rooms.items()
        }
    return cur_dists["T"][("L", "R")]


def part_one(text: str) -> int | str:
    """Return fewest steps from left to right edge after 8 expansions."""
    return _shortest_crossing(text, expansions=8)


def part_two(text: str) -> int | str:
    """Placeholder for Part 2."""
    return None


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
