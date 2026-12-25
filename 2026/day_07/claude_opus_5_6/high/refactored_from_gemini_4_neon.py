"""Advent of Code 2026 Day 7: Lava Flows."""

from collections import defaultdict
from math import gcd
from pathlib import Path

# Map each location to its coefficient, with the right-hand sides for the two
# axes under "x" and "y". Location names are uppercase, so the keys never clash.
type Equation = dict[str, int]

AXES = {"x", "y"}


def _parse_equation(line: str) -> Equation:
    """Convert an instruction into a linear equation shared by both axes.

    - 'A is at x,y' becomes A = (x, y).
    - 'A is dx,dy from B' becomes A - B = (dx, dy).
    - 'A is between B and C' becomes 2A - B - C = (0, 0).
    """
    match line.replace(",", " ").split():
        case [name, "is", "at", x, y]:
            terms = [(name, 1), ("x", int(x)), ("y", int(y))]
        case [name, "is", "between", first, "and", second]:
            terms = [(name, 2), (first, -1), (second, -1)]
        case [name, "is", dx, dy, "from", base]:
            terms = [(name, 1), (base, -1), ("x", int(dx)), ("y", int(dy))]
        case _:
            raise ValueError(f"Unrecognised instruction: {line!r}")

    # Sum the terms because an instruction may repeat a location.
    equation: Equation = defaultdict(int)
    for key, value in terms:
        equation[key] += value
    return {key: value for key, value in equation.items() if value}


def _cancel(name: str, equation: Equation, pivot: Equation) -> Equation:
    """Combine an equation with a pivot so that the named location cancels."""
    divisor = gcd(equation[name], pivot[name])
    scale = pivot[name] // divisor
    pivot_scale = equation[name] // divisor
    combined = {key: value * scale for key, value in equation.items()}
    for key, value in pivot.items():
        combined[key] = combined.get(key, 0) - value * pivot_scale
    return {key: value for key, value in combined.items() if value}


def _locate(text: str, target: str) -> str:
    """Find a location's coordinates by eliminating every other location.

    Propagating known coordinates is not enough, because instructions can be
    circular or refer to locations that are never pinned down.

    Args:
        text: Raw puzzle input text.
        target: Name of the location to find.

    Returns:
        The coordinates of the target formatted as 'x,y'.

    Raises:
        ValueError: If an instruction is malformed, the relevant instructions
            conflict, or the target has no unique integer coordinates.
    """
    equations = [
        _parse_equation(line) for line in text.splitlines() if line.strip()
    ]
    containing: dict[str, set[int]] = defaultdict(set)
    for index, equation in enumerate(equations):
        for key in equation:
            containing[key].add(index)

    # List the locations connected to the target in breadth-first order. The
    # loop also visits the names appended while it runs.
    order = [target]
    seen = AXES | {target}
    for name in order:
        for index in containing[name]:
            neighbours = equations[index].keys() - seen
            seen |= neighbours
            order.extend(neighbours)

    # Eliminate the farthest locations first so that chains fold in towards the
    # target and equations stay short. Each step uses up one pivot equation, so
    # the last pivot contains only the target.
    pivot: Equation = {}
    for name in reversed(order):
        indices = containing.pop(name)
        if not indices:
            pivot = {}
            continue
        pivot_index = min(indices, key=lambda index: len(equations[index]))
        pivot = equations[pivot_index]
        for key in pivot.keys() - {name}:
            containing[key].remove(pivot_index)

        for index in indices - {pivot_index}:
            old = equations[index]
            new = equations[index] = _cancel(name, old, pivot)
            if new and new.keys() <= AXES:
                raise ValueError("Inconsistent location constraints")
            for key in new.keys() - old.keys():
                containing[key].add(index)
            for key in old.keys() - new.keys() - {name}:
                containing[key].remove(index)

    if not pivot:
        raise ValueError(f"Could not determine coordinates for {target}")
    x, x_remainder = divmod(pivot.get("x", 0), pivot[target])
    y, y_remainder = divmod(pivot.get("y", 0), pivot[target])
    if x_remainder or y_remainder:
        raise ValueError(f"Non-integer coordinates for {target}")
    return f"{x},{y}"


def part_one(text: str) -> str:
    """Return the coordinates of SHOVEL formatted as 'x,y'."""
    return _locate(text, "SHOVEL")


def part_two(text: str) -> str:
    """Return the coordinates of X formatted as 'x,y'."""
    return _locate(text, "X")


def main() -> None:
    """Run Parts 1 and 2 on the Day 7 puzzle input and print the results."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
