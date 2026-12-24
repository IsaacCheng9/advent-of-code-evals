"""Solve Advent of Code 2026 Day 8, Word Pass."""

from math import isqrt


def _read(seed: str, start: int, stop: int) -> str:
    """Read the zero-based slice [start, stop) of the extended string."""
    if stop <= len(seed):
        return seed[start:stop]

    chunks = []
    if start < len(seed):
        chunks.append(seed[start:])
        start = len(seed)

    while start < stop:
        # Invert the triangular numbers to locate the block containing start.
        offset = start - len(seed)
        step = (isqrt(8 * offset + 1) + 1) // 2
        block_end = len(seed) + step * (step + 1) // 2
        chunk_end = min(stop, block_end)

        # Measure from the block's right edge since its last letter
        # comes from source index step - 1.
        source_start = step - 1 + (block_end - chunk_end)
        source_stop = step - 1 + (block_end - start)
        chunks.append(_read(seed, source_start, source_stop)[::-1])
        start = chunk_end

    return "".join(chunks)


def _password(text: str, shift: int = 0) -> str:
    """Convert the one-based password position to a zero-based slice."""
    seed, start, length = (
        line.partition(": ")[2] for line in text.strip().splitlines()
    )
    first = int(start) - 1 + shift
    return _read(seed, first, first + int(length))


def part_one(text: str) -> str:
    """Return the password at the given start."""
    return _password(text)


def part_two(text: str) -> str:
    """Return the password at the corrected start."""
    return _password(text, shift=100_000_000_000_000)
