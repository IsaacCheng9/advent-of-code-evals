"""Generality audit specification for Advent of Code 2026 Day 7: Lava Flows."""

from __future__ import annotations

import random
import re
from dataclasses import dataclass
from fractions import Fraction

from scripts.generality.spec import DayAuditSpec, Part, TestCase, Tier

# Worked example verbatim from 2026/day_07/problem.txt (Part 1 only).
_WORKED_EXAMPLE_P1 = """\
A is at 10606,13707
B is +17,-161 from A
C is -91,+60 from D
E is at 10379,13888
G is +0,-0 from H
SHOVEL is between F and C
F is at 9960,13817
D is between E and B
"""

_AT_RE = re.compile(r"^([A-Z]+) is at ([+-]?\d+),([+-]?\d+)$")
_OFFSET_RE = re.compile(r"^([A-Z]+) is ([+-]?\d+),([+-]?\d+) from ([A-Z]+)$")
_BETWEEN_RE = re.compile(r"^([A-Z]+) is between ([A-Z]+) and ([A-Z]+)$")

type _LinearRow = tuple[dict[str, Fraction], Fraction, Fraction]
type _Point = tuple[Fraction, Fraction]


@dataclass(frozen=True, slots=True)
class _PlantedCase:
    """Test case paired with a consistent coordinate witness."""

    case: TestCase
    witness: dict[str, _Point]


def _parse_equations(text: str) -> list[_LinearRow]:
    """Parse location instructions into linear equations over Fraction.

    Each instruction constrains both X and Y with the same left-hand-side
    coefficients:
      - ``A is at x,y`` -> ``1*A = (x, y)``
      - ``A is dx,dy from B`` -> ``1*A - 1*B = (dx, dy)``
      - ``A is between B and C`` -> ``2*A - 1*B - 1*C = (0, 0)``

    Args:
        text: Raw puzzle input text.

    Returns:
        List of ``(coeffs, rhs_x, rhs_y)`` tuples for all non-blank lines.

    Raises:
        ValueError: If any non-blank line does not match the Day 7 grammar.
    """
    rows: list[_LinearRow] = []
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        if match := _AT_RE.fullmatch(line):
            name, x_str, y_str = match.groups()
            rows.append(
                ({name: Fraction(1)}, Fraction(int(x_str)), Fraction(int(y_str)))
            )
            continue
        if match := _OFFSET_RE.fullmatch(line):
            lhs, dx_str, dy_str, rhs = match.groups()
            coeffs: dict[str, Fraction] = {lhs: Fraction(1)}
            updated = coeffs.get(rhs, Fraction(0)) - Fraction(1)
            if updated == 0:
                coeffs.pop(rhs, None)
            else:
                coeffs[rhs] = updated
            rows.append((coeffs, Fraction(int(dx_str)), Fraction(int(dy_str))))
            continue
        if match := _BETWEEN_RE.fullmatch(line):
            mid, left, right = match.groups()
            coeffs = {mid: Fraction(2)}
            for endpoint in (left, right):
                updated = coeffs.get(endpoint, Fraction(0)) - Fraction(1)
                if updated == 0:
                    coeffs.pop(endpoint, None)
                else:
                    coeffs[endpoint] = updated
            rows.append((coeffs, Fraction(0), Fraction(0)))
            continue
        raise ValueError(f"Unrecognized Day 7 rule on line {line_no}: {line!r}")
    return rows


def _solve_target(text: str, target: str) -> str:
    """Solve the linear location system exactly via sparse Fraction RREF.

    Maintains a reduced row-echelon basis where each pivot variable has
    coefficient 1 in its own row and 0 in every other pivot row. Because all
    free variables remain explicit in every pivot row, ``target`` is uniquely
    determined by the system if and only if ``target`` is a pivot variable
    whose RREF row contains no other variables.

    Args:
        text: Raw puzzle input text containing Day 7 location instructions.
        target: Capital-letter location name to solve for.

    Returns:
        Coordinate string formatted as ``x,y`` with exact integers.

    Raises:
        ValueError: If the system is inconsistent, ``target`` is not uniquely
            determined, or ``target`` resolves to non-integer coordinates.
    """
    rows = _parse_equations(text)
    pivots: dict[str, _LinearRow] = {}
    col_rows: dict[str, set[str]] = {}

    for raw_coeffs, rx, ry in rows:
        coeffs = dict(raw_coeffs)
        # Reduce incoming equation against existing pivot rows.
        while True:
            hit = next((var for var in coeffs if var in pivots), None)
            if hit is None:
                break
            factor = coeffs.pop(hit)
            p_coeffs, p_rx, p_ry = pivots[hit]
            rx -= factor * p_rx
            ry -= factor * p_ry
            for p_var, p_val in p_coeffs.items():
                if p_var == hit:
                    continue
                new_val = coeffs.get(p_var, Fraction(0)) - factor * p_val
                if new_val == 0:
                    coeffs.pop(p_var, None)
                else:
                    coeffs[p_var] = new_val

        if not coeffs:
            if rx != 0 or ry != 0:
                raise ValueError(f"Inconsistent linear system: 0 = ({rx}, {ry})")
            continue

        # Pick the variable in the fewest existing rows to limit fill-in.
        pivot_var = min(coeffs, key=lambda var: len(col_rows.get(var, ())))
        scale = coeffs[pivot_var]
        if scale != 1:
            coeffs = {var: val / scale for var, val in coeffs.items()}
            rx /= scale
            ry /= scale

        # Eliminate pivot_var from all existing pivot rows to keep full RREF.
        affected = list(col_rows.get(pivot_var, ()))
        for existing_pivot in affected:
            e_coeffs, e_rx, e_ry = pivots[existing_pivot]
            factor = e_coeffs.pop(pivot_var)
            col_rows[pivot_var].discard(existing_pivot)
            e_rx -= factor * rx
            e_ry -= factor * ry
            for n_var, n_val in coeffs.items():
                if n_var == pivot_var:
                    continue
                new_val = e_coeffs.get(n_var, Fraction(0)) - factor * n_val
                if new_val == 0:
                    if n_var in e_coeffs:
                        del e_coeffs[n_var]
                        col_rows[n_var].discard(existing_pivot)
                else:
                    if n_var not in e_coeffs:
                        col_rows.setdefault(n_var, set()).add(existing_pivot)
                    e_coeffs[n_var] = new_val
            pivots[existing_pivot] = (e_coeffs, e_rx, e_ry)

        pivots[pivot_var] = (coeffs, rx, ry)
        for n_var in coeffs:
            if n_var != pivot_var:
                col_rows.setdefault(n_var, set()).add(pivot_var)

    if target not in pivots:
        raise ValueError(f"Target {target!r} is not uniquely determined")
    t_coeffs, tx, ty = pivots[target]
    if len(t_coeffs) != 1:
        raise ValueError(
            f"Target {target!r} depends on free variables: {sorted(t_coeffs)}"
        )
    if tx.denominator != 1 or ty.denominator != 1:
        raise ValueError(
            f"Target {target!r} resolved to non-integer coordinates ({tx}, {ty})"
        )
    return f"{tx.numerator},{ty.numerator}"


