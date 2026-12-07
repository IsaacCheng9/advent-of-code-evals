"""Advent of Code 2026 Day 7: Lava Flows."""

from collections import defaultdict, deque
from math import gcd
from pathlib import Path

type Coord = tuple[int, int]
type Equation = (
    tuple[str, str, int, int]
    | tuple[str, str, str, int, int]
    | tuple[str, str, str, str]
)


def _parse_instructions(
    text: str,
) -> tuple[list[Equation], dict[str, list[int]]]:
    """Parse location instructions into equations and variable adjacency.

    Args:
        text: Raw puzzle input containing one location instruction per line.

    Returns:
        A pair of the parsed equation list and a mapping from each location
        name to the indices of equations referencing it.

    Raises:
        ValueError: If any non-empty line does not match a known instruction.
    """
    equations: list[Equation] = []
    adj: dict[str, list[int]] = defaultdict(list)

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        idx = len(equations)
        match line.split():
            case [name, "is", "at", coords]:
                x_str, y_str = coords.split(",")
                equations.append(("at", name, int(x_str), int(y_str)))
                adj[name].append(idx)
            case [target, "is", delta, "from", base]:
                dx_str, dy_str = delta.split(",")
                equations.append(("from", target, base, int(dx_str), int(dy_str)))
                adj[target].append(idx)
                adj[base].append(idx)
            case [mid, "is", "between", left, "and", right]:
                equations.append(("between", mid, left, right))
                adj[mid].append(idx)
                adj[left].append(idx)
                adj[right].append(idx)
            case _:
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


