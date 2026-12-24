"""Solve Advent of Code 2026 Day 7: Lava Flows."""

from collections import defaultdict
from math import gcd
from pathlib import Path

type Point = tuple[int, int]
# A name, and the offset added to the average position of its sources.
type Rule = tuple[str, Point, tuple[str, ...]]
# Integer weights of names, and the x and y totals they must sum to.
type Equation = tuple[dict[str, int], int, int]


def parse_point(text: str) -> Point:
    """Parse a comma-separated pair of integers."""
    x, y = text.split(",")
    return int(x), int(y)


def parse_rules(text: str) -> list[Rule]:
    """Parse each instruction into a name, offset, and sources.

    Raises:
        ValueError: If a line matches none of the instruction formats.
    """
    rules: list[Rule] = []
    for line in text.strip().splitlines():
        match line.split():
            case [name, "is", "at", point]:
                rules.append((name, parse_point(point), ()))
            case [name, "is", offset, "from", source]:
                rules.append((name, parse_point(offset), (source,)))
            case [name, "is", "between", first, "and", second]:
                rules.append((name, (0, 0), (first, second)))
            case _:
                raise ValueError(f"Unrecognised instruction: {line!r}")
    return rules


def follow(rules: list[Rule], target: str) -> Point:
    """Locate the target by applying rules once their sources are known.

    Start from the absolute locations. Each newly known location releases
    the rules waiting on it, so every rule is only revisited when one of its
    sources is found.

    Raises:
        ValueError: If the target cannot be reached.
    """
    dependants: defaultdict[str, list[Rule]] = defaultdict(list)
    for rule in rules:
        for source in rule[2]:
            dependants[source].append(rule)

    known: dict[str, Point] = {}
    ready = [rule for rule in rules if not rule[2]]
    while ready:
        name, (x, y), sources = ready.pop()
        if name in known:
            continue
        if sources:
            x += sum(known[source][0] for source in sources) // len(sources)
            y += sum(known[source][1] for source in sources) // len(sources)
        if name == target:
            return x, y
        known[name] = (x, y)
        ready += [
            rule
            for rule in dependants[name]
            if all(source in known for source in rule[2])
        ]
    raise ValueError(f"Cannot locate {target}")


def to_equation(rule: Rule) -> Equation:
    """Convert a rule to `n * name - sum(sources) = n * offset`.

    Scaling by the number of sources, `n`, keeps every weight an integer.
    """
    name, (x, y), sources = rule
    count = len(sources) or 1
    weights = {name: count}
    for source in sources:
        weights[source] = weights.get(source, 0) - 1
    return weights, count * x, count * y


def substitute(equation: Equation, definitions: dict[str, Equation]) -> Equation:
    """Eliminate every defined name from an equation."""
    weights, x, y = equation
    while name := next((key for key in weights if key in definitions), None):
        other_weights, other_x, other_y = definitions[name]
        # Cross-multiply by the two weights of the name so that it cancels.
        divisor = gcd(weights[name], other_weights[name])
        scale = other_weights[name] // divisor
        other_scale = weights[name] // divisor
        weights = {
            key: weight
            for key in weights | other_weights
            if (
                weight := scale * weights.get(key, 0)
                - other_scale * other_weights.get(key, 0)
            )
        }
        x = scale * x - other_scale * other_x
        y = scale * y - other_scale * other_y
    return weights, x, y


def solve(rules: list[Rule], target: str) -> Point:
    """Locate the target by solving all rules as simultaneous equations.

    Use sparse Gaussian elimination. Each equation, once rid of the names
    already defined, defines one of its remaining names. Definitions thus only
    refer to names that were undefined at the time, so they never form a cycle
    and only the target needs back-substitution.

    Raises:
        ValueError: If the rules are contradictory or do not determine the
            target.
    """
    definitions: dict[str, Equation] = {}
    for rule in rules:
        equation = substitute(to_equation(rule), definitions)
        weights, x, y = equation
        if weights:
            definitions[next(iter(weights))] = equation
        elif x or y:
            raise ValueError(f"Contradictory instruction for {rule[0]}")

    if target not in definitions:
        raise ValueError(f"Cannot locate {target}")
    # Remove the target's own definition so that the target is not eliminated.
    weights, x, y = substitute(definitions.pop(target), definitions)
    if weights.keys() != {target}:
        raise ValueError(f"Cannot locate {target}")
    return x // weights[target], y // weights[target]


def part_one(text: str) -> int | str:
    """Return the coordinates of the shovel as `x,y`."""
    x, y = follow(parse_rules(text), "SHOVEL")
    return f"{x},{y}"


def part_two(text: str) -> int | str:
    """Return the coordinates of location `X` as `x,y`."""
    x, y = solve(parse_rules(text), "X")
    return f"{x},{y}"


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
