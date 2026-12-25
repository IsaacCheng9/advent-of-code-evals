"""Solve Advent of Code 2026 Day 7: Lava Flows."""

from fractions import Fraction
from pathlib import Path
from typing import NamedTuple, Self

type Point = tuple[int, int]


class Rule(NamedTuple):
    """Place a location at an offset from the average of its sources.

    The offset is an absolute position when there are no sources.
    """

    name: str
    offset: Point
    sources: tuple[str, ...]


class Equation(NamedTuple):
    """State that a weighted sum of locations is at the point `x,y`."""

    weights: dict[str, Fraction]
    x: Fraction
    y: Fraction

    @classmethod
    def from_rule(cls, rule: Rule) -> Self:
        """Rearrange a rule into `name - average(sources) = offset`."""
        weights = {rule.name: Fraction(1)}
        for source in rule.sources:
            share = Fraction(1, len(rule.sources))
            weights[source] = weights.get(source, 0) - share
        x, y = rule.offset
        return cls(weights, Fraction(x), Fraction(y))

    def solve_for(self, name: str) -> Self:
        """Scale the equation so that the name has a weight of 1."""
        scale = self.weights[name]
        weights = {key: weight / scale for key, weight in self.weights.items()}
        return type(self)(weights, self.x / scale, self.y / scale)

    def eliminate(self, name: str, definition: Self) -> Self:
        """Cancel out a name using an equation already solved for it."""
        scale = self.weights[name]
        weights = dict(self.weights)
        for key, weight in definition.weights.items():
            remaining = weights.get(key, 0) - scale * weight
            if remaining:
                weights[key] = remaining
            else:
                del weights[key]
        x = self.x - scale * definition.x
        y = self.y - scale * definition.y
        return type(self)(weights, x, y)


def parse_point(text: str) -> Point:
    """Parse a pair of optionally signed integers such as `-2,+8`."""
    x, y = text.split(",")
    return int(x), int(y)


def parse_rules(text: str) -> list[Rule]:
    """Parse each instruction into a rule.

    Raises:
        ValueError: If a line matches none of the instruction formats.
    """
    rules: list[Rule] = []
    for line in text.strip().splitlines():
        match line.split():
            case [name, "is", "at", position]:
                rules.append(Rule(name, parse_point(position), ()))
            case [name, "is", offset, "from", source]:
                rules.append(Rule(name, parse_point(offset), (source,)))
            case [name, "is", "between", first, "and", second]:
                rules.append(Rule(name, (0, 0), (first, second)))
            case _:
                raise ValueError(f"Unrecognised instruction: {line!r}")
    return rules


def follow_rules(rules: list[Rule]) -> dict[str, Point]:
    """Return every location reachable by following rules from known sources.

    A name may have several rules, some of which depend on names that are
    never defined. Sweep the rules repeatedly, applying any whose sources are
    all known, until a sweep makes no progress.
    """
    known: dict[str, Point] = {}
    progressed = True
    while progressed:
        progressed = False
        for name, (x, y), sources in rules:
            if name in known or any(source not in known for source in sources):
                continue
            if sources:
                xs, ys = zip(*[known[source] for source in sources])
                x += sum(xs) // len(sources)
                y += sum(ys) // len(sources)
            known[name] = (x, y)
            progressed = True
    return known


def solve_rules(rules: list[Rule]) -> dict[str, tuple[Fraction, Fraction]]:
    """Return every location uniquely determined by the rules taken together.

    Run sparse Gaussian elimination over the rules' equations, then substitute
    backwards. A location is determined exactly when its final definition
    mentions no other names.

    Raises:
        ValueError: If the rules contradict each other.
    """
    # Map each solved name to an equation in which it has a weight of 1. A
    # definition only mentions names that were unsolved when it was added.
    definitions: dict[str, Equation] = {}
    for rule in rules:
        equation = Equation.from_rule(rule)
        # Eliminating one solved name can introduce others, so keep going until
        # none are left.
        while solved := next(
            (name for name in equation.weights if name in definitions), None
        ):
            equation = equation.eliminate(solved, definitions[solved])

        if equation.weights:
            unsolved = next(iter(equation.weights))
            definitions[unsolved] = equation.solve_for(unsolved)
        elif equation.x or equation.y:
            raise ValueError(f"Contradictory instruction: {rule}")

    # Work from the newest definition to the oldest, so that every definition
    # being substituted is already free of other solved names.
    for name, definition in reversed(definitions.items()):
        for other in definition.weights:
            if other != name and other in definitions:
                definition = definition.eliminate(other, definitions[other])
        definitions[name] = definition

    return {
        name: (definition.x, definition.y)
        for name, definition in definitions.items()
        if len(definition.weights) == 1
    }


def part_one(text: str) -> int | str:
    """Return the coordinates of the shovel as `x,y`."""
    x, y = follow_rules(parse_rules(text))["SHOVEL"]
    return f"{x},{y}"


def part_two(text: str) -> int | str:
    """Return the coordinates of location `X` as `x,y`."""
    x, y = solve_rules(parse_rules(text))["X"]
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
