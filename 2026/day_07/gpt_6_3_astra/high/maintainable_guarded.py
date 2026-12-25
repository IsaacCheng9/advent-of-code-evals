from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path


@dataclass(slots=True)
class Expression:
    """Represent a coordinate pair plus a weighted sum of named locations."""

    terms: dict[str, Fraction]
    x: Fraction = Fraction(0)
    y: Fraction = Fraction(0)

    def add_term(self, name: str, weight: Fraction) -> None:
        """Combine repeated locations and remove terms that cancel."""
        if name in self.terms:
            weight += self.terms[name]
        if weight:
            self.terms[name] = weight
        else:
            self.terms.pop(name, None)

    def substitute(self, definitions: dict[str, Expression]) -> None:
        """Replace leading names until the first undefined name or a constant."""
        while self.terms:
            name = min(self.terms)
            replacement = definitions.get(name)
            if replacement is None:
                break
            weight = self.terms.pop(name)
            self.x += weight * replacement.x
            self.y += weight * replacement.y
            for other, coefficient in replacement.terms.items():
                self.add_term(other, weight * coefficient)

    def solve_for(self, name: str) -> Expression:
        """Solve weight * name + rest = 0 by dividing rest by -weight."""
        divisor = -self.terms[name]
        terms = {
            other: weight / divisor
            for other, weight in self.terms.items()
            if other != name
        }
        return Expression(terms, self.x / divisor, self.y / divisor)


def _parse_rule(line: str) -> Expression:
    """Move all terms to one side so that each rule equals zero."""
    match line.split():
        case [name, "is", "at", coords]:
            x, y = map(Fraction, coords.split(","))
            return Expression({name: Fraction(-1)}, x, y)
        case [name, "is", offset, "from", base]:
            x, y = map(Fraction, offset.split(","))
            rule = Expression({name: Fraction(-1)}, x, y)
            rule.add_term(base, Fraction(1))
            return rule
        case [name, "is", "between", a, "and", b]:
            rule = Expression({name: Fraction(-2)})
            rule.add_term(a, Fraction(1))
            rule.add_term(b, Fraction(1))
            return rule
        case _:
            raise ValueError(f"Invalid instruction: {line}")


def _coordinates(text: str, target: str) -> str:
    """Solve the rules by substitution, allowing unrelated unknowns."""
    definitions: dict[str, Expression] = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        rule = _parse_rule(line)
        rule.substitute(definitions)
        if not rule.terms:
            if rule.x or rule.y:
                raise ValueError("Inconsistent instructions")
            continue

        # Define the first name in terms of later names so substitution
        # always moves forwards, even when the original rules contain cycles.
        name = min(rule.terms)
        definitions[name] = rule.solve_for(name)

    result = Expression({target: Fraction(1)})
    result.substitute(definitions)
    if result.terms:
        raise ValueError(f"Cannot resolve {target}")
    return f"{result.x},{result.y}"


def part_one(text: str) -> str:
    """Find the shovel's coordinates."""
    return _coordinates(text, "SHOVEL")


def part_two(text: str) -> str:
    """Find the coordinates of the giant X."""
    return _coordinates(text, "X")


if __name__ == "__main__":
    text = Path(__file__).with_name("input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
