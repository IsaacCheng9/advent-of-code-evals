from collections import defaultdict
from fractions import Fraction
from math import gcd
from pathlib import Path

type Row = dict[str, int]
type Equation = tuple[Row, int, int]


def _equation(line: str) -> Equation:
    """Express both axes as one row of coefficients and two constants."""
    row = defaultdict(int)
    match line.split():
        case [name, "is", "at", coords]:
            row[name] = 1
            x, y = map(int, coords.split(","))
        case [name, "is", offset, "from", base]:
            row[name] = 1
            row[base] -= 1
            x, y = map(int, offset.split(","))
        case [name, "is", "between", left, "and", right]:
            row[name] = 2
            row[left] -= 1
            row[right] -= 1
            x = y = 0
        case _:
            raise ValueError(f"Invalid instruction: {line}")
    return {key: value for key, value in row.items() if value}, x, y


def _eliminate(name: str, equation: Equation, pivot: Equation) -> Equation:
    """Cancel a location using the smallest integer multipliers."""
    row, x, y = equation
    other, px, py = pivot
    common = gcd(row[name], other[name])
    scale = other[name] // common
    factor = row[name] // common

    reduced = {key: scale * value for key, value in row.items()}
    for key, value in other.items():
        reduced[key] = reduced.get(key, 0) - factor * value
        if not reduced[key]:
            del reduced[key]
    return reduced, scale * x - factor * px, scale * y - factor * py


def _coordinates(text: str, target: str) -> str:
    """Isolate the target with sparse integer Gaussian elimination."""
    pivots: dict[str, Equation] = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        row, x, y = _equation(line)
        while row:
            # Put the target last so its pivot contains no other locations.
            name = min(row.keys() - {target}, default=target)
            if name not in pivots:
                pivots[name] = row, x, y
                break
            row, x, y = _eliminate(name, (row, x, y), pivots[name])
        if not row and (x or y):
            raise ValueError("Inconsistent instructions")

    if target not in pivots:
        raise ValueError(f"Cannot resolve {target}")
    row, x, y = pivots[target]
    return f"{Fraction(x, row[target])},{Fraction(y, row[target])}"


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
