"""Advent of Code 2026 Day 7: Lava Flows."""

import re
import sys
from collections.abc import Iterator
from fractions import Fraction

Point = tuple[Fraction, Fraction]
# Sparse linear equation: sum(coeff * point[name]) == rhs, per axis.
Equation = tuple[dict[str, Fraction], Point]

AT_RE = re.compile(r"^([A-Z]+) is at (-?\d+),(-?\d+)$")
OFFSET_RE = re.compile(r"^([A-Z]+) is ([+-]\d+),([+-]\d+) from ([A-Z]+)$")
BETWEEN_RE = re.compile(r"^([A-Z]+) is between ([A-Z]+) and ([A-Z]+)$")


def iter_rules(text: str) -> Iterator[tuple[str, tuple]]:
    """Yield (name, rule) for every instruction line, in input order.

    Rules are ("at", (x, y)), ("offset", (dx, dy), ref), or
    ("between", ref_a, ref_b). A name may appear on several lines.
    """
    for line in text.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        if m := AT_RE.match(line):
            name, x, y = m.groups()
            yield name, ("at", (Fraction(int(x)), Fraction(int(y))))
        elif m := OFFSET_RE.match(line):
            name, dx, dy, ref = m.groups()
            yield name, ("offset", (int(dx), int(dy)), ref)
        elif m := BETWEEN_RE.match(line):
            name, a, b = m.groups()
            yield name, ("between", a, b)
        else:
            raise ValueError(f"Unrecognised line: {line!r}")


def parse(text: str) -> dict[str, tuple]:
    """Map each location name to its defining rule (the last one wins)."""
    return dict(iter_rules(text))


def deps(rule: tuple) -> tuple[str, ...]:
    """Return the location names a rule depends on."""
    match rule:
        case ("at", _):
            return ()
        case ("offset", _, ref):
            return (ref,)
        case ("between", a, b):
            return (a, b)
    raise ValueError(f"Bad rule: {rule!r}")


def resolve(rules: dict[str, tuple], target: str) -> Point:
    """Resolve a location's coordinates, visiting only what it needs.

    Use an explicit post-order DFS stack so deep dependency chains cannot hit
    the recursion limit; a node is computed once all its dependencies are.
    """
    known: dict[str, Point] = {}
    on_stack: set[str] = set()
    stack = [target]
    while stack:
        name = stack[-1]
        if name in known:
            stack.pop()
            continue
        pending = [d for d in deps(rules[name]) if d not in known]
        if pending:
            if name in on_stack:
                raise ValueError(f"Cycle detected at {name}")
            on_stack.add(name)
            stack.extend(pending)
            continue
        stack.pop()
        on_stack.discard(name)
        match rules[name]:
            case ("at", pt):
                known[name] = pt
            case ("offset", (dx, dy), ref):
                rx, ry = known[ref]
                known[name] = (rx + dx, ry + dy)
            case ("between", a, b):
                ax, ay = known[a]
                bx, by = known[b]
                known[name] = ((ax + bx) / 2, (ay + by) / 2)
    return known[target]


def fmt(value: Fraction) -> str:
    """Format a coordinate, as an integer when it is whole."""
    return str(value.numerator) if value.denominator == 1 else str(value)


def part_one(text: str) -> int | str:
    """Return the SHOVEL coordinates as 'x,y'."""
    x, y = resolve(parse(text), "SHOVEL")
    return f"{fmt(x)},{fmt(y)}"


def to_equation(name: str, rule: tuple) -> Equation:
    """Express one instruction as a linear equation over location points."""
    zero = Fraction(0)
    match rule:
        case ("at", pt):
            return {name: Fraction(1)}, pt
        case ("offset", (dx, dy), ref):
            coeffs = {name: Fraction(1)}
            coeffs[ref] = coeffs.get(ref, zero) - 1
            return coeffs, (Fraction(dx), Fraction(dy))
        case ("between", a, b):
            # 2 * name - a - b == 0; accumulate in case names repeat.
            coeffs = {name: Fraction(2)}
            coeffs[a] = coeffs.get(a, zero) - 1
            coeffs[b] = coeffs.get(b, zero) - 1
            return coeffs, (zero, zero)
    raise ValueError(f"Bad rule: {rule!r}")


def solve_linear(equations: list[Equation], target: str) -> Point:
    """Solve for one location using every equation, in any direction.

    Run incremental exact Gauss-Jordan elimination. Each pivot row is kept
    as `pivot + sum(rest) == rhs`, where `rest` only mentions free
    (non-pivot) names, so reducing a new equation needs one substitution
    per pivot it mentions. `users` indexes which pivot rows mention each
    free name so a new pivot can be eliminated from just those rows. The
    target is determined once its pivot row has no free names left.

    Raises:
        ValueError: If the equations are inconsistent or do not pin down
            the target.
    """
    zero = Fraction(0)
    pivots: dict[str, tuple[dict[str, Fraction], list[Fraction]]] = {}
    users: dict[str, set[str]] = {}

    for coeffs, (cx, cy) in equations:
        row = {k: v for k, v in coeffs.items() if v}
        rhs = [cx, cy]
        for var in [v for v in row if v in pivots]:
            factor = row.pop(var)
            rest, prhs = pivots[var]
            for k, val in rest.items():
                new = row.get(k, zero) - factor * val
                if new:
                    row[k] = new
                else:
                    row.pop(k, None)
            rhs[0] -= factor * prhs[0]
            rhs[1] -= factor * prhs[1]
        if not row:
            if rhs[0] or rhs[1]:
                raise ValueError("Inconsistent location instructions")
            continue

        # Normalise on a new pivot name and remove it from older rows.
        new_pivot = target if target in row else next(iter(row))
        scale = row.pop(new_pivot)
        row = {k: v / scale for k, v in row.items()}
        rhs = [rhs[0] / scale, rhs[1] / scale]
        for owner in users.pop(new_pivot, set()):
            orest, orhs = pivots[owner]
            factor = orest.pop(new_pivot)
            for k, val in row.items():
                new = orest.get(k, zero) - factor * val
                if new:
                    if k not in orest:
                        users.setdefault(k, set()).add(owner)
                    orest[k] = new
                else:
                    orest.pop(k, None)
                    users[k].discard(owner)
            orhs[0] -= factor * rhs[0]
            orhs[1] -= factor * rhs[1]
        for k in row:
            users.setdefault(k, set()).add(new_pivot)
        pivots[new_pivot] = (row, rhs)

    if target not in pivots or pivots[target][0]:
        raise ValueError(f"{target} is not uniquely determined")
    x, y = pivots[target][1]
    return x, y


def part_two(text: str) -> int | str:
    """Return the X coordinates as 'x,y'.

    The instructions repeat names, and X hangs off names that are never
    defined directly, so treat every line as a linear constraint and solve
    the whole system rather than following one rule per name.
    """
    equations = [to_equation(n, r) for n, r in iter_rules(text)]
    x, y = solve_linear(equations, "X")
    return f"{fmt(x)},{fmt(y)}"


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
