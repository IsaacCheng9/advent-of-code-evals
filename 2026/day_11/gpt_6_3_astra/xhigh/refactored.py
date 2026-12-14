from collections.abc import Iterator
from math import inf

_ITEM = 2026
type _Condition = tuple[str, int]
type _Changes = dict[int | float, int]


def _instructions(text: str) -> Iterator[tuple[str, int, _Condition | None]]:
    """Yield each arithmetic operator, operand and optional condition."""
    for line in text.splitlines():
        if not line.strip():
            continue
        _, _, left, op, right, *guard = line.split()
        value = int(right if op == "+" else left)
        condition = None
        if guard:
            _, _, comparison, limit = guard
            condition = comparison, int(limit)
        yield op, value, condition


def part_one(text: str) -> int:
    """Run the program with item 2026 as the initial accumulator."""
    acc = _ITEM
    for op, value, condition in _instructions(text):
        if condition:
            comparison, limit = condition
            if comparison == "<" and acc >= limit:
                continue
            if comparison == ">" and acc <= limit:
                continue
        acc = acc + value if op == "+" else value - acc
    return acc


def _split(changes: _Changes, condition: _Condition) -> tuple[_Changes, _Changes]:
    """Separate the counts that take the instruction from those that skip it."""
    comparison, limit = condition
    cut = limit if comparison == "<" else limit + 1
    lower: _Changes = {}
    upper: _Changes = {}
    for point, delta in changes.items():
        if point < cut:
            lower[point] = delta
        elif point > cut:
            upper[point] = delta

    # Rebuild the jump at the cut on each side. Each half must have zero
    # count outside its range, so its jumps must sum to zero.
    lower[cut] = -sum(lower.values())
    upper[cut] = -sum(upper.values())
    return (lower, upper) if comparison == "<" else (upper, lower)


def part_two(text: str) -> int:
    """Count all starting locations that end at item 2026."""
    # Store jumps in the number of locations reaching each accumulator value.
    # Start with one location per integer, including both unbounded tails.
    changes: _Changes = {-inf: 1, inf: -1}
    for op, value, condition in _instructions(text):
        skipped: _Changes = {}
        if condition:
            changes, skipped = _split(changes, condition)

        if op == "+":
            changes = {x + value: delta for x, delta in changes.items()}
        else:
            # Reflect the boundary between x - 1 and x. The new right-hand
            # integer is value - (x - 1), and the jump reverses direction.
            changes = {value + 1 - x: -delta for x, delta in changes.items()}

        for point, delta in skipped.items():
            changes[point] = changes.get(point, 0) + delta

    return sum(delta for point, delta in changes.items() if point <= _ITEM)
