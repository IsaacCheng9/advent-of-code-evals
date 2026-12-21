"""Advent of Code 2026 Day 8: Word Pass."""

from math import isqrt
from pathlib import Path

PART_TWO_START_OFFSET = 100_000_000_000_000


def part_one(text: str) -> str:
    """Return the password at the given start position."""
    return read_password(*parse_input(text))


def part_two(text: str) -> str:
    """Return the password after applying the Part Two start offset."""
    seed, start, length = parse_input(text)
    return read_password(seed, start + PART_TWO_START_OFFSET, length)


def parse_input(text: str) -> tuple[str, int, int]:
    """Return the seed, 1-based password start, and password length."""
    seed, start, length = (line.split(": ")[1] for line in text.splitlines())
    return seed, int(start), int(length)


def read_password(seed: str, start: int, length: int) -> str:
    """Return the letters of the extended string from a 1-based start."""
    first = start - 1
    return "".join(find_letter(seed, i) for i in range(first, first + length))


def find_letter(seed: str, index: int) -> str:
    """Return the letter at a 0-based index of the extended string.

    Follow the letter back through the steps that copied it until it lands in
    the seed. Each hop shrinks the index to roughly its square root, so this
    takes O(log log index) hops and never builds the string.

    Args:
        seed: Initial string, containing at least two letters.
        index: 0-based position in the extended string.

    Returns:
        The letter at that position.
    """
    while index >= len(seed):
        appended_index = index - len(seed)
        # Invert the triangular number n(n + 1) / 2, the count of letters
        # appended by the first n steps, to find the steps already completed.
        completed = (isqrt(8 * appended_index + 1) - 1) // 2
        offset = appended_index - completed * (completed + 1) // 2
        # The next step copies the 0-based positions from completed to
        # 2 * completed in reverse, so count back from the last one.
        index = 2 * completed - offset
    return seed[index]


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
