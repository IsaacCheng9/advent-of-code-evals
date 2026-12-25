import math
from pathlib import Path

type Row = dict[str, int]
type Equation = tuple[Row, int, int]
# Store each pivot as (tail_terms, lead_coeff, rhs_x, rhs_y) with lead omitted.
type Pivot = tuple[Row, int, int, int]


def _parse_equation(line: str) -> Equation | None:
    """Parse an instruction line into a sparse integer linear equation.

    Each instruction is rewritten as sum(coeff * var) = (rhs_x, rhs_y) with
    integer coefficients, avoiding fractions during parsing.

    Args:
        line: Single line from the puzzle input.

    Returns:
        Tuple of (coefficients, rhs_x, rhs_y), or None for a blank line.

    Raises:
        ValueError: If the line does not match a known instruction form.
    """
    match line.split():
        case []:
            return None
        case [name, "is", "at", coords]:
            x_str, y_str = coords.split(",")
            return {name: 1}, int(x_str), int(y_str)
        case [name, "is", offset, "from", base]:
            dx_str, dy_str = offset.split(",")
            row = {} if name == base else {name: 1, base: -1}
            return row, int(dx_str), int(dy_str)
        case [name, "is", "between", first, "and", second]:
            if name != first and name != second and first != second:
                return {name: 2, first: -1, second: -1}, 0, 0
            row = {name: 2}
            row[first] = row.get(first, 0) - 1
            row[second] = row.get(second, 0) - 1
            return {k: v for k, v in row.items() if v}, 0, 0
        case _:
            raise ValueError(f"Invalid instruction: {line}")


def _eliminate(
    row: Row,
    x: int,
    y: int,
    pivots: dict[str, Pivot],
) -> tuple[str | None, Row, int, int, int]:
    """Reduce an equation against existing pivots via integer elimination.

    Cross-multiplies by reduced integer factors (lead_coeff / gcd, coeff / gcd)
    so every intermediate value remains an exact integer. Tracks the cumulative
    multiplier applied to the input row so callers can recover exact values.

    Args:
        row: Mutable mapping of variable names to nonzero integer coefficients.
        x: Right-hand side x value.
        y: Right-hand side y value.
        pivots: Upper-triangular pivot table keyed by leading variable name.

    Returns:
        Tuple of (lead, row, x, y, scale), where lead is the smallest remaining
        variable name (or None if all variables were eliminated) and scale is
        the positive integer multiplier applied to the original equation.
    """
    scale = 1
    while row:
        lead = min(row)
        pivot = pivots.get(lead)
        if pivot is None:
            return lead, row, x, y, scale

        coeff = row.pop(lead)
        tail, lead_coeff, px, py = pivot
        if lead_coeff == 1:
            pivot_scale = coeff
        else:
            divisor = math.gcd(coeff, lead_coeff)
            row_scale = lead_coeff // divisor
            pivot_scale = coeff // divisor
            if row_scale != 1:
                for key in row:
                    row[key] *= row_scale
                x *= row_scale
                y *= row_scale
                scale *= row_scale

        for key, value in tail.items():
            updated = row.get(key, 0) - pivot_scale * value
            if updated:
                row[key] = updated
            elif key in row:
                del row[key]
        x -= pivot_scale * px
        y -= pivot_scale * py

    return None, row, x, y, scale


def _build_pivots(text: str) -> dict[str, Pivot]:
    """Build a sparse upper-triangular integer basis from instructions.

    Args:
        text: Full puzzle input containing location instructions.

    Returns:
        Mapping from each pivot variable name to its reduced Pivot tuple.

    Raises:
        ValueError: If any instruction is malformed or inconsistent.
    """
    pivots: dict[str, Pivot] = {}
    for line in text.splitlines():
        parsed = _parse_equation(line)
        if parsed is None:
            continue

        row, x, y = parsed
        lead, row, x, y, _ = _eliminate(row, x, y, pivots)
        if lead is None:
            if x or y:
                raise ValueError("Inconsistent instructions")
            continue

        lead_coeff = row.pop(lead)
        # Keep lead_coeff positive so cross-multiplication scales stay > 0.
        if lead_coeff < 0:
            row = {k: -v for k, v in row.items()}
            x = -x
            y = -y
            lead_coeff = -lead_coeff

        if lead_coeff != 1:
            divisor = math.gcd(lead_coeff, *row.values(), x, y)
            if divisor > 1:
                row = {k: v // divisor for k, v in row.items()}
                x //= divisor
                y //= divisor
                lead_coeff //= divisor

        pivots[lead] = (row, lead_coeff, x, y)

    return pivots


def _format_coord(numerator: int, denominator: int) -> str:
    """Format an exact rational coordinate, omitting '/1' for integers."""
    quotient, remainder = divmod(numerator, denominator)
    if not remainder:
        return str(quotient)
    divisor = math.gcd(numerator, denominator)
    return f"{numerator // divisor}/{denominator // divisor}"


def _solve_target(text: str, target: str) -> str:
    """Solve for a target location's coordinates from the linear system.

    Because pivots form a row-echelon basis, target is uniquely determined if
    and only if reducing -target = (0, 0) eliminates all variables, leaving
    0 = (scale * target_x, scale * target_y).

    Args:
        text: Full puzzle input containing location instructions.
        target: Name of the location to resolve.

    Returns:
        Comma-separated x,y coordinates for target.

    Raises:
        ValueError: If instructions are invalid, inconsistent, or do not
            uniquely determine target.
    """
    pivots = _build_pivots(text)
    lead, _, x, y, scale = _eliminate({target: -1}, 0, 0, pivots)
    if lead is not None:
        raise ValueError(f"Cannot resolve {target}")
    return f"{_format_coord(x, scale)},{_format_coord(y, scale)}"


def part_one(text: str) -> str:
    """Find the coordinates of the emergency backup shovel.

    Args:
        text: Full puzzle input containing location instructions.

    Returns:
        Comma-separated x,y coordinates of SHOVEL.
    """
    return _solve_target(text, "SHOVEL")


def part_two(text: str) -> str:
    """Find the coordinates of the giant X marking the buried barrel.

    Args:
        text: Full puzzle input containing location instructions.

    Returns:
        Comma-separated x,y coordinates of X.
    """
    return _solve_target(text, "X")


if __name__ == "__main__":
    input_path = Path(__file__).resolve().with_name("input.txt")
    if not input_path.exists():
        input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
