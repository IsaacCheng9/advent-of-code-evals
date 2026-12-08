"""Advent of Code 2026 Day 8: Word Pass."""

import math
from pathlib import Path

PART_TWO_OFFSET = 100_000_000_000_000


def parse_input(text: str) -> tuple[str, int, int]:
    """Parse seed, password start, and password length from puzzle input.

    Args:
        text: Raw puzzle input text.

    Returns:
        Tuple of (seed, password_start, password_length).
    """
    fields: dict[str, str] = {}
    for line in text.strip().splitlines():
        if not line.strip():
            continue
        key, value = line.split(":", maxsplit=1)
        fields[key.strip()] = value.strip()
    return (
        fields["Seed"],
        int(fields["Password start"]),
        int(fields["Password length"]),
    )


def _char_at(seed: str, pos: int) -> str:
    """Return the 1-indexed character at pos in the extended string.

    Step n appends the reverse of positions [n, 2n - 1] immediately after
    length L_{n-1} = len(seed) + n * (n - 1) // 2. Mapping pos back to its
    source position shrinks pos to O(sqrt(pos)) each iteration, reaching the
    seed in O(log log pos) steps.

    Args:
        seed: Initial seed string.
        pos: 1-indexed character position in the extended string.

    Returns:
        The single character at the given position.
    """
    seed_len = len(seed)
    while pos > seed_len:
        offset = pos - seed_len
        step = (math.isqrt(8 * offset + 1) - 1) // 2
        while step * (step + 1) // 2 < offset:
            step += 1
        while step * (step - 1) // 2 >= offset:
            step -= 1
        prev_len = seed_len + step * (step - 1) // 2
        pos = prev_len + 2 * step - pos
    return seed[pos - 1]


def _extract_password(seed: str, start: int, length: int) -> str:
    """Extract a password substring from the extended seed string.

    Args:
        seed: Initial seed string.
        start: 1-indexed starting position of the password.
        length: Number of characters in the password.

    Returns:
        The extracted password string.
    """
    return "".join(_char_at(seed, pos) for pos in range(start, start + length))


def part_one(text: str) -> int | str:
    """Extract the Part 1 password from the extended seed string.

    Args:
        text: Raw puzzle input text.

    Returns:
        The extracted password string.
    """
    seed, start, length = parse_input(text)
    return _extract_password(seed, start, length)


def part_two(text: str) -> int | str:
    """Extract the Part 2 password after adding the protocol offset.

    Args:
        text: Raw puzzle input text.

    Returns:
        The extracted password string.
    """
    seed, start, length = parse_input(text)
    return _extract_password(seed, start + PART_TWO_OFFSET, length)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
