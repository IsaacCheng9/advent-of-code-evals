"""Solve Advent of Code 2026 Day 8, Word Pass."""

from math import isqrt

PART_TWO_SHIFT = 100_000_000_000_000


def _seed_index(index: int, seed_length: int) -> int:
    """Trace a zero-based index through reversed copies to the original seed.

    Args:
        index: Position in the extended string.
        seed_length: Number of letters before the first copied block.

    Returns:
        The zero-based position of the corresponding seed letter.
    """
    while index >= seed_length:
        offset = index - seed_length

        # Invert the triangular number n * (n + 1) // 2 to count the
        # complete blocks before the one containing this letter.
        n = (isqrt(8 * offset + 1) - 1) // 2
        block_start = n * (n + 1) // 2

        # Step n + 1 copies indices n through 2 * n in reverse order.
        index = 2 * n - (offset - block_start)

    return index


def _password(text: str, shift: int = 0) -> str:
    """Read only the requested letters of the extended string.

    Args:
        text: Puzzle input with the seed, one-based start and length.
        shift: Number of positions to add to the start.

    Returns:
        The password at the shifted start.
    """
    seed, start, length = (
        line.partition(": ")[2] for line in text.strip().splitlines()
    )
    first = int(start) - 1 + shift
    positions = range(first, first + int(length))
    seed_length = len(seed)
    return "".join(seed[_seed_index(i, seed_length)] for i in positions)


def part_one(text: str) -> str:
    """Read the password at the given start.

    Args:
        text: Puzzle input.

    Returns:
        The requested sequence of seed letters.
    """
    return _password(text)


def part_two(text: str) -> str:
    """Read the password at the corrected start.

    Args:
        text: Puzzle input.

    Returns:
        The requested sequence of seed letters.
    """
    return _password(text, PART_TWO_SHIFT)
