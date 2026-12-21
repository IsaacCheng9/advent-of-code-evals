"""Solve Advent of Code 2026 Day 8: Word Pass."""

from math import isqrt
from pathlib import Path

PART_TWO_OFFSET = 100_000_000_000_000


def parse(text: str) -> tuple[str, int, int]:
    """Return the seed, 1-based password start, and password length."""
    seed, start, length = (line.split(": ")[1] for line in text.strip().splitlines())
    return seed, int(start), int(length)


def letter_at(seed: str, index: int) -> str:
    """Return the letter at a 0-based index of the extended string.

    Trace the letter back through the copies until it lands in the seed. Each
    hop maps an index to O(sqrt(index)), so only a handful are needed.
    """
    while index >= len(seed):
        appended_index = index - len(seed)
        # The first k steps append k * (k + 1) / 2 letters in total, so find
        # the largest k for which that does not exceed appended_index.
        completed_steps = (isqrt(8 * appended_index + 1) - 1) // 2
        offset = appended_index - completed_steps * (completed_steps + 1) // 2
        # The next step copies indices k to 2k in reverse, starting from 2k.
        index = 2 * completed_steps - offset
    return seed[index]


def read_password(seed: str, start: int, length: int) -> str:
    """Return the password of the given length from a 1-based start."""
    first = start - 1
    return "".join(letter_at(seed, first + i) for i in range(length))


def part_one(text: str) -> str:
    """Return the password read from the extended seed."""
    return read_password(*parse(text))


def part_two(text: str) -> str:
    """Return the password after adding the Part 2 offset to its start."""
    seed, start, length = parse(text)
    return read_password(seed, start + PART_TWO_OFFSET, length)


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")
