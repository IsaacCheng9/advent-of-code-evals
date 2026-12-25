"""Advent of Code 2026 Day 8: Word Pass."""

from math import isqrt
from pathlib import Path

PART_TWO_OFFSET = 100_000_000_000_000


def _slice(seed: str, start: int, stop: int) -> str:
    """Read a zero-based, half-open slice of the extended string.

    Trace each contiguous piece back through the step that appended it.
    Each step maps positions to roughly their square root, so even distant
    slices reach the seed in a handful of recursive calls.

    Args:
        seed: Original string of at least two letters.
        start: First index to read.
        stop: First index to exclude.

    Returns:
        The requested letters in order.
    """
    if stop <= len(seed):
        return seed[start:stop]

    pieces = []
    if start < len(seed):
        pieces.append(seed[start:])
        start = len(seed)

    while start < stop:
        # Invert the triangular lengths to find the step containing start.
        distance = start - len(seed)
        step = (isqrt(8 * distance + 1) + 1) // 2
        block_end = len(seed) + step * (step + 1) // 2
        end = min(stop, block_end)

        # The block's last letter came from index step - 1. Count backwards
        # from block_end to map both slice boundaries into the source.
        source_start = step - 1 + (block_end - end)
        source_stop = step - 1 + (block_end - start)
        pieces.append(_slice(seed, source_start, source_stop)[::-1])
        start = end

    return "".join(pieces)


def _password(text: str, offset: int = 0) -> str:
    fields = {}
    for line in text.splitlines():
        key, _, value = line.partition(":")
        fields[key.strip().lower()] = value.strip()

    try:
        seed = fields["seed"]
        start = int(fields["password start"]) - 1 + offset
        length = int(fields["password length"])
    except KeyError as exc:
        raise ValueError(f"Missing required input field: {exc}") from exc

    return _slice(seed, start, start + length)


def part_one(text: str) -> str:
    """Read the password at the given one-based position.

    Args:
        text: Puzzle input with the seed, start and length.

    Returns:
        The requested password.
    """
    return _password(text)


def part_two(text: str) -> str:
    """Read the password at the shifted position.

    Args:
        text: Puzzle input with the seed, start and length.

    Returns:
        The password after applying the part two offset.
    """
    return _password(text, PART_TWO_OFFSET)


if __name__ == "__main__":
    puzzle = Path(__file__).with_name("input.txt").read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")
