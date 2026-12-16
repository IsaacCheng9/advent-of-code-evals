from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path


@dataclass
class Equation:
    """Represent a weighted sum of locations equal to the point (x, y)."""

    coefficients: dict[str, Fraction]
    x: Fraction
    y: Fraction

    def eliminate(self, name: str, pivot: Equation) -> None:
        """Subtract a multiple of the pivot to cancel name on both axes."""
        factor = self.coefficients[name] / pivot.coefficients[name]
        for location, weight in pivot.coefficients.items():
            remaining = self.coefficients.get(location, 0) - factor * weight
            if remaining:
                self.coefficients[location] = remaining
            else:
                del self.coefficients[location]
        self.x -= factor * pivot.x
        self.y -= factor * pivot.y


def _parse_instruction(line: str) -> Equation:
    """Move all location terms to the left and combine repeated names."""
    coefficients = defaultdict(Fraction)
    match line.split():
        case [name, "is", "at", coordinates]:
            coefficients[name] = Fraction(1)
            x, y = map(Fraction, coordinates.split(","))
        case [name, "is", offset, "from", base]:
            coefficients[name] = Fraction(1)
            coefficients[base] -= 1
            x, y = map(Fraction, offset.split(","))
        case [name, "is", "between", first, "and", second]:
            # Double the midpoint to get the sum of the endpoints.
            coefficients[name] = Fraction(2)
            coefficients[first] -= 1
            coefficients[second] -= 1
            x = y = Fraction(0)
        case _:
            raise ValueError(f"Invalid instruction: {line}")

    terms = {name: weight for name, weight in coefficients.items() if weight}
    return Equation(terms, x, y)


def _coordinates(text: str, target: str) -> str:
    """Solve both axes together using sparse Gaussian elimination.

    Order the target last so that its pivot equation contains only the
    target, even when other locations have no unique solution.
    """
    pivots: dict[str, Equation] = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        equation = _parse_instruction(line)
        while equation.coefficients:
            name = min(equation.coefficients.keys() - {target}, default=target)
            if name not in pivots:
                pivots[name] = equation
                break
            equation.eliminate(name, pivots[name])
        else:
            if equation.x or equation.y:
                raise ValueError("Inconsistent instructions")

    if target not in pivots:
        raise ValueError(f"Cannot resolve {target}")
    result = pivots[target]
    scale = result.coefficients[target]
    return f"{result.x / scale},{result.y / scale}"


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
