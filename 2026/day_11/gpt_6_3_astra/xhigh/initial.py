from collections import defaultdict
from itertools import pairwise


class _Instruction:
    def __init__(self, line: str) -> None:
        _, _, left, op, right, *condition = line.split()
        self.add = op == "+"
        self.value = int(right if self.add else left)
        self.cut: int | None = None
        if condition:
            _, _, comparison, value = condition
            # Split at the first integer on the right of the condition.
            self.below = comparison == "<"
            self.cut = int(value) if self.below else int(value) + 1

    def apply(self, acc: int) -> int:
        """Run this instruction if its condition holds."""
        if self.cut is not None and (acc < self.cut) != self.below:
            return acc
        return acc + self.value if self.add else self.value - acc


def _parse(text: str) -> list[_Instruction]:
    return [_Instruction(line) for line in text.splitlines() if line.strip()]


def part_one(text: str) -> int | str:
    """Run the program with an initial accumulator of 2026."""
    acc = 2026
    for instruction in _parse(text):
        acc = instruction.apply(acc)
    return acc


def part_two(text: str) -> int | str:
    """Count the location IDs that produce item 2026."""
    program = _parse(text)
    # Bound the initial magnitude by undoing each operation. Each inverse
    # can increase the magnitude by at most the absolute operand.
    bound = 2026 + sum(abs(instruction.value) for instruction in program)
    changes = {-bound: 1, bound + 1: -1}

    for instruction in program:
        # Split the constant-count intervals where the condition changes.
        if instruction.cut is not None:
            changes.setdefault(instruction.cut, 0)

        updated: dict[int, int] = defaultdict(int)
        count = 0
        for start, stop in pairwise(sorted(changes)):
            count += changes[start]
            if not count:
                continue

            # Map both inclusive endpoints. Record changes in multiplicity
            # so that overlapping output intervals add on the next sweep.
            first = instruction.apply(start)
            last = instruction.apply(stop - 1)
            updated[min(first, last)] += count
            updated[max(first, last) + 1] -= count
        changes = updated

    return sum(delta for value, delta in changes.items() if value <= 2026)
