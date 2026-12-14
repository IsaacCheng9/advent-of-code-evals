"""Solve Advent of Code 2026 Day 8, Word Pass."""

import sys
from math import isqrt


def _read(seed: str, start: int, stop: int) -> str:
    """Read the zero-based slice [start, stop) without expanding the seed."""
    size = len(seed)
    if stop <= size:
        return seed[start:stop]

    chunks = []
    if start < size:
        chunks.append(seed[start:])
        start = size

    # Find the first step n with size + n(n+1)/2 > start.
    step = (isqrt(8 * (start - size) + 1) + 1) // 2
    block_end = size + step * (step + 1) // 2
    while start < stop:
        end = min(stop, block_end)
        # Measure from the block's end because step n reverses [n-1, 2n-1).
        source_start = step - 1 + (block_end - end)
        source_stop = source_start + (end - start)
        chunks.append(_read(seed, source_start, source_stop)[::-1])
        start = end
        step += 1
        block_end += step

    return "".join(chunks)


def _password(text: str, shift: int = 0) -> str:
    """Convert the shifted one-based password position to a slice."""
    seed, position, length = (line.split()[-1] for line in text.strip().splitlines())
    start = int(position) - 1 + shift
    return _read(seed, start, start + int(length))


def part_one(text: str) -> str:
    """Return the password at the given position."""
    return _password(text)


def part_two(text: str) -> str:
    """Return the password at the corrected position."""
    return _password(text, shift=100_000_000_000_000)


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
