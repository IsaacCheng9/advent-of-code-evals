"""Solve Advent of Code 2026 Day 8, Word Pass."""

from math import isqrt


def _read(seed: str, start: int, stop: int) -> str:
    """Read the zero-based slice [start, stop) without expanding the seed."""
    if stop <= len(seed):
        return seed[start:stop]

    pieces = []
    if start < len(seed):
        pieces.append(seed[start:])
        start = len(seed)

    # Invert the triangular numbers to find the first overlapping block.
    # Block n ends after n * (n + 1) / 2 letters beyond the seed.
    offset = start - len(seed)
    step = (isqrt(8 * offset + 1) + 1) // 2
    block_stop = len(seed) + step * (step + 1) // 2

    while start < stop:
        end = min(stop, block_stop)
        # Measure from the right edge because the copy reverses the slice
        # that starts at index step - 1.
        source_start = step - 1 + (block_stop - end)
        source_stop = step - 1 + (block_stop - start)
        pieces.append(_read(seed, source_start, source_stop)[::-1])
        start = end
        step += 1
        block_stop += step

    return "".join(pieces)


def _password(text: str, shift: int = 0) -> str:
    """Convert the shifted one-based start to a zero-based slice."""
    seed, start, length = (line.split(": ", 1)[1] for line in text.strip().splitlines())
    first = int(start) - 1 + shift
    return _read(seed, first, first + int(length))


def part_one(text: str) -> str:
    """Return the password at the given start."""
    return _password(text)


def part_two(text: str) -> str:
    """Return the password at the corrected start."""
    return _password(text, shift=100_000_000_000_000)
