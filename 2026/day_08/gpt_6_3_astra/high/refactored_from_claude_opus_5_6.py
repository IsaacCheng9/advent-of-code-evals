"""Solve Advent of Code 2026 Day 8: Word Pass."""

import re
from math import isqrt
from pathlib import Path

PART_TWO_OFFSET = 100_000_000_000_000


def _read(seed: str, start: int, stop: int) -> str:
    """Read the zero-based slice [start, stop) of the extended seed.

    Trace each run within one appended block back to its source slice.
    Every step reverses its source, so reverse the result on the way back.
    """
    if stop <= len(seed):
        return seed[start:stop]

    pieces = []
    if start < len(seed):
        pieces.append(seed[start:])
        start = len(seed)

    while start < stop:
        # Step n starts after 1 + ... + (n - 1) appended letters.
        index = start - len(seed)
        step = (1 + isqrt(8 * index + 1)) // 2
        block_end = len(seed) + step * (step + 1) // 2
        end = min(stop, block_end)

        # Step n copies [n - 1, 2n - 1) in reverse. Count backwards from
        # the block's end to get offsets from the start of that source.
        source = step - 1
        left = source + (block_end - end)
        right = source + (block_end - start)
        pieces.append(_read(seed, left, right)[::-1])
        start = end

    return "".join(pieces)


def _password(text: str, offset: int = 0) -> str:
    """Convert the one-based password position to a Python slice."""
    match = re.search(
        r"Seed: (\w+)\s+Password start: (\d+)\s+Password length: (\d+)", text
    )
    if match is None:
        raise ValueError("Input does not match the expected format.")
    seed, start, length = match.groups()
    first = int(start) - 1 + offset
    return _read(seed, first, first + int(length))


def part_one(text: str) -> str:
    """Return the password at the given position."""
    return _password(text)


def part_two(text: str) -> str:
    """Return the password at the shifted position."""
    return _password(text, PART_TWO_OFFSET)


if __name__ == "__main__":
    puzzle = Path(__file__).with_name("input.txt").read_text()
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")
