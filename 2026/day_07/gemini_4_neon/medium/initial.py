"""Advent of Code 2026 Day 7: Lava Flows."""

import re
from collections import defaultdict, deque
from fractions import Fraction
from pathlib import Path

type Coord = tuple[Fraction, Fraction]
type Equation = (
    tuple[str, str, int, int]
    | tuple[str, str, str, int, int]
    | tuple[str, str, str, str]
)

AT_RE = re.compile(r"^([A-Z]+) is at (-?\d+),(-?\d+)$")
FROM_RE = re.compile(r"^([A-Z]+) is ([+-]?\d+),([+-]?\d+) from ([A-Z]+)$")
BETWEEN_RE = re.compile(r"^([A-Z]+) is between ([A-Z]+) and ([A-Z]+)$")


def _parse_instructions(
    text: str,
) -> tuple[list[Equation], dict[str, list[int]]]:
    """Parse location instructions into equations and variable adjacency."""
    equations: list[Equation] = []
    adj: dict[str, list[int]] = defaultdict(list)

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        idx = len(equations)
        if match := AT_RE.fullmatch(line):
            name, x, y = match.group(1), int(match.group(2)), int(match.group(3))
            equations.append(("at", name, x, y))
            adj[name].append(idx)
        elif match := FROM_RE.fullmatch(line):
            target = match.group(1)
            dx, dy = int(match.group(2)), int(match.group(3))
            base = match.group(4)
            equations.append(("from", target, base, dx, dy))
            adj[target].append(idx)
            adj[base].append(idx)
        elif match := BETWEEN_RE.fullmatch(line):
            mid, left, right = match.group(1), match.group(2), match.group(3)
            equations.append(("between", mid, left, right))
            adj[mid].append(idx)
            adj[left].append(idx)
            adj[right].append(idx)
        else:
            raise ValueError(f"Unrecognised instruction: {line!r}")

    return equations, adj


def _equation_vars(eq: Equation) -> tuple[str, ...]:
    """Return all location names referenced by an equation."""
    if eq[0] == "at":
        return (eq[1],)
    if eq[0] == "from":
        return (eq[1], eq[2])
    return (eq[1], eq[2], eq[3])


def _component_equations(
    target: str,
    equations: list[Equation],
    adj: dict[str, list[int]],
) -> set[int]:
    """Return equation indices in the connected component of target."""
    seen_vars = {target}
    seen_eqs: set[int] = set()
    queue = deque([target])

    while queue:
        var = queue.popleft()
        for eq_idx in adj.get(var, ()):
            if eq_idx in seen_eqs:
                continue
            seen_eqs.add(eq_idx)
            for neighbour in _equation_vars(equations[eq_idx]):
                if neighbour not in seen_vars:
                    seen_vars.add(neighbour)
                    queue.append(neighbour)

    return seen_eqs


def _solve_component(
    equations: list[Equation],
    adj: dict[str, list[int]],
    component_eqs: set[int],
) -> dict[str, Coord]:
    """Resolve coordinates in a component via worklist propagation."""
    known: dict[str, Coord] = {}
    queue: deque[str] = deque()

    def record(name: str, coord: Coord) -> None:
        if name in known:
            if known[name] != coord:
                raise ValueError(
                    f"Contradictory coordinates for {name}: {known[name]} vs {coord}"
                )
            return
        known[name] = coord
        queue.append(name)

    for eq_idx in component_eqs:
        eq = equations[eq_idx]
        if eq[0] == "at":
            _, name, x, y = eq
            record(name, (Fraction(x), Fraction(y)))

    while queue:
        var = queue.popleft()
        for eq_idx in adj.get(var, ()):
            if eq_idx not in component_eqs:
                continue
            eq = equations[eq_idx]
            if eq[0] == "from":
                _, target, base, dx, dy = eq
                if base in known and target not in known:
                    bx, by = known[base]
                    record(target, (bx + dx, by + dy))
                elif target in known and base not in known:
                    tx, ty = known[target]
                    record(base, (tx - dx, ty - dy))
            elif eq[0] == "between":
                _, mid, left, right = eq
                if left in known and right in known and mid not in known:
                    lx, ly = known[left]
                    rx, ry = known[right]
                    record(mid, ((lx + rx) / 2, (ly + ry) / 2))
                elif mid in known and left in known and right not in known:
                    mx, my = known[mid]
                    lx, ly = known[left]
                    record(right, (2 * mx - lx, 2 * my - ly))
                elif mid in known and right in known and left not in known:
                    mx, my = known[mid]
                    rx, ry = known[right]
                    record(left, (2 * mx - rx, 2 * my - ry))

    return known


