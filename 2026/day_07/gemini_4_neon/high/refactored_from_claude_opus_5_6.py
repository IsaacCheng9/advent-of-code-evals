"""Solve Advent of Code 2026 Day 7: Lava Flows."""

import math
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

# Linear equation sum(coeff * name) = (x, y) with exact integer coefficients.
type Equation = tuple[dict[str, int], int, int]


def _parse_pair(token: str) -> tuple[int, int]:
    """Parse a comma-separated integer pair."""
    x_text, y_text = token.split(",")
    return int(x_text), int(y_text)


def parse_equations(text: str) -> list[Equation]:
    """Parse location instructions into exact integer linear equations.

    Scale midpoint instructions (`Z is between X and Y`) by 2 so every
    equation starts with integer coefficients: `2*Z - X - Y = (0, 0)`.

    Args:
        text: Raw puzzle input containing one instruction per non-empty line.

    Returns:
        List of `(coefficients, x, y)` equations.

    Raises:
        ValueError: If a non-empty line does not match any instruction format.
    """
    equations: list[Equation] = []
    for line in text.splitlines():
        tokens = line.split()
        if not tokens:
            continue
        match tokens:
            case [name, "is", "at", coords]:
                x, y = _parse_pair(coords)
                equations.append(({name: 1}, x, y))
            case [name, "is", delta, "from", source]:
                dx, dy = _parse_pair(delta)
                coeffs = {} if name == source else {name: 1, source: -1}
                equations.append((coeffs, dx, dy))
            case [name, "is", "between", first, "and", second]:
                coeffs: dict[str, int] = {name: 2}
                for source in (first, second):
                    updated = coeffs.get(source, 0) - 1
                    if updated:
                        coeffs[source] = updated
                    else:
                        coeffs.pop(source, None)
                equations.append((coeffs, 0, 0))
            case _:
                raise ValueError(f"Unrecognised instruction: {line!r}")
    return equations


def _related_equations(
    equations: list[Equation],
    target: str,
) -> list[Equation]:
    """Return the connected component of equations linked to `target`.

    Linear systems decouple across connected components, so equations outside
    the target's component cannot constrain its coordinates.
    """
    by_var: dict[str, list[int]] = defaultdict(list)
    for index, (coeffs, _, _) in enumerate(equations):
        for name in coeffs:
            by_var[name].append(index)

    seen_vars = {target}
    seen_eqs: set[int] = set()
    stack = [target]
    while stack:
        for index in by_var[stack.pop()]:
            if index in seen_eqs:
                continue
            seen_eqs.add(index)
            for name in equations[index][0]:
                if name not in seen_vars:
                    seen_vars.add(name)
                    stack.append(name)
    return [equations[index] for index in seen_eqs]


def _eliminate(
    equation: Equation,
    pivot_eq: Equation,
    var: str,
) -> tuple[Equation, list[str], list[str]]:
    """Eliminate `var` from `equation` in place using `pivot_eq`.

    Cross-multiply by reduced integer factors so all arithmetic stays exact
    without `Fraction` overhead, then divide out the row GCD to keep
    coefficients small.

    Args:
        equation: Target equation whose coefficient dict is updated in place.
        pivot_eq: Reduced equation containing `var` with a non-zero weight.
        var: Variable name to eliminate.

    Returns:
        Tuple `(updated_equation, added_vars, removed_vars)` listing variables
        that entered or left `equation` (excluding `var`).
    """
    coeffs, x, y = equation
    piv_coeffs, piv_x, piv_y = pivot_eq

    scale_var = coeffs.pop(var)
    scale_piv = piv_coeffs[var]
    divisor = math.gcd(scale_var, scale_piv)
    mul_eq = scale_piv // divisor
    mul_piv = scale_var // divisor

    if mul_eq != 1:
        x *= mul_eq
        y *= mul_eq
        for key in coeffs:
            coeffs[key] *= mul_eq

    x -= mul_piv * piv_x
    y -= mul_piv * piv_y

    added: list[str] = []
    removed: list[str] = []
    for key, piv_val in piv_coeffs.items():
        if key == var:
            continue
        old = coeffs.get(key)
        new = (old or 0) - mul_piv * piv_val
        if new:
            if old is None:
                added.append(key)
            coeffs[key] = new
        elif old is not None:
            del coeffs[key]
            removed.append(key)

    common = math.gcd(x, y, *coeffs.values())
    if common > 1:
        x //= common
        y //= common
        for key in coeffs:
            coeffs[key] //= common

    return (coeffs, x, y), added, removed