def oracle_part_one(text: str) -> str:
    """Solve Day 7 Part 1 for the coordinates of SHOVEL.

    Args:
        text: Raw puzzle input text.

    Returns:
        Integer coordinate string ``x,y`` for ``SHOVEL``.
    """
    return _solve_target(text, "SHOVEL")


def oracle_part_two(text: str) -> str:
    """Solve Day 7 Part 2 for the coordinates of X.

    Args:
        text: Raw puzzle input text.

    Returns:
        Integer coordinate string ``x,y`` for ``X``.
    """
    return _solve_target(text, "X")


def _fmt_at(name: str, pt: _Point) -> str:
    """Format an exact integer anchor instruction."""
    x, y = pt
    if x.denominator != 1 or y.denominator != 1:
        raise ValueError(f"Anchor {name!r} requires integer coords, got {pt}")
    return f"{name} is at {x.numerator},{y.numerator}"


def _fmt_offset(lhs: str, rhs: str, lhs_pt: _Point, rhs_pt: _Point) -> str:
    """Format an exact signed offset instruction ``lhs is dx,dy from rhs``."""
    dx = lhs_pt[0] - rhs_pt[0]
    dy = lhs_pt[1] - rhs_pt[1]
    if dx.denominator != 1 or dy.denominator != 1:
        raise ValueError(f"Offset {lhs!r}->{rhs!r} must be integer, got {dx},{dy}")
    return f"{lhs} is {dx.numerator:+d},{dy.numerator:+d} from {rhs}"


def _fmt_between(mid: str, left: str, right: str) -> str:
    """Format a midpoint instruction ``mid is between left and right``."""
    return f"{mid} is between {left} and {right}"


def _int_point(x: int, y: int) -> _Point:
    """Create an exact integer Fraction point."""
    return (Fraction(x), Fraction(y))


