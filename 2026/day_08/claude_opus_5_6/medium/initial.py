"""Solve Advent of Code 2026 Day 8: Word Pass."""

import re
from math import isqrt
from pathlib import Path

PART_TWO_OFFSET = 100_000_000_000_000


def parse(raw_input: str) -> tuple[str, int, int]:
    """Return the seed, 1-indexed password start, and password length."""
    match = re.fullmatch(
        r"Seed: (\w+)\s+Password start: (\d+)\s+Password length: (\d+)",
        raw_input.strip(),
    )
    if match is None:
        raise ValueError("Unexpected input format")
    seed, start, length = match.groups()
    return seed, int(start), int(length)


def part_one(raw_input: str) -> int | str:
    """Extend the seed until it contains the password, then read it."""
    text, start, length = parse(raw_input)
    step = 1
    while len(text) < start - 1 + length:
        # Step N reverses the N letters starting from the Nth letter.
        text += text[step - 1 : 2 * step - 1][::-1]
        step += 1
    return text[start - 1 : start - 1 + length]


def letter_at(seed: str, index: int) -> str:
    """Return the letter at a 0-indexed position of the extended string.

    Trace the position back through the copies until it lands in the seed.
    Each hop shrinks the index to roughly its square root.
    """
    while index >= len(seed):
        offset = index - len(seed)
        # Step N appends N letters after the N * (N - 1) / 2 letters added by
        # earlier steps, so invert the triangular number to find N.
        step = (1 + isqrt(8 * offset + 1)) // 2
        position = offset - step * (step - 1) // 2
        # Step N copies indices N - 1 to 2N - 2 in reverse order.
        index = 2 * step - 2 - position
    return seed[index]


def part_two(raw_input: str) -> int | str:
    """Read the password from the far larger start without extending."""
    seed, start, length = parse(raw_input)
    first = start - 1 + PART_TWO_OFFSET
    return "".join(letter_at(seed, first + i) for i in range(length))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
