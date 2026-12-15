from heapq import heappop, heappush
from math import inf

type Graph = list[list[tuple[int, int]]]
type Routes = dict[tuple[int, int], int]


def _routes(graph: Graph, sides: list[list[int]]) -> Routes:
    """Find shortest paths between doors and check the compression invariant."""
    centres = [side[len(side) // 2] for side in sides]
    boundary = {node for side in sides for node in side}
    routes = {}
    for start in boundary:
        distances = {start: 0}
        queue = [(0, start)]
        while queue:
            cost, node = heappop(queue)
            if cost != distances[node]:
                continue
            if node in boundary and node != start:
                # Discard off-centre doors only if they are all dead ends.
                if start not in centres or node not in centres:
                    raise ValueError("Found a path through an off-centre door")
                routes[centres.index(start), centres.index(node)] = cost
            for neighbour, weight in graph[node]:
                candidate = cost + weight
                if candidate < distances.get(neighbour, inf):
                    distances[neighbour] = candidate
                    heappush(queue, (candidate, neighbour))
    return routes


def _mundane(grid: list[str]) -> Routes:
    """Connect adjacent floor squares and locate the four doorways."""
    n = len(grid)
    graph: Graph = [[] for _ in range(n * n)]
    for y, row in enumerate(grid):
        for x, cell in enumerate(row):
            if cell == "#":
                continue
            node = y * n + x
            if x and row[x - 1] == ".":
                graph[node].append((node - 1, 1))
                graph[node - 1].append((node, 1))
            if y and grid[y - 1][x] == ".":
                graph[node].append((node - n, 1))
                graph[node - n].append((node, 1))
    mid = n // 2
    return _routes(graph, [[mid], [mid * n + n - 1], [n * (n - 1) + mid], [mid * n]])


def _recursive(grid: list[str], rooms: dict[str, Routes]) -> Routes:
    """Replace each child room with its weighted door-to-door paths."""
    n = len(grid)
    graph: Graph = [[] for _ in range(4 * n * n)]
    sides: list[list[int]] = [[], [], [], []]
    for y, row in enumerate(grid):
        for x, name in enumerate(row):
            base = 4 * (y * n + x)
            for (src, dst), cost in rooms[name].items():
                graph[base + src].append((base + dst, cost))
            # Number doors clockwise from north and charge one step to cross.
            for side, (dy, dx) in enumerate(((-1, 0), (0, 1), (1, 0), (0, -1))):
                if 0 <= y + dy < n and 0 <= x + dx < n:
                    other = base + 4 * (dy * n + dx) + (side + 2) % 4
                    graph[base + side].append((other, 1))
                else:
                    sides[side].append(base + side)
    return _routes(graph, sides)


def _solve(text: str, expansions: int) -> int:
    """Build the initial recursive deployment plus the requested expansions."""
    templates = {}
    rooms = {}
    for block in text.strip().split('Room "')[1:]:
        header, template, mundane = block.strip().split("\n\n")
        name = header[0]
        templates[name] = template.split()
        rooms[name] = _mundane(mundane.split())
    for _ in range(expansions + 1):
        rooms = {name: _recursive(grid, rooms) for name, grid in templates.items()}
    return rooms["T"][3, 1]


def part_one(text: str) -> int | str:
    """Return the fewest steps across the fully expanded workshop."""
    return _solve(text, 8)


def part_two(text: str) -> int | str | None:
    """Return None because the finale has only one part."""
    return None