def _back_substitute(
    reduced: dict[str, Equation],
    dependents: dict[str, set[str]],
    pivot: str,
    equation: Equation,
) -> None:
    """Eliminate a new `pivot` from every existing reduced row that uses it."""
    for dep in dependents.pop(pivot, ()):
        reduced[dep], added, removed = _eliminate(reduced[dep], equation, pivot)
        for name in added:
            dependents[name].add(dep)
        for name in removed:
            dependents[name].discard(dep)


def _reduce_equations(equations: list[Equation]) -> dict[str, Equation]:
    """Reduce linear equations to sparse integer reduced row echelon form.

    Index non-pivot occurrences so back-substitution touches only rows that
    reference the newly introduced pivot.

    Raises:
        ValueError: If any two equations contradict each other.
    """
    reduced: dict[str, Equation] = {}
    # Map each non-pivot variable to the pivot rows that currently reference it.
    dependents: dict[str, set[str]] = defaultdict(set)

    for raw_coeffs, raw_x, raw_y in equations:
        equation: Equation = (dict(raw_coeffs), raw_x, raw_y)
        # Reduced rows never mention another row's pivot, so one pass over the
        # original variables eliminates every existing pivot.
        for name in raw_coeffs:
            if name in reduced:
                equation, _, _ = _eliminate(equation, reduced[name], name)

        coeffs, x, y = equation
        if not coeffs:
            if x or y:
                raise ValueError("Contradictory location instructions")
            continue

        # Pivot on the variable referenced by the fewest existing rows to limit
        # fill-in and back-substitution work.
        pivot = min(coeffs, key=lambda name: len(dependents[name]))
        _back_substitute(reduced, dependents, pivot, equation)

        reduced[pivot] = equation
        for name in coeffs:
            if name != pivot:
                dependents[name].add(pivot)

    return reduced


def solve_location(
    equations: list[Equation],
    target: str,
) -> tuple[Fraction, Fraction]:
    """Solve for a single location's exact coordinates.

    Args:
        equations: Parsed linear equations for the puzzle.
        target: Name of the location to locate.

    Returns:
        Exact `(x, y)` coordinates of `target`.

    Raises:
        ValueError: If the target's component is inconsistent or `target` is
            not uniquely determined.
    """
    reduced = _reduce_equations(_related_equations(equations, target))
    if target not in reduced or len(reduced[target][0]) != 1:
        raise ValueError(f"Location {target!r} is not uniquely determined")

    coeffs, x, y = reduced[target]
    scale = coeffs[target]
    return Fraction(x, scale), Fraction(y, scale)


def _format_location(text: str, target: str) -> str:
    """Solve for `target` in `text` and format its coordinates as `x,y`."""
    x, y = solve_location(parse_equations(text), target)
    return f"{x},{y}"


def part_one(text: str) -> str:
    """Return the coordinates of `SHOVEL` as `x,y`."""
    return _format_location(text, "SHOVEL")


def part_two(text: str) -> str:
    """Return the coordinates of `X` as `x,y`."""
    return _format_location(text, "X")


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input.txt")
    if not input_path.exists():
        input_path = Path(__file__).parents[2] / "input.txt"
    puzzle_input = input_path.read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