def _solve_linear_system(
    equations: list[Equation],
    component_eqs: set[int],
    known: dict[str, Coord],
) -> dict[str, Coord]:
    """Solve remaining uniquely determined coordinates via sparse Gauss-Jordan."""
    unknowns = sorted(
        {
            var
            for eq_idx in component_eqs
            for var in _equation_vars(equations[eq_idx])
            if var not in known
        }
    )
    if not unknowns:
        return known

    var_idx = {var: idx for idx, var in enumerate(unknowns)}
    pivots: dict[int, tuple[dict[int, Fraction], Fraction, Fraction]] = {}

    for eq_idx in component_eqs:
        eq = equations[eq_idx]
        coeffs: dict[int, Fraction] = {}
        rx = Fraction(0)
        ry = Fraction(0)

        if eq[0] == "at":
            _, name, x, y = eq
            terms: tuple[tuple[str, int], ...] = ((name, 1),)
            rx, ry = Fraction(x), Fraction(y)
        elif eq[0] == "from":
            _, target, base, dx, dy = eq
            terms = ((target, 1), (base, -1))
            rx, ry = Fraction(dx), Fraction(dy)
        else:
            _, mid, left, right = eq
            terms = ((mid, 2), (left, -1), (right, -1))

        for var, coeff in terms:
            if var in known:
                kx, ky = known[var]
                rx -= coeff * kx
                ry -= coeff * ky
            else:
                col = var_idx[var]
                updated = coeffs.get(col, Fraction(0)) + coeff
                if updated == 0:
                    coeffs.pop(col, None)
                else:
                    coeffs[col] = updated

        while True:
            pcol = next((col for col in coeffs if col in pivots), None)
            if pcol is None:
                break
            factor = coeffs[pcol]
            p_coeffs, p_rx, p_ry = pivots[pcol]
            for col, val in p_coeffs.items():
                updated = coeffs.get(col, Fraction(0)) - factor * val
                if updated == 0:
                    coeffs.pop(col, None)
                else:
                    coeffs[col] = updated
            rx -= factor * p_rx
            ry -= factor * p_ry

        if not coeffs:
            if rx != 0 or ry != 0:
                raise ValueError("Inconsistent linear system")
            continue

        pcol = next(iter(coeffs))
        pval = coeffs[pcol]
        if pval != 1:
            coeffs = {col: val / pval for col, val in coeffs.items()}
            rx /= pval
            ry /= pval

        # Eliminate the new pivot column from all existing pivot rows to keep
        # the basis in reduced row echelon form (up to column permutation).
        for other_col, (o_coeffs, o_rx, o_ry) in list(pivots.items()):
            if pcol in o_coeffs:
                factor = o_coeffs[pcol]
                for col, val in coeffs.items():
                    updated = o_coeffs.get(col, Fraction(0)) - factor * val
                    if updated == 0:
                        o_coeffs.pop(col, None)
                    else:
                        o_coeffs[col] = updated
                pivots[other_col] = (
                    o_coeffs,
                    o_rx - factor * rx,
                    o_ry - factor * ry,
                )

        pivots[pcol] = (coeffs, rx, ry)

    for col, (coeffs, rx, ry) in pivots.items():
        if len(coeffs) == 1:
            known[unknowns[col]] = (rx, ry)

    return known


def _solve_location(text: str, target: str) -> str:
    """Return the 'x,y' coordinates of target from location instructions."""
    equations, adj = _parse_instructions(text)
    component_eqs = _component_equations(target, equations, adj)
    known = _solve_component(equations, adj, component_eqs)
    if target not in known:
        known = _solve_linear_system(equations, component_eqs, known)

    if target not in known:
        raise ValueError(f"Could not determine coordinates of {target}")

    x, y = known[target]
    if x.denominator != 1 or y.denominator != 1:
        raise ValueError(f"Non-integer coordinates for {target}: {x},{y}")

    return f"{x.numerator},{y.numerator}"


def part_one(text: str) -> int | str:
    """Return the 'x,y' coordinates of the SHOVEL location."""
    return _solve_location(text, "SHOVEL")


def part_two(text: str) -> int | str | None:
    """Return the 'x,y' coordinates of the X location."""
    return _solve_location(text, "X")


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
