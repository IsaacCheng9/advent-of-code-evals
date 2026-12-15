import sys
from functools import cache


def _parse(text: str) -> list[tuple[int, int, str, int]]:
    """Represent each update as sign * acc + offset with an optional guard."""
    program = []
    for line in text.splitlines():
        if not line.strip():
            continue
        _, _, left, operator, right, *guard = line.split()
        sign, offset = (1, int(right)) if operator == "+" else (-1, int(left))
        comparison, limit = (guard[2], int(guard[3])) if guard else ("", 0)
        program.append((sign, offset, comparison, limit))
    return program


def _run(text: str, acc: int) -> int:
    """Execute the warehouse program with the given initial accumulator."""
    for sign, offset, comparison, limit in _parse(text):
        if comparison == "<" and acc >= limit:
            continue
        if comparison == ">" and acc <= limit:
            continue
        acc = sign * acc + offset
    return acc


def part_one(text: str) -> int | str:
    """Return the storage location of item 2026."""
    return _run(text, 2026)


def part_two(text: str) -> int | str:
    """Count all integer location IDs that produce item 2026."""
    program = _parse(text)

    @cache
    def count(index: int, low: int, high: int) -> int:
        """Count successful values in the inclusive range before this step."""
        if index == len(program):
            return int(low <= 2026 <= high)

        sign, offset, comparison, limit = program[index]
        # Count the skipped branch separately even if the outputs overlap.
        skipped = 0
        if comparison == "<" and high >= limit:
            skipped = count(index + 1, max(low, limit), high)
            high = limit - 1
        elif comparison == ">" and low <= limit:
            skipped = count(index + 1, low, min(high, limit))
            low = limit + 1

        if low > high:
            return skipped
        if sign == -1:
            low, high = -high, -low
        return skipped + count(index + 1, low + offset, high + offset)

    # Bound the magnitude by undoing each update, adding at most abs(offset).
    bound = 2026 + sum(abs(offset) for _, offset, _, _ in program)
    return count(0, -bound, bound)


if __name__ == "__main__":
    text = sys.stdin.read()
    print(part_one(text))
    print(part_two(text))
