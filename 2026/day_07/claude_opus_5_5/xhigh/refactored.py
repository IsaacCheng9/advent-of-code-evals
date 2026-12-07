"""Advent of Code 2026 Day 7: Lava Flows.

Every instruction is a linear constraint on 2D points, with the same
coefficients on both axes. Names repeat and some are never placed directly,
so rather than following one rule per name, both parts solve the whole
system for a single target in two stages:

1. `A is at x,y` and `B is dx,dy from A` only fix one point relative to
   another (absolute points relative to a virtual origin), so a weighted
   union-find collapses them, writing every name as a representative plus
   a known integer offset.
2. `C is between A and B` becomes `2C - A - B = 0` over representatives,
   and exact integer Gauss-Jordan elimination solves that much smaller
   system for the target's representative.
"""

import sys
from collections import defaultdict
from fractions import Fraction
from math import gcd

# Virtual representative fixed at 0,0 that absolute positions hang off.
ORIGIN = ""

# Coefficients per name, plus the x and y right-hand sides.
type Equation = tuple[dict[str, int], int, int]
# Name -> (parent, dx, dy), meaning name == parent + (dx, dy).
type Links = dict[str, tuple[str, int, int]]


def find(links: Links, name: str) -> tuple[str, int, int]:
    """Return (root, dx, dy) with name == root + (dx, dy).

    Walk up to the root, then point every visited name straight at it with
    its accumulated offset, so later lookups are a single hop.
    """
    if (parent := links.get(name)) and parent[0] not in links:
        return parent
    path = []
    while name in links:
        path.append(name)
        name = links[name][0]
    root, dx, dy = name, 0, 0
    for node in reversed(path):
        _, step_x, step_y = links[node]
        dx, dy = dx + step_x, dy + step_y
        links[node] = (root, dx, dy)
    return root, dx, dy


def link(links: Links, name: str, ref: str, dx: int, dy: int) -> None:
    """Record name == ref + (dx, dy), merging their groups.

    Raises:
        ValueError: If the pair is already linked with a different offset.
    """
    name_root, name_x, name_y = find(links, name)
    ref_root, ref_x, ref_y = find(links, ref)
    # name_root = ref_root + (ref + d - name), relative to the roots.
    dx, dy = ref_x + dx - name_x, ref_y + dy - name_y
    if name_root == ref_root:
        if dx or dy:
            raise ValueError(f"Conflicting instructions for {name}")
    elif name_root == ORIGIN:
        links[ref_root] = (ORIGIN, -dx, -dy)
    else:
        links[name_root] = (ref_root, dx, dy)


def parse(text: str) -> tuple[Links, list[tuple[str, str, str]]]:
    """Link every absolute and offset instruction, and collect midpoints.

    Raises:
        ValueError: If a line matches no known instruction.
    """
    links: Links = {}
    midpoints = []
    for line in text.splitlines():
        match line.split():
            case []:
                continue
            case [name, "is", "at", point]:
                x, y = point.split(",")
                link(links, name, ORIGIN, int(x), int(y))
            case [name, "is", "between", a, "and", b]:
                midpoints.append((name, a, b))
            case [name, "is", offset, "from", ref]:
                dx, dy = offset.split(",")
                link(links, name, ref, int(dx), int(dy))
            case _:
                raise ValueError(f"Unrecognised line: {line!r}")
    return links, midpoints


def to_equation(links: Links, mid: str, a: str, b: str) -> Equation:
    """Express `mid is between a and b` over representatives.

    Substituting name = root + offset into 2 * mid - a - b = 0 moves the
    offsets to the right-hand side; the origin is zero, so it drops out.
    """
    coeffs: dict[str, int] = {}
    x = y = 0
    for name, coeff in ((mid, 2), (a, -1), (b, -1)):
        root, dx, dy = find(links, name)
        if root != ORIGIN:
            coeffs[root] = coeffs.get(root, 0) + coeff
        x, y = x - coeff * dx, y - coeff * dy
    return {root: coeff for root, coeff in coeffs.items() if coeff}, x, y


def eliminate(row: Equation, pivot_row: Equation, name: str) -> Equation:
    """Cancel `name` from `row` by subtracting a multiple of `pivot_row`.

    Scale `row` by the pivot's coefficient instead of dividing, then divide
    out the common factor, so coefficients stay small exact integers.
    """
    coeffs, x, y = row
    pivot_coeffs, pivot_x, pivot_y = pivot_row
    scale, factor = pivot_coeffs[name], coeffs[name]
    out = {term: scale * coeff for term, coeff in coeffs.items()}
    for term, coeff in pivot_coeffs.items():
        if value := out.get(term, 0) - factor * coeff:
            out[term] = value
        else:
            del out[term]
    x, y = scale * x - factor * pivot_x, scale * y - factor * pivot_y
    if (divisor := gcd(x, y, *out.values())) > 1:
        out = {term: coeff // divisor for term, coeff in out.items()}
        x, y = x // divisor, y // divisor
    return out, x, y


def solve(equations: list[Equation], target: str) -> tuple[Fraction, Fraction]:
    """Return the target's coordinates once the equations pin them down.

    Keep each pivot name in exactly one row, so a new equation is reduced
    by substituting the pivots it mentions, and a new pivot is cancelled
    from the rows `users` says may mention it (a superset, since names can
    cancel out). Prefer the target as pivot, so it is determined exactly
    when its row has no other names left, and otherwise pick the name in
    the fewest rows to limit fill-in. Shorter equations go first because
    they are cheap and simplify later ones.

    Raises:
        ValueError: If the equations are inconsistent or leave the target
            undetermined.
    """
    pivots: dict[str, Equation] = {}
    users: dict[str, set[str]] = defaultdict(set)
    for row in sorted(equations, key=lambda equation: len(equation[0])):
        for name in [name for name in row[0] if name in pivots]:
            row = eliminate(row, pivots[name], name)
        coeffs, x, y = row
        if not coeffs:
            if x or y:
                raise ValueError("Inconsistent location instructions")
            continue

        if target in coeffs:
            pivot = target
        else:
            pivot = min(coeffs, key=lambda name: len(users[name]))
        others = coeffs.keys() - {pivot}
        for user in users.pop(pivot, ()):
            if pivot in pivots[user][0]:
                pivots[user] = eliminate(pivots[user], row, pivot)
                for name in others:
                    users[name].add(user)
        for name in others:
            users[name].add(pivot)
        pivots[pivot] = row

        if target in pivots and len(pivots[target][0]) == 1:
            coeffs, x, y = pivots[target]
            return Fraction(x, coeffs[target]), Fraction(y, coeffs[target])
    raise ValueError(f"{target} is not uniquely determined")


def locate(text: str, target: str) -> str:
    """Return a location's coordinates as 'x,y'."""
    links, midpoints = parse(text)
    root, dx, dy = find(links, target)
    if root != ORIGIN:
        equations = [to_equation(links, *names) for names in midpoints]
        x, y = solve(equations, root)
        dx, dy = x + dx, y + dy
    return f"{dx},{dy}"


def part_one(text: str) -> str:
    """Return the SHOVEL coordinates."""
    return locate(text, "SHOVEL")


def part_two(text: str) -> str:
    """Return the X coordinates."""
    return locate(text, "X")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
