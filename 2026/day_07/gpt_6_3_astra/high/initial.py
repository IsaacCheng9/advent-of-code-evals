from collections import defaultdict
from fractions import Fraction
from pathlib import Path

type Row = dict[str, Fraction]
type Equation = tuple[Row, Fraction, Fraction]


def _equation(line: str) -> Equation:
    """Express a rule as a linear equation with a pair of coordinates."""
    row = defaultdict(Fraction)
    match line.split():
        case [name, "is", "at", coords]:
            row[name] = Fraction(1)
            x, y = map(Fraction, coords.split(","))
        case [name, "is", offset, "from", base]:
            row[name] = Fraction(1)
            row[base] -= 1
            x, y = map(Fraction, offset.split(","))
        case [name, "is", "between", a, "and", b]:
            row[name] = Fraction(2)
            row[a] -= 1
            row[b] -= 1
            x = y = Fraction(0)
        case _:
            raise ValueError(f"Invalid instruction: {line}")
    return {k: v for k, v in row.items() if v}, x, y


def _eliminate(equation: Equation, pivots: dict[str, Equation]) -> Equation:
    """Cancel leading variables using previously normalised equations."""
    row, x, y = equation
    while row and (name := min(row)) in pivots:
        factor = row[name]
        pivot, px, py = pivots[name]
        for key, value in pivot.items():
            row[key] = row.get(key, 0) - factor * value
            if not row[key]:
                del row[key]
        x -= factor * px
        y -= factor * py
    return row, x, y


def _coordinates(text: str, target: str) -> str:
    """Solve for the target even if other locations are underdetermined."""
    pivots: dict[str, Equation] = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        row, x, y = _eliminate(_equation(line), pivots)
        if not row:
            if x or y:
                raise ValueError("Inconsistent instructions")
            continue
        name = min(row)
        scale = row[name]
        pivots[name] = {k: v / scale for k, v in row.items()}, x / scale, y / scale

    # Reduce -target = (0, 0) to read the target from the right-hand side.
    query = {target: Fraction(-1)}, Fraction(0), Fraction(0)
    remaining, x, y = _eliminate(query, pivots)
    if remaining:
        raise ValueError(f"Cannot resolve {target}")
    return f"{x},{y}"


def part_one(text: str) -> str:
    """Find the shovel's coordinates."""
    return _coordinates(text, "SHOVEL")


def part_two(text: str) -> str:
    """Find the coordinates of the giant X."""
    return _coordinates(text, "X")


if __name__ == "__main__":
    text = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
