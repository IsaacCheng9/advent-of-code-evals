"""Solve Advent of Code 2026 Day 8: Word Pass."""

import re
from math import isqrt
from pathlib import Path

PART_TWO_OFFSET = 100_000_000_000_000
INPUT_PATTERN = re.compile(
    r"Seed: (\w+)\s+Password start: (\d+)\s+Password length: (\d+)"
)


def parse(raw_input: str) -> tuple[str, int, int]:
    """Return the seed, 1-indexed password start, and password length."""
    match = INPUT_PATTERN.fullmatch(raw_input.strip())
    if match is None:
        raise ValueError("Unexpected input format")
    seed, start, length = match.groups()
    return seed, int(start), int(length)


def letter_at(seed: str, index: int) -> str:
    """Return the letter at a 0-indexed position of the extended string.

    Trace the letter back through the copies until it lands in the seed. Each
    hop shrinks the index to roughly its square root, so this takes
    O(log log index) hops and never builds the string.
    """
    while index >= len(seed):
        copied = index - len(seed)
        # Steps before N append N * (N - 1) / 2 letters in total, so invert
        # the triangular number to find the step that wrote this letter.
        step = (1 + isqrt(8 * copied + 1)) // 2
        offset = copied - step * (step - 1) // 2
        # Step N copies indices N - 1 to 2N - 2, last letter first.
        index = 2 * step - 2 - offset
    return seed[index]


def read_password(raw_input: str, start_offset: int = 0) -> str:
    """Read the password after shifting its start by the given offset."""
    seed, start, length = parse(raw_input)
    first = start - 1 + start_offset
    return "".join(letter_at(seed, i) for i in range(first, first + length))


def part_one(raw_input: str) -> str:
    """Return the password at the given start."""
    return read_password(raw_input)


def part_two(raw_input: str) -> str:
    """Return the password at the start shifted by the protocol change."""
    return read_password(raw_input, PART_TWO_OFFSET)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