def _propagate_known(
    equations: list[Equation],
    adj: dict[str, list[int]],
    component_eqs: set[int],
) -> dict[str, Coord]:
    """Resolve integer coordinates in a component via worklist propagation.

    Any midpoint with an odd coordinate sum is deferred to the exact linear
    solver so propagation stays in integer arithmetic.
    """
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
            record(eq[1], (eq[2], eq[3]))

    while queue:
        var = queue.popleft()
        for eq_idx in adj.get(var, ()):
            if eq_idx not in component_eqs:
                continue
            match equations[eq_idx]:
                case ("from", target, base, dx, dy):
                    if base in known:
                        bx, by = known[base]
                        record(target, (bx + dx, by + dy))
                    elif target in known:
                        tx, ty = known[target]
                        record(base, (tx - dx, ty - dy))
                case ("between", mid, left, right):
                    if left in known and right in known:
                        lx, ly = known[left]
                        rx, ry = known[right]
                        sx, sy = lx + rx, ly + ry
                        if sx % 2 == 0 and sy % 2 == 0:
                            record(mid, (sx // 2, sy // 2))
                        elif mid in known:
                            raise ValueError(f"Contradictory coordinates for {mid}")
                    elif mid in known and left in known:
                        mx, my = known[mid]
                        lx, ly = known[left]
                        record(right, (2 * mx - lx, 2 * my - ly))
                    elif mid in known and right in known:
                        mx, my = known[mid]
                        rx, ry = known[right]
                        record(left, (2 * mx - rx, 2 * my - ry))

    return known


def _solve_target_linear(
    target: str,
    equations: list[Equation],
    adj: dict[str, list[int]],
    known: dict[str, Coord],
) -> Coord:
    """Solve for target using exact sparse integer row-echelon elimination.

    Unknowns in target's remaining connected component are ordered by reverse
    BFS distance from target so that target occupies the final column. In row
    echelon form, target is uniquely determined if and only if that final
    column acquires a pivot, avoiding back-substitution and Gauss-Jordan work.

    Args:
        target: Unresolved location name to solve for.
        equations: All parsed equations.
        adj: Variable-to-equation-index adjacency map.
        known: Coordinates already resolved by propagation.

    Returns:
        The exact integer (x, y) coordinates of target.

    Raises:
        ValueError: If the system is inconsistent, target is underdetermined,
            or target has non-integer coordinates.
    """
    order: list[str] = []
    seen_vars = {target}
    active_eqs: list[int] = []
    seen_eqs: set[int] = set()
    queue = deque([target])

    while queue:
        var = queue.popleft()
        order.append(var)
        for eq_idx in adj.get(var, ()):
            if eq_idx in seen_eqs:
                continue
            seen_eqs.add(eq_idx)
            active_eqs.append(eq_idx)
            for neighbour in _equation_vars(equations[eq_idx]):
                if neighbour not in known and neighbour not in seen_vars:
                    seen_vars.add(neighbour)
                    queue.append(neighbour)

    order.reverse()
    var_idx = {var: idx for idx, var in enumerate(order)}
    target_col = len(order) - 1

    # Map each pivot column to (row_coeffs, rhs_x, rhs_y) with integer entries.
    pivots: dict[int, tuple[dict[int, int], int, int]] = {}

    for eq_idx in active_eqs:
        coeffs: dict[int, int] = {}
        rx = 0
        ry = 0

        match equations[eq_idx]:
            case ("at", name, x, y):
                terms: tuple[tuple[str, int], ...] = ((name, 1),)
                rx, ry = x, y
            case ("from", dst, base, dx, dy):
                terms = ((dst, 1), (base, -1))
                rx, ry = dx, dy
            case ("between", mid, left, right):
                terms = ((mid, 2), (left, -1), (right, -1))

        for var, coeff in terms:
            if var in known:
                kx, ky = known[var]
                rx -= coeff * kx
                ry -= coeff * ky
            else:
                col = var_idx[var]
                updated = coeffs.get(col, 0) + coeff
                if updated:
                    coeffs[col] = updated
                else:
                    coeffs.pop(col, None)

        while coeffs:
            pcol = min(coeffs)
            if pcol not in pivots:
                divisor = gcd(rx, ry, *coeffs.values())
                if divisor > 1:
                    coeffs = {c: v // divisor for c, v in coeffs.items()}
                    rx //= divisor
                    ry //= divisor
                pivots[pcol] = (coeffs, rx, ry)
                break

            p_coeffs, p_rx, p_ry = pivots[pcol]
            a = coeffs[pcol]
            b = p_coeffs[pcol]
            common = gcd(a, b)
            scale_row = b // common
            scale_piv = a // common

            if scale_row != 1:
                for col in coeffs:
                    coeffs[col] *= scale_row
                rx *= scale_row
                ry *= scale_row

            for col, val in p_coeffs.items():
                updated = coeffs.get(col, 0) - scale_piv * val
                if updated:
                    coeffs[col] = updated
                else:
                    coeffs.pop(col, None)
            rx -= scale_piv * p_rx
            ry -= scale_piv * p_ry
        else:
            if rx != 0 or ry != 0:
                raise ValueError("Inconsistent linear system")

    if target_col not in pivots:
        raise ValueError(f"Could not determine coordinates of {target}")

    p_coeffs, rx, ry = pivots[target_col]
    pivot_val = p_coeffs[target_col]
    if rx % pivot_val != 0 or ry % pivot_val != 0:
        raise ValueError(
            f"Non-integer coordinates for {target}: {rx}/{pivot_val},{ry}/{pivot_val}"
        )

    return rx // pivot_val, ry // pivot_val


def _solve_location(text: str, target: str) -> str:
    """Return the 'x,y' coordinates of target from location instructions."""
    equations, adj = _parse_instructions(text)
    if target not in adj:
        raise ValueError(f"Could not determine coordinates of {target}")

    component_eqs = _component_equations(target, equations, adj)
    known = _propagate_known(equations, adj, component_eqs)
    if target in known:
        x, y = known[target]
    else:
        x, y = _solve_target_linear(target, equations, adj, known)

    return f"{x},{y}"


def part_one(text: str) -> str:
    """Return the 'x,y' coordinates of the SHOVEL location."""
    return _solve_location(text, "SHOVEL")


def part_two(text: str) -> str:
    """Return the 'x,y' coordinates of the X location."""
    return _solve_location(text, "X")


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
