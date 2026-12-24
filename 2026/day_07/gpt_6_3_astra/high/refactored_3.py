from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from math import gcd
from pathlib import Path


@dataclass(slots=True)
class Equation:
    """Represent a weighted sum of locations equal to the vector (x, y)."""

    terms: dict[str, int]
    x: int
    y: int

    def reduce(self, pivots: dict[str, "Equation"]) -> int:
        """Cancel known leading terms in place and return the row multiplier."""
        # Always eliminate in alphabetical order so cancelled names stay gone.
        scale = 1
        while self.terms and (name := min(self.terms)) in pivots:
            pivot = pivots[name]
            a, b = self.terms[name], pivot.terms[name]

            # Use the smallest integer multiples that cancel this location.
            common = gcd(a, b)
            row_factor, pivot_factor = b // common, a // common
            if row_factor != 1:
                for key in self.terms:
                    self.terms[key] *= row_factor
                scale *= row_factor
            for key, value in pivot.terms.items():
                self.terms[key] = self.terms.get(key, 0) - pivot_factor * value
                if not self.terms[key]:
                    del self.terms[key]
            self.x = row_factor * self.x - pivot_factor * pivot.x
            self.y = row_factor * self.y - pivot_factor * pivot.y
        return scale


def _parse(line: str) -> Equation:
    """Move all named locations to the left, combining repeated names."""
    terms = defaultdict(int)
    match line.split():
        case [name, "is", "at", coords]:
            terms[name] = 1
            x, y = map(int, coords.split(","))
        case [name, "is", offset, "from", base]:
            terms[name] = 1
            terms[base] -= 1
            x, y = map(int, offset.split(","))
        case [name, "is", "between", first, "and", second]:
            terms[name] = 2
            terms[first] -= 1
            terms[second] -= 1
            x = y = 0
        case _:
            raise ValueError(f"Invalid instruction: {line}")
    return Equation({k: v for k, v in terms.items() if v}, x, y)


@lru_cache(maxsize=1)
def _pivots(text: str) -> dict[str, Equation]:
    """Build a sparse echelon form shared by both target queries."""
    pivots: dict[str, Equation] = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        equation = _parse(line)
        equation.reduce(pivots)
        if equation.terms:
            pivots[min(equation.terms)] = equation
        elif equation.x or equation.y:
            raise ValueError("Inconsistent instructions")
    return pivots


def _coordinates(text: str, target: str) -> str:
    """Resolve just the target, allowing unrelated locations to remain free."""
    # Reduce -target = 0. The residual is the target times the row multiplier.
    query = Equation({target: -1}, 0, 0)
    scale = query.reduce(_pivots(text))
    if query.terms:
        raise ValueError(f"Cannot resolve {target}")
    return f"{Fraction(query.x, scale)},{Fraction(query.y, scale)}"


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
