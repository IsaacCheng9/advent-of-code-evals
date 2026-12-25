"""Solve Advent of Code 2026 Day 8, Word Pass."""

from math import isqrt

START_CORRECTION = 100_000_000_000_000


def _letter_at(seed: str, index: int) -> str:
    """Return the letter at a zero-based index of the extended string.

    Follow each copied letter back to its source until it lands in the seed.
    Every hop shrinks the index to roughly its square root, so only a handful
    of hops are needed and the string is never built.
    """
    seed_length = len(seed)
    while index >= seed_length:
        # Steps 1 to N - 1 append N * (N - 1) / 2 letters in total, so invert
        # that triangular number to find the step that wrote this letter.
        offset = index - seed_length
        step = (isqrt(8 * offset + 1) + 1) // 2
        position = offset - step * (step - 1) // 2
        # Step N copies indices N - 1 to 2N - 2, last letter first.
        index = 2 * step - 2 - position
    return seed[index]


def _password(text: str, correction: int = 0) -> str:
    """Read the password after adding a correction to its start value."""
    seed, start, length = (
        line.split(": ")[1] for line in text.strip().splitlines()
    )
    first = int(start) - 1 + correction
    return "".join(
        _letter_at(seed, index) for index in range(first, first + int(length))
    )


def part_one(text: str) -> str:
    """Return the password at the given start."""
    return _password(text)


def part_two(text: str) -> str:
    """Return the password at the corrected start."""
    return _password(text, START_CORRECTION)
