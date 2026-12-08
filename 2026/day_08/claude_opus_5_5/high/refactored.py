"""Advent of Code 2026 Day 8: Word Pass."""

import sys
from math import isqrt

PART_TWO_OFFSET = 100_000_000_000_000


def parse(text: str) -> tuple[str, int, int]:
    """Parse the seed, 1-indexed password start and password length."""
    fields = dict(line.split(":", 1) for line in text.strip().splitlines())
    return (
        fields["Seed"].strip(),
        int(fields["Password start"]),
        int(fields["Password length"]),
    )


def letter_at(seed: str, index: int) -> str:
    """Return the letter at a 0-indexed position of the extended string.

    Step n appends n letters starting at len(seed) + T(n-1), where T is the
    triangular number, and offset k within that block copies index
    2n - 2 - k. Each hop maps an index p to one of roughly 2 * sqrt(2p), so
    even a 1e14 index reaches the seed within a handful of hops.

    Args:
        seed: The seed string.
        index: The 0-indexed position in the extended string.

    Returns:
        The letter at that position.
    """
    base = len(seed)
    while index >= base:
        q = index - base
        # The largest n with T(n-1) = n(n-1)/2 <= q satisfies
        # (2n-1)^2 <= 8q+1, so n = (isqrt(8q+1) + 1) // 2 exactly.
        n = (isqrt(8 * q + 1) + 1) // 2
        k = q - n * (n - 1) // 2
        index = 2 * n - 2 - k
    return seed[index]


def password(text: str, offset: int = 0) -> str:
    """Read the password after shifting its 1-indexed start by an offset."""
    seed, start, length = parse(text)
    first = start + offset - 1
    return "".join(letter_at(seed, i) for i in range(first, first + length))


def part_one(text: str) -> str:
    return password(text)


def part_two(text: str) -> str:
    return password(text, PART_TWO_OFFSET)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
