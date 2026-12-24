"""Solve Advent of Code 2026 Day 8, Word Pass."""

from math import isqrt

PART_TWO_SHIFT = 100_000_000_000_000


def _read(seed: str, start: int, stop: int) -> str:
    """Read the zero-based slice [start, stop) from the extended seed."""
    if stop <= len(seed):
        return seed[start:stop]

    parts = []
    if start < len(seed):
        parts.append(seed[start:])
        start = len(seed)

    # Invert the triangular numbers to find the first overlapping step.
    offset = start - len(seed)
    step = (isqrt(8 * offset + 1) + 1) // 2
    block_end = len(seed) + step * (step + 1) // 2

    while start < stop:
        end = min(stop, block_end)
        # Count backwards from the block end to map into the source
        # slice, which starts at index step - 1 before reversal.
        source_start = step - 1 + (block_end - end)
        source_stop = step - 1 + (block_end - start)
        parts.append(_read(seed, source_start, source_stop)[::-1])

        start = end
        step += 1
        block_end += step

    return "".join(parts)


def _password(text: str, shift: int = 0) -> str:
    """Convert the one-based password start to a shifted slice."""
    seed, start, length = (line.split(": ", 1)[1] for line in text.strip().splitlines())
    first = int(start) - 1 + shift
    return _read(seed, first, first + int(length))


def part_one(text: str) -> str:
    """Return the password at the supplied start."""
    return _password(text)


def part_two(text: str) -> str:
    """Return the password at the corrected start."""
    return _password(text, PART_TWO_SHIFT)
