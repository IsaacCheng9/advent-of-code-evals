"""Solve Advent of Code 2026 Day 8: Word Pass."""

from math import isqrt
from pathlib import Path

PART_TWO_OFFSET = 100_000_000_000_000


def parse(text: str) -> tuple[str, int, int]:
    """Return the seed, 1-based password start, and password length."""
    seed, start, length = (
        line.split(": ")[1] for line in text.strip().splitlines()
    )
    return seed, int(start), int(length)


def letter_at(seed: str, index: int) -> str:
    """Return the letter at a 0-based index of the extended string.

    Trace the letter back through the copies until it lands in the seed. With
    steps counted from 0, step n reverses indices n to 2n onto the end of the
    string, after the n(n + 1) / 2 letters that earlier steps appended.

    Each hop takes an index i to O(sqrt(i)), so O(log log i) hops suffice.
    """
    while (appended := index - len(seed)) >= 0:
        # Invert the triangular number to find the step that wrote the letter.
        step = (isqrt(8 * appended + 1) - 1) // 2
        offset = appended - step * (step + 1) // 2
        index = 2 * step - offset
    return seed[index]


def read_password(seed: str, start: int, length: int) -> str:
    """Return the password of the given length at a 1-based start."""
    first = start - 1
    return "".join(letter_at(seed, i) for i in range(first, first + length))


def part_one(text: str) -> str:
    """Return the password at the given start."""
    return read_password(*parse(text))


def part_two(text: str) -> str:
    """Return the password after adding the Part 2 offset to its start."""
    seed, start, length = parse(text)
    return read_password(seed, start + PART_TWO_OFFSET, length)


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")