def _mint_names(prefix: str, count: int) -> list[str]:
    """Generate distinct capital-letter location names."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWYZ"
    base = len(alphabet)
    names: list[str] = []
    for idx in range(count):
        n = idx
        suffix = []
        for _ in range(3):
            suffix.append(alphabet[n % base])
            n //= base
        names.append(f"{prefix}{''.join(reversed(suffix))}")
    return names


def _parity_offset(rng: random.Random, bound: int, want_parity: int) -> int:
    """Return a random integer in [-bound, bound] with the requested parity."""
    val = rng.randint(-bound, bound)
    if val % 2 != want_parity:
        val = val + 1 if val < bound else val - 1
    return val


def _build_acyclic_dag(
    target: str,
    prefix: str,
    size: int,
    rng: random.Random,
    *,
    coord_min: int = 8500,
    coord_max: int = 19500,
    offset_bound: int = 350,
) -> tuple[list[str], dict[str, _Point]]:
    """Build a uniquely solvable multi-layer acyclic DAG feeding target.

    Every node in the DAG has exactly one rule with itself on the LHS, matching
    the SHOVEL component structure in 2026/day_07/input.txt. Unconsumed
    frontier nodes are advanced in FIFO order through ``from`` offsets,
    DAG-sharing ``between`` midpoints, and frontier-merging ``between``
    midpoints so ``target`` transitively depends on all ``size - 1`` other
    nodes at substantial depth.

    Args:
        target: Name of the final DAG node to solve for.
        prefix: Capital-letter prefix for internal node names.
        size: Total number of variables in the DAG (must be >= 6).
        rng: Seeded random generator.
        coord_min: Minimum anchor coordinate.
        coord_max: Maximum anchor coordinate.
        offset_bound: Maximum absolute offset magnitude (must be >= 1).

    Returns:
        Tuple of ``(rules, coords)`` where ``coords`` maps every variable to
        its exact planted Fraction coordinate pair.
    """
    node_names = _mint_names(prefix, size - 1) + [target]
    anchor_count = max(2, min(size // 5, 20, (size + 2) // 3))
    coords: dict[str, _Point] = {}
    rules: list[str] = []

    for name in node_names[:anchor_count]:
        pt = _int_point(
            rng.randint(coord_min, coord_max),
            rng.randint(coord_min, coord_max),
        )
        coords[name] = pt
        rules.append(_fmt_at(name, pt))

    def parity(node: str) -> tuple[int, int]:
        px, py = coords[node]
        return (px.numerator % 2, py.numerator % 2)

    def find_frontier_pair(nodes: list[str]) -> tuple[int, int] | None:
        seen: dict[tuple[int, int], int] = {}
        for i, node in enumerate(nodes):
            key = parity(node)
            if key in seen:
                return (seen[key], i)
            seen[key] = i
        return None

    frontier = list(node_names[:anchor_count])
    consumed: list[str] = []

    for idx in range(anchor_count, size):
        name = node_names[idx]
        rem = size - idx
        f_len = len(frontier)

        if rem == 1:
            # Final target merges the last two same-parity frontier roots.
            left, right = frontier.pop(0), frontier.pop(0)
            lx, ly = coords[left]
            rx, ry = coords[right]
            coords[name] = ((lx + rx) / 2, (ly + ry) / 2)
            rules.append(_fmt_between(name, left, right))
            consumed.extend((left, right))
            frontier.append(name)
            continue

        pair = find_frontier_pair(frontier)
        must_align = (f_len == 2 and rem == 2) or (
            pair is None and rem <= 2 * f_len - 2
        )
        if must_align:
            left = frontier.pop(0)
            partner = frontier[0]
            lx, ly = coords[left]
            px, py = coords[partner]
            dx = _parity_offset(rng, offset_bound, (px - lx).numerator % 2)
            dy = _parity_offset(rng, offset_bound, (py - ly).numerator % 2)
            coords[name] = (lx + dx, ly + dy)
            rules.append(_fmt_offset(name, left, coords[name], coords[left]))
            consumed.append(left)
            frontier.append(name)
            continue

        merge_prob = (f_len - 2) / max(1, rem - 1)
        must_merge = f_len > 2 and rem <= 2 * f_len - 2
        if f_len > 2 and pair is not None and (must_merge or rng.random() < merge_prob):
            i, j = pair
            right = frontier.pop(j)
            left = frontier.pop(i)
            lx, ly = coords[left]
            rx, ry = coords[right]
            coords[name] = ((lx + rx) / 2, (ly + ry) / 2)
            rules.append(_fmt_between(name, left, right))
            consumed.extend((left, right))
            frontier.append(name)
            continue

        # Advance the oldest frontier node via DAG-sharing midpoint or offset.
        left = frontier.pop(0)
        lx, ly = coords[left]
        left_parity = parity(left)
        shared_cands = [cand for cand in consumed if parity(cand) == left_parity]
        if shared_cands and rng.random() < 0.45:
            partner = rng.choice(shared_cands)
            rx, ry = coords[partner]
            coords[name] = ((lx + rx) / 2, (ly + ry) / 2)
            rules.append(_fmt_between(name, left, partner))
        else:
            dx = rng.randint(-offset_bound, offset_bound)
            dy = rng.randint(-offset_bound, offset_bound)
            coords[name] = (lx + dx, ly + dy)
            rules.append(_fmt_offset(name, left, coords[name], coords[left]))
        consumed.append(left)
        frontier.append(name)

    return rules, coords


def _build_coupled_component(
    target: str,
    prefix: str,
    cycle_len: int,
    extra_nodes: int,
    rng: random.Random,
    *,
    coord_min: int = 8500,
    coord_max: int = 19500,
    offset_bound: int = 350,
    include_underdetermined_tail: bool = False,
) -> tuple[list[str], dict[str, _Point]]:
    """Build a coupled linear component that stalls 1-unknown substitution.

    Constructs a nonsingular cycle of ``cycle_len`` variables linked by
    ``between`` and ``from`` equations (determinant ``2^m - 1 != 0`` for
    ``m >= 1`` midpoint equations), with external nodes fed by anchors and DAG
    chains. Rewrites one cycle offset from the opposite side so the component
    contains both zero-LHS and multi-LHS variables like input.txt's X graph.

    Args:
        target: Target location name placed inside the coupled subsystem.
        prefix: Capital-letter prefix for helper node names.
        cycle_len: Number of variables in the core coupled cycle (>= 3).
        extra_nodes: Number of additional helper nodes feeding the cycle.
        rng: Seeded random generator.
        coord_min: Minimum planted coordinate value.
        coord_max: Maximum planted coordinate value.
        offset_bound: Maximum absolute offset for DAG feeders.
        include_underdetermined_tail: Whether to attach an underdetermined
            two-variable branch to ``target`` (like input.txt's X component).

    Returns:
        Tuple of ``(rules, coords)`` where ``coords`` is an exact consistent
        coordinate assignment for every variable in the component.
    """
    cycle_vars = [target] + _mint_names(f"{prefix}C", cycle_len - 1)
    coords: dict[str, _Point] = {}
    for var in cycle_vars:
        coords[var] = _int_point(
            rng.randint(coord_min, coord_max),
            rng.randint(coord_min, coord_max),
        )

    rules: list[str] = []
    source_names = _mint_names(f"{prefix}S", cycle_len)
    source_anchors: list[str] = []

    # Cycle edges: every equation involves two cycle variables, so iterative
    # 1-unknown substitution (forward or bidirectional) makes zero progress.
    for idx in range(cycle_len):
        curr = cycle_vars[idx]
        nxt = cycle_vars[(idx + 1) % cycle_len]
        if idx == cycle_len - 1:
            # Flip LHS to cycle_vars[0] so the component mixes zero-LHS and
            # multi-LHS variables like input.txt's X component.
            rules.append(_fmt_offset(nxt, curr, coords[nxt], coords[curr]))
        else:
            # Midpoint rule: curr is between nxt and src => src = 2*curr - nxt.
            src = source_names[idx]
            cx, cy = coords[curr]
            nx, ny = coords[nxt]
            coords[src] = (2 * cx - nx, 2 * cy - ny)
            rules.append(_fmt_between(curr, nxt, src))
            source_anchors.append(src)

    # Expand each cycle source through a small reverse-derived chain/anchor set
    # so the component reaches the requested size with a mix of rule types.
    feeder_pool = _mint_names(f"{prefix}F", max(0, extra_nodes))
    pool_idx = 0
    for src in source_anchors:
        steps = 0
        if pool_idx < len(feeder_pool):
            steps = min(
                len(feeder_pool) - pool_idx,
                max(1, extra_nodes // max(1, len(source_anchors))),
            )
        cur = src
        for _ in range(steps):
            if pool_idx >= len(feeder_pool):
                break
            helper = feeder_pool[pool_idx]
            pool_idx += 1
            cx, cy = coords[cur]
            if pool_idx < len(feeder_pool) and rng.random() < 0.45:
                # Split cur as midpoint of helper and partner.
                partner = feeder_pool[pool_idx]
                pool_idx += 1
                dx = rng.randint(-offset_bound, offset_bound)
                dy = rng.randint(-offset_bound, offset_bound)
                coords[helper] = (cx + dx, cy + dy)
                coords[partner] = (cx - dx, cy - dy)
                rules.append(_fmt_between(cur, helper, partner))
                rules.append(_fmt_at(partner, coords[partner]))
                cur = helper
            else:
                dx = rng.randint(-offset_bound, offset_bound)
                dy = rng.randint(-offset_bound, offset_bound)
                coords[helper] = (cx - dx, cy - dy)
                rules.append(_fmt_offset(cur, helper, coords[cur], coords[helper]))
                cur = helper
        rules.append(_fmt_at(cur, coords[cur]))

    # Use any remaining feeder nodes as extra coupled/derived clutter.
    known_names = list(coords)
    while pool_idx < len(feeder_pool):
        extra = feeder_pool[pool_idx]
        pool_idx += 1
        base = rng.choice(known_names)
        bx, by = coords[base]
        dx = rng.randint(-offset_bound, offset_bound)
        dy = rng.randint(-offset_bound, offset_bound)
        coords[extra] = (bx + dx, by + dy)
        rules.append(_fmt_offset(extra, base, coords[extra], coords[base]))
        known_names.append(extra)

    if include_underdetermined_tail:
        tail_a, tail_b = f"{prefix}TA", f"{prefix}TB"
        tx, ty = coords[target]
        coords[tail_a] = (tx + 20, ty - 14)
        coords[tail_b] = (tx + 40, ty - 28)
        # Single equation with 2 free variables attached to target.
        rules.append(_fmt_between(tail_a, target, tail_b))

    return rules, coords


def _finalize_rules(
    rules: list[str],
    rng: random.Random | None = None,
) -> str:
    """Optionally shuffle rules and format as newline-terminated text."""
    ordered = list(rules)
    if rng is not None:
        rng.shuffle(ordered)
    return "\n".join(ordered) + "\n"


def _pair_cases(
    *,
    prefix: str,
    tier: Tier,
    category: str,
    text: str,
    witness: dict[str, _Point],
    description: str,
) -> list[_PlantedCase]:
    """Create paired Part 1 (SHOVEL) and Part 2 (X) cases for one text."""
    entries: list[_PlantedCase] = []
    for part, target in ((1, "SHOVEL"), (2, "X")):
        typed_part: Part = part
        tx, ty = witness[target]
        expected = f"{tx.numerator},{ty.numerator}"
        entries.append(
            _PlantedCase(
                case=TestCase(
                    case_id=f"{prefix}_p{part}",
                    tier=tier,
                    category=category,
                    part=typed_part,
                    text=text,
                    expected=expected,
                    description=f"{description} (part {part})",
                ),
                witness=witness,
            )
        )
    return entries


def _build_half_int_acyclic_system() -> tuple[str, dict[str, _Point]]:
    """Build an acyclic system with 1/2 and 1/4 intermediate coordinates.

    Integer floor-division ``// 2`` on midpoints produces wrong answers for
    both SHOVEL and X while exact Fraction arithmetic yields exact integers.
    """
    coords: dict[str, _Point] = {
        # Part 1: half- and quarter-integer intermediates leading to SHOVEL.
        "HE": _int_point(107, 207),
        "HF": _int_point(108, 210),
        "HP": (Fraction(215, 2), Fraction(417, 2)),
        "HG": _int_point(111, 211),
        "HI": _int_point(110, 212),
        "HR": (Fraction(437, 4), Fraction(839, 4)),
        "HS": (Fraction(435, 4), Fraction(841, 4)),
        "SHOVEL": _int_point(109, 210),
        # Part 2: half- and quarter-integer intermediates leading to X.
        "XA": _int_point(501, 803),
        "XB": _int_point(502, 804),
        "XM": (Fraction(1003, 2), Fraction(1607, 2)),
        "XC": _int_point(505, 807),
        "XQ": (Fraction(2013, 4), Fraction(3221, 4)),
        "XD": _int_point(503, 805),
        "XE": _int_point(504, 808),
        "XN": (Fraction(1007, 2), Fraction(1613, 2)),
        "XF": _int_point(506, 807),
        "XR": (Fraction(2019, 4), Fraction(3227, 4)),
        "X": _int_point(504, 806),
    }
    rules = [
        _fmt_at("HE", coords["HE"]),
        _fmt_at("HF", coords["HF"]),
        _fmt_between("HP", "HE", "HF"),
        _fmt_at("HG", coords["HG"]),
        _fmt_between("HR", "HP", "HG"),
        _fmt_at("HI", coords["HI"]),
        _fmt_between("HS", "HP", "HI"),
        _fmt_between("SHOVEL", "HR", "HS"),
        _fmt_at("XA", coords["XA"]),
        _fmt_at("XB", coords["XB"]),
        _fmt_between("XM", "XA", "XB"),
        _fmt_at("XC", coords["XC"]),
        _fmt_between("XQ", "XM", "XC"),
        _fmt_at("XD", coords["XD"]),
        _fmt_at("XE", coords["XE"]),
        _fmt_between("XN", "XD", "XE"),
        _fmt_at("XF", coords["XF"]),
        _fmt_between("XR", "XN", "XF"),
        _fmt_between("X", "XQ", "XR"),
    ]
    rng = random.Random(20260711)
    return _finalize_rules(rules, rng), coords


def _build_rational_thirds_coupled_system() -> tuple[str, dict[str, _Point]]:
    """Build a coupled system whose intermediate unknowns have denominator 3.

    Every anchor and offset in the input text is an exact integer, every
    intermediate variable in the cycle has denominator 3 (non-terminating
    binary float), and both SHOVEL and X resolve to exact integers.
    """
    coords: dict[str, _Point] = {
        # SHOVEL cycle with denominator 3:
        # 2*SUA - SUB = SA, 2*SUB - SUC = SB, SUA - SUC = (-1, -1).
        "SA": _int_point(100, 201),
        "SB": _int_point(100, 199),
        "SUA": (Fraction(301, 3), Fraction(602, 3)),
        "SUB": (Fraction(302, 3), Fraction(601, 3)),
        "SUC": (Fraction(304, 3), Fraction(605, 3)),
        "SHOVEL": _int_point(101, 201),
        # X cycle with denominator 3 (and larger integer scale):
        # 2*XUA - XUB = XA, 2*XUB - XUC = XB, XUA - XUC = (-1, -1).
        "XA": _int_point(5000, 7001),
        "XB": _int_point(5000, 6999),
        "XUA": (Fraction(15001, 3), Fraction(21002, 3)),
        "XUB": (Fraction(15002, 3), Fraction(21001, 3)),
        "XUC": (Fraction(15004, 3), Fraction(21005, 3)),
        "X": _int_point(5001, 7001),
    }
    rules = [
        _fmt_at("SA", coords["SA"]),
        _fmt_at("SB", coords["SB"]),
        _fmt_between("SUA", "SUB", "SA"),
        _fmt_between("SUB", "SUC", "SB"),
        _fmt_offset("SUA", "SUC", coords["SUA"], coords["SUC"]),
        _fmt_between("SHOVEL", "SUB", "SUC"),
        _fmt_at("XA", coords["XA"]),
        _fmt_at("XB", coords["XB"]),
        _fmt_between("XUA", "XUB", "XA"),
        _fmt_between("XUB", "XUC", "XB"),
        _fmt_offset("XUA", "XUC", coords["XUA"], coords["XUC"]),
        _fmt_between("X", "XUB", "XUC"),
    ]
    rng = random.Random(20260712)
    return _finalize_rules(rules, rng), coords


def _build_negative_and_zero_system(
    *,
    shovel_target: tuple[int, int],
    x_target: tuple[int, int],
    seed: int,
) -> tuple[str, dict[str, _Point]]:
    """Build a system with negative coords, 0,0, and signed +/-0 offsets."""
    sx, sy = shovel_target
    xx, xy = x_target
    coords: dict[str, _Point] = {
        # Acyclic SHOVEL branch using negative coords, 0,0, and +0/-0 offsets.
        "NA": _int_point(sx - 120, sy + 80),
        "NB": _int_point(sx + 120, sy - 80),
        "NC": _int_point(sx, sy),
        "ND": _int_point(sx, sy),
        "NE": _int_point(sx, sy),
        "SHOVEL": _int_point(sx, sy),
        # Coupled X cycle centered around x_target with negative anchors.
        "XO": _int_point(0, 0),
        "X": _int_point(xx, xy),
        "XU": _int_point(xx - 37, xy + 53),
        "XV": _int_point(xx + 19, xy - 41),
    }
    coords["XS"] = (
        2 * coords["X"][0] - coords["XU"][0],
        2 * coords["X"][1] - coords["XU"][1],
    )
    coords["XT"] = (
        2 * coords["XU"][0] - coords["XV"][0],
        2 * coords["XU"][1] - coords["XV"][1],
    )

    rules = [
        _fmt_at("NA", coords["NA"]),
        _fmt_at("NB", coords["NB"]),
        _fmt_between("NC", "NA", "NB"),
        "ND is +0,-0 from NC",
        "NE is -0,+0 from ND",
        "SHOVEL is +0,+0 from NE",
        _fmt_at("XO", coords["XO"]),
        _fmt_offset("XS", "XO", coords["XS"], coords["XO"]),
        _fmt_at("XT", coords["XT"]),
        _fmt_between("X", "XU", "XS"),
        _fmt_between("XU", "XV", "XT"),
        _fmt_offset("X", "XV", coords["X"], coords["XV"]),
    ]
    rng = random.Random(seed)
    return _finalize_rules(rules, rng), coords


def _build_underdetermined_system() -> tuple[str, dict[str, _Point]]:
    """Build a system with disconnected and attached underdetermined parts."""
    rng = random.Random(20260715)
    shovel_rules, shovel_coords = _build_acyclic_dag("SHOVEL", "US", 18, rng)
    x_rules, x_coords = _build_coupled_component(
        "X",
        "UX",
        cycle_len=4,
        extra_nodes=12,
        rng=rng,
        include_underdetermined_tail=True,
    )
    coords: dict[str, _Point] = {**shovel_coords, **x_coords}
    rules = list(shovel_rules) + list(x_rules)

    # Attach an underdetermined branch directly to SHOVEL's component.
    sx, sy = coords["SHOVEL"]
    coords["USHFA"] = (sx + 10, sy - 6)
    coords["USHFB"] = (sx + 20, sy - 12)
    rules.append(_fmt_between("USHFA", "SHOVEL", "USHFB"))

    # Add disconnected underdetermined components: free midpoint, free offset,
    # and a singular consistent offset cycle (rank deficient).
    coords["DISCA"] = _int_point(100, 200)
    coords["DISCB"] = _int_point(110, 220)
    coords["DISCC"] = _int_point(120, 240)
    coords["DISCD"] = _int_point(-50, 75)
    coords["DISCE"] = _int_point(-45, 72)
    coords["CYCA"] = _int_point(10, 20)
    coords["CYCB"] = _int_point(15, 17)
    coords["CYCC"] = _int_point(12, 25)
    rules.extend(
        [
            _fmt_between("DISCB", "DISCA", "DISCC"),
            _fmt_offset("DISCE", "DISCD", coords["DISCE"], coords["DISCD"]),
            _fmt_offset("CYCB", "CYCA", coords["CYCB"], coords["CYCA"]),
            _fmt_offset("CYCC", "CYCB", coords["CYCC"], coords["CYCB"]),
            _fmt_offset("CYCA", "CYCC", coords["CYCA"], coords["CYCC"]),
        ]
    )
    return _finalize_rules(rules, rng), coords


def _build_redundant_system() -> tuple[str, dict[str, _Point]]:
    """Build an overdetermined consistent system with duplicate rules."""
    rng = random.Random(20260716)
    shovel_rules, shovel_coords = _build_acyclic_dag("SHOVEL", "RS", 16, rng)
    x_rules, x_coords = _build_coupled_component(
        "X",
        "RX",
        cycle_len=4,
        extra_nodes=10,
        rng=rng,
    )
    coords: dict[str, _Point] = {**shovel_coords, **x_coords}
    rules = list(shovel_rules) + list(x_rules)

    # Exact duplicate lines.
    rules.append(shovel_rules[0])
    rules.append(shovel_rules[-1])
    rules.append(x_rules[0])
    rules.append(x_rules[-1])

    # Add offsets in both directions for each component.
    s_nodes = sorted(shovel_coords)
    x_nodes = sorted(x_coords)
    rules.append(
        _fmt_offset("SHOVEL", s_nodes[0], coords["SHOVEL"], coords[s_nodes[0]])
    )
    rules.append(
        _fmt_offset(s_nodes[0], "SHOVEL", coords[s_nodes[0]], coords["SHOVEL"])
    )
    rules.append(_fmt_offset("X", x_nodes[0], coords["X"], coords[x_nodes[0]]))
    rules.append(_fmt_offset(x_nodes[0], "X", coords[x_nodes[0]], coords["X"]))

    # Add one swapped-endpoint midpoint duplicate per component.
    for component_rules in (shovel_rules, x_rules):
        for rule in component_rules:
            if match := _BETWEEN_RE.fullmatch(rule):
                mid, left, right = match.groups()
                rules.append(_fmt_between(mid, right, left))
                break

    # Shuffle base rules, then append a consistent reverse-offset on an anchor
    # after its 'is at' line so last-write-wins LHS dicts lose the anchor.
    rng.shuffle(rules)
    anchor_name = shovel_rules[0].split()[0]
    rules.append(
        _fmt_offset(anchor_name, "SHOVEL", coords[anchor_name], coords["SHOVEL"])
    )
    return _finalize_rules(rules, rng=None), coords


def _build_reverse_chain_system() -> tuple[str, dict[str, _Point]]:
    """Build a 120-step dependency chain in strictly reversed row order."""
    rng = random.Random(20260717)
    chain_len = 120
    s_names = ["SHOVEL"] + _mint_names("CS", chain_len - 1)
    x_names = ["X"] + _mint_names("CX", chain_len - 1)

    coords: dict[str, _Point] = {}
    rules: list[str] = []

    for names, base_x, base_y in ((s_names, 12000, 15000), (x_names, 9000, 18000)):
        # Assign coordinates from anchor (last) backwards to target (index 0).
        coords[names[-1]] = _int_point(base_x, base_y)
        for idx in range(len(names) - 2, -1, -1):
            nx, ny = coords[names[idx + 1]]
            dx = rng.randint(-90, 90)
            dy = rng.randint(-90, 90)
            coords[names[idx]] = (nx + dx, ny + dy)

        # Emit strictly reversed order: target first, anchor last.
        for idx in range(len(names) - 1):
            rules.append(
                _fmt_offset(
                    names[idx],
                    names[idx + 1],
                    coords[names[idx]],
                    coords[names[idx + 1]],
                )
            )
        rules.append(_fmt_at(names[-1], coords[names[-1]]))

    # Do NOT shuffle so the strict reverse dependency order is preserved.
    return _finalize_rules(rules, rng=None), coords


def _build_large_coords_system() -> tuple[str, dict[str, _Point]]:
    """Build a system with 10^7-scale positive and negative coordinates."""
    rng = random.Random(20260718)
    s_rules, s_coords = _build_acyclic_dag(
        "SHOVEL",
        "LS",
        20,
        rng,
        coord_min=10_000_000,
        coord_max=90_000_000,
        offset_bound=2_000_000,
    )
    x_rules, x_coords = _build_coupled_component(
        "X",
        "LX",
        cycle_len=5,
        extra_nodes=14,
        rng=rng,
        coord_min=-50_000_000,
        coord_max=50_000_000,
        offset_bound=3_000_000,
    )
    coords = {**s_coords, **x_coords}
    return _finalize_rules(s_rules + x_rules, rng), coords


def _build_direct_and_long_names_system() -> tuple[str, dict[str, _Point]]:
    """Build a minimal system with direct anchor and single/long names."""
    coords: dict[str, _Point] = {
        "SHOVEL": _int_point(42, 99),
        "VOLCANICASHLAYER": _int_point(1000, -500),
        "QUANTUMBARRELPIT": _int_point(1010, -490),
        "X": _int_point(1005, -495),
        "A": _int_point(7, 8),
        "B": _int_point(7, 8),
    }
    rules = [
        _fmt_at("SHOVEL", coords["SHOVEL"]),
        _fmt_at("VOLCANICASHLAYER", coords["VOLCANICASHLAYER"]),
        _fmt_at("QUANTUMBARRELPIT", coords["QUANTUMBARRELPIT"]),
        _fmt_between("X", "VOLCANICASHLAYER", "QUANTUMBARRELPIT"),
        "A is +0,-0 from B",
    ]
    return _finalize_rules(rules, rng=None), coords


def _build_case_entries() -> list[_PlantedCase]:
    """Build all Tier 1 and Tier 2 cases with planted coordinate witnesses."""
    entries: list[_PlantedCase] = [
        # Tier 1: Worked example verbatim from 2026/day_07/problem.txt.
        _PlantedCase(
            case=TestCase(
                case_id="t1_example_p1",
                tier="tier1",
                category="worked_example",
                part=1,
                text=_WORKED_EXAMPLE_P1,
                expected="10185,13797",
                description="Part 1 worked example from problem.txt",
            ),
            witness={
                "A": _int_point(10606, 13707),
                "B": _int_point(10623, 13546),
                "E": _int_point(10379, 13888),
                "D": _int_point(10501, 13717),
                "C": _int_point(10410, 13777),
                "F": _int_point(9960, 13817),
                "SHOVEL": _int_point(10185, 13797),
                "G": _int_point(0, 0),
                "H": _int_point(0, 0),
            },
        ),
    ]

    # Tier 1: Seeded input.txt-shaped acyclic DAG systems for Part 1.
    for idx, (seed, main_size, noise_size) in enumerate(
        ((20260701, 45, 25), (20260702, 140, 40)),
        start=1,
    ):
        rng = random.Random(seed)
        main_rules, main_coords = _build_acyclic_dag("SHOVEL", "DA", main_size, rng)
        noise_rules, noise_coords = _build_acyclic_dag("NOISE", "DN", noise_size, rng)
        witness = {**main_coords, **noise_coords}
        sx, sy = witness["SHOVEL"]
        entries.append(
            _PlantedCase(
                case=TestCase(
                    case_id=f"t1_dag_p1_s{idx}",
                    tier="tier1",
                    category="acyclic_dag",
                    part=1,
                    text=_finalize_rules(main_rules + noise_rules, rng),
                    expected=f"{sx.numerator},{sy.numerator}",
                    description=(
                        f"Seeded input-shaped acyclic SHOVEL DAG "
                        f"({main_size} main + {noise_size} noise vars, seed {seed})"
                    ),
                ),
                witness=witness,
            )
        )

    # Tier 1: Seeded input.txt-shaped coupled systems for Part 2.
    for idx, (seed, cycle_len, extra_nodes, shovel_size) in enumerate(
        ((20260703, 5, 35, 20), (20260704, 7, 130, 30)),
        start=1,
    ):
        rng = random.Random(seed)
        x_rules, x_coords = _build_coupled_component(
            "X",
            "PX",
            cycle_len=cycle_len,
            extra_nodes=extra_nodes,
            rng=rng,
            include_underdetermined_tail=True,
        )
        s_rules, s_coords = _build_acyclic_dag("SHOVEL", "PS", shovel_size, rng)
        witness = {**x_coords, **s_coords}
        xx, xy = witness["X"]
        entries.append(
            _PlantedCase(
                case=TestCase(
                    case_id=f"t1_coupled_p2_s{idx}",
                    tier="tier1",
                    category="coupled_part2",
                    part=2,
                    text=_finalize_rules(x_rules + s_rules, rng),
                    expected=f"{xx.numerator},{xy.numerator}",
                    description=(
                        f"Seeded input-shaped coupled X system "
                        f"(cycle={cycle_len}, {len(x_coords)} X-comp vars, seed {seed})"
                    ),
                ),
                witness=witness,
            )
        )

    # Tier 2: Coupled/cyclic systems for Part 1 (breaks DAG-only shortcuts).
    for suffix, seed, cycle_len, extra_nodes in (
        ("small", 20260705, 4, 4),
        ("medium", 20260706, 6, 40),
    ):
        rng = random.Random(seed)
        s_rules, s_coords = _build_coupled_component(
            "SHOVEL",
            "KC",
            cycle_len=cycle_len,
            extra_nodes=extra_nodes,
            rng=rng,
        )
        sx, sy = s_coords["SHOVEL"]
        entries.append(
            _PlantedCase(
                case=TestCase(
                    case_id=f"t2_coupled_p1_{suffix}",
                    tier="tier2",
                    category="coupled_part1",
                    part=1,
                    text=_finalize_rules(s_rules, rng),
                    expected=f"{sx.numerator},{sy.numerator}",
                    description=(
                        f"Coupled {suffix} cycle for SHOVEL requiring simultaneous "
                        f"elimination (cycle={cycle_len}, seed {seed})"
                    ),
                ),
                witness=s_coords,
            )
        )

    # Tier 2: Half-integer / quarter-integer intermediates in acyclic systems.
    half_text, half_witness = _build_half_int_acyclic_system()
    entries.extend(
        _pair_cases(
            prefix="t2_half_int_acyclic",
            tier="tier2",
            category="rational_intermediates",
            text=half_text,
            witness=half_witness,
            description="Acyclic system with half- and quarter-integer intermediates",
        )
    )

    # Tier 2: Denominator-3 intermediates in coupled systems.
    thirds_text, thirds_witness = _build_rational_thirds_coupled_system()
    entries.extend(
        _pair_cases(
            prefix="t2_rational_thirds_coupled",
            tier="tier2",
            category="rational_intermediates",
            text=thirds_text,
            witness=thirds_witness,
            description="Coupled system with denominator-3 intermediate coordinates",
        )
    )

    # Tier 2: Negative coordinates, origin 0,0, and signed zero offsets.
    neg1_text, neg1_witness = _build_negative_and_zero_system(
        shovel_target=(0, 0),
        x_target=(-12345, -67890),
        seed=20260713,
    )
    entries.extend(
        _pair_cases(
            prefix="t2_neg_zero_a",
            tier="tier2",
            category="negative_and_zero",
            text=neg1_text,
            witness=neg1_witness,
            description="SHOVEL at 0,0 and X at negative coords with +/-0 offsets",
        )
    )

    neg2_text, neg2_witness = _build_negative_and_zero_system(
        shovel_target=(-4321, -8765),
        x_target=(0, 0),
        seed=20260714,
    )
    entries.extend(
        _pair_cases(
            prefix="t2_neg_zero_b",
            tier="tier2",
            category="negative_and_zero",
            text=neg2_text,
            witness=neg2_witness,
            description="SHOVEL at negative coords and X at 0,0 with +/-0 offsets",
        )
    )

    # Tier 2: Disconnected and attached underdetermined components.
    under_text, under_witness = _build_underdetermined_system()
    entries.extend(
        _pair_cases(
            prefix="t2_underdetermined",
            tier="tier2",
            category="underdetermined_components",
            text=under_text,
            witness=under_witness,
            description="Disconnected and attached underdetermined components",
        )
    )

    # Tier 2: Redundant and duplicate consistent equations.
    red_text, red_witness = _build_redundant_system()
    entries.extend(
        _pair_cases(
            prefix="t2_redundant",
            tier="tier2",
            category="redundant_equations",
            text=red_text,
            witness=red_witness,
            description="Overdetermined consistent system with duplicate rules",
        )
    )

    # Tier 2: Strictly reversed 120-step dependency chain.
    rev_text, rev_witness = _build_reverse_chain_system()
    entries.extend(
        _pair_cases(
            prefix="t2_reverse_chain",
            tier="tier2",
            category="adversarial_ordering",
            text=rev_text,
            witness=rev_witness,
            description="120-step chain in strictly reversed dependency order",
        )
    )

    # Tier 2: Large 10^7-scale integer coordinates.
    large_text, large_witness = _build_large_coords_system()
    entries.extend(
        _pair_cases(
            prefix="t2_large_coords",
            tier="tier2",
            category="large_coordinates",
            text=large_text,
            witness=large_witness,
            description="Large 10^7-scale coordinates and 10^6-scale offsets",
        )
    )

    # Tier 2: Direct anchor target and single/long capital-letter names.
    direct_text, direct_witness = _build_direct_and_long_names_system()
    entries.extend(
        _pair_cases(
            prefix="t2_direct_long_names",
            tier="tier2",
            category="edge_names_and_direct",
            text=direct_text,
            witness=direct_witness,
            description="Direct anchor target with single-letter and long names",
        )
    )

    return entries


def build_cases() -> list[TestCase]:
    """Build deterministic Tier 1 and Tier 2 generality test cases for Day 7.

    Returns:
        Ordered list of TestCase objects covering the problem.txt worked
        example, input-shaped DAG and coupled systems, and valid-spec stress
        cases.
    """
    return [entry.case for entry in _build_case_entries()]


def get_spec() -> DayAuditSpec:
    """Return the DayAuditSpec for Advent of Code 2026 Day 7."""
    return DayAuditSpec(
        day=7,
        title="Lava Flows",
        oracle_part_one=oracle_part_one,
        oracle_part_two=oracle_part_two,
        build_cases=build_cases,
    )
