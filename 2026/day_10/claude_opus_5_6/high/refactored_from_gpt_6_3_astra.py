from math import prod

type State = tuple[int, ...]


def _parse(region: str) -> tuple[list[State], list[int], State]:
    """Number the open tiles by distance from their nearest shelter.

    Search outwards from all shelters at once, using visiting order as the
    tile number. Distances therefore never decrease as tile numbers rise.

    Args:
        region: Map of a region, fully enclosed by crystals.

    Returns:
        The destination of each broadcast direction from every tile, the
        distance of every tile from a shelter, and the robots' tiles.
    """
    width = region.index("\n") + 1
    positions = [p for p, tile in enumerate(region) if tile == "S"]
    tiles = {position: number for number, position in enumerate(positions)}
    distances = [0] * len(positions)
    neighbours = []

    # Extend the list while iterating so that it doubles as the BFS queue.
    for tile, position in enumerate(positions):
        adjacent = (
            position - 1,
            position + 1,
            position - width,
            position + width,
        )
        neighbours.append(adjacent)
        for step in adjacent:
            if region[step] != "#" and step not in tiles:
                tiles[step] = len(positions)
                positions.append(step)
                distances.append(distances[tile] + 1)

    # A robot stays on its current tile when a crystal blocks its move.
    moves = [
        tuple(tiles.get(step, tile) for step in adjacent)
        for tile, adjacent in enumerate(neighbours)
    ]
    robots = tuple(tiles[p] for p, tile in enumerate(region) if tile == "@")
    return moves, distances, robots


def _fewest_moves(region: str) -> int:
    """Sum the shortest paths, as each robot has its own maze and shelter."""
    _, distances, robots = _parse(region)
    return sum(distances[robot] for robot in robots)


def _fewest_broadcasts(region: str) -> int:
    """Find the shortest broadcast sequence using A* with bucketed states.

    The furthest robot's distance is a lower bound on the broadcasts left. A
    broadcast changes that bound by at most one, so the estimated total rises
    by zero, one, or two. Three buckets can then replace a priority queue.

    Args:
        region: Map of a region in which every robot has its own maze.

    Returns:
        The fewest broadcasts that put every robot on a shelter.

    Raises:
        ValueError: If no broadcast sequence reaches the shelters.
    """
    moves, distances, robots = _parse(region)
    estimate = distances[max(robots)]
    buckets: list[list[State]] = [[robots], [], []]
    visited = set()

    while any(buckets):
        current = buckets[0]
        while current:
            state = current.pop()
            if state in visited:
                continue
            visited.add(state)

            # The highest tile number always belongs to the furthest robot.
            remaining = distances[max(state)]
            if remaining == 0:
                return estimate

            # Transpose the robots' moves to get one state per direction.
            for target in zip(*[moves[tile] for tile in state]):
                if target not in visited:
                    increase = 1 + distances[max(target)] - remaining
                    buckets[increase].append(target)

        buckets = [*buckets[1:], []]
        estimate += 1

    raise ValueError("No broadcast sequence reaches the shelters")


def part_one(text: str) -> int:
    """Multiply the fewest individual instructions for each region."""
    return prod(map(_fewest_moves, text.strip().split("\n\n")))


def part_two(text: str) -> int:
    """Multiply the fewest broadcast instructions for each region."""
    return prod(map(_fewest_broadcasts, text.strip().split("\n\n")))
