"""Advent of Code 2026 Day 8: Word Pass."""

from math import isqrt
from pathlib import Path

PART_TWO_SHIFT = 100_000_000_000_000


def parse(text: str) -> tuple[str, int, int]:
    """Return the seed, 1-based password start, and password length."""
    fields = dict(line.split(": ") for line in text.strip().splitlines())
    return (
        fields["Seed"].strip(),
        int(fields["Password start"]),
        int(fields["Password length"]),
    )


def letter_at(seed: str, index: int) -> str:
    """Return the letter at a 0-based index of the extended string.

    Step N appends N letters, so the string has len(seed) + N(N - 1)/2 letters
    before step N. Trace the index back through the steps that copied it until
    it lands in the seed, which avoids building the string.

    Args:
        seed: Starting string for the extension algorithm.
        index: 0-based index into the extended string.

    Returns:
        The single letter at that index.
    """
    while index >= len(seed):
        appended = index - len(seed)
        # Find the largest number of completed steps whose total appended
        # letters, steps * (steps + 1) / 2, does not exceed this offset.
        steps = (isqrt(8 * appended + 1) - 1) // 2
        offset = appended - steps * (steps + 1) // 2
        # Step N = steps + 1 copies 0-based indices N - 1 to 2N - 2 in reverse.
        index = 2 * steps - offset
    return seed[index]


def read_password(text: str, start_shift: int = 0) -> str:
    """Return the password after adding a shift to the password start."""
    seed, start, length = parse(text)
    first = start - 1 + start_shift
    return "".join(letter_at(seed, index) for index in range(first, first + length))


def part_one(text: str) -> str:
    """Return the password read from the extended string."""
    return read_password(text)


def part_two(text: str) -> str:
    """Return the password read from the shifted password start."""
    return read_password(text, PART_TWO_SHIFT)


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")
