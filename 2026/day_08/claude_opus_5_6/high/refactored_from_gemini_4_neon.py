"""Advent of Code 2026 Day 8: Word Pass."""

from math import isqrt
from pathlib import Path

PART_TWO_OFFSET = 100_000_000_000_000


def parse_input(text: str) -> tuple[str, int, int]:
    """Parse the seed, 1-based password start, and password length."""
    seed, start, length = (
        line.partition(": ")[2] for line in text.strip().splitlines()
    )
    return seed, int(start), int(length)


def letter_at(seed: str, index: int) -> str:
    """Return the letter at a 0-based index of the extended string.

    Trace the letter back through the copies that produced it until it lands
    in the seed. Each hop shrinks the index to roughly its square root, so
    this takes O(log log index) hops.

    Args:
        seed: Starting string, which must have at least two letters.
        index: 0-based index into the extended string.

    Returns:
        The letter at the index.
    """
    while index >= len(seed):
        # The first n steps append 1 + 2 + ... + n = n(n + 1) / 2 letters, so
        # invert that to count the steps completed before this letter's step.
        appended = index - len(seed)
        steps_before = (isqrt(8 * appended + 1) - 1) // 2
        offset = appended - steps_before * (steps_before + 1) // 2
        # Step n + 1 copies 0-based indices n to 2n, starting from the end.
        index = 2 * steps_before - offset
    return seed[index]


def find_password(seed: str, start: int, length: int) -> str:
    """Read the password from its 1-based start in the extended string."""
    first = start - 1
    return "".join(letter_at(seed, i) for i in range(first, first + length))


def part_one(text: str) -> str:
    """Return the password at the given start."""
    return find_password(*parse_input(text))


def part_two(text: str) -> str:
    """Return the password after shifting the start by the protocol offset."""
    seed, start, length = parse_input(text)
    return find_password(seed, start + PART_TWO_OFFSET, length)


def main() -> None:
    """Print both answers for the local Day 8 input file."""
    text = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
