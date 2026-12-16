"""Solve Advent of Code 2026 Day 8, Word Pass."""

from math import isqrt

PART_TWO_SHIFT = 100_000_000_000_000


def _source_index(offset: int) -> int:
    """Map a zero-based offset after the seed to its original index.

    Step n appends n letters, so its block starts after n(n - 1) / 2
    appended letters. Invert that count with integer arithmetic to find
    the largest n whose block starts at or before the offset.
    """
    step = (1 + isqrt(1 + 8 * offset)) // 2
    block_start = step * (step - 1) // 2
    index_in_block = offset - block_start

    # Count backwards through the source slice, starting at its last index.
    source_start = step - 1
    source_last = source_start + step - 1
    return source_last - index_in_block


def _letter_at(seed: str, index: int) -> str:
    """Trace a zero-based index through earlier copies until it hits the seed."""
    while index >= len(seed):
        index = _source_index(index - len(seed))
    return seed[index]


def _password(text: str, *, shift: int = 0) -> str:
    """Read the requested letters without building the extended string."""
    seed_line, start_line, length_line = text.strip().splitlines()
    seed = seed_line.removeprefix("Seed: ")
    start = int(start_line.removeprefix("Password start: "))
    length = int(length_line.removeprefix("Password length: "))

    first_index = start - 1 + shift
    indices = range(first_index, first_index + length)
    return "".join(_letter_at(seed, index) for index in indices)


def part_one(text: str) -> str:
    """Return the password at the supplied one-based start."""
    return _password(text)


def part_two(text: str) -> str:
    """Return the password after applying the warden's correction."""
    return _password(text, shift=PART_TWO_SHIFT)
