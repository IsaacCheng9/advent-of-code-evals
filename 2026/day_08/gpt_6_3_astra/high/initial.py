"""Solve Advent of Code 2026 Day 8, Word Pass."""

from math import isqrt


def _letter(seed: str, index: int) -> str:
    """Trace a zero-based index back through reversed copies to the seed."""
    while index >= len(seed):
        offset = index - len(seed)
        # Find the step whose block starts at or before this offset:
        # step * (step - 1) / 2 <= offset < step * (step + 1) / 2.
        step = (isqrt(8 * offset + 1) + 1) // 2
        block_start = step * (step - 1) // 2
        # Count backwards from the last source letter of this step.
        index = 2 * step - 2 - (offset - block_start)
    return seed[index]


def _password(text: str, shift: int) -> str:
    """Read the requested letters after shifting the one-based start."""
    seed, start, length = (line.split(": ", 1)[1] for line in text.strip().splitlines())
    first = int(start) - 1 + shift
    return "".join(_letter(seed, i) for i in range(first, first + int(length)))


def part_one(text: str) -> str:
    """Return the password at the given start."""
    return _password(text, 0)


def part_two(text: str) -> str:
    """Return the password at the corrected start."""
    return _password(text, 100_000_000_000_000)
