"""Solve Advent of Code 2026 Day 8, Word Pass."""

import sys
from math import isqrt


def _letter_at(seed: str, index: int) -> str:
    """Trace a zero-based index back through reversed copies to the seed."""
    while index >= len(seed):
        added = index - len(seed)
        # Find the step n with n(n-1)/2 <= added < n(n+1)/2.
        step = (isqrt(8 * added + 1) + 1) // 2
        offset = added - step * (step - 1) // 2
        # Count backwards from the last index of the copied slice.
        index = 2 * (step - 1) - offset
    return seed[index]


def _password(text: str, shift: int) -> str:
    """Read the requested letters after shifting the one-based start."""
    seed, start_text, length_text = (
        line.split()[-1] for line in text.strip().splitlines()
    )
    start = int(start_text) - 1 + shift
    stop = start + int(length_text)
    return "".join(_letter_at(seed, index) for index in range(start, stop))


def part_one(text: str) -> int | str:
    """Return the password at the given start position."""
    return _password(text, 0)


def part_two(text: str) -> int | str:
    """Return the password at the corrected start position."""
    return _password(text, 100_000_000_000_000)


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
