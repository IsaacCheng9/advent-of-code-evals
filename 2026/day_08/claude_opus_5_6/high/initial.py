"""Solve Advent of Code 2026 Day 8: Word Pass."""

import re
from math import isqrt
from pathlib import Path

PART_TWO_OFFSET = 100_000_000_000_000


def parse(text: str) -> tuple[str, int, int]:
    """Return the seed, 1-based password start, and password length."""
    match = re.search(
        r"Seed: (\w+)\s+Password start: (\d+)\s+Password length: (\d+)", text
    )
    if match is None:
        raise ValueError("Input does not match the expected format.")
    seed, start, length = match.groups()
    return seed, int(start), int(length)


def letter_at(seed: str, position: int) -> str:
    """Return the letter at a 1-based position of the extended string.

    Step N appends letters N to 2N - 1 in reverse, so the string has
    len(seed) + N(N + 1) / 2 letters after it. Trace the position back to the
    letter it was copied from until it lands in the seed. Each hop maps
    position p to O(sqrt(p)), so only a handful of hops are needed.
    """
    while position > len(seed):
        appended = position - len(seed)
        # Find the smallest step with step * (step + 1) / 2 >= appended.
        step = (isqrt(8 * appended - 7) + 1) // 2
        offset = appended - step * (step - 1) // 2
        position = 2 * step - offset
    return seed[position - 1]


def read_password(seed: str, start: int, length: int) -> str:
    """Return the password of the given length at a 1-based start."""
    return "".join(letter_at(seed, start + i) for i in range(length))


def part_one(text: str) -> int | str:
    """Return the password read from the extended seed."""
    return read_password(*parse(text))


def part_two(text: str) -> int | str | None:
    """Return the password after adding the Part 2 offset to its start."""
    seed, start, length = parse(text)
    return read_password(seed, start + PART_TWO_OFFSET, length)


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")
