"""Solve Advent of Code 2026 Day 8: Word Pass."""

import re
from math import isqrt
from pathlib import Path

INPUT_PATTERN = re.compile(
    r"Seed: (\w+)\s+Password start: (\d+)\s+Password length: (\d+)"
)
PART_TWO_OFFSET = 100_000_000_000_000


def parse(text: str) -> tuple[str, int, int]:
    """Return the seed, 1-based password start, and password length."""
    match = INPUT_PATTERN.search(text)
    if match is None:
        raise ValueError("Input does not match the expected format.")
    seed, start, length = match.groups()
    return seed, int(start), int(length)


def letter_at(seed: str, index: int) -> str:
    """Return the letter at a 0-based index of the extended string.

    Trace the letter back through the copies that produced it until it lands
    in the seed, rather than building the string. Each copy comes from an
    index of roughly the square root of its own, so few hops are needed.
    """
    seed_length = len(seed)
    while index >= seed_length:
        appended_index = index - seed_length
        # The first n steps append n * (n + 1) / 2 letters in total, so find
        # the largest n whose total does not exceed appended_index.
        completed_steps = (isqrt(8 * appended_index + 1) - 1) // 2
        completed_letters = completed_steps * (completed_steps + 1) // 2
        offset_in_step = appended_index - completed_letters
        # The next step, n + 1, copies indices n to 2n in reverse order.
        index = 2 * completed_steps - offset_in_step
    return seed[index]


def read_password(seed: str, start: int, length: int) -> str:
    """Return the password of the given length at a 1-based start."""
    first_index = start - 1
    return "".join(
        letter_at(seed, index) for index in range(first_index, first_index + length)
    )


def part_one(text: str) -> str:
    """Return the password at the given start."""
    seed, start, length = parse(text)
    return read_password(seed, start, length)


def part_two(text: str) -> str:
    """Return the password after adding the Part 2 offset to its start."""
    seed, start, length = parse(text)
    return read_password(seed, start + PART_TWO_OFFSET, length)


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")
