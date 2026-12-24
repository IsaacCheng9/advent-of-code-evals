from fractions import Fraction
from math import gcd
from pathlib import Path

type Equation = tuple[dict[str, int], int, int]


def _equation(line: str) -> Equation:
    """Express both axes as one coefficient row and two integer constants."""
    match line.split():
        case [name, "is", "at", coords]:
            x, y = map(int, coords.split(","))
            return {name: 1}, x, y
        case [name, "is", offset, "from", base]:
            x, y = map(int, offset.split(","))
            row = {name: 1}
            references = (base,)
        case [name, "is", "between", left, "and", right]:
            # Double the midpoint to keep the coefficients integral.
            x = y = 0
            row = {name: 2}
            references = (left, right)
        case _:
            raise ValueError(f"Invalid instruction: {line}")

    # Combine repeated names, including references to the location itself.
    for ref in references:
        row[ref] = row.get(ref, 0) - 1
        if not row[ref]:
            del row[ref]
    return row, x, y


def _eliminate(equation: Equation, pivot: Equation, name: str) -> Equation:
    """Cancel one variable using the smallest integer multipliers."""
    row, x, y = equation
    other, px, py = pivot
    common = gcd(row[name], other[name])
    a, b = other[name] // common, row[name] // common
    reduced = {}
    for key in row.keys() | other.keys():
        value = a * row.get(key, 0) - b * other.get(key, 0)
        if value:
            reduced[key] = value
    return reduced, a * x - b * px, a * y - b * py


def _coordinates(text: str, target: str) -> str:
    """Solve for one location even when unrelated coordinates are unknown."""
    pivots: dict[str, Equation] = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        row, x, y = _equation(line)
        while row:
            # Order the target last so its pivot contains no other variables.
            name = min(row, key=lambda key: (key == target, key))
            if name not in pivots:
                pivots[name] = row, x, y
                break
            row, x, y = _eliminate((row, x, y), pivots[name], name)
        else:
            if x or y:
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
